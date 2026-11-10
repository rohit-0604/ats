"""Fixture issuer only. No inference, credential lookup or operator workspace."""
from pathlib import Path
import json,sys
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.product_workspace import ProductWorkspace
from app.core.model_effects import OperationalModelEffects
from app.generation_contracts import GenerationError
from native_model_support import review_evidence
from model_effect_boundary_support import budget

workspace=ProductWorkspace(sys.argv[1]);rid=sys.argv[2]
value=dict(budget(),accounting_domain='native_task_once',task_request_id=rid);value['caps']['output_tokens']=3500
service=OperationalModelEffects(workspace)
sys.stdin.buffer.readline()
try:
    service.authorize_fixture_task(rid,str(uuid4()),value,review_evidence(),str(uuid4()),service.operator_context())
    result='OK'
except GenerationError as error:result=error.code
print(json.dumps({'code':result}))
