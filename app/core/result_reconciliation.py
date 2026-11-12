"""Pure M3 planned-versus-observed accounting; imports perform no external effects."""
from __future__ import annotations

from collections import defaultdict

from app.baseline_contracts import BaselineSnapshotV1, M0Error, parse_json, validate_model
from app.plan_contracts import PlanError, parse_plan
from app.artifact_contracts import ArtifactError, parse_artifact_package
from app.core.artifact_policy import validate_artifact_references
from app.core.playwright_results import read_playwright_report
from app.result_contracts import (
    ResultError, ObservationBatchV1, AttemptContextV1, TestObservationV1,
    DiscrepancyV1, RunnerIssueV1, PairResultV1, PairKeyV1, FractionV1,
    ResultMetricsV1, CriterionRollupV1, ResultGapV1, ReconciliationV1,
    MAX_INPUT, MAX_PAIRS, MAX_OBSERVATIONS, MAX_ISSUES, MAX_DISCREPANCIES,
    MAX_AGGREGATE, MAX_AUXILIARY, POLICY_VERSION, HARD_CODES, _wire,
    decode_result_json, raw_digest, resolve_reference,
)

def _pair(v): return v.test_id, v.configuration_key


def _evidence_key(v):
    return v.evidence.document_digest, v.evidence.pointer


def _expected_inventory(package):
    if sum(len(t.configuration_keys) for t in package.manifest.tests)>MAX_PAIRS:
        raise ResultError('LIMIT_EXCEEDED')
    return {(t.test_id,key) for t in package.manifest.tests for key in t.configuration_keys}


def _fraction(numerator, denominator):
    def records(keys):
        return tuple(PairKeyV1(schema_version=1,test_id=t,configuration_key=c) for t,c in sorted(keys))
    return FractionV1(schema_version=1,numerator=records(numerator),denominator=records(denominator),
        fraction=len(numerator)/len(denominator) if denominator else None,
        reason=None if denominator else 'empty_denominator')


def _correlation(document, context):
    """Compare explicit claims; absence never becomes authentication."""
    if type(document) is not dict:
        return
    if 'context' in document and AttemptContextV1.model_validate(document['context']) != context:
        raise ResultError('AUTHORITY_MISMATCH')
    for name,value in context.model_dump().items():
        if name!='schema_version' and name in document and document[name]!=value:
            raise ResultError('AUTHORITY_MISMATCH')


def _reconcile(baseline_bytes, plan_bytes, package_bytes, batch_bytes, raw_report_bytes, auxiliary_documents):
    for raw in (baseline_bytes,plan_bytes,package_bytes):
        if type(raw) is not bytes or raw.startswith(b'\xef\xbb\xbf'):
            raise ResultError('INVALID_INPUT')
        if len(raw)>MAX_INPUT:
            raise ResultError('LIMIT_EXCEEDED')
    baseline=validate_model(BaselineSnapshotV1,parse_json(baseline_bytes))
    plan=parse_plan(plan_bytes);package=parse_artifact_package(package_bytes)
    validate_artifact_references(package,plan,baseline)
    return _reconcile_inventory(baseline,plan,package,batch_bytes,raw_report_bytes,auxiliary_documents)


def _reconcile_inventory(baseline,plan,package,batch_bytes,raw_report_bytes,auxiliary_documents,*,native_paths=None,decode_document=None):
    """Shared accounting after each versioned ingress validates its own parents.

    V1 keeps its original strict parsers. Selected API ingress validates the full
    selected envelope and never converts its parent into a legacy plan.
    """
    batch=ObservationBatchV1.model_validate(decode_result_json(batch_bytes))
    binding=batch.binding;context=binding.context;manifest=package.manifest
    if (context.project_id,context.baseline_digest,context.plan_digest,context.package_digest) != (
            baseline.project_id,baseline.digest,plan.digest,package.digest):
        raise ResultError('AUTHORITY_MISMATCH')
    expected=_expected_inventory(package)
    declared={v.configuration_key:v.runner_project_name for v in binding.configuration_bindings}
    if declared!={v.configuration_key:v.project_name for v in manifest.configurations}:
        raise ResultError('AUTHORITY_MISMATCH')
    if type(raw_report_bytes) is not bytes:
        raise ResultError('INVALID_INPUT')
    if len(raw_report_bytes)>MAX_INPUT:
        raise ResultError('LIMIT_EXCEEDED')
    if raw_digest(raw_report_bytes)!=binding.raw_report_digest:
        raise ResultError('INTEGRITY_ERROR')
    if type(auxiliary_documents) is not dict:
        raise ResultError('INVALID_INPUT')
    if len(auxiliary_documents)>MAX_AUXILIARY:
        raise ResultError('LIMIT_EXCEEDED')
    total=len(raw_report_bytes)
    for key,raw in auxiliary_documents.items():
        if type(key) is not str or type(raw) is not bytes:
            raise ResultError('INVALID_INPUT')
        total+=len(raw)
        if len(raw)>MAX_INPUT or total>MAX_AGGREGATE:
            raise ResultError('LIMIT_EXCEEDED')
        if raw_digest(raw)!=key:
            raise ResultError('INTEGRITY_ERROR')
    if total>MAX_AGGREGATE:
        raise ResultError('LIMIT_EXCEEDED')
    decoder=decode_document or decode_result_json
    raw=decoder(raw_report_bytes)
    documents={binding.raw_report_digest:raw}
    for h,body in auxiliary_documents.items():
        documents[h]=decoder(body)
    for document in documents.values():
        _correlation(document,context)
    if batch.termination.evidence is not None:
        claim=resolve_reference(batch.termination.evidence,documents)
        if (type(claim) is not dict or claim.get('status')!=batch.termination.status
                or type(claim.get('exit_code')) is not type(batch.termination.exit_code)
                or claim.get('exit_code')!=batch.termination.exit_code):
            raise ResultError('INTEGRITY_ERROR')

    if binding.adapter_id=='synthetic-observations-v1':
        if type(raw) is not dict or set(raw)!={'context','observations','runner_issues','termination'}:
            raise ResultError('INVALID_INPUT')
        if type(raw['observations']) not in (tuple,list) or type(raw['runner_issues']) not in (tuple,list):
            raise ResultError('INVALID_INPUT')
        if len(raw['observations'])!=len(batch.observations) or len(raw['runner_issues'])!=len(batch.runner_issues):
            raise ResultError('INTEGRITY_ERROR')
        observations=list(batch.observations);issues=list(batch.runner_issues);discrepancies=[]
        # A fixture cannot omit records or point every observation to the same occurrence.
        for name,records in (('observations',observations),('runner_issues',issues)):
            for i,record in enumerate(records):
                pointed=resolve_reference(record.evidence,documents)
                if (record.evidence.document_digest!=binding.raw_report_digest or record.evidence.pointer!='/'+name+'/'+str(i)
                        or pointed!=record.model_dump(mode='python',exclude={'evidence'})):
                    raise ResultError('INTEGRITY_ERROR')
    else:
        if batch.observations or batch.runner_issues:
            raise ResultError('INVALID_INPUT')
        observations,issues,discrepancies=read_playwright_report(raw,binding,
            native_paths if native_paths is not None else {t.test_id:t.spec_path for t in manifest.tests},selected_api=native_paths is not None)
    if len(observations)>MAX_OBSERVATIONS or len(issues)>MAX_ISSUES or len(discrepancies)>MAX_DISCREPANCIES:
        raise ResultError('LIMIT_EXCEEDED')
    for record in (*observations,*issues,*discrepancies):
        resolve_reference(record.evidence,documents)

    codes_by_pair=defaultdict(set)
    for d in discrepancies:codes_by_pair[_pair(d)].add(d.code)

    def discrepancy(code, tid, config, evidence):
        if len(discrepancies)>=MAX_DISCREPANCIES:
            raise ResultError('LIMIT_EXCEEDED')
        discrepancies.append(DiscrepancyV1(schema_version=1,code=code,test_id=tid,configuration_key=config,evidence=evidence))
        codes_by_pair[(tid,config)].add(code)

    def issue(code,phase,tid,config,evidence):
        if len(issues)>=MAX_ISSUES:
            raise ResultError('LIMIT_EXCEEDED')
        issues.append(RunnerIssueV1(schema_version=1,code=code,phase=phase,test_id=tid,configuration_key=config,evidence=evidence))

    if batch.termination.status in ('interrupted','infrastructure_failed'):
        issue('INTERRUPTED_RUN' if batch.termination.status=='interrupted' else 'INFRASTRUCTURE_FAILURE',
              'runner',None,None,batch.termination.evidence)
    tests={t.test_id:t for t in manifest.tests};configs={c.configuration_key for c in manifest.configurations}
    groups=defaultdict(list); native=defaultdict(list)
    for obs in observations:
        pair=_pair(obs)
        if None in pair:code='MISSING_IDENTITY'
        elif obs.test_id not in tests:code='UNKNOWN_TEST'
        elif obs.configuration_key not in configs:code='UNKNOWN_CONFIGURATION'
        elif pair not in expected:code='FOREIGN_PAIR'
        else:code=None
        if code is not None:
            discrepancy(code,*pair,obs.evidence)
            continue
        groups[pair].append(obs)
        if obs.runner_test_id is not None:
            native[(obs.runner_test_id,obs.configuration_key)].append(obs)
        if obs.phase!='test':
            issue('UNSUPPORTED_PHASE_COMPOSITION',obs.phase,*pair,obs.evidence)
    for entries in native.values():
        if len({v.test_id for v in entries})>1:
            for obs in entries:discrepancy('RUNNER_ID_CONFLICT',*_pair(obs),obs.evidence)

    scenarios={s.scenario_id:s for s in plan.scenarios}
    pairs=[];reported=set()
    for pair in sorted(expected):
        entries=groups[pair]
        if entries and not codes_by_pair[pair]&{'SPEC_PATH_MISMATCH','RUNNER_ID_CONFLICT'}:
            reported.add(pair)
        by_retry=defaultdict(list)
        for obs in entries:
            by_retry[(obs.retry_index,obs.phase)].append(obs)
        for duplicates in by_retry.values():
            if len(duplicates)>1:
                fingerprints={(o.outcome,o.expectation,o.native_status,o.runner_test_id) for o in duplicates}
                for obs in duplicates:
                    discrepancy('CONTRADICTORY_OBSERVATION' if len(fingerprints)>1 else 'DUPLICATE_OBSERVATION',*pair,obs.evidence)
        retries=sorted((v for v in entries if v.phase=='test'),key=lambda v:(v.retry_index,*_evidence_key(v)))
        if len({v.expectation for v in retries})>1:
            for obs in retries:discrepancy('CONTRADICTORY_OBSERVATION',*pair,obs.evidence)
        if len({v.runner_test_id for v in retries if v.runner_test_id is not None})>1:
            for obs in retries:discrepancy('RUNNER_ID_CONFLICT',*pair,obs.evidence)
        indices=sorted(set(v.retry_index for v in retries))
        gap=bool(indices and indices!=list(range(indices[-1]+1)))
        if gap:
            for obs in retries:discrepancy('RETRY_GAP',*pair,obs.evidence)
        if not gap:
            for previous,current in zip(retries,retries[1:]):
                if previous.outcome not in ('failed','timed_out') or previous.expectation=='expected_failure':
                    discrepancy('INVALID_RETRY_CHAIN',*pair,previous.evidence)
                    discrepancy('INVALID_RETRY_CHAIN',*pair,current.evidence)
        codes=codes_by_pair[pair]
        if codes&HARD_CODES:state='conflicted'
        elif not entries:state='incomplete' if 'NO_ATTEMPT_RESULT' in codes else 'missing'
        elif gap or not retries or any(v.phase!='test' for v in entries) or batch.termination.status=='unknown':state='incomplete'
        else:state='resolved'
        final=retries[-1].outcome if state=='resolved' else None
        expectation='unknown';retry_class='unknown'
        if final is not None:
            exp=retries[-1].expectation
            if final!='unknown' and exp!='unknown':
                expectation='met' if (exp,final) in (('normal','passed'),('expected_failure','failed'),('expected_skip','skipped')) else 'unmet'
            retry_class='none' if len(retries)==1 else 'flaky' if final=='passed' and any(v.outcome in ('failed','timed_out') for v in retries[:-1]) else 'consistent' if len({v.outcome for v in retries})==1 else 'unknown'
        test=tests[pair[0]]
        refs=tuple(v.evidence for v in sorted(entries,key=_evidence_key))
        pairs.append(PairResultV1(schema_version=1,test_id=pair[0],configuration_key=pair[1],scenario_id=test.scenario_id,
            criterion_id=scenarios[test.scenario_id].criterion_id,state=state,observation_references=refs,retries=tuple(retries),
            final_outcome=final,expectation_result=expectation,retry_class=retry_class))

    term=batch.termination
    unexpected=any(p.state=='resolved' and p.expectation_result=='unmet' and p.final_outcome in ('failed','timed_out','error','passed') for p in pairs)
    all_normal_pass=bool(pairs) and all(p.state=='resolved' and p.final_outcome=='passed' and p.retries[-1].expectation=='normal' for p in pairs)
    if term.status=='completed' and ((term.exit_code==0 and unexpected) or (term.exit_code!=0 and all_normal_pass and not issues)):
        discrepancy('TERMINATION_CONFLICT',None,None,term.evidence)
    def dkey(d):return d.code,d.test_id or '',d.configuration_key or '',*_evidence_key(d)
    # One diagnostic per code/source occurrence; duplicate input occurrences have distinct pointers.
    distinct_discrepancies={dkey(d):d for d in discrepancies}
    discrepancies=tuple(distinct_discrepancies[key] for key in sorted(distinct_discrepancies))
    def ikey(i):return i.code,i.phase,i.test_id or '',i.configuration_key or '',*_evidence_key(i)
    distinct_issues={ikey(i):i for i in issues}
    issues=tuple(distinct_issues[key] for key in sorted(distinct_issues))
    decisive={_pair(p) for p in pairs if p.state=='resolved' and p.final_outcome in ('passed','failed')}
    passes={_pair(p) for p in pairs if p.state=='resolved' and p.final_outcome=='passed'}
    if not expected:accounting='empty_inventory'
    elif any(d.code in HARD_CODES for d in discrepancies):accounting='invalid_evidence'
    elif decisive!=expected or issues or term.status!='completed':accounting='partial'
    else:accounting='complete'

    gaps=[]
    def gap_record(code,criterion_id=None,scenario_id=None,configuration_key=None,requirement_id=None):
        gaps.append(ResultGapV1(schema_version=1,code=code,criterion_id=criterion_id,scenario_id=scenario_id,configuration_key=configuration_key,requirement_id=requirement_id))
    for d in manifest.scenario_dispositions:
        if d.status=='unbuilt':gap_record('SCENARIO_UNBUILT',scenarios[d.scenario_id].criterion_id,d.scenario_id)
    used={c for _,c in expected}
    for c in manifest.configurations:
        if c.configuration_key not in used:gap_record('CONFIGURATION_UNUSED',configuration_key=c.configuration_key)
    if not expected:gap_record('NO_TESTS')
    for d in plan.dispositions:
        if d.status!='planned':gap_record('CRITERION_UNSUPPORTED' if d.status=='unsupported' else 'CRITERION_UNPLANNED',d.criterion_id)
    for criterion in baseline.criteria:
        if criterion.clarity=='unresolved':gap_record('CRITERION_UNRESOLVED',criterion.criterion_id)
    for requirement in baseline.requirements:
        if not any(c.requirement_id==requirement.requirement_id for c in baseline.criteria):
            gap_record('REQUIREMENT_NO_CRITERIA',requirement_id=requirement.requirement_id)
    gaps=tuple(sorted(gaps,key=lambda g:(g.code,g.criterion_id or '',g.scenario_id or '',g.configuration_key or '',g.requirement_id or '')))
    rollups=[]
    for criterion in sorted(baseline.criteria,key=lambda c:c.criterion_id):
        required=tuple(p for p in pairs if p.criterion_id==criterion.criterion_id);reasons=[]
        if not required:reasons.append('NO_PAIRS')
        if any(g.criterion_id==criterion.criterion_id for g in gaps):reasons.append('DESIGN_GAP')
        if any(not(p.state=='resolved' and p.final_outcome=='passed' and p.expectation_result=='met' and p.retry_class=='none') for p in required):
            reasons.append('PAIR_NOT_NORMAL_PASS')
        if discrepancies or issues or term.status!='completed':reasons.append('EVIDENCE_ISSUE')
        rollups.append(CriterionRollupV1(schema_version=1,criterion_id=criterion.criterion_id,
            required_pairs=tuple(PairKeyV1(schema_version=1,test_id=p.test_id,configuration_key=p.configuration_key) for p in required),
            candidate_normal_pass=not reasons,unmet_reasons=tuple(sorted(reasons))))
    input_digest=raw_digest(_wire(dict(schema_version=1,policy_version=POLICY_VERSION,
        baseline_digest=baseline.digest,plan_digest=plan.digest,package_digest=package.digest,
        batch=batch.model_dump(mode='json'),auxiliary_document_digests=sorted(auxiliary_documents))))
    return ReconciliationV1(schema_version=1,policy_version=POLICY_VERSION,input_digest=input_digest,binding=binding,
        provenance=batch.provenance,termination=term,attempt_accounting=accounting,pairs=tuple(pairs),
        discrepancies=discrepancies,runner_issues=issues,
        metrics=ResultMetricsV1(schema_version=1,reported_fraction=_fraction(reported,expected),execution_completeness=_fraction(decisive,expected),raw_final_pass_fraction=_fraction(passes,decisive)),
        criterion_rollups=tuple(rollups),gaps=gaps,execution_authorized=False,closure_status='unverified',verified_support_criterion_ids=())


def reconcile_results(baseline_bytes: bytes, plan_bytes: bytes, package_bytes: bytes,
                      batch_bytes: bytes, raw_report_bytes: bytes, auxiliary_documents: dict[str,bytes]) -> ReconciliationV1:
    """Revalidate every input. This function reads no paths/stores and performs no effects."""
    try:
        return _reconcile(baseline_bytes,plan_bytes,package_bytes,batch_bytes,raw_report_bytes,auxiliary_documents)
    except M0Error as exc:
        raise ResultError(exc.code,source='m0') from None
    except (PlanError,ArtifactError) as exc:
        raise ResultError(exc.code,source=exc.source) from None
