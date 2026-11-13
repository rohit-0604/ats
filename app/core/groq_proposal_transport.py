"""One Groq exchange: sealed admission, bounded reporting and pre-custody filtering.

Native capabilities are issued only by acknowledged original ledger launches. No
public transport method, key, environment setting or grant JSON can issue one.
"""
import asyncio
from dataclasses import dataclass
import json
import os
import queue
import re
import threading
import time
from urllib.parse import unquote
import httpx
from app.core.generation_proposal import GroqProposalAdapter, decode_provider_json, proposal_bytes, proposal_digest
from app.generation_contracts import GenerationError, ProposalProviderPolicyV1


@dataclass(frozen=True)
class HTTPObservation:
    body: bytes | None
    code: str
    elapsed_ms: int
    provenance: str = 'synthetic_http'
    response_bytes: int = 0


class _LivePermit:
    """An unregistered instance has no authority; never persisted."""


class FixtureSecretResolver:
    """Trusted test fixture only. Cannot be installed in a live authority."""
    def __init__(self, value):
        self.__value = value
        self.calls = 0

    def _read(self):
        self.calls += 1
        return self.__value


_LOOKUPS = {}
_LOOKUP_LOCK = threading.Lock()


def _contains_credential(raw, secret):
    if not secret:
        return False
    text = raw.decode('utf-8','ignore') if isinstance(raw,bytes) else raw
    # Decode JSON string tokens before loose escape normalization. This follows
    # envelope content -> scenario JSON -> field values even when the surrounding
    # envelope is malformed. Raw replacement alone leaves extra backslashes.
    pending=[(text,0)];seen=set();inspected=0
    while pending:
        text,depth=pending.pop()
        if text in seen:continue
        seen.add(text);inspected+=len(text.encode('utf-8','surrogatepass'))
        if depth>8 or len(seen)>20000 or inspected>524288:return True
        if secret in text:
            return True
        normalized=unquote(re.sub(r'\\u([a-fA-F0-9]{4})',lambda m:chr(int(m[1],16)),text))
        if normalized!=text:pending.append((normalized,depth+1))
        for match in re.finditer(r'"(?:[^"\\]|\\.)*"',text):
            try:decoded=json.loads(match[0])
            except (ValueError,UnicodeError):continue
            if decoded!=text:pending.append((decoded,depth+1))
    return False


class GroqOneShotTransport:
    def _endpoint(self,policy):return GroqProposalAdapter.endpoint

    def _auth_headers(self,secret):return {"Authorization":"Bearer "+secret} if secret is not None else {}

    def _secret(self,access):return self._resolve_credential("ATS_GROQ_FIRST_CALL_KEY",access)

    def send(self, *args, **kwargs):
        raise GenerationError('LIVE_OPERATION_NOT_AUTHORIZED')

    @staticmethod
    def _check_tls_environment():
        if os.environ.get('SSLKEYLOGFILE'):
            raise GenerationError('PROVIDER_TLS_INITIALIZATION_UNSAFE')

    @staticmethod
    def _native_transport():
        # Check before the SSL factory could open an ambient key-log filename.
        GroqOneShotTransport._check_tls_environment()
        import ssl
        import certifi
        context=ssl.create_default_context(cafile=certifi.where())
        if context.keylog_filename is not None or context.verify_mode!=ssl.CERT_REQUIRED or not context.check_hostname:
            raise GenerationError('PROVIDER_TLS_INITIALIZATION_UNSAFE')
        return httpx.AsyncHTTPTransport(verify=context,trust_env=False,retries=0)

    @staticmethod
    def _resolve_credential(handle, access=None):
        with _LOOKUP_LOCK:
            entry = _LOOKUPS.pop(access,None) if access is not None else None
        if entry is None or handle != 'ATS_GROQ_FIRST_CALL_KEY':
            raise GenerationError('CREDENTIAL_RESOLUTION_NOT_AUTHORIZED')
        domain, resolver, expires_at = entry
        from app.core.model_effects import now
        if now() >= expires_at:
            raise GenerationError('MODEL_AUTHORITY_EXPIRED')
        if domain == 'fixture_native_once' and type(resolver) is FixtureSecretResolver:
            value = resolver._read()
        elif domain == 'live_native_once' and resolver is None:
            # The sole real lookup. No caller can choose another variable/path.
            value = os.environ.get('ATS_GROQ_FIRST_CALL_KEY')
        else:
            raise GenerationError('CREDENTIAL_RESOLUTION_NOT_AUTHORIZED')
        if (type(value) is not str or not 16 <= len(value) <= 256
                or not re.fullmatch(r'[A-Za-z0-9_-]+',value)
                or domain == 'live_native_once' and not re.fullmatch(r'gsk_[A-Za-z0-9]{20,252}',value)):
            raise GenerationError('CREDENTIAL_UNAVAILABLE_OR_INVALID')
        return value

    def _send_admitted(self, permit, policy, wire, secret_handle):
        from app.core.model_effects import _take_native_permit, now
        entry = _take_native_permit(permit)
        # Pop before any validation or lookup: a failed invocation is not replayable.
        if (entry['wire_digest'] != proposal_digest(wire)
                or entry['policy_digest'] != proposal_digest(proposal_bytes(policy))
                or entry['secret_ref'] != secret_handle or entry['expires_at'] <= now()):
            raise GenerationError('LIVE_OPERATION_NOT_AUTHORIZED')
        access = object()
        with _LOOKUP_LOCK:
            _LOOKUPS[access] = (entry['domain'],entry['resolver'],entry['expires_at'])
        try:
            return self._exchange(policy,wire,entry['transport'],connect_seconds=5,read_seconds=10,
                overall_seconds=policy.deadline_seconds,envelope_limit=65536,
                cancelled=entry['cancelled'],late_receipt=entry['late_receipt'],access=access,
                provenance='mock_native' if entry['domain']=='fixture_native_once' else 'provider_reported',
                task_profile=entry.get('task_profile'))
        finally:
            with _LOOKUP_LOCK:
                _LOOKUPS.pop(access,None)

    def simulate(self, policy, wire, transport, *, connect_seconds=5, read_seconds=15,
                 overall_seconds=None, envelope_limit=262144, cancelled=None, late_receipt=None):
        if type(transport) is not httpx.MockTransport:
            raise GenerationError('SYNTHETIC_HTTP_TRANSPORT_REQUIRED')
        return self._exchange(policy,wire,transport,connect_seconds=connect_seconds,
            read_seconds=read_seconds,overall_seconds=overall_seconds,envelope_limit=envelope_limit,
            cancelled=cancelled,late_receipt=late_receipt,access=None,provenance='synthetic_http')

    @staticmethod
    def _error_evidence(raw, status, correlation, *, complete, secret=None, include_envelope_digest=True):
        data = {}
        if complete:
            try:
                value=decode_provider_json(raw);data=value if isinstance(value,dict) else {}
            except GenerationError:
                pass
        identity=None
        for candidate in (data.get('id'),correlation):
            if (isinstance(candidate,str) and re.fullmatch(
                    r'(?:chatcmpl-[A-Za-z0-9-]{1,96}|req_[A-Za-z0-9-]{8,96})',candidate)
                    and not any(x in candidate.lower() for x in ('gsk','sk-','nvapi','secret','sentinel'))
                    and not _contains_credential(candidate,secret)):
                identity=candidate;break
        error=data.get('error');code=error.get('code') if isinstance(error,dict) else None
        if code not in ('rate_limit_exceeded','invalid_api_key','service_unavailable','context_length_exceeded','json_validate_failed'):
            code=None
        usage=data.get('usage')
        safe={k:v for k,v in usage.items() if k in ('prompt_tokens','completion_tokens','total_tokens')
            and type(v) is int and 0<=v<=10**12} if isinstance(usage,dict) else {}
        extra=usage.get('completion_tokens_details') if isinstance(usage,dict) else None
        reasoning=extra.get('reasoning_tokens') if isinstance(extra,dict) else None
        if type(reasoning) is int and 0<=reasoning<=10**12:
            safe['completion_tokens_details']=dict(reasoning_tokens=reasoning)
        return proposal_bytes(dict(http_status=status,provider_request_id=identity,usage=safe,
            provider_error_code=code,envelope_digest=proposal_digest(raw) if complete and include_envelope_digest else None,
            envelope_bytes=len(raw),envelope_complete=complete))

    def _exchange(self,policy,wire,transport,*,connect_seconds,read_seconds,overall_seconds,
                  envelope_limit,cancelled,late_receipt,access,provenance,task_profile=None):
        if access is None and type(transport) is not httpx.MockTransport:
            raise GenerationError('LIVE_OPERATION_NOT_AUTHORIZED')
        policy=self._validate_exchange(policy,wire,access,task_profile,envelope_limit)
        overall=policy.deadline_seconds if overall_seconds is None else overall_seconds
        if (not 0<overall<=policy.deadline_seconds or not 0<connect_seconds<=60
                or not 0<read_seconds<=60 or envelope_limit not in (65536,262144)):
            raise GenerationError('INVALID_TRANSPORT_DEADLINE')
        if type(wire) is not bytes or len(wire)>policy.max_input_bytes:
            raise GenerationError('PROVIDER_INPUT_LIMIT')
        started=time.monotonic();deadline=started+overall
        result=queue.Queue(maxsize=1);stopped=threading.Event();finished=threading.Event()
        channel_lock=threading.Lock()
        reason=['PROVIDER_TIMEOUT_UNKNOWN'];loop_ref=[]
        def elapsed():return int((time.monotonic()-started)*1000)
        def interrupt(code):
            with channel_lock:reason[0]=code;stopped.set()
            if loop_ref:
                loop,task=loop_ref[0]
                try:loop.call_soon_threadsafe(task.cancel)
                except RuntimeError:pass  # Already closed; no extra effect is issued.
        def observe_cancel():
            # Own daemon thread: no SQLite/file operation runs on the HTTP event
            # loop or the caller's deadline/reporting thread. Never join this poller.
            while not stopped.is_set() and not finished.is_set():
                try:
                    if cancelled():interrupt('MODEL_CANCEL_REQUESTED');return
                except Exception:
                    interrupt('MODEL_AUTHORITY_OBSERVATION_UNKNOWN');return
                stopped.wait(.02)
        async def once(secret,active):
            loop_ref.append((asyncio.get_running_loop(),asyncio.current_task()))
            if stopped.is_set() or time.monotonic()>=deadline:
                raise asyncio.CancelledError()
            headers={'Content-Type':'application/json','Accept-Encoding':'identity'}
            headers.update(self._auth_headers(secret))
            remaining=max(.001,deadline-time.monotonic())
            timeout=httpx.Timeout(min(read_seconds,remaining),connect=min(connect_seconds,remaining),
                write=min(connect_seconds,remaining),pool=min(connect_seconds,remaining))
            async with httpx.AsyncClient(transport=active,verify=True,trust_env=False,
                    follow_redirects=False,timeout=timeout) as client:
                if stopped.is_set() or time.monotonic()>=deadline:
                    raise asyncio.CancelledError()
                async with client.stream('POST',self._endpoint(policy),content=wire,headers=headers) as response:
                    status=response.status_code;identity=response.headers.get('x-request-id')
                    if _contains_credential(identity or '',secret):
                        return proposal_bytes(dict(http_status=status,response_bytes=0,category='credential_echo_denied')),'PROVIDER_CREDENTIAL_ECHO_DENIED',0
                    if 300<=status<400:return None,'PROVIDER_REDIRECT_DENIED',0
                    if response.headers.get('content-encoding','identity')!='identity':
                        return None,'PROVIDER_ENCODING_DENIED',0
                    raw=bytearray();complete=True;observed=0
                    iterator=response.aiter_bytes(4096) if response.is_stream_consumed else response.aiter_raw(4096)
                    async for chunk in iterator:
                        observed+=len(chunk)
                        if len(raw)+len(chunk)>envelope_limit:complete=False;break
                        raw.extend(chunk)
                    # Never hash contaminated bytes, even for an error envelope.
                    if _contains_credential(bytes(raw),secret):
                        evidence=decode_provider_json(self._error_evidence(bytes(raw),status,identity,
                            complete=complete,secret=secret,include_envelope_digest=False))
                        evidence.update(response_bytes=observed,category='credential_echo_denied')
                        return proposal_bytes(evidence),'PROVIDER_CREDENTIAL_ECHO_DENIED',observed
                    data=None
                    if complete:
                        try:data=decode_provider_json(bytes(raw),envelope_limit)
                        except GenerationError:pass
                    is_error=isinstance(data,dict) and 'error' in data
                    if status!=200 or is_error:
                        body=self._error_evidence(bytes(raw),status,identity,complete=complete)
                        code={401:'PROVIDER_AUTH_REJECTED',403:'PROVIDER_AUTH_REJECTED',429:'PROVIDER_RATE_LIMITED'}.get(status,'PROVIDER_HTTP_REJECTED')
                        if status==200:
                            error=data.get('error');kind=error.get('code') if isinstance(error,dict) else None
                            if not isinstance(kind,str):kind=None
                            code={'invalid_api_key':'PROVIDER_AUTH_REJECTED','rate_limit_exceeded':'PROVIDER_RATE_LIMITED'}.get(kind,'PROVIDER_HTTP_REJECTED')
                        return body,code if complete else 'PROVIDER_OUTPUT_LIMIT',observed
                    return (bytes(raw),'HTTP_RESPONSE_RECEIVED',observed) if complete else (None,'PROVIDER_OUTPUT_LIMIT',observed)
        def publish_late(observation):
            def record():
                try:late_receipt(observation)
                except Exception:
                    # Explicit safe operational diagnostic; never exception text,
                    # raw body, credential or a digest of contaminated content.
                    import logging
                    logging.getLogger(__name__).error('MODEL_LATE_RECEIPT_UNAVAILABLE')
            if late_receipt is not None:
                threading.Thread(target=record,daemon=True,name='ats-model-late-receipt').start()
        def worker():
            try:
                if cancelled is not None and cancelled():
                    raise GenerationError('MODEL_CANCEL_REQUESTED')
                if stopped.is_set() or time.monotonic()>=deadline:
                    raise GenerationError('PROVIDER_TIMEOUT_UNKNOWN')
                # HTTPcore DEBUG can log raw response headers before our filter;
                # HTTPX INFO includes provider-controlled reason text. Refuse the
                # attempt before credential lookup rather than muting host logs.
                import logging
                client_loggers=('httpcore',)+tuple(name for name in logging.Logger.manager.loggerDict
                    if name.startswith('httpcore.'))
                if access is not None and (logging.getLogger('httpx').isEnabledFor(logging.INFO)
                        or any(logging.getLogger(name).isEnabledFor(logging.DEBUG) for name in client_loggers)):
                    raise GenerationError('PROVIDER_CLIENT_LOGGING_UNSAFE')
                if access is not None:self._check_tls_environment()
                active=self._native_transport() if transport is None else transport
                secret=self._secret(access) if access is not None else None
                from langsmith.run_helpers import tracing_context
                with tracing_context(enabled=False,parent=False):
                    body,code,size=asyncio.run(once(secret,active))
            except (asyncio.CancelledError,TimeoutError,httpx.TimeoutException):
                body,code,size=None,'PROVIDER_TIMEOUT_UNKNOWN',0
            except httpx.HTTPError:
                body,code,size=None,'PROVIDER_TRANSPORT_UNKNOWN',0
            except GenerationError as error:
                allowed={'MODEL_CANCEL_REQUESTED','MODEL_AUTHORITY_EXPIRED','PROVIDER_TIMEOUT_UNKNOWN',
                    'CREDENTIAL_RESOLUTION_NOT_AUTHORIZED','CREDENTIAL_UNAVAILABLE_OR_INVALID',
                    'PROVIDER_CLIENT_LOGGING_UNSAFE','PROVIDER_TLS_INITIALIZATION_UNSAFE'}
                body,code,size=None,error.code if error.code in allowed else 'PROVIDER_LOCAL_FAILURE_UNKNOWN',0
            except Exception:
                body,code,size=None,'PROVIDER_LOCAL_FAILURE_UNKNOWN',0
            observation=HTTPObservation(body,code,elapsed(),provenance,size)
            with channel_lock:
                late=stopped.is_set() or time.monotonic()>deadline
                if not late:result.put_nowait(observation)
            if late:
                # A cancelled wait with no new evidence needs no duplicate receipt.
                if observation.body is not None:publish_late(observation)
            finished.set()
        if cancelled is not None:
            threading.Thread(target=observe_cancel,daemon=True,name='ats-model-cancel').start()
        threading.Thread(target=worker,daemon=True,name='ats-model-http').start()
        while not stopped.is_set():
            remaining=deadline-time.monotonic()
            if remaining<=0:break
            try:
                observation=result.get(timeout=min(.02,remaining))
                if time.monotonic()<=deadline and not stopped.is_set():
                    finished.set();return observation
                publish_late(observation)
                break
            except queue.Empty:pass
        interrupt(reason[0])
        # Reporting never waits indefinitely for cancellation-resistant cleanup,
        # an executor, a SQLite lock or OS I/O. A surviving worker can only publish
        # sanitized late evidence; ledger fencing prohibits selection/re-dispatch.
        finished.wait(.1)
        with channel_lock:
            try:pending_result=result.get_nowait()
            except queue.Empty:pending_result=None
        if pending_result is not None and pending_result.body is not None:publish_late(pending_result)
        return HTTPObservation(None,reason[0],elapsed(),provenance,0)

    def _validate_exchange(self,policy,wire,access,task_profile,envelope_limit):
        policy=ProposalProviderPolicyV1.model_validate(policy)
        request=decode_provider_json(wire,policy.max_input_bytes)
        if (not isinstance(request,dict) or request.get('model')!=policy.model_id
                or request.get('stream') is not False or request.get('n')!=1
                or request.get('max_completion_tokens')!=policy.max_output_tokens
                or request.get('tools') or request.get('functions')):
            raise GenerationError('PROVIDER_REQUEST_MISMATCH')
        output_limit=3500 if task_profile=='grounded_scenarios_v1' else 2048
        if access is not None and (policy.model_id!='openai/gpt-oss-20b' or policy.max_input_tokens>4096
                or policy.max_output_tokens>output_limit or policy.max_total_tokens>4096+output_limit
                or policy.max_input_bytes>16384 or policy.max_output_bytes>32768
                or policy.max_cost_microusd>10000 or policy.deadline_seconds>30 or envelope_limit!=65536
                or request.get('reasoning_effort')!='low' or request.get('include_reasoning') is not False
                or request.get('response_format')!={'type':'json_object'}
                or set(request)!={'model','messages','response_format','max_completion_tokens','temperature',
                    'n','stream','reasoning_effort','include_reasoning'}):
            raise GenerationError('MODEL_DEPLOYMENT_POLICY_MISMATCH')
        return policy
