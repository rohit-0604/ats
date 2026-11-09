"""Versioned product references; approvals remain exclusively in M0/M2-R."""
from __future__ import annotations

from typing import Annotated, Literal
from pydantic import Field, StrictInt, StrictStr, model_validator
from app.baseline_contracts import (
    Digest, FrozenV1, M0Error, ProjectRecordV1, UUIDText, Version, validate_model,
)


class ProductError(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code.replace('_', ' ').capitalize())

    def as_dict(self) -> dict[str, str]:
        return {'source': 'product', 'code': self.code, 'message': str(self)}


# Explicit, nonsecret planning input. These records never issue runtime authority
# and are not added to any existing persisted M0-M5, cursor or ledger schema.
ScopeName = Annotated[StrictStr, Field(pattern=r'^[a-z][a-z0-9_-]{0,63}$')]


class ApplicationTargetV1(FrozenV1):
    target_ref: ScopeName
    origin: Annotated[StrictStr, Field(max_length=256)]


class ApplicationActorV1(FrozenV1):
    actor_ref: ScopeName
    application_role: ScopeName
    identity_ref: UUIDText | None
    session_ref: UUIDText | None


class ApplicationStepV1(FrozenV1):
    step_id: ScopeName
    target_ref: ScopeName
    path_template: Annotated[StrictStr, Field(min_length=1, max_length=512)]
    method: Literal['GET', 'POST', 'PUT', 'PATCH', 'DELETE']
    action: Literal['navigate', 'observe', 'authenticate', 'create', 'update', 'delete']
    actor_ref: ScopeName
    phase: Literal['exploration', 'functional_test']


class ApplicationJourneyV1(FrozenV1):
    journey_id: ScopeName
    criterion_ids: Annotated[tuple[UUIDText, ...], Field(min_length=1, max_length=64)]
    predecessor_ids: Annotated[tuple[ScopeName, ...], Field(max_length=16)]
    steps: Annotated[tuple[ApplicationStepV1, ...], Field(max_length=64)]


class ApplicationDiscoveryLimitsV1(FrozenV1):
    pages: Annotated[StrictInt, Field(ge=1, le=100)]
    depth: Annotated[StrictInt, Field(ge=0, le=10)]
    interactions: Annotated[StrictInt, Field(ge=0, le=100)]
    seconds: Annotated[StrictInt, Field(ge=1, le=600)]


class ApplicationContextV1(FrozenV1):
    kind: Literal['source', 'logs', 'traces', 'ci']
    content_digest: Digest


class ApplicationOnboardingV1(FrozenV1):
    schema_version: Version
    project_id: UUIDText
    baseline_digest: Digest
    application_ref: ScopeName
    mode: Literal['design', 'black_box', 'integrated']
    environment_kind: Literal['local', 'staging', 'production']
    environment_ref: ScopeName
    build_digest: Digest | None
    dataset_digest: Digest | None
    reset_policy_digest: Digest | None
    scope_status: Literal['proposed']
    targets: Annotated[tuple[ApplicationTargetV1, ...], Field(max_length=16)]
    actors: Annotated[tuple[ApplicationActorV1, ...], Field(max_length=16)]
    journeys: Annotated[tuple[ApplicationJourneyV1, ...], Field(min_length=1, max_length=64)]
    selected_journey_ids: Annotated[tuple[ScopeName, ...], Field(min_length=1, max_length=16)]
    discovery_limits: ApplicationDiscoveryLimitsV1
    optional_context: Annotated[tuple[ApplicationContextV1, ...], Field(max_length=16)]


class ProductBindingV1(FrozenV1):
    schema_version: Version
    workspace_id: UUIDText
    thread_id: UUIDText
    project: ProjectRecordV1
    review_store_id: UUIDText
    # Local file identities detect accidental replacement/rebinding, not hostile
    # same-user tampering or backup/restore. Relocation requires a future migration.
    root: str
    baseline_file: str
    review_file: str
    checkpoint_file: str


class ProductCursorV1(FrozenV1):
    schema_version: Version
    workspace_id: UUIDText
    project_id: UUIDText
    thread_id: UUIDText
    review_store_id: UUIDText
    source_digest: Digest
    baseline_digest: Digest
    plan_input_digest: Digest | None
    pending_request_id: UUIDText | None


class ProductReviewRequestV1(FrozenV1):
    schema_version: Version
    workspace_id: UUIDText
    project_id: UUIDText
    thread_id: UUIDText
    review_store_id: UUIDText
    kind: Literal['baseline', 'plan']
    # The nested existing command is validated at the service boundary. The file
    # stores exact command bytes, not a copied decision or effective authority.
    command_digest: Digest


def _v2_boundary(cls, value):
    if isinstance(value, dict):
        if set(value) - set(cls.model_fields):
            raise M0Error('UNKNOWN_FIELD')
        if 'schema_version' in value:
            if type(value['schema_version']) is not int:
                raise M0Error('INVALID_INPUT')
            if value['schema_version'] != 2:
                raise M0Error('UNSUPPORTED_VERSION')
    return value


class ProductCursorV2(ProductCursorV1):
    """Additive product-only transition; M0-M5 persisted contracts stay V1."""
    schema_version: Annotated[StrictInt, Field(ge=2, le=2)]
    package_input_digest: Digest | None

    @model_validator(mode='before')
    @classmethod
    def boundary(cls, value):
        return _v2_boundary(cls, value)


class ProductReviewRequestV2(ProductReviewRequestV1):
    schema_version: Annotated[StrictInt, Field(ge=2, le=2)]
    kind: Literal['baseline', 'plan', 'package']

    @model_validator(mode='before')
    @classmethod
    def boundary(cls, value):
        return _v2_boundary(cls, value)


def _versioned(value, first, second):
    if isinstance(value, FrozenV1):
        value = value.model_dump(mode='json')
    if not isinstance(value, dict) or type(value.get('schema_version')) is not int:
        raise M0Error('INVALID_INPUT')
    cls = {1: first, 2: second}.get(value['schema_version'])
    if cls is None:
        raise M0Error('UNSUPPORTED_VERSION')
    return validate_model(cls, value)


def parse_cursor(value) -> ProductCursorV1 | ProductCursorV2:
    if isinstance(value, dict) and value.get('schema_version') == 2 and 'package_input_digest' not in value:
        # Editing the V1 version number is not the explicit complete V2 transition.
        raise M0Error('UNSUPPORTED_VERSION')
    return _versioned(value, ProductCursorV1, ProductCursorV2)


def parse_product_request(value) -> ProductReviewRequestV1 | ProductReviewRequestV2:
    return _versioned(value, ProductReviewRequestV1, ProductReviewRequestV2)


def upgrade_cursor(value: ProductCursorV1) -> ProductCursorV2:
    cursor = parse_cursor(value)
    if isinstance(cursor, ProductCursorV2):
        return cursor
    return validate_model(ProductCursorV2, {**cursor.model_dump(mode='json'),
        'schema_version': 2, 'package_input_digest': None})
