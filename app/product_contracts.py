"""Versioned product references; approvals remain exclusively in M0/M2-R."""
from __future__ import annotations

from typing import Literal
from app.baseline_contracts import (
    Digest, FrozenV1, ProjectRecordV1, UUIDText, Version,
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
