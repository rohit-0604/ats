"""Independent M4 wire and budget vectors, before implementation."""
import hashlib
import json
import unittest
from app.lifecycle_contracts import (
    LifecycleError, UsageV1, BudgetPolicyV1, EnvironmentPolicyV1, CheckpointEnvelopeV1,
    canonical_lifecycle_bytes, decode_command_json, digest, MAX_COMMAND,
)
from app.core.lifecycle_policy import available, reserve_vector, allowed_actions, validate_transition


class LifecycleContractTests(unittest.TestCase):
    def error(self,code,fn,*args,**kwargs):
        with self.assertRaises(LifecycleError) as caught:fn(*args,**kwargs)
        self.assertEqual(code,caught.exception.code)
    def test_m4_ac_01_strict_wire_and_independent_vector(self):
        values={k:0 for k in UsageV1.model_fields}; values['model_calls']=1
        expected=json.dumps(values,sort_keys=True,separators=(',',':')).encode()
        model=UsageV1(**values)
        self.assertEqual(expected,canonical_lifecycle_bytes(model))
        self.assertEqual('sha256:'+hashlib.sha256(expected).hexdigest(),digest(expected))
        for value in (True,1.0,-1,2**53):
            self.error('INVALID_INPUT',model.model_copy,update={'model_calls':value})
        self.error('UNKNOWN_FIELD',UsageV1.model_validate,dict(values,extra=0))
        self.error('INVALID_INPUT',decode_command_json,b'{"x":0,"x":1}')
    def test_m4_ac_16_vector_bounds_are_atomic(self):
        caps=UsageV1(model_calls=2,tool_calls=1)
        held=UsageV1(model_calls=1)
        self.assertEqual(UsageV1(model_calls=1,tool_calls=1),available(caps,UsageV1(),held))
        self.assertEqual(UsageV1(model_calls=2,tool_calls=1),reserve_vector(caps,UsageV1(),held,UsageV1(model_calls=1,tool_calls=1)))
        self.error('BUDGET_EXHAUSTED',reserve_vector,caps,UsageV1(),held,UsageV1(model_calls=2))
        self.assertEqual(1,held.model_calls)
    def test_m4_ac_34_early_input_bounds(self):
        self.error('LIMIT_EXCEEDED',decode_command_json,b' '* (MAX_COMMAND+1))
        self.error('LIMIT_EXCEEDED',decode_command_json,b'['*18+b'0'+b']'*18)
        self.error('INVALID_INPUT',decode_command_json,b'{"x":NaN}')
    def test_m4_ac_07_fixed_stop_and_forbidden_edges(self):
        self.assertEqual(('extract',),allowed_actions('requirements_review','ready',False,False,False))
        self.assertEqual((),allowed_actions('requirements_review','completed',False,False,False))
        self.error('INVALID_TRANSITION',validate_transition,'completed','running')
        self.error('INVALID_TRANSITION',validate_transition,'ready','completed')
        validate_transition('ready','running')


if __name__=='__main__':unittest.main()
