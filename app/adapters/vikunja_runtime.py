"""Exact-package worker qualification for the pinned Vikunja API adapter.

No Docker operations, authority or imports with external effects occur here.
"""
import json
from pathlib import Path
from app.core.baseline_files import read_bounded
from app.core.generation_proposal import proposal_bytes, proposal_digest
from app.product_contracts import ProductError

ROOT = Path(__file__).resolve().parents[2]
WORKER_IMAGE = 'sha256:b2b5103a33fa050212e46e43c1f2624de0d894ece0f7144cadf94a1143f2a58b'
TARGET_IMAGE = 'sha256:751ee43b963fc13cf9f155236714956bc4022806efbfc075afa0000cbdca5691'
MODES = ('typecheck', 'boundary', 'pipe', 'pipe_limits', 'list', 'good', 'fail', 'interrupted')


def worker_assets_digest():
    # Qualification concerns the exact mounted worker and deterministic compiler.
    # Later host integration needs its own packet-bound source identity.
    files = list((ROOT / 'app/adapters/vikunja_worker').rglob('*'))
    files += [ROOT / p for p in ('app/adapters/vikunja_package.py', 'app/adapters/application_profiles.py',
        'app/core/selected_api_compiler.py', 'app/core/selected_artifact_policy.py',
        'app/templates/selected_api/playwright.config.ts.txt')]
    return proposal_digest(proposal_bytes({p.relative_to(ROOT).as_posix(): proposal_digest(read_bounded(p))
        for p in sorted(files) if p.is_file()}))


def verify_worker_record(mode, record, test_count):
    if record.get('mode') != 'qualify_' + mode:
        raise ProductError('VIKUNJA_QUALIFICATION_MODE')
    if mode in ('boundary', 'pipe', 'pipe_limits'):
        valid = record.get('ok') is True
    elif mode in ('typecheck', 'list'):
        valid = record.get('requests') == 0 and record.get('exit', {}).get('code') == 0
        if mode == 'typecheck': valid = valid and not record.get('type_diagnostics')
    elif mode == 'good':
        valid = (record.get('requests') == 12 and record.get('exit', {}).get('code') == 0 and
            record.get('report', {}).get('stats', {}).get('expected') == test_count and not record.get('protocol_failed'))
    elif mode == 'fail':
        valid = record.get('requests') == 5 and record.get('exit', {}).get('code') == 1 and record.get('report', {}).get('stats', {}).get('unexpected') == 1
    elif mode == 'interrupted':
        valid = record.get('requests') == 8 and record.get('interrupted') is True and record.get('exit', {}).get('code') != 0
    else: valid = False
    if not valid: raise ProductError('VIKUNJA_QUALIFICATION_FAILED')


def verify_worker_qualification(q):
    from app.adapters.realworld_execution import qualification_directory, file_digest
    if q.get('application_profile_id') != 'vikunja-task-v1' or q.get('functional_requests') != 12 or q.get('test_count', 0) < 1:
        raise ProductError('VIKUNJA_QUALIFICATION_SCOPE')
    required = {'qualification-' + m + '.json' for m in MODES} | {'metadata-preflight.json', 'focused-verification.json'}
    if set(q.get('evidence_digests', {})) != required:
        raise ProductError('VIKUNJA_QUALIFICATION_INCOMPLETE')
    directory = qualification_directory(q)
    for name, digest in q['evidence_digests'].items():
        if file_digest(directory / name) != digest: raise ProductError('VIKUNJA_QUALIFICATION_CHANGED')
    for mode in MODES:
        record = json.loads(read_bounded(directory / ('qualification-' + mode + '.json'), 2*1024*1024))
        if any(record.get(k) != q.get(k) for k in ('package_digest', 'runtime_digest', 'assets_digest')):
            raise ProductError('VIKUNJA_QUALIFICATION_SUBJECT')
        verify_worker_record(mode, record, q['test_count'])
    focused = json.loads(read_bounded(directory / 'focused-verification.json'))
    if any(focused.get(k) for k in ('failures', 'errors', 'skips')) or not focused.get('source_unchanged'):
        raise ProductError('VIKUNJA_QUALIFICATION_FAILED')
