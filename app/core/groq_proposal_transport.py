"""One-shot Groq HTTP qualification using an exact httpx.MockTransport only.

No key resolver, network transport constructor or operational enable switch exists.
The operational entry point always denies, including for otherwise valid grants.
"""
import asyncio
from dataclasses import dataclass
import time
import httpx
from app.core.generation_proposal import GroqProposalAdapter, decode_provider_json
from app.generation_contracts import GenerationError, ProposalProviderPolicyV1


@dataclass(frozen=True)
class HTTPObservation:
    body: bytes | None
    code: str
    elapsed_ms: int
    provenance: str = 'synthetic_http'


class GroqOneShotTransport:
    def send(self, *args, **kwargs):
        # No caller-owned document, flag, transport, callback or secret unlocks this.
        raise GenerationError('LIVE_OPERATION_NOT_AUTHORIZED')

    def simulate(self, policy: ProposalProviderPolicyV1, wire: bytes,
                 transport: httpx.MockTransport, *, connect_seconds: float = 5,
                 read_seconds: float = 15, overall_seconds: float | None = None) -> HTTPObservation:
        if type(transport) is not httpx.MockTransport:
            raise GenerationError('SYNTHETIC_HTTP_TRANSPORT_REQUIRED')
        policy = ProposalProviderPolicyV1.model_validate(policy)
        overall = policy.deadline_seconds if overall_seconds is None else overall_seconds
        if (not 0 < overall <= policy.deadline_seconds
                or not 0 < connect_seconds <= 60 or not 0 < read_seconds <= 60):
            raise GenerationError('INVALID_TRANSPORT_DEADLINE')
        if type(wire) is not bytes or len(wire) > policy.max_input_bytes:
            raise GenerationError('PROVIDER_INPUT_LIMIT')
        request = decode_provider_json(wire, policy.max_input_bytes)
        if (not isinstance(request, dict) or request.get('model') != policy.model_id
                or request.get('stream') is not False or request.get('n') != 1
                or request.get('max_completion_tokens') != policy.max_output_tokens
                or request.get('tools') or request.get('functions')):
            raise GenerationError('PROVIDER_REQUEST_MISMATCH')
        started = time.monotonic_ns()

        async def once():
            # HTTP streaming bounds the envelope; the model wire itself is nonstreaming.
            async with httpx.AsyncClient(transport=transport, verify=True, trust_env=False,
                    follow_redirects=False, timeout=httpx.Timeout(read_seconds,
                    connect=connect_seconds, write=connect_seconds, pool=connect_seconds)) as client:
                async with client.stream('POST', GroqProposalAdapter.endpoint,
                        content=wire, headers={'Content-Type': 'application/json',
                        'Accept-Encoding': 'identity'}) as response:
                    if 300 <= response.status_code < 400:
                        return None, 'PROVIDER_REDIRECT_DENIED'
                    if response.headers.get('content-encoding', 'identity') != 'identity':
                        return None, 'PROVIDER_ENCODING_DENIED'
                    if response.status_code != 200:
                        return None, {401: 'PROVIDER_AUTH_REJECTED', 403: 'PROVIDER_AUTH_REJECTED',
                            429: 'PROVIDER_RATE_LIMITED'}.get(response.status_code, 'PROVIDER_HTTP_REJECTED')
                    result = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(result) + len(chunk) > 262144:
                            return None, 'PROVIDER_OUTPUT_LIMIT'
                        result.extend(chunk)
                    return bytes(result), 'HTTP_RESPONSE_RECEIVED'

        async def bounded():
            return await asyncio.wait_for(once(), timeout=overall)

        try:
            body, code = asyncio.run(bounded())
        except (TimeoutError, httpx.TimeoutException):
            body, code = None, 'PROVIDER_TIMEOUT_UNKNOWN'
        except httpx.HTTPError:
            body, code = None, 'PROVIDER_TRANSPORT_UNKNOWN'
        return HTTPObservation(body, code, (time.monotonic_ns() - started) // 1000000)
