"""Constrained reference encoding and one exact free backend; no real inference."""
import copy,json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from vikunja_support import fixture,ROOT
from test_native_routing import profile
from native_model_support import make_assets
from app.core.dependency_planning import messages,candidate,CONSTRAINED_PROFILE
from app.core.native_providers import make_wire,wire_messages,token_bound,parse_response
from app.native_routing_contracts import NativeDeployment
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.generation_contracts import GenerationError


class NativeReferenceContract(unittest.TestCase):
    def setUp(self):self.base,self.binding,self.intent=fixture()

    def test_constrained_schema_has_exact_enums_and_does_not_choose_business_actions(self):
        self.binding['profile']=CONSTRAINED_PROFILE;p=NativeDeployment.model_validate(profile())
        wire=make_wire(p,messages(self.binding,self.base,p.model_id,2048));body=json.loads(wire)
        fmt=body['response_format'];self.assertEqual('json_schema',fmt['type']);self.assertTrue(fmt['json_schema']['strict'])
        row=fmt['json_schema']['schema']['properties']['scenarios']['items'];action=row['properties']['actions']['items']
        self.assertIn('read_created_task_observation',action['properties']['oracle']['enum']);self.assertNotIn('read_created_task',action['properties']['oracle']['enum'])
        self.assertEqual('array',row['properties']['actions']['type']);self.assertNotIn('default',row['properties']['actions'])
        self.assertFalse(row['additionalProperties']);self.assertEqual(set(row['properties']),set(row['required']))
        self.assertEqual(body['messages'],wire_messages(p,wire))

    def test_schema_tokens_are_reserved_and_old_json_object_bytes_remain_exact(self):
        p=profile();old_messages=messages(self.binding,self.base,p['model_id'],2048)
        old_wire=make_wire(NativeDeployment.model_validate(p),old_messages);self.assertEqual('json_object',json.loads(old_wire)['response_format']['type'])
        self.binding['profile']=CONSTRAINED_PROFILE;new_messages=messages(self.binding,self.base,p['model_id'],2048)
        new_wire=make_wire(NativeDeployment.model_validate(p),new_messages)
        with tempfile.TemporaryDirectory() as folder:
            w=SimpleNamespace(path=lambda name:Path(folder)/name)
            pins=make_assets(w,make_wire(NativeDeployment.model_validate(p),[old_messages[0],dict(role='user',content=old_messages[1]['content']+new_messages[1]['content'])]))
            p.update(tokenizer_digest=pins['tokenizer_digest'],framing_digest=pins['framing_digest']);p=NativeDeployment.model_validate(p)
            a=token_bound(w,p,old_wire);b=token_bound(w,p,new_wire)
            self.assertNotIn('schema_tokens',a);self.assertGreater(b['schema_tokens'],0)
            self.assertEqual(b['content_tokens']+b['schema_tokens']+b['reserve'],b['input_tokens_upper'])
        # Historical exact approved wire stays identical, despite a new opt-in format.
        legacy_messages=[dict(role='system',content='Legacy system'),dict(role='user',content='Legacy user')]
        golden=b'{"include_reasoning":false,"max_completion_tokens":4096,"messages":[{"content":"Legacy system","role":"system"},{"content":"Legacy user","role":"user"}],"model":"openai/gpt-oss-20b","n":1,"reasoning_effort":"low","response_format":{"type":"json_object"},"stream":false,"temperature":0}'
        self.assertEqual(golden,make_wire(NativeDeployment.model_validate(profile()),legacy_messages))

    def test_consumer_still_rejects_mock_response_with_missing_oracle_or_observation(self):
        self.binding['profile']=CONSTRAINED_PROFILE
        bad=copy.deepcopy(self.intent);bad['scenarios'][2]['actions'][1]['oracle']='read_created_task'
        with self.assertRaises(GenerationError):candidate(bad,self.base,self.binding)
        bad=copy.deepcopy(self.intent);bad['scenarios'][3]['actions'].pop()
        with self.assertRaises(GenerationError):candidate(bad,self.base,self.binding)

    def test_flint_route_is_free_exact_private_no_fallback_and_provider_identity_checked(self):
        p=profile();p.update(provider_id='openrouter',model_id='recursive/flint-v1.0:free',token_counter='pinned_flint_json',billing='free_catalog_verified')
        p=NativeDeployment.model_validate(p);body=json.loads(make_wire(p,messages(self.binding,self.base,p.model_id,2048)))
        self.assertEqual(['recursive'],body['provider']['only']);self.assertEqual(['bf16'],body['provider']['quantizations'])
        self.assertEqual('deny',body['provider']['data_collection']);self.assertFalse(body['provider']['allow_fallbacks'])
        self.assertEqual(dict(prompt=0,completion=0),body['provider']['max_price'])
        response=dict(model=p.model_id,provider='Recursive',choices=[dict(finish_reason='stop',message=dict(content=json.dumps(self.intent)))])
        self.assertEqual(self.intent,parse_response(p,proposal_bytes(response))[0])
        response['provider']='foreign'
        with self.assertRaises(GenerationError):parse_response(p,proposal_bytes(response))
        self.binding['profile']=CONSTRAINED_PROFILE
        with self.assertRaises(GenerationError):make_wire(p,messages(self.binding,self.base,p.model_id,2048))


if __name__=='__main__':unittest.main()
