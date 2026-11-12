"""Read-only, sanitized projection of existing product stores and evidence services.

The optional custody catalog pins published manifests, not statuses or authority.
No browser-supplied identifiers are resolved as files, URLs, grants or actions.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import base64
import json
from pathlib import Path
import re

from app.core.api_execution import APIExecution, ROOT
from app.core.baseline_files import read_bounded
from app.core.diagnosis_service import DiagnosisService
from app.core.diagnostic_trials import DiagnosticTrials
from app.core.generation_proposal import proposal_digest
from app.core import package_review_service as reviews
from app.core.product_workspace import ProductWorkspace
from app.core.scenario_intent import resolve_design_evidence
from app.selected_plan_contracts import parse_plan


class ConsoleDataError(ValueError):
    pass


SENSITIVE = re.compile(r'password|secret|authorization|cookie|credential|session|(?:^|[._])token(?:$|[._])', re.I)
SECRET_VALUE = re.compile(
    r'\b(?:Bearer|Token)\s+[A-Za-z0-9._~+/=-]+|'
    r'\b(?:gsk_|sk-|ghp_|github_pat_)[A-Za-z0-9_-]+|'
    r'\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+|'
    r'-----BEGIN [A-Z ]*PRIVATE KEY-----|'
    r'(?i:(?:password|api[_ -]?key|secret|authorization|cookie|access[_ -]?token|session[_ -]?token)\s*[:=]\s*[^\s,;]+)|'
    r'(?i:(?<![A-Za-z0-9])[A-Z]:[\\/][^\s]+|\\\\[^\s]+)|'
    r'\b[A-Za-z0-9+/=_-]{80,}\b'
)
DIGEST = re.compile(r'sha256:[a-f0-9]{64}')
NAME = re.compile(r'[a-zA-Z0-9_.-]+')


def text(value, limit=4000):
    """Display text only; raw evidence, environment, bodies and headers never export."""
    if value is None or isinstance(value, (bool, int, float)):
        return value
    value = str(value)
    value = SECRET_VALUE.sub('[redacted]', value)
    value = re.sub(r'(https?://)[^\s/@]+(?::[^\s/@]*)?@', r'\1[credentials withheld]@', value)
    # Evidence source URLs are displayed as inert text; strip all URL queries/fragments.
    value = re.sub(r'(https?://[^\s?#]+)[?#][^\s]*', r'\1 [parameters withheld]', value)
    return ''.join(c for c in value[:limit] if c in '\n\t' or ord(c) >= 32)


def fields(value, names):
    return {key: text(value.get(key)) for key in names}


def checks(values):
    result = []
    for value in values[:100]:
        name = value.get('name', value.get('path', value.get('kind', 'status')))
        private = bool(SENSITIVE.search(name))
        result.append(dict(name=text(name), operator=text(value.get('operator', 'eq')),
            expected='[presence check only]' if private else text(value.get('expected')),
            observed='[value withheld]' if private else text(value.get('observed')),
            passed=value.get('passed') is True))
    return result


def outcome_counts(values):
    counts = Counter(values)
    # Preserve timeout/error/unknown outcomes instead of disappearing them from totals.
    return {**{k: counts[k] for k in ('passed', 'failed', 'skipped', 'not_run')},
        **{k: v for k, v in counts.items() if k not in ('passed', 'failed', 'skipped', 'not_run')}}


def scenario_steps(values):
    display = []
    for step in values:
        try:
            item = json.loads(step)
        except (ValueError, TypeError):
            display.append(text(step))
            continue
        if not isinstance(item, dict) or 'method' not in item or 'status' not in item:
            raise ConsoleDataError('SCENARIO_STEP_SCHEMA')
        display.append(text(item['method'] + ' ' + item['route'] + ' · actor ' + item['actor'] + ' · HTTP ' + str(item['status'])))
    return display


def json_file(path, digest=None):
    raw = read_bounded(path)
    if digest is not None and (not DIGEST.fullmatch(digest) or proposal_digest(raw) != digest):
        raise ConsoleDataError('EVIDENCE_INTEGRITY')
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ConsoleDataError('EVIDENCE_SCHEMA')
    return value


def child(root, name):
    # Local stored references still cannot escape their original artifact directory.
    if not isinstance(name, str) or not NAME.fullmatch(name) or name in ('.', '..'):
        raise ConsoleDataError('EVIDENCE_REFERENCE')
    path = root / name
    if path.resolve().parent != root.resolve():
        raise ConsoleDataError('EVIDENCE_REFERENCE')
    return path


def claim_started_at(path, digest):
    """Display recorded admission time, never filesystem modification time."""
    claim = json_file(path)
    if claim.get('packet_digest') != digest:
        raise ConsoleDataError('CLAIM_IDENTITY')
    epoch = claim.get('started_epoch')
    if isinstance(epoch, bool) or not isinstance(epoch, (int, float)):
        raise ConsoleDataError('CLAIM_TIME')
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat().replace('+00:00', 'Z')


def observation(value):
    return {**fields(value, ('observation_id', 'run_id', 'criterion_id', 'test_id',
        'oracle_digest', 'oracle_text', 'build_digest', 'environment_digest',
        'artifact_digest', 'operation', 'original_failure', 'transport_error', 'source', 'custody')),
        'actor_verified': value['actor_verified'] is True,
        'target_ready': value['target_ready'] is True, 'checks': checks(value['checks']),
        'evidence': [fields(e, ('kind', 'digest', 'pointer')) for e in value['evidence']]}


class OperatorReadModel:
    def __init__(self, workspace, catalog=None):
        self.workspace_root = Path(workspace).absolute()
        self.catalog = Path(catalog).absolute() if catalog else None

    def _custody(self, key, root):
        if self.catalog is None:
            raise ConsoleDataError('CUSTODY_CATALOG_REQUIRED')
        index = json_file(self.catalog)
        entry = index['sources'].get(key)
        if entry is None:
            raise ConsoleDataError('CUSTODY_NOT_REGISTERED')
        relative = Path(entry['manifest'])
        manifest_path = ROOT / relative
        if relative.is_absolute() or not manifest_path.resolve().is_relative_to(ROOT / 'docs'):
            raise ConsoleDataError('CUSTODY_REFERENCE')
        manifest = json_file(manifest_path, entry['digest'])
        for name, digest in manifest['files'].items():
            if proposal_digest(read_bounded(child(root, name))) != digest:
                raise ConsoleDataError('EVIDENCE_INTEGRITY')
        return manifest['files']

    @staticmethod
    def _error(kind, identity):
        # Never propagate exception text: it may contain local paths or private data.
        return dict(kind=kind, identity=text(identity), code='EVIDENCE_UNAVAILABLE_OR_CORRUPT',
            message='Evidence could not be verified. No result or diagnosis is inferred. Inspect the original local custody records.')

    def snapshot(self):
        # Reopen existing stores for every request. Their public readers use mode=ro;
        # no graph session, checkpoint initialization, local_context or write API.
        w = ProductWorkspace(self.workspace_root)
        before = w.reviews.snapshot()
        history = w.baseline.history(w.binding.project.project_id)
        if history.next_after_sequence is not None:
            raise ConsoleDataError('HISTORY_LIMIT')
        baseline_head = next((d.resulting_active_digest for d in reversed(history.decisions)
            if d.resulting_active_digest), None)
        if baseline_head is None:
            raise ConsoleDataError('ACTIVE_BASELINE_REQUIRED')
        baseline_view = w.baseline.inspect(w.binding.project.project_id, baseline_head)
        baseline = baseline_view.snapshot
        reqs = {r.requirement_id: r for r in baseline.requirements}
        criteria = {c.criterion_id: c for c in baseline.criteria}
        output = dict(schema_version=1, read_only=True,
            project=dict(project_id=w.binding.project.project_id,
                title='RealWorld · Article ownership' if any(s.reference.startswith('https://github.com/realworld-apps/') for s in baseline.sources) else 'ATS project',
                baseline_digest=baseline.digest, requirements=len(reqs), criteria=len(criteria)),
            reviews=[], decisions=[], runs=[], batches=[], errors=[], criteria=[], blockers=[],
            assurance=dict(worker_origin='Owned local API worker; host references verified',
                inner_m3='untrusted_import', diagnosis='Controlled seeded experiments only',
                production_trusted_ingestion=False, independent_review='FIT-03 remains open',
                legacy_repair='F01 remains open; no legacy repair route is exposed'))
        output['reviews'].append(dict(kind='M0', subject=baseline.digest,
            status=baseline_view.review.status, effective=baseline_view.review.status == 'approved' and
                baseline_view.review.active_digest == baseline.digest,
            sequence=baseline_view.review.project_sequence, blockers=[]))
        scenarios = []
        for (kind, digest), stored in before.subjects.items():
            review = (reviews.assess_plan_review if kind == 'plan' else reviews.assess_package_review)(w.reviews, w.baseline, digest)
            effective = review.plan_review_effective if kind == 'plan' else review.package_review_effective
            output['reviews'].append(dict(kind='M1' if kind == 'plan' else 'M2-R', subject=digest,
                status=review.raw_status, effective=effective, sequence=review.latest_decision_sequence,
                blockers=[text(b) for b in review.blockers], baseline_digest=stored.subject.baseline_digest))
            if kind == 'plan' and effective and stored.subject.baseline_digest == baseline.digest:
                plan = parse_plan(w.reviews.export_subject('plan', digest))
                scenarios.extend(dict(scenario_id=s.scenario_id, criterion_id=s.criterion_id,
                    plan_digest=digest, title=text(s.title), preconditions=[text(p) for p in s.preconditions],
                    steps=scenario_steps(s.steps)) for s in plan.scenarios)
        for d in history.decisions:
            output['decisions'].append(dict(kind='M0', subject=d.subject_digest, decision=d.decision,
                sequence=d.sequence, recorded_at=d.recorded_at, note=text(d.reason), reviewer=text(d.reviewer_label)))
        for d in before.decisions:
            output['decisions'].append(dict(kind='M1' if d.kind == 'plan' else 'M2-R', subject=d.subject_digest,
                decision=d.decision, sequence=d.sequence, recorded_at=d.recorded_at, note=text(d.note), reviewer=text(d.reviewer_label)))
        # Discovery is restricted to product-owned filenames, never browser paths.
        api = APIExecution(w)
        reports = []
        packet_paths = sorted(w.root.glob('api-packet-*.json'))
        batch_paths = sorted(w.root.glob('diagnostic-packet-*.json'))
        if len(packet_paths) + len(batch_paths) > 100:
            raise ConsoleDataError('HISTORY_LIMIT')
        for path in packet_paths:
            digest = 'sha256:' + path.stem.removeprefix('api-packet-')
            run_id = digest
            try:
                packet = api.packet(digest); run_id = packet.run_id
                if packet.project_id != w.binding.project.project_id:
                    raise ConsoleDataError('PROJECT_MISMATCH')
                result = api.replay(digest)
                run = dict(run_id=run_id, packet_digest=digest, execution=result['execution'],
                    started_at=claim_started_at(w.path('api-claim-' + run_id + '.json'), digest),
                    failure=text(result.get('failure')), image_digest=packet.image_digest,
                    package_digest=packet.package_digest, environment=packet.profile,
                    application_requests=result.get('requests'), elapsed_ms=None, tests=[],
                    counts=None, evidence_state='result_reference_verified', manual_hold=None, deferred=None)
                if result['execution'] == 'finished':
                    packet, report, report_digest, _ = DiagnosisService(w).load_selected_run(digest)
                    root = ROOT / 'tmp/api-run-20261110' / run_id
                    manifest = self._custody('run:' + run_id, root)
                    if manifest.get('report.json') != report_digest:
                        raise ConsoleDataError('REPORT_MANIFEST_MISMATCH')
                    package = api.authority(packet)
                    plan = parse_plan(w.reviews.export_subject('plan', packet.plan_digest))
                    design = resolve_design_evidence(plan.design, baseline)
                    scs = {s.scenario_id: s for s in plan.scenarios}
                    by_key = {s.scenario_key: s for s in plan.scenarios}
                    designs = {s.scenario_key: s for s in design.proposal.scenarios}
                    files = {f.path: f for f in package.manifest.files}
                    payloads = {f.path: base64.b64decode(f.content_base64, validate=True) for f in package.payloads}
                    for test in report['tests']:
                        scenario = scs[test['scenario_id']]
                        calls = [c for c in report['worker_evidence']['calls'] if c['scenario_id'] == test['scenario_id']]
                        assertion_sources = []
                        for span in test['assertion_ranges']:
                            raw = payloads[span['path']]
                            if proposal_digest(raw) != files[span['path']].digest:
                                raise ConsoleDataError('PACKAGE_BYTES_CHANGED')
                            assertion_sources.append(dict(path=text(span['path']), start_byte=span['start_byte'],
                                end_byte=span['end_byte'], content=text(raw[span['start_byte']:span['end_byte']].decode('utf-8'), 12000)))
                        run['tests'].append({**fields(test, ('test_id', 'scenario_id', 'criterion_id', 'outcome', 'expected_outcome')),
                            'title': text(scenario.title), 'requirement_id': criteria[test['criterion_id']].requirement_id,
                            'dependencies': [dict(scenario_id=by_key[key].scenario_id, title=text(by_key[key].title),
                                criterion_id=by_key[key].criterion_id) for key in designs[scenario.scenario_key].after],
                            'assertion_sources': assertion_sources,
                            'approved_steps': [dict(method=text(s['method']), route=text(s['route']), status=s['status'],
                                actor=text(s['actor']), resource_binding=text(s.get('resource')),
                                session_binding=text(s.get('session')),
                                checks=[dict(path=text(c['path']), operator=c['operator'], value=text(c['value'])) for c in s['checks']]) for s in map(json.loads, scenario.steps)],
                            'observations': [dict(ordinal=c['ordinal'], method=text(c['method']), status=c['status'],
                                transport_ms=c['transport_ms'], actor=text(c['actor']), path=text(c['path']),
                                session_bound=c['session_bound'] is True, response_bytes=c['response_bytes'],
                                checks=checks(c['checks'])) for c in calls]})
                    counts = outcome_counts(t['outcome'] for t in report['tests'])
                    scope = Counter(c['status'] for c in report['criteria'])
                    if report['reconciliation']['provenance'] != 'untrusted_import':
                        raise ConsoleDataError('UNSUPPORTED_PROVENANCE')
                    run.update(counts=counts,
                        manual_hold=scope['HOLD'], deferred=scope['deferred'], elapsed_ms=report['worker_evidence']['elapsed_ms'],
                        report_digest=report_digest, plan_digest=packet.plan_digest, baseline_digest=packet.baseline_digest,
                        evidence_state='local_custody_verified', environment=report['worker_evidence']['profile'],
                        criteria=report['criteria'], original_m3=report['reconciliation']['provenance'],
                        test_count=len(report['tests']))
                    reports.append(run)
                output['runs'].append(run)
            except Exception:
                output['errors'].append(self._error('run', run_id))
        for path in batch_paths:
            digest = 'sha256:' + path.stem.removeprefix('diagnostic-packet-')
            batch_id = digest
            try:
                output['batches'].append(self._batch(w, digest))
            except Exception:
                output['errors'].append(self._error('diagnostic batch', batch_id))
        # Coverage can only come from a verified actual report of this exact active baseline.
        applicable = [r for r in reports if r['baseline_digest'] == baseline.digest]
        # One real baseline currently exists. Multiple observations remain separate;
        # conflicting criterion outcomes cannot be silently promoted to pass.
        for c in baseline.criteria:
            rows = [row for r in applicable for row in r['criteria'] if row['criterion_id'] == c.criterion_id]
            statuses = {row['status'] for row in rows}
            status = next(iter(statuses)) if len(statuses) == 1 else 'conflicting' if statuses else 'unverified'
            output['criteria'].append(dict(criterion_id=c.criterion_id, requirement_id=c.requirement_id,
                title=text(reqs[c.requirement_id].title), action=text(c.action), expected_outcome=text(c.expected_outcome),
                status=status, origin=c.origin, support=c.automation_support,
                rationale=text(rows[0]['rationale']) if rows else 'No verified actual report for this criterion.',
                test_ids=sorted({t for row in rows for t in row['test_ids']}),
                scenarios=[s for s in scenarios if s['criterion_id'] == c.criterion_id],
                sources=[fields(s.model_dump(mode='json'), ('evidence_id', 'reference', 'excerpt', 'content_digest'))
                    for s in baseline.sources if s.evidence_id in c.source_ids]))
        output['coverage'] = dict(Counter(c['status'] for c in output['criteria']))
        output['runs'].sort(key=lambda r: r['started_at'], reverse=True)
        output['blockers'] = [
            'Manual/UI criteria require reviewed DOM, navigation and browser-session qualification.',
            'Deferred criteria are retained outside the executed selection.',
            'Operator review and execution controls are not implemented in this read-only console.',
            'FIT-03, production evidence ingestion, legacy F01 and historical regression failures remain open.']
        # Detect authority changes during the multi-store read instead of presenting an atomic claim.
        if w.reviews.snapshot() != before or w.baseline.history(w.binding.project.project_id) != history:
            raise ConsoleDataError('STATE_CHANGED_DURING_READ')
        w.verify()
        return output

    def _batch(self, w, digest):
        service = DiagnosticTrials(w)
        packet = service.packet(digest)
        parent = APIExecution(w).packet(packet.baseline_packet_digest)
        if parent.project_id != w.binding.project.project_id:
            raise ConsoleDataError('PROJECT_MISMATCH')
        result = service.inspect(digest)
        if result['execution'] != 'finished':
            return dict(batch_id=packet.batch_id, execution=result['execution'], cases=[], repair=None)
        root = service.root(packet.batch_id) / 'execution'
        grant = json_file(w.path('diagnostic-authority-' + packet.batch_id + '.json'))
        claim = json_file(w.path('diagnostic-claim-' + packet.batch_id + '.json'))
        if (grant['packet_digest'] != digest or claim['packet_digest'] != digest or
                grant['reviewed_probe_packages'] != [packet.good_probe_digest, packet.broken_probe_digest, packet.repair_probe_digest]):
            raise ConsoleDataError('DIAG_REVIEW_IDENTITY')
        manifest = self._custody('batch:' + packet.batch_id, root)
        report = json_file(root / 'report.json', result['report_digest'])
        if manifest.get('report.json') != result['report_digest'] or report['packet_digest'] != digest:
            raise ConsoleDataError('BATCH_IDENTITY')
        cases = []
        for row in report['results']:
            diagnosis = DiagnosisService(w).inspect(row['diagnosis']['diagnosis_digest'])
            o = diagnosis['observation']
            if (o['project_id'] != w.binding.project.project_id or o['parent_package_digest'] != packet.parent_package_digest
                    or o['baseline_digest'] != packet.baseline_digest or o['source'] != 'actual_diagnostic_trial'):
                raise ConsoleDataError('DIAG_IDENTITY')
            for obs in [o, *diagnosis['controls']]:
                for ref in obs['evidence']:
                    if manifest.get(ref['pointer']) != ref['digest']:
                        raise ConsoleDataError('DIAG_CUSTODY')
                    json_file(child(root, ref['pointer']), ref['digest'])
            case_packet = next(c for c in packet.cases if c.key == row['case'])
            cases.append(dict(case=row['case'], run_id=o['run_id'],
                native_failed=row['native_failed'], application_requests=row['observed_http_requests'],
                diagnosis_digest=row['diagnosis']['diagnosis_digest'], outcome=text(diagnosis['outcome']),
                image_digest=packet.image_digest, package_digest=packet.parent_package_digest,
                target_variant=case_packet.target_variant,
                findings=[fields(f, ('category', 'state', 'reason', 'evidence_scope')) for f in diagnosis['findings']],
                observation=observation(o), controls=[observation(c) for c in diagnosis['controls']],
                alternatives=[text(a) for a in diagnosis['alternatives']], uncertainty=[text(a) for a in diagnosis['uncertainty']]))
        repair = None
        if report['repair_proposal']:
            name = report['repair_proposal']
            proposal = json_file(child(root, name), manifest[name])
            good = json_file(root / 'repair-good-build-validation.json', manifest['repair-good-build-validation.json'])
            bad = json_file(root / 'repair-defect-sensitivity.json', manifest['repair-defect-sensitivity.json'])
            if (proposal['proposed_package_digest'] != packet.repair_probe_digest
                    or good['oracle_digest'] != bad['oracle_digest'] or good['test_id'] != bad['test_id']
                    or good['criterion_id'] != bad['criterion_id']):
                raise ConsoleDataError('REPAIR_IDENTITY')
            repair = {**fields(proposal, ('status', 'mechanism', 'diff', 'oracle_digest', 'test_id', 'criterion_id',
                'broken_package_digest', 'proposed_package_digest', 'review_scope')),
                'oracle_preserved': proposal['oracle_preserved'] is True, 'automatically_applied': False,
                'experimental_review_packet': digest, 'original_package_promoted': False,
                'correct_build': observation(good), 'defective_build': observation(bad)}
        return dict(batch_id=packet.batch_id, execution=result['execution'], report_digest=result['report_digest'],
            started_at=claim_started_at(w.path('diagnostic-claim-' + packet.batch_id + '.json'), digest),
            packet_digest=digest, elapsed_ms=report['elapsed_ms'], application_requests=report['application_requests'],
            qualification_scope=text(report['qualification_scope']), evidence_scope=text(report['evidence_scope']),
            production_trust_qualified=False, inner_m3=report['original_m3_provenance'], cases=cases, repair=repair)
