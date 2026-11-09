"""Fixture-only static discovery input. No live grant or M0-M5 migration."""
from typing import Annotated, Literal
from pydantic import Field, StrictInt, StrictStr
from app.baseline_contracts import Digest, FrozenV1, UUIDText, Version
from app.product_contracts import ScopeName


class DiscoveryPinV1(FrozenV1):
    target_ref: ScopeName
    ipv4: Literal['127.0.0.1']


class DiscoveryReadV1(FrozenV1):
    rule_id: ScopeName
    actor_ref: ScopeName
    target_ref: ScopeName
    path: Annotated[StrictStr, Field(pattern=r'^/[a-zA-Z0-9/_~.-]*$', max_length=512)]
    method: Literal['GET']
    action: Literal['observe', 'navigate']
    phase: Literal['exploration']
    reviewed_semantics: Literal['nonmutating_read']
    classification: Literal['identity', 'document', 'api']
    step_id: ScopeName | None
    projection: Annotated[tuple[StrictStr, ...], Field(max_length=16)]


class DiscoveryActorV1(FrozenV1):
    actor_ref: ScopeName
    identity_ref: UUIDText
    session_ref: UUIDText
    identity_rule_id: ScopeName
    subject_pointer: Annotated[StrictStr, Field(pattern=r'^/(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+$', max_length=128)]
    role_pointer: Annotated[StrictStr, Field(pattern=r'^/(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+$', max_length=128)]
    expected_subject: ScopeName


class DiscoveryScopeV1(FrozenV1):
    schema_version: Version
    profile: Literal['fixture-loopback-static-v1']
    project_id: UUIDText
    baseline_digest: Digest
    onboarding_digest: Digest
    pins: Annotated[tuple[DiscoveryPinV1, ...], Field(min_length=1, max_length=16)]
    actors: Annotated[tuple[DiscoveryActorV1, ...], Field(min_length=1, max_length=16)]
    reads: Annotated[tuple[DiscoveryReadV1, ...], Field(min_length=2, max_length=64)]
    visit_rule_ids: Annotated[tuple[ScopeName, ...], Field(min_length=1, max_length=32)]
    max_requests: Annotated[StrictInt, Field(ge=1, le=64)]
    max_response_bytes: Annotated[StrictInt, Field(ge=128, le=65536)]
    max_total_bytes: Annotated[StrictInt, Field(ge=128, le=262144)]
    seconds: Annotated[StrictInt, Field(ge=1, le=120)]


class FixtureDiscoveryReviewV1(FrozenV1):
    schema_version: Version
    review_id: UUIDText
    workspace_id: UUIDText
    project_id: UUIDText
    baseline_digest: Digest
    m0_sequence: Annotated[StrictInt, Field(ge=1)]
    onboarding_ref: Digest
    scope_ref: Digest
    packet_digest: Digest
    review_kind: Literal['local_fixture_operator_review']
    qualification: Literal['no_live_authority_no_human_audit_attestation']


class DiscoveryClaimV1(FrozenV1):
    schema_version: Version
    review: FixtureDiscoveryReviewV1
    deadline_counter_ns: Annotated[StrictInt, Field(ge=1)]


class DiscoveryEventV1(FrozenV1):
    kind: Literal['identity', 'http', 'dom', 'deny']
    actor_ref: ScopeName | None
    rule_id: ScopeName | None
    code: Annotated[StrictStr, Field(pattern=r'^[A-Z_]+$', max_length=96)]
    status: Annotated[StrictInt, Field(ge=100, le=599)] | None
    projection: dict[StrictStr, StrictStr | StrictInt | bool | None]
    selectors: Annotated[tuple[StrictStr, ...], Field(max_length=64)]


class DiscoveryOutcomeReferenceV1(FrozenV1):
    schema_version: Version
    review_id: UUIDText
    packet_digest: Digest
    result_ref: Digest


class DiscoveryResultV1(FrozenV1):
    schema_version: Version
    review_id: UUIDText
    packet_digest: Digest
    status: Literal['completed', 'denied', 'failed', 'unknown']
    code: Annotated[StrictStr, Field(pattern=r'^[A-Z_]+$', max_length=96)]
    events: Annotated[tuple[DiscoveryEventV1, ...], Field(max_length=256)]
    requests_sent: Annotated[StrictInt, Field(ge=0, le=64)] | None
    response_bytes: Annotated[StrictInt, Field(ge=0, le=327680)] | None
    browser_contexts: Annotated[StrictInt, Field(ge=0, le=16)] | None
    containment: Literal['pinned_loopback_http_offline_static_browser_not_os_isolation']
    live_authority: Literal[False]
