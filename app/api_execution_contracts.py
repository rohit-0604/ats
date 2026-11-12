"""Additive synthetic-owned API execution family; M4/M5 V1/V2 remain unchanged."""
from typing import Annotated,Literal
from pydantic import Field,model_validator
from app.plan_contracts import PlanModel
from app.baseline_contracts import UUIDText,Digest,Sequence,SourceKey


class APIExecutionPacketV1(PlanModel):
    schema_version: Literal[1]
    profile: Literal['owned-selected-api-worker-v1']
    project_id: UUIDText
    run_id: UUIDText
    attempt_id: UUIDText
    fixture_id: UUIDText
    baseline_digest: Digest
    plan_digest: Digest
    selection_digest: Digest
    package_digest: Digest
    m0_project_sequence: Sequence
    m0_approval_sequence: Sequence
    m1_approval_sequence: Sequence
    m2_approval_sequence: Sequence
    image_digest: Digest
    target_name: SourceKey
    worker_name: SourceKey
    data_volume: SourceKey
    origin: Literal['http://realworld-api:3000']
    transport: Literal['network-none-loopback-private-docker-exec-v1']
    runtime_digest: Digest
    assets_digest: Digest
    qualification_digest: Digest
    request_ceiling: Literal[13]
    setup_requests: Literal[2]
    functional_requests: Literal[11]
    seconds: Literal[240]
    cpu_per_container: Literal[1]
    memory_per_container: Literal[1073741824]
    pids_per_container: Literal[128]
    no_retry: Literal[True]
    preserve_volumes: Literal[True]
    synthetic_identities_only: Literal[True]
    mutations: tuple[Literal['register_a','register_b','login_a','login_b','create_article','deny_b_delete','deny_b_update','owner_delete'],...]

    @model_validator(mode='after')
    def exact_operation(self):
        from app.product_contracts import ProductError
        name='ats-api-'+self.run_id[:12]
        if (self.target_name!=name+'-target' or self.worker_name!=name+'-worker' or self.data_volume!=name+'-data'
            or len({self.run_id,self.attempt_id,self.fixture_id})!=3
            or self.image_digest!='sha256:b2b5103a33fa050212e46e43c1f2624de0d894ece0f7144cadf94a1143f2a58b'
            or min(self.m0_project_sequence,self.m0_approval_sequence,self.m1_approval_sequence,self.m2_approval_sequence)<1
            or self.mutations!=('register_a','register_b','login_a','login_b','create_article','deny_b_delete','deny_b_update','owner_delete')):
            raise ProductError('API_INVALID_OPERATION_PACKET')
        return self

