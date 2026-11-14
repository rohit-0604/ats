"""Read-only allowlisted discovery. No generation, SDK retries, billing writes or keys in URLs."""
import asyncio,json,logging,time
import httpx
from app.core.groq_proposal_transport import GroqOneShotTransport,_contains_credential
from app.core.generation_proposal import proposal_digest
from app.generation_contracts import GenerationError
from app.core.provider_credentials import RuntimeCredentials

URLS={'gemini':'https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000',
    'groq':'https://api.groq.com/openai/v1/models','openrouter':'https://openrouter.ai/api/v1/models',
    'openrouter-account':'https://openrouter.ai/api/v1/key',
    'openrouter-providers':'https://openrouter.ai/api/v1/providers',
    'nvidia':'https://integrate.api.nvidia.com/v1/models'}

def public_request(kind,*,provider=None,source=None,payload=None,url=None):
    endpoint=URLS.get(kind)
    if kind=='openrouter-endpoints' and url and __import__('re').fullmatch(r'https://openrouter.ai/api/v1/models/[A-Za-z0-9._-]+/[A-Za-z0-9._:-]+/endpoints',url):endpoint=url
    if kind=='gemini-count' and url and __import__('re').fullmatch(r'https://generativelanguage.googleapis.com/v1beta/models/[A-Za-z0-9._-]+:countTokens',url):endpoint=url
    if endpoint is None:raise GenerationError('DISCOVERY_ENDPOINT_DENIED')
    expected={'gemini':'gemini','groq':'groq','openrouter':'openrouter','openrouter-account':'openrouter',
        'openrouter-providers':'openrouter','openrouter-endpoints':'openrouter','nvidia':'nvidia','gemini-count':'gemini'}[kind]
    if provider not in (None,expected) or payload is not None and kind!='gemini-count':raise GenerationError('DISCOVERY_ARGUMENTS_DENIED')
    if kind=='gemini-count' and (provider!='gemini' or type(payload) is not dict):raise GenerationError('DISCOVERY_ARGUMENTS_DENIED')
    client_loggers=('httpcore',)+tuple(name for name in logging.Logger.manager.loggerDict if name.startswith('httpcore.'))
    if logging.getLogger('httpx').isEnabledFor(logging.INFO) or any(logging.getLogger(name).isEnabledFor(logging.DEBUG) for name in client_loggers):raise GenerationError('PROVIDER_CLIENT_LOGGING_UNSAFE')
    GroqOneShotTransport._check_tls_environment()
    secret=RuntimeCredentials().resolve(provider,source) if provider else None
    headers={'Accept-Encoding':'identity'}
    if secret:headers.update({'x-goog-api-key':secret} if provider=='gemini' else {'Authorization':'Bearer '+secret})
    async def once():
        async with httpx.AsyncClient(transport=GroqOneShotTransport._native_transport(),trust_env=False,follow_redirects=False,timeout=15) as client:
            async with client.stream('POST' if payload else 'GET',endpoint,headers=headers,json=payload) as response:
                raw=bytearray()
                async for chunk in response.aiter_raw():
                    if len(raw)+len(chunk)>2*1024*1024:raise GenerationError('DISCOVERY_SIZE_DENIED')
                    raw.extend(chunk)
                raw=bytes(raw)
                if _contains_credential(raw,secret):raise GenerationError('PROVIDER_CREDENTIAL_ECHO_DENIED')
                if response.status_code!=200:return dict(http_status=response.status_code,error='READ_ONLY_DISCOVERY_REJECTED',body_digest=proposal_digest(raw))
                return dict(http_status=200,data=json.loads(raw),body_digest=proposal_digest(raw))
    try:return asyncio.run(asyncio.wait_for(once(),20))
    except (httpx.HTTPError,TimeoutError,ValueError):raise GenerationError('DISCOVERY_UNAVAILABLE') from None
