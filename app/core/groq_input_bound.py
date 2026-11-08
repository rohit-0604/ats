"""Pinned local data-only tokenization; never downloads assets or executes templates."""
import json
from pydantic import Field, StrictInt
from typing import Annotated, Literal
from app.baseline_contracts import Digest, M0Error
from app.core.baseline_files import read_bounded
from app.core.generation_proposal import decode_provider_json, proposal_digest
from app.generation_contracts import GenerationError
from app.model_effect_contracts import OperationalRecord, ModelTokenizerPinsV2, ModelInputBoundV2


class GroqFramingBoundV2(OperationalRecord):
    schema_version: Literal[2]
    model_id: Literal['openai/gpt-oss-20b']
    provenance: Literal['reviewed_local_assets', 'synthetic_fixture']
    per_message_tokens: Annotated[StrictInt, Field(ge=1, le=512)]
    fixed_tokens: Annotated[StrictInt, Field(ge=1, le=1024)]
    evidence_digest: Digest


class PinnedGroqInputBound:
    """The operator's reviewed pins must establish Groq/model/framing compatibility.

    A claimed count is never accepted. The count is recomputed from exact wire bytes
    with truncation/padding disabled. Fixture assets cannot qualify a live authority.
    Files have fixed names under the identified workspace; no arbitrary resolver path.
    """
    def __init__(self, workspace, pins):
        self.workspace = workspace
        self.pins = ModelTokenizerPinsV2.model_validate(pins)

    def bound(self, wire):
        try:
            raw = read_bounded(self.workspace.path('groq-tokenizer.json'), 32*1024*1024)
            framing_raw = read_bounded(self.workspace.path('groq-framing.json'), 16384)
        except (OSError, ValueError, M0Error):
            raise GenerationError('TOKEN_ASSETS_UNAVAILABLE') from None
        if (proposal_digest(raw) != self.pins.tokenizer_digest
                or proposal_digest(framing_raw) != self.pins.framing_digest):
            raise GenerationError('TOKEN_ASSET_IDENTITY_MISMATCH')
        framing = GroqFramingBoundV2.model_validate(decode_provider_json(framing_raw,16384))
        if framing.provenance != self.pins.provenance:
            raise GenerationError('TOKEN_QUALIFICATION_MISMATCH')
        request = decode_provider_json(wire,16384)
        if (request.get('model') != self.pins.model_id or not isinstance(request.get('messages'),list)
                or len(request['messages']) != 2
                or any(not isinstance(m,dict) for m in request['messages'])
                or [m.get('role') for m in request['messages']] != ['system','user']
                or any(set(m) != {'role','content'} or type(m['content']) is not str for m in request['messages'])):
            raise GenerationError('TOKEN_INPUT_UNSUPPORTED')
        try:
            # tokenizers reads JSON data only; no HF hub, auth cache, AutoTokenizer,
            # remote code, chat-template evaluation, network, or dependency install.
            from tokenizers import Tokenizer
            model = json.loads(raw)
            if model.get('model',{}).get('type') != 'BPE':
                raise ValueError()
            tokenizer = Tokenizer.from_str(raw.decode('utf-8'))
            tokenizer.no_truncation(); tokenizer.no_padding()
            encodings=[tokenizer.encode(m['content'],add_special_tokens=False).ids for m in request['messages']]
            if any(tokenizer.decode(ids,skip_special_tokens=False)!=m['content'] for ids,m in zip(encodings,request['messages'])):
                raise ValueError()
            count = sum(map(len,encodings)) + framing.fixed_tokens + 2*framing.per_message_tokens
        except Exception:
            raise GenerationError('TOKEN_QUALIFICATION_UNAVAILABLE') from None
        if not 1 <= count <= 4096:
            raise GenerationError('PROVIDER_INPUT_TOKEN_LIMIT')
        return ModelInputBoundV2(schema_version=2, wire_digest=proposal_digest(wire), pins=self.pins,
            input_tokens_upper=count, framing_evidence_digest=framing.evidence_digest)
