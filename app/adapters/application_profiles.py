"""Static reviewed adapter registry; no executable plugins or caller-selected paths."""
from pathlib import Path

from app.application_adapter_contracts import ApplicationProfileV1
from app.baseline_contracts import parse_json
from app.core.baseline_files import read_bounded
from app.core.generation_proposal import proposal_digest
from app.product_contracts import ProductError

ROOT = Path(__file__).resolve().parents[2]
PROFILES = {
    'realworld-article-v1': 'realworld.json',
    'vikunja-task-v1': 'vikunja.json',
}


def load_profile(profile_id: str) -> ApplicationProfileV1:
    if profile_id not in PROFILES:
        raise ProductError('APPLICATION_PROFILE_UNSUPPORTED')
    raw = read_bounded(ROOT / 'app/adapters/profiles' / PROFILES[profile_id])
    profile = ApplicationProfileV1.model_validate(parse_json(raw))
    if profile.profile_id != profile_id:
        raise ProductError('APPLICATION_PROFILE_IDENTITY')
    for source in profile.sources:
        path = Path(source.local_path)
        if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0] not in ('docs', 'examples'):
            raise ProductError('ADAPTER_SOURCE_PATH')
        resolved = (ROOT / path).resolve()
        if not resolved.is_relative_to(ROOT) or proposal_digest(read_bounded(resolved)) != source.local_digest:
            raise ProductError('ADAPTER_SOURCE_CHANGED')
    return profile


def api_package_material(environment,evidence,baseline):
    """Static application integration selection, never a caller-supplied plugin."""
    if environment.get('application_profile_id')=='vikunja-task-v1':
        from app.adapters.vikunja_package import material
        return material(environment,evidence,baseline)
    raise ProductError('APPLICATION_PROFILE_UNSUPPORTED')
