"""Pinned synthetic BPE assets and synthetic review evidence; never live qualification."""
from tokenizers import Tokenizer, models, pre_tokenizers, decoders, trainers
from app.core.generation_proposal import proposal_bytes,proposal_digest
from model_effect_boundary_support import budget


def native_budget():
    return dict(budget(),accounting_domain='native_once')


def review_evidence():
    return dict(schema_version=2,**{name:proposal_digest(('SYNTHETIC C38 '+name).encode()) for name in (
        'independent_review_digest','operator_approval_digest','account_evidence_digest','data_handling_digest')})


def make_assets(workspace,wire):
    import json
    content=[m['content'] for m in json.loads(wire)['messages']]
    tokenizer=Tokenizer(models.BPE(unk_token='[UNK]'))
    tokenizer.pre_tokenizer=pre_tokenizers.ByteLevel(add_prefix_space=False)
    tokenizer.decoder=decoders.ByteLevel()
    tokenizer.train_from_iterator(content,trainers.BpeTrainer(vocab_size=1024,
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),special_tokens=['[UNK]'],show_progress=False))
    raw=tokenizer.to_str().encode()
    frame=proposal_bytes(dict(schema_version=2,model_id='openai/gpt-oss-20b',provenance='synthetic_fixture',
        per_message_tokens=8,fixed_tokens=32,evidence_digest=proposal_digest(b'SYNTHETIC framing; no Groq qualification')))
    workspace.path('groq-tokenizer.json').write_bytes(raw)
    workspace.path('groq-framing.json').write_bytes(frame)
    return dict(schema_version=2,model_id='openai/gpt-oss-20b',provenance='synthetic_fixture',revision='a'*40,
        tokenizer_digest=proposal_digest(raw),framing_digest=proposal_digest(frame))
