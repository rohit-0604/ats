"""Additive native-domain identity; V2 authority/usage/grants remain unchanged."""
from typing import Literal
from app.baseline_contracts import Digest
from app.model_effect_contracts import ModelNativeRequestV2


class ModelNativeDomainRequestV2(ModelNativeRequestV2):
    task_profile: Literal['domain_analysis_v1']='domain_analysis_v1'
    manifest_digest: Digest
    evidence_digest: Digest
    assessment_policy_digest: Digest
