"""Bounded diagnostic observations; these records never grant execution authority."""
from typing import Annotated, Literal
from pydantic import Field, StrictBool, StrictInt, StrictStr, model_validator
from app.plan_contracts import PlanModel
from app.baseline_contracts import Digest, UUIDText
from app.product_contracts import ProductError

Text = Annotated[StrictStr, Field(min_length=1, max_length=8192)]
Scalar = Annotated[StrictStr, Field(max_length=4096)] | StrictInt | StrictBool | None
Category = Literal['application_defect','automation_defect','environment_failure',
                   'requirement_mismatch','nondeterministic_result','unknown']


class DiagnosticReferenceV1(PlanModel):
    kind: Literal['m3_report','host_receipt','probe_report','infrastructure','control','source_delta','approved_baseline']
    digest: Digest
    pointer: Annotated[StrictStr, Field(max_length=512)]


class DiagnosticCheckV1(PlanModel):
    name: Text
    operator: Literal['eq','contains','nonempty','absent'] = 'eq'
    expected: Scalar
    observed: Scalar
    passed: StrictBool


class FailureObservationV1(PlanModel):
    schema_version: Literal[1]
    observation_id: UUIDText
    run_id: UUIDText
    project_id: UUIDText
    baseline_digest: Digest
    parent_package_digest: Digest
    criterion_id: UUIDText
    test_id: UUIDText
    oracle_digest: Digest
    oracle_text: Text
    build_digest: Digest
    environment_digest: Digest
    artifact_digest: Digest
    fixture_class_digest: Digest
    source: Literal['recorded_selected_worker','actual_diagnostic_trial','controlled_offline_fixture','external_unverified']
    custody: Literal['local_host_reference_verified','fixture_only','unverified']
    original_failure: Annotated[StrictStr, Field(max_length=8192)]
    operation: Text
    requested_resource: Annotated[StrictStr, Field(max_length=1024)]
    intended_resource: Annotated[StrictStr, Field(max_length=1024)]
    actor_verified: StrictBool
    target_ready: StrictBool
    transport_error: Literal['target_not_running','connection_refused','worker_unavailable','unknown'] | None
    checks: Annotated[tuple[DiagnosticCheckV1,...], Field(max_length=32)]
    evidence: Annotated[tuple[DiagnosticReferenceV1,...], Field(min_length=1,max_length=32)]

    @model_validator(mode='after')
    def source_custody(self):
        if self.source=='controlled_offline_fixture' and self.custody!='fixture_only':
            raise ProductError('DIAG_FIXTURE_CANNOT_CLAIM_REAL_CUSTODY')
        if self.source=='external_unverified' and self.custody!='unverified':
            raise ProductError('DIAG_UNVERIFIED_CUSTODY')
        return self


class DiagnosticInterventionV1(PlanModel):
    kind: Literal['ownership_guard_disabled','wrong_resource_suffix','approved_oracle_revision']
    before_digest: Digest
    after_digest: Digest
    manifest_digest: Digest
    source_delta: DiagnosticReferenceV1
    precommitted: StrictBool
    exact_delta_verified: StrictBool


class DiagnosisInputV1(PlanModel):
    schema_version: Literal[1]
    observation: FailureObservationV1
    controls: Annotated[tuple[FailureObservationV1,...], Field(max_length=16)]
    interventions: Annotated[tuple[DiagnosticInterventionV1,...], Field(max_length=8)]


class DiagnosticProbeV1(PlanModel):
    schema_version: Literal[1]
    profile: Literal['diagnostic-delete-probe-v1']
    parent_package_digest: Digest
    baseline_digest: Digest
    criterion_id: UUIDText
    test_id: UUIDText
    oracle_digest: Digest
    resource_suffix: Literal['','-ats-missing']
    expected_status: Literal[403]
    expected_error: Literal['forbidden']
    error_operator: Literal['contains']
    expected_survival_status: Literal[200]
    no_retry: Literal[True]


class DiagnosticCaseV1(PlanModel):
    key: Literal['control','application','automation','repair_sensitivity','environment']
    run_id: UUIDText
    fixture_id: UUIDText
    target_name: Text
    data_volume: Text
    worker_names: Annotated[tuple[Text,...], Field(max_length=2)]
    target_variant: Literal['original','ownership_guard_disabled','stopped']
    http_ceiling: Annotated[StrictInt,Field(ge=0,le=12)]


class DiagnosticTrialPacketV1(PlanModel):
    schema_version: Literal[1]
    profile: Literal['owned-diagnostic-trials-v1']
    batch_id: UUIDText
    baseline_packet_digest: Digest
    parent_package_digest: Digest
    baseline_digest: Digest
    assets_digest: Digest
    image_digest: Digest
    good_probe_digest: Digest
    broken_probe_digest: Digest
    repair_probe_digest: Digest
    guard_original_digest: Digest
    guard_mutant_digest: Digest
    worker_digest: Digest
    ground_truth_digest: Digest
    qualification_digest: Digest
    cases: Annotated[tuple[DiagnosticCaseV1,...],Field(min_length=5,max_length=5)]
    request_ceiling: Literal[33]
    seconds: Literal[600]
    no_retry: Literal[True]
    preserve_data: Literal[True]
    package_review_required: Literal[True]

    @model_validator(mode='after')
    def exact_cases(self):
        expected=[('control','original',7,0),('application','ownership_guard_disabled',7,1),
                  ('automation','original',12,2),('repair_sensitivity','ownership_guard_disabled',7,1),
                  ('environment','stopped',0,1)]
        if [(c.key,c.target_variant,c.http_ceiling,len(c.worker_names)) for c in self.cases]!=expected:
            raise ProductError('DIAG_TRIAL_SHAPE')
        all_names=[]
        for c in self.cases:
            prefix='ats-diag-'+c.run_id[:12]
            if c.target_name!=prefix+'-target' or c.data_volume!=prefix+'-data' or c.worker_names!=tuple(prefix+'-worker-'+str(n+1) for n in range(len(c.worker_names))):
                raise ProductError('DIAG_RESOURCE_IDENTITY')
            all_names.extend([c.target_name,c.data_volume,*c.worker_names])
        if len(set(all_names))!=len(all_names) or len({self.batch_id,*[c.run_id for c in self.cases],*[c.fixture_id for c in self.cases]})!=11 or self.repair_probe_digest!=self.good_probe_digest:
            raise ProductError('DIAG_TRIAL_IDENTITY')
        return self
