"""Separate exact Vikunja authority; legacy RealWorld packets remain unchanged."""
from typing import Literal
from pydantic import model_validator
from app.api_execution_contracts import APIExecutionPacketV1
from app.baseline_contracts import SourceKey,Digest
from app.product_contracts import ProductError
from app.plan_contracts import PlanError,_tuple_tree


class VikunjaExecutionPacketV2(APIExecutionPacketV1):
    schema_version: Literal[2]
    profile: Literal['owned-vikunja-api-worker-v2']
    origin: Literal['http://vikunja-api:3456']
    transport: Literal['private-pid-network-anchor-loopback-v1']
    request_ceiling: Literal[14]
    functional_requests: Literal[12]
    initializer_name: SourceKey
    anchor_name: SourceKey
    target_image_digest: Digest
    host_assets_digest: Digest
    mutations: tuple[Literal['register_a','register_b','login_a','login_b','create_project','create_task','deny_b_rename','owner_delete_task','owner_delete_project'],...]

    @model_validator(mode='before')
    @classmethod
    def boundary(cls,value):
        # Override only this additive family's frozen V1 version boundary.
        if isinstance(value,dict):
            if set(value)-set(cls.model_fields):raise PlanError('UNKNOWN_FIELD')
            if type(value.get('schema_version')) is not int or value['schema_version']!=2:raise PlanError('UNSUPPORTED_VERSION')
            return _tuple_tree(value)
        return value

    @model_validator(mode='after')
    def exact_operation(self):
        from app.adapters.vikunja_runtime import TARGET_IMAGE,WORKER_IMAGE
        prefix='ats-vik-'+self.run_id[:12]
        if (any(getattr(self,k+'_name')!=prefix+'-'+k for k in ('initializer','anchor','target','worker'))
            or self.data_volume!=prefix+'-data' or self.image_digest!=WORKER_IMAGE or self.target_image_digest!=TARGET_IMAGE
            or len({self.run_id,self.attempt_id,self.fixture_id})!=3
            or min(self.m0_project_sequence,self.m0_approval_sequence,self.m1_approval_sequence,self.m2_approval_sequence)<1
            or self.mutations!=('register_a','register_b','login_a','login_b','create_project','create_task','deny_b_rename','owner_delete_task','owner_delete_project')):
            raise ProductError('VIKUNJA_INVALID_OPERATION_PACKET')
        return self
