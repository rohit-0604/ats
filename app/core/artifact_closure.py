"""Data-only closure planning. Never loads TS, configuration or dependencies.

Executable AST/type/config/collection validation belongs inside the future
qualified guest. Synthetic check results exercise only the offline protocol.
"""
import json
import re
import unicodedata

from app.artifact_contracts import parse_artifact_package, decode_payload, manifest_digest
from app.lifecycle_contracts import LifecycleError, decode_command_json
from app.worker_contracts import (
    WorkerProfileV1, ExecutionEnvironmentV2, ClosurePlanV1, ClosureEvidenceV1,
    InventoryEntryV1, DiscoveryPairV1, identity, json_bytes, raw_digest,
)

CHECKS = ('materialization', 'dependencies', 'syntax', 'types', 'imports', 'config', 'cold_collection', 'repeat_collection')
RESERVED = {'con', 'prn', 'aux', 'nul', *(f'com{i}' for i in range(10)), *(f'lpt{i}' for i in range(10))}


def validate_logical_paths(paths: tuple[str, ...]) -> None:
    folded = set()
    for path in paths:
        if type(path) is not str or not 1 <= len(path) <= 240 or path != unicodedata.normalize('NFC', path):
            raise LifecycleError('PATH_POLICY')
        # Deliberately narrow portable ASCII subset for this first profile.
        if re.fullmatch(r'[a-zA-Z0-9_.\-/]+', path) is None or path.startswith('/') or '\\' in path:
            raise LifecycleError('PATH_POLICY')
        parts = path.split('/')
        if any(not part or part in ('.', '..') or part.endswith(('.', ' ')) or part.split('.')[0].casefold() in RESERVED for part in parts):
            raise LifecycleError('PATH_POLICY')
        key = path.casefold()
        if key in folded:
            raise LifecycleError('PATH_POLICY')
        folded.add(key)
    for path in folded:
        if any('/'.join(path.split('/')[:index]) in folded for index in range(1, len(path.split('/')))):
            raise LifecycleError('PATH_POLICY')


def _data_json(raw):
    value = decode_command_json(raw)
    if type(value) is not dict:
        raise LifecycleError('INVALID_INPUT')
    return value


def dependency_plan(package, profile):
    files = {entry.path: entry for entry in package.manifest.files}
    payloads = {entry.path: decode_payload(entry.content_base64) for entry in package.payloads}
    if any(path not in files or files[path].role != 'config' for path in ('package.json', 'tsconfig.json')):
        raise LifecycleError('EVIDENCE_REQUIRED')
    declaration = _data_json(payloads['package.json'])
    if set(declaration) - {'name', 'version', 'private', 'type', 'dependencies', 'devDependencies'}:
        raise LifecycleError('SCOPE_DENIED')
    dependencies = {}
    for field in ('dependencies', 'devDependencies'):
        values = declaration.get(field, {})
        if type(values) is not dict:
            raise LifecycleError('INVALID_INPUT')
        for name, version in values.items():
            if type(name) is not str or type(version) is not str or re.fullmatch(r'\d+\.\d+\.\d+', version) is None:
                raise LifecycleError('SCOPE_DENIED')
            if name in dependencies:
                raise LifecycleError('INTEGRITY_ERROR')
            dependencies[name] = version
    if dependencies.get('@playwright/test') != '1.58.2':
        raise LifecycleError('SCOPE_DENIED')
    compiler = _data_json(payloads['tsconfig.json'])
    if set(compiler) - {'compilerOptions', 'files', 'include', 'exclude'} or type(compiler.get('compilerOptions')) is not dict:
        raise LifecycleError('SCOPE_DENIED')
    options = compiler['compilerOptions']
    if options.get('noEmit') is not True or set(options) - {'noEmit', 'strict', 'target', 'module', 'moduleResolution', 'types', 'lib', 'esModuleInterop', 'resolveJsonModule', 'skipLibCheck'}:
        raise LifecycleError('SCOPE_DENIED')
    configuration = package.manifest.configurations[0]
    lock_raw = payloads[configuration.dependency_lock_path]
    if raw_digest(lock_raw) != profile.lock_digest:
        raise LifecycleError('INTEGRITY_ERROR')
    lock = _data_json(lock_raw)
    if type(lock.get('lockfileVersion')) is not int or lock['lockfileVersion'] != 3 or type(lock.get('packages')) is not dict:
        raise LifecycleError('SCOPE_DENIED')
    if set(lock) - {'name', 'version', 'lockfileVersion', 'requires', 'packages'}:
        raise LifecycleError('SCOPE_DENIED')
    nodes = lock['packages']
    if '' not in nodes or type(nodes['']) is not dict:
        raise LifecycleError('EVIDENCE_REQUIRED')
    root_dependencies = {}
    for key in ('dependencies', 'devDependencies'):
        root_dependencies.update(nodes[''].get(key, {}))
    if root_dependencies != dependencies:
        raise LifecycleError('INTEGRITY_ERROR')
    if any('node_modules/'+name not in nodes for name in dependencies):
        raise LifecycleError('EVIDENCE_REQUIRED')
    for path, node in nodes.items():
        if type(node) is not dict or node.get('hasInstallScript') or node.get('link') or node.get('inBundle'):
            raise LifecycleError('SCOPE_DENIED')
        if path:
            if not path.startswith('node_modules/') or '..' in path.split('/'):
                raise LifecycleError('PATH_POLICY')
            if re.fullmatch(r'\d+\.\d+\.\d+', str(node.get('version'))) is None:
                raise LifecycleError('SCOPE_DENIED')
            if not str(node.get('resolved', '')).startswith('https://registry.npmjs.org/') or re.fullmatch(r'sha512-[A-Za-z0-9+/]+={0,2}', str(node.get('integrity', ''))) is None:
                raise LifecycleError('SCOPE_DENIED')
    # Exact lock bytes and platform-installed byte inventory are both bound to
    # the profile. Actual installed-tree checks remain required guest evidence.
    return profile.inventory_digest


def plan_closure(package_bytes: bytes, environment: ExecutionEnvironmentV2, profile: WorkerProfileV1) -> ClosurePlanV1:
    package = parse_artifact_package(package_bytes)
    environment = ExecutionEnvironmentV2.model_validate(environment)
    profile = WorkerProfileV1.model_validate(profile)
    if environment.project_id != package.manifest.project_id or environment.profile_digest != identity(profile):
        raise LifecycleError('AUTHORITY_MISMATCH')
    if len(package.manifest.configurations) != 1:
        raise LifecycleError('SCOPE_DENIED')
    config = package.manifest.configurations[0]
    if '/' in config.config_path or config.configuration_key != 'chromium':
        raise LifecycleError('SCOPE_DENIED')
    validate_logical_paths(tuple(entry.path for entry in package.manifest.files))
    dependencies = dependency_plan(package, profile)
    inventory = tuple(InventoryEntryV1(schema_version=1, logical_path=entry.path, size=entry.size_bytes,
                                      digest=entry.digest, role=entry.role, kind='regular', link_count=1)
                      for entry in sorted(package.manifest.files, key=lambda entry: entry.path))
    expected = tuple(DiscoveryPairV1(schema_version=1, test_id=test.test_id, configuration_key=key, spec_path=test.spec_path)
                     for test in sorted(package.manifest.tests, key=lambda test: test.test_id) for key in sorted(test.configuration_keys))
    payload_digest = raw_digest(b'ats:m5:payload:v1\0' + json_bytes([(entry.logical_path, entry.size, entry.digest) for entry in inventory]))
    return ClosurePlanV1(schema_version=1, package_digest=package.digest, manifest_digest=manifest_digest(package.manifest),
                          payload_digest=payload_digest, environment_digest=identity(environment), profile_digest=identity(profile),
                          qualification_digest=environment.qualification_digest,
                          toolchain_digest=raw_digest(b'ats:m5:toolchain:v1\0' + json_bytes([profile.node_digest, profile.npm_digest, profile.compiler_digest, profile.browser_digest])),
                          resolved_dependencies_digest=dependencies, inventory=inventory, expected=expected,
                          checks_required=CHECKS, closure_status='unverified')


def validate_closure_evidence(plan: ClosurePlanV1, evidence: ClosureEvidenceV1, *, synthetic: bool = True) -> None:
    plan = ClosurePlanV1.model_validate(plan)
    evidence = ClosureEvidenceV1.model_validate(evidence)
    if (evidence.plan_digest, evidence.inventory_digest, evidence.toolchain_digest, evidence.dependencies_digest) != (
        identity(plan), raw_digest(json_bytes(plan.inventory)), plan.toolchain_digest, plan.resolved_dependencies_digest):
        raise LifecycleError('INTEGRITY_ERROR')
    if synthetic and evidence.source != 'synthetic_fixture':
        raise LifecycleError('SCOPE_DENIED')
    if evidence.verdict != 'passed' or set(evidence.checks_passed) != set(CHECKS) or len(evidence.checks_passed) != len(CHECKS):
        raise LifecycleError('EVIDENCE_REQUIRED')
    if evidence.cold_collection != plan.expected or evidence.repeat_collection != plan.expected:
        raise LifecycleError('EVIDENCE_CONFLICT')
