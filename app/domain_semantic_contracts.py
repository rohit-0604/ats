"""Opt-in finite term canonicalization; original V1 policy/assessor stay frozen."""
from typing import Literal
from pydantic import model_validator
from app.domain_contracts import DomainAssessmentPolicyV1
from app.plan_contracts import PlanError,_tuple_tree


class DomainAssessmentPolicyV2(DomainAssessmentPolicyV1):
    schema_version: Literal[2]
    normalization_profile: Literal['actor_preserving_terms_v1']

    @model_validator(mode='before')
    @classmethod
    def boundary(cls,value):
        if isinstance(value,dict):
            if set(value)-set(cls.model_fields):raise PlanError('UNKNOWN_FIELD')
            if type(value.get('schema_version')) is not int or value['schema_version']!=2:raise PlanError('UNSUPPORTED_VERSION')
            return _tuple_tree(value)
        return value


def parse_domain_policy(value):
    if hasattr(value,'model_dump'):value=value.model_dump(mode='json')
    if not isinstance(value,dict):raise PlanError('INVALID_INPUT')
    kind=DomainAssessmentPolicyV2 if value.get('schema_version')==2 else DomainAssessmentPolicyV1
    return kind.model_validate(value)
