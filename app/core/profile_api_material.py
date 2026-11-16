"""Declarative profile binding for environment V3; no application branches/effects."""
import re
from pathlib import Path
from app.adapters.application_profiles import load_profile
from app.core.application_adapters import profile_digest
from app.artifact_contracts import ArtifactError


def material(environment,evidence,baseline):
    profile=load_profile(environment['application_profile_id'])
    if (environment['application_profile_digest']!=profile_digest(profile)
            or not all(any(source.local_digest==item.content_digest for item in baseline.sources) for source in profile.sources)):
        raise ArtifactError('AUTHORITY_MISMATCH')
    operations={op.key:op for op in profile.operations};bindings={b.key:b for b in profile.bindings}
    for operation in evidence.grounding.operations:
        original=operations.get(operation.key)
        if (original is None or operation.method!=original.method
                or operation.route!=re.sub(r'\{[A-Za-z_]+\}','{resource}',original.path)
                or operation.authentication!=('none' if original.authentication=='none' else 'token')):
            raise ArtifactError('INVALID_REFERENCE')
    scalars={}
    for binding in evidence.grounding.bindings:
        declared=bindings.get(binding.key)
        if declared is None or declared.kind!=('data' if binding.kind=='value' else binding.kind):
            raise ArtifactError('INVALID_REFERENCE')
        scalars[binding.key]='positive_integer' if declared.scalar=='integer' else 'string'
    for scenario in evidence.proposal.scenarios:
        for step in scenario.steps:
            captures={'.'.join(str(x) for x in c.path):bindings[c.binding].scalar for c in operations[step.operation].captures}
            for alias,path in step.saves.items():
                if path not in captures or scalars.get(alias)!=('positive_integer' if captures[path]=='integer' else 'string'):
                    raise ArtifactError('INVALID_REFERENCE')
    return dict(templates=Path(__file__).resolve().parents[1]/'templates/profile_api',spec_path='specs/api.spec.ts',
        bindings=dict(authorizationScheme=profile.authorization_scheme,scalars=scalars,
            applicationProfile=profile.profile_id,applicationProfileDigest=profile_digest(profile)))
