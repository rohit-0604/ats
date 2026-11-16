"""Finite configuration for the existing reviewed API execution family, V3.

Data only. A profile, executable digest or valid packet never grants execution.
"""
from typing import Annotated,Literal
from urllib.parse import urlsplit
from pydantic import Field,model_validator
from app.plan_contracts import PlanModel,PlanError,_tuple_tree
from app.baseline_contracts import Digest,SourceKey,UUIDText,Sequence
from app.product_contracts import ProductError

Identifier=Annotated[str,Field(pattern=r'^[A-Za-z_][A-Za-z0-9_]{0,62}$')]


class InitialValueV1(PlanModel):
    kind:Literal['random_secret','random_email','run_label','literal']
    value:Annotated[str,Field(max_length=128)]=''


class TableObservationV1(PlanModel):
    name:Identifier
    id_column:Identifier
    initial_count:Annotated[int,Field(strict=True,ge=0,le=32)]
    final_count:Annotated[int,Field(strict=True,ge=0,le=32)]


class ProfileTargetV1(PlanModel):
    schema_version:Literal[1]
    application_profile_id:SourceKey
    application_profile_digest:Digest
    archive_url:Annotated[str,Field(max_length=1024)]
    archive_digest:Digest
    archive_bytes:Annotated[int,Field(strict=True,ge=1,le=64*1024*1024)]
    archive_member:Annotated[str,Field(pattern=r'^[A-Za-z0-9_.-]{1,64}$')]
    program_path:Annotated[str,Field(max_length=256)]
    arguments:Annotated[tuple[Annotated[str,Field(max_length=256)],...],Field(max_length=16)]
    port:Annotated[int,Field(strict=True,ge=1024,le=65535)]
    database:Annotated[str,Field(pattern=r'^[A-Za-z0-9_.-]{1,64}\.db$')]
    tables:Annotated[tuple[TableObservationV1,...],Field(min_length=1,max_length=8)]
    initial_values:dict[SourceKey,InitialValueV1]
    execution_authorized:Literal[False]

    @model_validator(mode='after')
    def bounded_paths(self):
        from pathlib import PurePosixPath
        u=urlsplit(self.archive_url);p=PurePosixPath(self.program_path)
        if (u.scheme!='https' or u.hostname!='github.com' or u.username or u.password or u.query or u.fragment
                or '/releases/download/' not in u.path or not u.path.endswith('.zip')
                or p.is_absolute() or '..' in p.parts or '\\' in self.program_path or not p.parts or p.parts[0]!='artifacts'
                or self.archive_member in ('.','..') or '\x00' in ''.join(self.arguments)
                or len({t.name for t in self.tables})!=len(self.tables)):
            raise ProductError('PROFILE_TARGET_CONFIGURATION_DENIED')
        return self


class ProfileExecutionPacketV3(PlanModel):
    @model_validator(mode='before')
    @classmethod
    def boundary(cls,value):
        if isinstance(value,dict):
            if set(value)-set(cls.model_fields):raise PlanError('UNKNOWN_FIELD')
            if type(value.get('schema_version')) is not int:raise PlanError('INVALID_INPUT')
            if value['schema_version']!=3:raise PlanError('UNSUPPORTED_VERSION')
            return _tuple_tree(value)
        return value

    schema_version:Literal[3]
    profile:Literal['owned-profile-api-worker-v3']
    project_id:UUIDText
    run_id:UUIDText
    attempt_id:UUIDText
    fixture_id:UUIDText
    baseline_digest:Digest
    plan_digest:Digest
    selection_digest:Digest
    package_digest:Digest
    m0_project_sequence:Sequence
    m0_approval_sequence:Sequence
    m1_approval_sequence:Sequence
    m2_approval_sequence:Sequence
    image_digest:Literal['sha256:b2b5103a33fa050212e46e43c1f2624de0d894ece0f7144cadf94a1143f2a58b']
    target_name:SourceKey
    worker_name:SourceKey
    initializer_name:SourceKey
    data_volume:SourceKey
    runtime_volume:SourceKey
    origin:str
    runtime_digest:Digest
    assets_digest:Digest
    qualification_digest:Digest
    target_configuration_digest:Digest
    program_digest:Digest
    application_profile_id:SourceKey
    application_profile_digest:Digest
    request_ceiling:Annotated[int,Field(strict=True,ge=1,le=32)]
    setup_requests:Literal[0]
    functional_requests:Annotated[int,Field(strict=True,ge=1,le=32)]
    seconds:Literal[240]
    cpu_per_container:Literal[1]
    memory_per_container:Literal[1073741824]
    pids_per_container:Literal[128]
    no_retry:Literal[True]
    preserve_volumes:Literal[True]
    synthetic_identities_only:Literal[True]
    dependency_layout:Literal['bind','local_archive']

    @model_validator(mode='after')
    def identity(self):
        prefix='ats-profile-'+self.run_id[:12]
        u=urlsplit(self.origin)
        if (any(getattr(self,k+'_name')!=prefix+'-'+k for k in ('target','worker','initializer'))
                or self.data_volume!=prefix+'-data' or self.runtime_volume!=prefix+'-runtime'
                or len({self.run_id,self.attempt_id,self.fixture_id})!=3
                or self.request_ceiling!=self.functional_requests
                or min(self.m0_project_sequence,self.m0_approval_sequence,self.m1_approval_sequence,self.m2_approval_sequence)<1
                or u.scheme!='http' or u.hostname!='api-target' or u.username or u.password or u.path or u.query or u.fragment
                or u.port is None or not 1024<=u.port<=65535 or self.origin!=f'http://api-target:{u.port}'):
            raise ProductError('API_INVALID_OPERATION_PACKET')
        return self
