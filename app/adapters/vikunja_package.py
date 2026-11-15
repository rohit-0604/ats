"""Vikunja-only wire typing for the existing deterministic API compiler.

Environment V2 activates this adapter explicitly. V1 templates/bytes remain exact.
"""
import re
from pathlib import Path
from app.adapters.application_profiles import load_profile
from app.core.application_adapters import profile_digest
from app.artifact_contracts import ArtifactError


def material(environment,evidence,baseline):
    grounding=evidence.grounding
    profile=load_profile('vikunja-task-v1')
    if (environment['application_profile_id']!=profile.profile_id or environment['application_profile_digest']!=profile_digest(profile)
            or environment['origin']!='http://vikunja-api:3456'
            or any(profile.revision not in s.reference for s in baseline.sources)):
        raise ArtifactError('AUTHORITY_MISMATCH')
    operations={o.key:o for o in profile.operations};bindings={b.key:b for b in profile.bindings}
    for operation in grounding.operations:
        original=operations.get(operation.key)
        if (original is None or operation.method!=original.method or operation.route!=re.sub(r'\{[A-Za-z_]+\}','{resource}',original.path)
                or operation.authentication!=('none' if original.authentication=='none' else 'token')):
            raise ArtifactError('INVALID_REFERENCE')
    scalars={b.key:'nonnegative_integer' if b.key=='root_parent_id' else 'string' for b in grounding.bindings if b.initial}
    for scenario in evidence.proposal.scenarios:
        for step in scenario.steps:
            original=operations[step.operation]
            captures={'.'.join(str(x) for x in c.path):bindings[c.binding].scalar for c in original.captures}
            for alias,path in step.saves.items():
                if path not in captures:raise ArtifactError('INVALID_REFERENCE')
                scalar='positive_integer' if captures[path]=='integer' else 'string'
                if alias in scalars and scalars[alias]!=scalar:raise ArtifactError('INVALID_REFERENCE')
                scalars[alias]=scalar
    if set(scalars)!={b.key for b in grounding.bindings}:raise ArtifactError('INVALID_REFERENCE')
    return dict(templates=Path(__file__).resolve().parent/'vikunja_worker/package',
        spec_path='specs/api.spec.ts',bindings=dict(authorizationScheme=profile.authorization_scheme,scalars=scalars,
            applicationProfile=profile.profile_id,applicationProfileDigest=profile_digest(profile)))
