"""Additive exact owned-loopback API profile; fixture V1 and M0-M5 remain intact."""
from typing import Annotated, Literal
from pydantic import Field, StrictInt

from app.baseline_contracts import Digest, FrozenV1, UUIDText, Version
from app.core.realworld_api import ExpectedRealWorldArticleV1
from app.discovery_contracts import DiscoveryPinV1, DiscoveryReadV1, DiscoveryResultV1
from app.product_contracts import ScopeName


class ApplicationAPIActorV1(FrozenV1):
    actor_ref: ScopeName
    identity_ref: UUIDText
    session_ref: UUIDText
    identity_rule_id: ScopeName
    expected_subject: ScopeName


class ApplicationAPIScopeV1(FrozenV1):
    schema_version: Version
    profile: Literal['owned-loopback-realworld-api-v1']
    project_id: UUIDText
    baseline_digest: Digest
    onboarding_digest: Digest
    source_onboarding_digest: Digest
    setup_receipt_digest: Digest
    pins: Annotated[tuple[DiscoveryPinV1, ...], Field(min_length=1, max_length=1)]
    actors: Annotated[tuple[ApplicationAPIActorV1, ...], Field(min_length=2, max_length=2)]
    reads: Annotated[tuple[DiscoveryReadV1, ...], Field(min_length=4, max_length=4)]
    visit_rule_ids: Annotated[tuple[ScopeName, ...], Field(min_length=2, max_length=2)]
    expected_article: ExpectedRealWorldArticleV1
    max_requests: Literal[6]
    max_response_bytes: Annotated[StrictInt, Field(ge=128, le=65536)]
    max_total_bytes: Annotated[StrictInt, Field(ge=128, le=262144)]
    seconds: Annotated[StrictInt, Field(ge=1, le=30)]


class ApplicationAPIReviewV1(FrozenV1):
    schema_version: Version
    review_id: UUIDText
    workspace_id: UUIDText
    project_id: UUIDText
    baseline_digest: Digest
    m0_sequence: Annotated[StrictInt, Field(ge=1)]
    onboarding_ref: Digest
    scope_ref: Digest
    source_onboarding_ref: Digest
    setup_receipt_ref: Digest
    packet_digest: Digest
    review_kind: Literal['owned_local_api_operator_review']
    qualification: Literal['pinned_loopback_api_only_no_browser_no_human_audit_attestation']


class ApplicationAPIClaimV1(FrozenV1):
    schema_version: Version
    review: ApplicationAPIReviewV1
    deadline_counter_ns: Annotated[StrictInt, Field(ge=1)]


class ApplicationAPIResultV1(DiscoveryResultV1):
    containment: Literal['pinned_loopback_http_api_only_no_browser_or_os_isolation']
    live_authority: Literal[True]
    criterion_pass_claimed: Literal[False]
    browser_contexts: Literal[0] | None
    requests_sent: Annotated[StrictInt, Field(ge=0, le=6)] | None
    source_onboarding_ref: Digest
    setup_receipt_ref: Digest
