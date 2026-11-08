"""Explicit synthetic V2 deployment/profile, never provider account credentials."""
from test_model_effects import expiry
from provider_proposal_support import policy as old_policy
from app.lifecycle_contracts import UsageV1


def deployment():
    return dict(schema_version=2, deployment_id='33333333-3333-4333-8333-333333333333',
        environment_id='local-first-call', provider_id='groq', model_id='openai/gpt-oss-20b',
        endpoint='https://api.groq.com/openai/v1/chat/completions',
        secret_ref='11111111-1111-4111-8111-111111111111',
        qualification='offline_http_only', token_qualification='unqualified')


def policy():
    return dict(old_policy(), model_id=deployment()['model_id'], environment_id='local-first-call',
        deployment_id=deployment()['deployment_id'], input_microusd_per_million=75000,
        output_microusd_per_million=300000, max_input_tokens=4096, max_output_tokens=2048,
        max_total_tokens=6144, max_cost_microusd=10000, deadline_seconds=30,
        max_input_bytes=16384, max_output_bytes=32768)


def budget():
    return dict(schema_version=2, expires_at=expiry(), caps=UsageV1(model_calls=1,
        input_tokens=4096, output_tokens=2048, runtime_ms=30000, cost_microunits=10000).model_dump())
