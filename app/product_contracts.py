"""Versioned product references; approvals remain exclusively in M0/M2-R."""
from __future__ import annotations

from typing import Annotated, Literal
from pydantic import Field, StrictInt, model_validator
from app.baseline_contracts import (
    Digest, FrozenV1, M0Error, ProjectRecordV1, UUIDText, Version, validate_model,
)


class ProductError(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code.replace('_', ' ').capitalize())

    def as_dict(self) -> dict[str, str]:
        return {'source': 'product', 'code': self.code, 'message': str(self)}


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
