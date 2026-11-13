"""Additive multi-document import envelope; no provider or model authority."""
from typing import Annotated,Literal
from pydantic import Field,ValidationError,model_validator
from app.baseline_contracts import Digest,FrozenV1,M0Error
from app.product_contracts import ProductError

class PublicEvidenceBundle(FrozenV1):
    schema_version:Literal[1]=1
    format:Literal['ats_public_evidence_bundle_v1']
    materials:Annotated[dict[Digest,Annotated[str,Field(min_length=1,max_length=131072)]],Field(min_length=1,max_length=32)]

    @model_validator(mode='wrap')
    @classmethod
    def safe(cls,value,handler):
        try:return handler(value)
        except (M0Error,ValidationError):raise ProductError('INVALID_SOURCE_BUNDLE') from None
