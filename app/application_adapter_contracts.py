"""Additive, non-authorizing application description; no M0-M5 wire migration."""
from typing import Annotated, Literal

from pydantic import Field, JsonValue, model_validator

from app.baseline_contracts import Digest, SourceKey
from app.plan_contracts import PlanModel
from app.product_contracts import ProductError

PathTokens = Annotated[tuple[str | int, ...], Field(min_length=1, max_length=8)]


class BindingV1(PlanModel):
    key: SourceKey
    kind: Literal['credential', 'session', 'resource', 'data']
    scalar: Literal['string', 'integer']


class CaptureV1(PlanModel):
    binding: SourceKey
    path: PathTokens


class OperationV1(PlanModel):
    key: SourceKey
    method: Literal['GET', 'POST', 'PUT', 'PATCH', 'DELETE']
    path: Annotated[str, Field(min_length=1, max_length=256)]
    authentication: Literal['none', 'session']
    effect: Literal['read', 'authenticate', 'create', 'update', 'delete']
    body: dict[str, JsonValue]
    captures: tuple[CaptureV1, ...]
    source_keys: Annotated[tuple[SourceKey, ...], Field(min_length=1)]


class SourceWitnessV1(PlanModel):
    key: SourceKey
    url: Annotated[str, Field(min_length=1, max_length=1024)]
    selector: Annotated[str, Field(min_length=1, max_length=512)]
    local_path: Annotated[str, Field(min_length=1, max_length=256)]
    local_digest: Digest


class LifecycleV1(PlanModel):
    isolation: Literal['fresh_owned_disposable_instance']
    identities: Literal['synthetic_per_run']
    cleanup_operations: tuple[SourceKey, ...]
    on_uncertain: Literal['hold_no_retry_no_cleanup']
    volume_disposal: Literal['separate_explicit_authorization']


class ApplicationProfileV1(PlanModel):
    schema_version: Literal[1]
    profile_id: SourceKey
    revision: Annotated[str, Field(min_length=1, max_length=128)]
    upstream_license: Annotated[str, Field(min_length=1, max_length=128)]
    authorization_scheme: Literal['Token', 'Bearer']
    bindings: Annotated[tuple[BindingV1, ...], Field(min_length=1, max_length=32)]
    operations: Annotated[tuple[OperationV1, ...], Field(min_length=1, max_length=32)]
    sources: Annotated[tuple[SourceWitnessV1, ...], Field(min_length=1, max_length=16)]
    lifecycle: LifecycleV1
    execution_authorized: Literal[False]

    @model_validator(mode='after')
    def references(self):
        for values in (self.bindings, self.operations, self.sources):
            if len({v.key for v in values}) != len(values):
                raise ProductError('ADAPTER_DUPLICATE_KEY')
        bindings = {b.key for b in self.bindings}
        sources = {s.key for s in self.sources}
        ops = {o.key: o for o in self.operations}
        for op in self.operations:
            if not set(op.source_keys) <= sources or any(c.binding not in bindings for c in op.captures):
                raise ProductError('ADAPTER_REFERENCE_INVALID')
        if any(k not in ops or ops[k].effect != 'delete' for k in self.lifecycle.cleanup_operations):
            raise ProductError('ADAPTER_REFERENCE_INVALID')
        return self
