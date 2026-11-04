"""Bounded inert M3 records. No I/O, authority issuance, or runner imports."""
from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StrictBool, StrictInt, ValidationError, model_validator

from app.baseline_contracts import Digest, UUIDText, SourceKey, Version, Text, M0Error, ERROR_CODES, parse_json
from app.plan_contracts import PLAN_CODES
from app.artifact_contracts import ARTIFACT_CODES

MAX_INPUT = 8 * 1024 * 1024
MAX_AGGREGATE = 16 * 1024 * 1024
MAX_AUXILIARY = 8
MAX_PAIRS = 5000
MAX_OBSERVATIONS = 20000
MAX_ISSUES = 1000
MAX_DISCREPANCIES = 20000
MAX_NODES = 100000
MAX_DEPTH = 32
POLICY_VERSION = 'm3-reconciliation-v1'
RESULT_CODES = ('INVALID_INPUT', 'UNKNOWN_FIELD', 'UNSUPPORTED_VERSION', 'UNSUPPORTED_PROFILE',
                'LIMIT_EXCEEDED', 'INTEGRITY_ERROR', 'INVALID_REFERENCE', 'AUTHORITY_MISMATCH')
Outcome = Literal['passed', 'failed', 'timed_out', 'skipped', 'interrupted', 'aborted', 'error', 'unknown']
Expectation = Literal['normal', 'expected_failure', 'expected_skip', 'unknown']
Phase = Literal['test', 'setup', 'teardown', 'collection', 'runner']
DiscrepancyCode = Literal['UNKNOWN_TEST', 'UNKNOWN_CONFIGURATION', 'FOREIGN_PAIR', 'MISSING_IDENTITY',
    'SPEC_PATH_MISMATCH', 'RUNNER_ID_CONFLICT', 'DUPLICATE_OBSERVATION', 'CONTRADICTORY_OBSERVATION',
    'NO_ATTEMPT_RESULT', 'RETRY_GAP', 'INVALID_RETRY_CHAIN', 'TERMINATION_CONFLICT', 'SUMMARY_MISMATCH']
IssueCode = Literal['RUNNER_ERROR', 'COLLECTION_ERROR', 'SETUP_ERROR', 'TEARDOWN_ERROR',
                    'UNSUPPORTED_PHASE_COMPOSITION', 'INTERRUPTED_RUN', 'INFRASTRUCTURE_FAILURE']
HARD_CODES = frozenset(('UNKNOWN_TEST','UNKNOWN_CONFIGURATION','FOREIGN_PAIR','MISSING_IDENTITY',
    'SPEC_PATH_MISMATCH','RUNNER_ID_CONFLICT','DUPLICATE_OBSERVATION','CONTRADICTORY_OBSERVATION',
    'INVALID_RETRY_CHAIN','TERMINATION_CONFLICT','SUMMARY_MISMATCH'))
def _nonblank(value):
    if not value.strip():
        raise ResultError('INVALID_INPUT')
    return value


NativeText = Annotated[Text, Field(min_length=1, max_length=512), AfterValidator(_nonblank)]
RetryIndex = Annotated[StrictInt, Field(ge=0, le=9)]


class ResultError(Exception):
    def __init__(self, code: str, *, source: str = 'm3'):
        catalogs = {'m0': ERROR_CODES, 'm1': PLAN_CODES, 'm2': ARTIFACT_CODES, 'm3': RESULT_CODES}
        if source not in catalogs or code not in catalogs[source]:
            raise ValueError('Unknown result error code')
        self.source, self.code = source, code
        self.message = code.replace('_', ' ').capitalize()
        super().__init__(self.message)

    def as_dict(self):
        return dict(source=self.source, code=self.code, pointer='', message=self.message)


def raw_digest(raw: bytes) -> str:
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _wire(value) -> bytes:
    try:
        if isinstance(value, BaseModel):
            value = value.model_dump(mode='json')
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
    except (ValueError, TypeError, UnicodeError, RecursionError):
        raise ResultError('INVALID_INPUT') from None


def checked_tree(value, depth=0, count=None):
    """Apply wire limits equally to Python callers, without coercing scalar types."""
    count = [0] if count is None else count
    count[0] += 1
    if count[0] > MAX_NODES:
        raise ResultError('LIMIT_EXCEEDED')
    if isinstance(value, BaseModel):
        value = value.model_dump(mode='python')
    if type(value) is str:
        if len(value) > 16384:
            raise ResultError('LIMIT_EXCEEDED')
        if any(ord(c) < 32 and c not in '\n\r\t' or 0xD800 <= ord(c) <= 0xDFFF for c in value):
            raise ResultError('INVALID_INPUT')
    elif type(value) in (dict, tuple, list):
        if depth >= MAX_DEPTH:
            raise ResultError('LIMIT_EXCEEDED')
        if type(value) is dict:
            out = {}
            for k, v in value.items():
                if type(k) is not str:
                    raise ResultError('INVALID_INPUT')
                # Keys have text bounds but do not count as value nodes, as in M0.
                checked_tree(k, depth + 1, [0])
                out[k] = checked_tree(v, depth + 1, count)
            return out
        return tuple(checked_tree(v, depth + 1, count) for v in value)
    elif type(value) is float:
        if not math.isfinite(value):
            raise ResultError('INVALID_INPUT')
    elif value is not None and type(value) not in (bool, int):
        raise ResultError('INVALID_INPUT')
    return value


def decode_result_json(raw: bytes):
    if type(raw) is not bytes or raw.startswith(b'\xef\xbb\xbf'):
        raise ResultError('INVALID_INPUT')
    try:
        value = parse_json(raw, MAX_INPUT)
    except M0Error as exc:
        raise ResultError(exc.code) from None
    return checked_tree(value)


class ResultModel(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra='forbid', revalidate_instances='always')

    @model_validator(mode='before')
    @classmethod
    def boundary(cls, value):
        if isinstance(value, BaseModel):
            value = value.model_dump(mode='python')
        if type(value) is dict:
            if set(value) - set(cls.model_fields):
                raise ResultError('UNKNOWN_FIELD')
            if 'schema_version' in value:
                if type(value['schema_version']) is not int:
                    raise ResultError('INVALID_INPUT')
                if value['schema_version'] != 1:
                    raise ResultError('UNSUPPORTED_VERSION')
            for name in ('execution_authorized', 'dependency_projects'):
                if name in value and (type(value[name]) is not bool or value[name] is not False):
                    raise ResultError('INVALID_INPUT')
            if 'fraction' in value and value['fraction'] is not None and type(value['fraction']) is not float:
                raise ResultError('INVALID_INPUT')
        return checked_tree(value)

    @model_validator(mode='wrap')
    @classmethod
    def safe_validation(cls, value, handler):
        try:
            result = handler(value)
            if len(_wire(result)) > MAX_INPUT:
                raise ResultError('LIMIT_EXCEEDED')
            return result
        except M0Error as exc:
            raise ResultError(exc.code) from None
        except ValidationError as exc:
            oversized = any(e['type'] in ('too_long', 'string_too_long') for e in exc.errors(include_input=False))
            raise ResultError('LIMIT_EXCEEDED' if oversized else 'INVALID_INPUT') from None

    def model_copy(self, *, update=None, deep=False) -> Self:
        value = self.model_dump(mode='python')
        value.update(update or {})
        return type(self).model_validate(value)

    def copy(self, *, include=None, exclude=None, update=None, deep=False):
        if include is not None or exclude is not None:
            raise ResultError('INVALID_INPUT')
        return self.model_copy(update=update, deep=deep)


def canonical_result_bytes(value: ResultModel) -> bytes:
    if not isinstance(value, ResultModel):
        raise ResultError('INVALID_INPUT')
    return _wire(type(value).model_validate(value))


class AttemptContextV1(ResultModel):
    schema_version: Version
    project_id: UUIDText
    run_id: UUIDText
    attempt_id: UUIDText
    baseline_digest: Digest
    plan_digest: Digest
    package_digest: Digest


class ExecutionShapeV1(ResultModel):
    repeat_each: Annotated[StrictInt, Field(ge=1, le=1)]
    shard: None
    selection: Literal['full_package']
    dependency_projects: Literal[False]


class ConfigurationBindingV1(ResultModel):
    configuration_key: SourceKey
    runner_project_id: NativeText
    runner_project_name: NativeText


class ResultBindingV1(ResultModel):
    schema_version: Version
    context: AttemptContextV1
    context_digest: Digest
    adapter_id: Literal['synthetic-observations-v1', 'playwright-test-json-1.58.2-v1']
    runner_version: Literal['fixture-v1', '1.58.2']
    raw_report_digest: Digest
    configuration_bindings: Annotated[tuple[ConfigurationBindingV1, ...], Field(min_length=1, max_length=64)]
    execution_shape: ExecutionShapeV1

    @model_validator(mode='before')
    @classmethod
    def profile(cls, value):
        if type(value) is dict:
            if 'adapter_id' in value and value['adapter_id'] not in ('synthetic-observations-v1','playwright-test-json-1.58.2-v1'):
                raise ResultError('UNSUPPORTED_PROFILE')
            if 'runner_version' in value and value['runner_version'] not in ('fixture-v1','1.58.2'):
                raise ResultError('UNSUPPORTED_VERSION')
        return value

    @model_validator(mode='after')
    def consistency(self):
        if self.context_digest != raw_digest(_wire(self.context)):
            raise ResultError('INTEGRITY_ERROR')
        if (self.adapter_id == 'synthetic-observations-v1') != (self.runner_version == 'fixture-v1'):
            raise ResultError('UNSUPPORTED_PROFILE')
        keys = [v.configuration_key for v in self.configuration_bindings]
        ids = [v.runner_project_id for v in self.configuration_bindings]
        if len(set(keys)) != len(keys) or len(set(ids)) != len(ids):
            raise ResultError('AUTHORITY_MISMATCH')
        return self


class EvidenceRefV1(ResultModel):
    schema_version: Version
    document_digest: Digest
    pointer: Annotated[Text, Field(max_length=2048, pattern=r'^(?:/(?:[^~]|~[01])*)*$')]


class TerminationClaimV1(ResultModel):
    schema_version: Version
    status: Literal['completed', 'interrupted', 'infrastructure_failed', 'unknown']
    exit_code: Annotated[StrictInt, Field(ge=-255, le=255)] | None
    evidence: EvidenceRefV1 | None

    @model_validator(mode='after')
    def consistency(self):
        if self.status == 'unknown':
            if self.exit_code is not None or self.evidence is not None:
                raise ResultError('INVALID_INPUT')
        elif self.evidence is None or self.status == 'completed' and self.exit_code is None:
            raise ResultError('INVALID_INPUT')
        return self


class TestObservationV1(ResultModel):
    schema_version: Version
    test_id: UUIDText | None
    configuration_key: SourceKey | None
    retry_index: RetryIndex
    phase: Phase
    outcome: Outcome
    expectation: Expectation
    native_status: NativeText
    runner_test_id: NativeText | None
    evidence: EvidenceRefV1


class RunnerIssueV1(ResultModel):
    schema_version: Version
    code: IssueCode
    phase: Phase
    test_id: UUIDText | None
    configuration_key: SourceKey | None
    evidence: EvidenceRefV1


class DiscrepancyV1(ResultModel):
    schema_version: Version
    code: DiscrepancyCode
    test_id: UUIDText | None
    configuration_key: SourceKey | None
    evidence: EvidenceRefV1


class ObservationBatchV1(ResultModel):
    schema_version: Version
    binding: ResultBindingV1
    provenance: Literal['synthetic', 'untrusted_import']
    termination: TerminationClaimV1
    observations: Annotated[tuple[TestObservationV1, ...], Field(max_length=MAX_OBSERVATIONS)]
    runner_issues: Annotated[tuple[RunnerIssueV1, ...], Field(max_length=MAX_ISSUES)]


class PairKeyV1(ResultModel):
    schema_version: Version
    test_id: UUIDText
    configuration_key: SourceKey


class PairResultV1(PairKeyV1):
    scenario_id: UUIDText
    criterion_id: UUIDText
    state: Literal['missing', 'incomplete', 'conflicted', 'resolved']
    observation_references: Annotated[tuple[EvidenceRefV1, ...], Field(max_length=MAX_OBSERVATIONS)]
    retries: Annotated[tuple[TestObservationV1, ...], Field(max_length=MAX_OBSERVATIONS)]
    final_outcome: Outcome | None
    expectation_result: Literal['met', 'unmet', 'unknown']
    retry_class: Literal['none', 'consistent', 'flaky', 'unknown']

    @model_validator(mode='after')
    def consistency(self):
        if (self.state=='resolved') != (self.final_outcome is not None):
            raise ResultError('INVALID_INPUT')
        if any((r.test_id,r.configuration_key)!=(self.test_id,self.configuration_key) or r.phase!='test' for r in self.retries):
            raise ResultError('INVALID_INPUT')
        if self.state=='resolved':
            if (not self.retries or [r.retry_index for r in self.retries]!=list(range(len(self.retries)))
                    or self.final_outcome!=self.retries[-1].outcome):
                raise ResultError('INVALID_INPUT')
        elif self.expectation_result!='unknown' or self.retry_class!='unknown':
            raise ResultError('INVALID_INPUT')
        return self


class FractionV1(ResultModel):
    schema_version: Version
    numerator: Annotated[tuple[PairKeyV1, ...], Field(max_length=MAX_PAIRS)]
    denominator: Annotated[tuple[PairKeyV1, ...], Field(max_length=MAX_PAIRS)]
    fraction: float | None
    reason: Literal['empty_denominator'] | None

    @model_validator(mode='after')
    def consistency(self):
        def keys(vs): return [(v.test_id, v.configuration_key) for v in vs]
        n, d = keys(self.numerator), keys(self.denominator)
        if n != sorted(set(n)) or d != sorted(set(d)) or not set(n) <= set(d):
            raise ResultError('INVALID_INPUT')
        if not d:
            if self.fraction is not None or self.reason != 'empty_denominator':
                raise ResultError('INVALID_INPUT')
        elif self.reason is not None or type(self.fraction) is not float or self.fraction != len(n)/len(d):
            raise ResultError('INVALID_INPUT')
        return self


class ResultMetricsV1(ResultModel):
    schema_version: Version
    reported_fraction: FractionV1
    execution_completeness: FractionV1
    raw_final_pass_fraction: FractionV1


class CriterionRollupV1(ResultModel):
    schema_version: Version
    criterion_id: UUIDText
    required_pairs: Annotated[tuple[PairKeyV1, ...], Field(max_length=MAX_PAIRS)]
    candidate_normal_pass: StrictBool
    unmet_reasons: tuple[Literal['NO_PAIRS', 'DESIGN_GAP', 'PAIR_NOT_NORMAL_PASS', 'EVIDENCE_ISSUE'], ...]

    @model_validator(mode='after')
    def consistency(self):
        keys=[(p.test_id,p.configuration_key) for p in self.required_pairs]
        if (keys!=sorted(set(keys)) or self.unmet_reasons!=tuple(sorted(set(self.unmet_reasons)))
                or self.candidate_normal_pass!=bool(self.required_pairs and not self.unmet_reasons)):
            raise ResultError('INVALID_INPUT')
        return self


class ResultGapV1(ResultModel):
    schema_version: Version
    code: Literal['SCENARIO_UNBUILT', 'CONFIGURATION_UNUSED', 'CRITERION_UNPLANNED',
                  'CRITERION_UNSUPPORTED', 'CRITERION_UNRESOLVED', 'REQUIREMENT_NO_CRITERIA', 'NO_TESTS']
    criterion_id: UUIDText | None
    scenario_id: UUIDText | None
    configuration_key: SourceKey | None
    requirement_id: UUIDText | None


class ReconciliationV1(ResultModel):
    schema_version: Version
    policy_version: Literal['m3-reconciliation-v1']
    input_digest: Digest
    binding: ResultBindingV1
    provenance: Literal['synthetic', 'untrusted_import']
    termination: TerminationClaimV1
    attempt_accounting: Literal['empty_inventory', 'invalid_evidence', 'partial', 'complete']
    pairs: Annotated[tuple[PairResultV1, ...], Field(max_length=MAX_PAIRS)]
    discrepancies: Annotated[tuple[DiscrepancyV1, ...], Field(max_length=MAX_DISCREPANCIES)]
    runner_issues: Annotated[tuple[RunnerIssueV1, ...], Field(max_length=MAX_ISSUES)]
    metrics: ResultMetricsV1
    criterion_rollups: Annotated[tuple[CriterionRollupV1, ...], Field(max_length=5000)]
    gaps: Annotated[tuple[ResultGapV1, ...], Field(max_length=20000)]
    execution_authorized: Literal[False]
    closure_status: Literal['unverified']
    verified_support_criterion_ids: Annotated[tuple[UUIDText, ...], Field(max_length=0)]

    @model_validator(mode='after')
    def consistency(self):
        def keys(vs):return [(p.test_id,p.configuration_key) for p in vs]
        expected=keys(self.pairs)
        decisive=[(p.test_id,p.configuration_key) for p in self.pairs if p.state=='resolved' and p.final_outcome in ('passed','failed')]
        passed=[(p.test_id,p.configuration_key) for p in self.pairs if p.state=='resolved' and p.final_outcome=='passed']
        if (expected!=sorted(set(expected)) or keys(self.metrics.reported_fraction.denominator)!=expected
                or keys(self.metrics.execution_completeness.denominator)!=expected
                or keys(self.metrics.execution_completeness.numerator)!=decisive
                or keys(self.metrics.raw_final_pass_fraction.denominator)!=decisive
                or keys(self.metrics.raw_final_pass_fraction.numerator)!=passed):
            raise ResultError('INVALID_INPUT')
        if not expected:accounting='empty_inventory'
        elif any(d.code in HARD_CODES for d in self.discrepancies):accounting='invalid_evidence'
        elif decisive!=expected or self.runner_issues or self.termination.status!='completed':accounting='partial'
        else:accounting='complete'
        if self.attempt_accounting!=accounting:
            raise ResultError('INVALID_INPUT')
        if any(c.candidate_normal_pass for c in self.criterion_rollups) and (self.discrepancies or self.runner_issues):
            raise ResultError('INVALID_INPUT')
        return self


def resolve_reference(ref: EvidenceRefV1, documents: dict):
    if ref.document_digest not in documents:
        raise ResultError('INVALID_REFERENCE')
    value = documents[ref.document_digest]
    if not ref.pointer:
        return value
    for part in ref.pointer[1:].split('/'):
        key = part.replace('~1', '/').replace('~0', '~')
        if type(value) is dict and key in value:
            value = value[key]
        elif type(value) in (tuple, list) and re.fullmatch(r'0|[1-9][0-9]*', key) and len(key) <= 6 and int(key) < len(value):
            value = value[int(key)]
        else:
            raise ResultError('INVALID_REFERENCE')
    return value
