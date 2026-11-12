"""Pure request/capture boundary and an exact MockTransport-only qualification port.

Profiles describe wire contracts, never review authority, a business oracle or a
worker grant. The port cannot use native HTTP and does not run generated code.
"""
from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass, field
from urllib.parse import quote, urlsplit

import httpx

from app.application_adapter_contracts import ApplicationProfileV1, OperationV1
from app.baseline_contracts import parse_json
from app.core.generation_proposal import proposal_bytes, proposal_digest
from app.product_contracts import ProductError


def profile_digest(profile: ApplicationProfileV1) -> str:
    return proposal_digest(proposal_bytes(profile))


def inspect_profile(profile_id: str) -> dict:
    from app.adapters.application_profiles import PROFILES, load_profile
    p = load_profile(profile_id)
    return dict(profile=p.model_dump(mode='json'), profile_digest=profile_digest(p),
                recognized_profiles=sorted(PROFILES), authority='description_only',
                execution_authorized=False, model_calls=0, target_requests=0,
                unsupported=['native_transport', 'worker_dispatch', 'automatic_review', 'automatic_cleanup'])


def _registered(profile: ApplicationProfileV1) -> None:
    from app.adapters.application_profiles import load_profile
    if profile != load_profile(profile.profile_id):
        raise ProductError('APPLICATION_PROFILE_CHANGED')


def _operation(profile: ApplicationProfileV1, key: str) -> OperationV1:
    op = next((o for o in profile.operations if o.key == key), None)
    if op is None:
        raise ProductError('APPLICATION_OPERATION_UNSUPPORTED')
    return op


def _origin(value: str) -> str:
    try:
        u = urlsplit(value)
        if (u.scheme not in ('http', 'https') or not u.hostname or u.username or u.password
                or u.path or u.query or u.fragment or '\\' in value or any(c.isspace() for c in value)
                or value != f'{u.scheme}://{u.netloc}' or u.port is not None and not 1 <= u.port <= 65535):
            raise ValueError()
    except ValueError:
        raise ProductError('ADAPTER_ORIGIN_DENIED') from None
    return value


def _fresh(value: float) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and value > time.time()


@dataclass(frozen=True)
class SessionBinding:
    profile_digest: str
    origin: str
    actor: str
    scope_id: str
    expires_at_epoch: float
    value: str = field(repr=False)


@dataclass(frozen=True)
class OfflineScope:
    scope_id: str
    profile_digest: str
    origin: str
    actor: str
    operation_keys: tuple[str, ...]
    request_limit: int
    expires_at_epoch: float


@dataclass(frozen=True)
class PreparedRequest:
    method: str
    url: str
    headers: dict[str, str] = field(repr=False)
    body: dict = field(repr=False)
    operation: str


def prepare_request(profile: ApplicationProfileV1, scope: OfflineScope, operation: str,
                    values: dict, session: SessionBinding | None = None) -> PreparedRequest:
    _registered(profile)
    origin = _origin(scope.origin)
    if (scope.profile_digest != profile_digest(profile) or not scope.scope_id or not scope.actor
            or not _fresh(scope.expires_at_epoch) or type(scope.request_limit) is not int
            or not 1 <= scope.request_limit <= 32 or operation not in scope.operation_keys):
        raise ProductError('ADAPTER_SCOPE_DENIED')
    op = _operation(profile, operation)
    specs = {b.key: b for b in profile.bindings}
    needed = set(re.findall(r'\{([a-z][a-z0-9_]*)\}', op.path))

    def collect(value):
        if isinstance(value, str) and value.startswith('$'):
            needed.add(value[1:])
        elif isinstance(value, dict):
            for v in value.values(): collect(v)
        elif isinstance(value, (list, tuple)):
            for v in value: collect(v)
    collect(op.body)
    if set(values) != needed or not needed <= specs.keys():
        raise ProductError('ADAPTER_BINDING_MISMATCH')
    for key, value in values.items():
        spec = specs[key]
        if (spec.scalar == 'integer' and (type(value) is not int or not 1 <= value <= 2**53-1)
                or spec.scalar == 'string' and (type(value) is not str or not value or len(value) > 4096)):
            raise ProductError('ADAPTER_BINDING_TYPE')
    path = op.path
    for key in re.findall(r'\{([a-z][a-z0-9_]*)\}', path):
        value = str(values[key])
        if (specs[key].kind != 'resource' or len(value) > 512 or value in ('.', '..')
                or any(ord(c) < 32 or c in '/\\' for c in value)):
            raise ProductError('ADAPTER_RESOURCE_DENIED')
        path = path.replace('{'+key+'}', quote(value, safe=''))
    if not re.fullmatch(r'/(?:[A-Za-z0-9_~./-]|%[0-9A-F]{2})+', path) or '//' in path or any(p in ('.', '..') for p in path.split('/')):
        raise ProductError('ADAPTER_PATH_DENIED')

    def resolve(value):
        if isinstance(value, str) and value.startswith('$'): return values[value[1:]]
        if isinstance(value, dict): return {k: resolve(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)): return [resolve(v) for v in value]
        return value
    headers = {}
    if op.authentication == 'session':
        if (session is None or (session.profile_digest, session.origin, session.actor, session.scope_id) !=
                (scope.profile_digest, origin, scope.actor, scope.scope_id)
                or not _fresh(session.expires_at_epoch) or type(session.value) is not str
                or not re.fullmatch(r'[A-Za-z0-9._~-]{1,4096}', session.value)):
            raise ProductError('ADAPTER_SESSION_DENIED')
        headers['Authorization'] = profile.authorization_scheme+' '+session.value
    elif session is not None:
        raise ProductError('ADAPTER_UNEXPECTED_SESSION')
    body = resolve(op.body)
    if len(proposal_bytes(body)) > 16384:
        raise ProductError('ADAPTER_BODY_LIMIT')
    return PreparedRequest(op.method, origin+path, headers, body, operation)


def capture_response(profile: ApplicationProfileV1, operation: str, body: dict) -> dict:
    """Private ephemeral captures only. This does not assert a business outcome."""
    _registered(profile)
    specs = {b.key: b for b in profile.bindings}
    captures = {}
    for capture in _operation(profile, operation).captures:
        value = body
        for token in capture.path:
            if isinstance(value, dict) and isinstance(token, str) and token in value: value = value[token]
            elif isinstance(value, list) and type(token) is int and 0 <= token < len(value): value = value[token]
            else: raise ProductError('ADAPTER_CAPTURE_MISSING')
        spec = specs[capture.binding]
        if (spec.scalar == 'integer' and (type(value) is not int or not 1 <= value <= 2**53-1)
                or spec.scalar == 'string' and (type(value) is not str or not value or len(value) > 4096)):
            raise ProductError('ADAPTER_CAPTURE_TYPE')
        captures[capture.binding] = value
    return captures


class ControlledApplicationPort:
    """One explicit fixture request at a time. No retries, redirects or SDKs.

    The caller supplies independent expected results. This port never creates
    a review, a generated package, a worker receipt or an M3 trusted result.
    """
    def __init__(self, profile: ApplicationProfileV1, scope: OfflineScope, transport: httpx.MockTransport):
        _registered(profile)
        if type(transport) is not httpx.MockTransport or not (urlsplit(_origin(scope.origin)).hostname or '').endswith('.invalid'):
            raise ProductError('ADAPTER_CONTROLLED_TRANSPORT_REQUIRED')
        self.profile, self.scope, self.transport = profile, scope, transport
        self.calls = 0
        self.terminal = False

    def request(self, operation: str, values: dict, session: SessionBinding | None = None) -> tuple[int, dict]:
        if self.terminal or self.calls >= self.scope.request_limit:
            raise ProductError('ADAPTER_ATTEMPT_CLOSED')
        request = prepare_request(self.profile, self.scope, operation, values, session)
        # Count BEFORE the callback; a thrown/unknown send cannot become a retry.
        self.calls += 1
        try:
            with httpx.Client(transport=self.transport, trust_env=False, follow_redirects=False, timeout=2) as client:
                response = client.request(request.method, request.url, headers=request.headers,
                                          json=request.body if request.body else None)
            if 300 <= response.status_code < 400 or len(response.content) > 65536:
                raise ProductError('ADAPTER_RESPONSE_DENIED')
            if response.status_code == 429 or response.status_code >= 500:
                self.terminal = True
            body = parse_json(response.content) if response.content else {}
            if not isinstance(body, dict): raise ProductError('ADAPTER_RESPONSE_DENIED')
            return response.status_code, body
        except Exception:
            self.terminal = True
            raise ProductError('ADAPTER_RESPONSE_UNCERTAIN') from None
