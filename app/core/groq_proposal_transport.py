"""Bounded Groq HTTP; no reviewed deployment issuer or credential resolver exists.

Only exact MockTransport is available. The private native seam cannot be entered
by a grant document, configuration flag, environment setting or forged capability.
"""
import asyncio
from dataclasses import dataclass
import hashlib
import re
import time
import httpx
from app.core.generation_proposal import GroqProposalAdapter, decode_provider_json, proposal_bytes
from app.generation_contracts import GenerationError, ProposalProviderPolicyV1


@dataclass(frozen=True)
class HTTPObservation:
    body: bytes | None
    code: str
    elapsed_ms: int
    provenance: str = 'synthetic_http'


class _LivePermit:
    """Trusted process attribution, not hostile same-process isolation."""


class GroqOneShotTransport:
    def __init__(self):
        self.__permits = {}  # No issuer until separate deployment authorization.

    def send(self, *args, **kwargs):
        raise GenerationError('LIVE_OPERATION_NOT_AUTHORIZED')

    def _send_admitted(self, permit, policy, wire, secret_handle):
        return self._exchange(policy, wire, None, envelope_limit=65536,
            connect_seconds=5, read_seconds=10, overall_seconds=30,
            authorization=None, cancelled=None, permit=permit, secret_handle=secret_handle)

    @staticmethod
    def _resolve_credential(secret_handle):
        # Proposed: approved opaque UUID -> ATS_GROQ_FIRST_CALL_KEY. No getenv,
        # dotenv, SDK fallback, file lookup, or real resolver exists in this patch.
        raise GenerationError('CREDENTIAL_RESOLUTION_NOT_AUTHORIZED')

    def simulate(self, policy: ProposalProviderPolicyV1, wire: bytes,
                 transport: httpx.MockTransport, *, connect_seconds: float = 5,
                 read_seconds: float = 15, overall_seconds: float | None = None,
                 envelope_limit: int = 262144, cancelled=None) -> HTTPObservation:
        if type(transport) is not httpx.MockTransport:
            raise GenerationError('SYNTHETIC_HTTP_TRANSPORT_REQUIRED')
        return self._exchange(policy, wire, transport, connect_seconds=connect_seconds,
            read_seconds=read_seconds, overall_seconds=overall_seconds,
            envelope_limit=envelope_limit, authorization=None, cancelled=cancelled)

    @staticmethod
    def _error_evidence(raw, status, correlation, *, complete):
        # No arbitrary message, type, param, headers, URLs or exception text.
        data = {}
        if complete:
            try:
                value = decode_provider_json(raw)
                data = value if isinstance(value, dict) else {}
            except GenerationError:
                pass
        identity = data.get('id') or correlation
        if (not isinstance(identity, str) or not re.fullmatch(
                r'(?:chatcmpl-[A-Za-z0-9-]{1,96}|req_[A-Za-z0-9-]{8,96})', identity)
                or any(x in identity.lower() for x in ('gsk', 'sk-', 'nvapi', 'secret', 'sentinel'))):
            identity = None
        error = data.get('error')
        code = error.get('code') if isinstance(error, dict) else None
        if code not in ('rate_limit_exceeded', 'invalid_api_key', 'service_unavailable',
                        'context_length_exceeded', 'json_validate_failed'):
            code = None
        usage = data.get('usage')
        safe_usage = {key:value for key,value in usage.items() if key in (
            'prompt_tokens','completion_tokens','total_tokens') and type(value) is int
            and 0 <= value <= 10**12} if isinstance(usage,dict) else {}
        details = usage.get('completion_tokens_details') if isinstance(usage,dict) else None
        reasoning = details.get('reasoning_tokens') if isinstance(details,dict) else None
        if type(reasoning) is int and 0 <= reasoning <= 10**12:
            safe_usage['completion_tokens_details'] = dict(reasoning_tokens=reasoning)
        return proposal_bytes(dict(http_status=status, provider_request_id=identity, usage=safe_usage,
            provider_error_code=code, envelope_digest='sha256:'+hashlib.sha256(raw).hexdigest()
            if complete else None, envelope_bytes=len(raw), envelope_complete=complete))

    def _exchange(self, policy, wire, transport, *, connect_seconds, read_seconds,
                  overall_seconds, envelope_limit, authorization, cancelled,
                  permit=None, secret_handle=None):
        native = transport is None
        if native:
            # The registry has no issuer. A future reviewed deployment boundary
            # must bind policy+wire+handle and the original committed grant/epoch,
            # and prove conservative input/reasoning bounds before issuance.
            subject = self.__permits.pop(permit, None) if type(permit) is _LivePermit else None
            if subject is None or subject != (hashlib.sha256(proposal_bytes(policy)).digest(),
                    hashlib.sha256(wire).digest(), secret_handle):
                raise GenerationError('LIVE_OPERATION_NOT_AUTHORIZED')
        elif type(transport) is not httpx.MockTransport or authorization is not None or permit is not None:
            raise GenerationError('LIVE_OPERATION_NOT_AUTHORIZED')
        policy = ProposalProviderPolicyV1.model_validate(policy)
        overall = policy.deadline_seconds if overall_seconds is None else overall_seconds
        if (not 0 < overall <= policy.deadline_seconds or not 0 < connect_seconds <= 60
                or not 0 < read_seconds <= 60 or envelope_limit not in (65536, 262144)):
            raise GenerationError('INVALID_TRANSPORT_DEADLINE')
        if type(wire) is not bytes or len(wire) > policy.max_input_bytes:
            raise GenerationError('PROVIDER_INPUT_LIMIT')
        request = decode_provider_json(wire, policy.max_input_bytes)
        if (not isinstance(request, dict) or request.get('model') != policy.model_id
                or request.get('stream') is not False or request.get('n') != 1
                or request.get('max_completion_tokens') != policy.max_output_tokens
                or request.get('tools') or request.get('functions')):
            raise GenerationError('PROVIDER_REQUEST_MISMATCH')
        if native:
            if (policy.model_id != 'openai/gpt-oss-20b' or policy.secret_ref != secret_handle
                    or policy.max_input_tokens > 4096 or policy.max_output_tokens > 2048
                    or policy.max_total_tokens > 6144 or policy.max_input_bytes > 16384
                    or policy.max_output_bytes > 32768 or policy.deadline_seconds > 30
                    or policy.max_cost_microusd > 10000 or envelope_limit != 65536
                    or request.get('reasoning_effort') != 'low' or request.get('include_reasoning') is not False
                    or request.get('response_format') != {'type':'json_object'}
                    or set(request) != {'model','messages','response_format','max_completion_tokens',
                        'temperature','n','stream','reasoning_effort','include_reasoning'}):
                raise GenerationError('MODEL_DEPLOYMENT_POLICY_MISMATCH')
            authorization = self._resolve_credential(secret_handle)
        started = time.monotonic_ns()

        async def once():
            active_transport = httpx.AsyncHTTPTransport(verify=True, trust_env=False, retries=0) if native else transport
            headers = {'Content-Type':'application/json', 'Accept-Encoding':'identity'}
            if authorization is not None:
                headers['Authorization'] = 'Bearer '+authorization
            async with httpx.AsyncClient(transport=active_transport, verify=True, trust_env=False,
                    follow_redirects=False, timeout=httpx.Timeout(read_seconds,
                    connect=connect_seconds, write=connect_seconds, pool=connect_seconds)) as client:
                async with client.stream('POST', GroqProposalAdapter.endpoint,
                        content=wire, headers=headers) as response:
                    if 300 <= response.status_code < 400:
                        return None, 'PROVIDER_REDIRECT_DENIED'
                    if response.headers.get('content-encoding', 'identity') != 'identity':
                        return None, 'PROVIDER_ENCODING_DENIED'
                    result = bytearray()
                    complete = True
                    iterator = response.aiter_bytes(4096) if response.is_stream_consumed else response.aiter_raw(4096)
                    async for chunk in iterator:
                        if len(result)+len(chunk) > envelope_limit:
                            complete = False
                            break
                        result.extend(chunk)
                    if response.status_code != 200:
                        body = self._error_evidence(bytes(result), response.status_code,
                            response.headers.get('x-request-id'), complete=complete)
                        code = {401:'PROVIDER_AUTH_REJECTED', 403:'PROVIDER_AUTH_REJECTED',
                            429:'PROVIDER_RATE_LIMITED'}.get(response.status_code, 'PROVIDER_HTTP_REJECTED')
                        return body, code if complete else 'PROVIDER_OUTPUT_LIMIT'
                    return (bytes(result), 'HTTP_RESPONSE_RECEIVED') if complete else (None, 'PROVIDER_OUTPUT_LIMIT')

        async def bounded():
            exchange = asyncio.create_task(once())
            watcher = None
            async def watch():
                while not cancelled():
                    await asyncio.sleep(.02)
            try:
                if cancelled is None:
                    return await asyncio.wait_for(exchange, timeout=overall)
                watcher = asyncio.create_task(watch())
                done, _ = await asyncio.wait((exchange, watcher), timeout=overall,
                    return_when=asyncio.FIRST_COMPLETED)
                if exchange in done:
                    return await exchange
                if watcher in done and watcher.exception() is not None:
                    return None, 'MODEL_AUTHORITY_OBSERVATION_UNKNOWN'
                return None, 'MODEL_CANCEL_REQUESTED' if watcher in done else 'PROVIDER_TIMEOUT_UNKNOWN'
            finally:
                pending = [task for task in (exchange, watcher) if task is not None]
                for task in pending:
                    if not task.done():
                        task.cancel()
                await asyncio.gather(*pending, return_exceptions=True)
        try:
            body, code = asyncio.run(bounded())
        except (TimeoutError, httpx.TimeoutException):
            body, code = None, 'PROVIDER_TIMEOUT_UNKNOWN'
        except httpx.HTTPError:
            body, code = None, 'PROVIDER_TRANSPORT_UNKNOWN'
        return HTTPObservation(body, code, (time.monotonic_ns()-started)//1000000)
