"""Observation-only URL discovery. These records never grant test or M0 authority."""
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import Field, StrictInt, StrictStr, model_validator

from app.baseline_contracts import Digest, FrozenV1, UUIDText, Version

PathText = Annotated[StrictStr, Field(pattern=r'^/[A-Za-z0-9/_~.-]*$', max_length=256)]
Name = Annotated[StrictStr, Field(min_length=1, max_length=160)]


class LocatorRecipeV1(FrozenV1):
    strategy: Literal['role', 'label', 'test_id']
    value: Name
    role: Name | None = None
    scope_test_id: Name | None = None

    @model_validator(mode='after')
    def role_shape(self):
        if (self.strategy == 'role') != (self.role is not None):
            raise ValueError('role required only for role locators')
        return self


class BrowserStatePermissionV1(FrozenV1):
    path: PathText
    locator: LocatorRecipeV1
    reviewed_semantics: Literal['nonmutating_ui_only']


class URLDiscoveryScopeV1(FrozenV1):
    schema_version: Version
    profile: Literal['owned-loopback-browser-v1']
    starting_url: Name
    allowed_origin: Name
    navigation_paths: Annotated[tuple[PathText, ...], Field(min_length=1, max_length=16)]
    read_paths: Annotated[tuple[PathText, ...], Field(max_length=16)]
    state_actions: Annotated[tuple[BrowserStatePermissionV1, ...], Field(max_length=8)]
    reviewed_navigation_semantics: Literal['nonmutating_reads_and_links']
    data_class: Literal['public_synthetic']
    actor: Literal['anonymous']
    route_budget: Annotated[StrictInt, Field(ge=1, le=16)]
    state_budget: Annotated[StrictInt, Field(ge=1, le=24)]
    interaction_budget: Annotated[StrictInt, Field(ge=0, le=32)]
    request_budget: Annotated[StrictInt, Field(ge=1, le=64)]
    depth_budget: Annotated[StrictInt, Field(ge=0, le=5)]
    element_budget: Annotated[StrictInt, Field(ge=1, le=64)]
    seconds: Annotated[StrictInt, Field(ge=1, le=120)]

    @model_validator(mode='after')
    def exact_loopback(self):
        origin = urlsplit(self.allowed_origin)
        if (origin.scheme != 'http' or origin.hostname != '127.0.0.1'
                or not origin.port or origin.username or origin.password
                or self.allowed_origin != f'http://127.0.0.1:{origin.port}'):
            raise ValueError('numeric loopback origin required')
        if self.starting_url not in {self.allowed_origin + p for p in self.navigation_paths}:
            raise ValueError('start must be a reviewed navigation')
        paths = self.navigation_paths + self.read_paths
        if len(set(paths)) != len(paths) or any('//' in p or any(x in ('.', '..') for x in p.split('/')) for p in paths):
            raise ValueError('canonical distinct paths required')
        if any(a.path not in self.navigation_paths for a in self.state_actions):
            raise ValueError('state action outside navigation scope')
        if len({(a.path, a.locator) for a in self.state_actions}) != len(self.state_actions):
            raise ValueError('duplicate action')
        return self


class BrowserDiscoveryPacketV1(FrozenV1):
    schema_version: Version
    run_id: UUIDText
    scope: URLDiscoveryScopeV1
    source_hashes: dict[StrictStr, Digest]
    playwright_version: Name
    browser_executable: Annotated[StrictStr, Field(max_length=512)]
    browser_sha256: Digest
    fixture_routes: dict[PathText, StrictStr]
    fixture_source_hashes: dict[StrictStr, Digest]


class BrowserDiscoveryApprovalV1(FrozenV1):
    schema_version: Version
    packet_digest: Digest
    decision: Literal['approve_one_bounded_local_discovery']
    authorization_ref: Name


class LocatorObservationV1(FrozenV1):
    element_id: Name
    tag: Name
    accessible_snapshot: Annotated[StrictStr, Field(max_length=4096)]
    dom: dict[StrictStr, StrictStr | None]
    candidates: tuple[dict, ...]
    verified: bool
    unresolved_reason: StrictStr | None
    stability: Literal['same_node_two_checks_only', 'unresolved']


class PageStateObservationV1(FrozenV1):
    state_id: Name
    url: Name
    observed_at: Name
    title: Annotated[StrictStr, Field(max_length=256)]
    accessibility: Annotated[StrictStr, Field(max_length=32768)]
    fingerprint: Digest
    elements: Annotated[tuple[LocatorObservationV1, ...], Field(max_length=64)]
    truncated: bool
    stability: Literal['two_animation_frames_only', 'changed_during_observation']


class BrowserDiscoveryResultV1(FrozenV1):
    schema_version: Version
    run_id: UUIDText
    packet_digest: Digest
    status: Literal['completed', 'partial', 'failed', 'unknown']
    states: Annotated[tuple[PageStateObservationV1, ...], Field(max_length=24)]
    edges: Annotated[tuple[dict, ...], Field(max_length=256)]
    network: Annotated[tuple[dict, ...], Field(max_length=128)]
    unknowns: Annotated[tuple[StrictStr, ...], Field(max_length=64)]
    counts: dict[StrictStr, StrictInt]
    observation_only: Literal[True]
    business_expectations: Literal['none_inferred_or_approved']
    containment: Literal['sandboxed_chromium_offline_context_numeric_broker_not_os_worker']
