"""Qualification subprocess. Private fake sessions only arrive on stdin."""
import json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.baseline_contracts import canonical_bytes
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.product_contracts import ProductError
from app.core import scoped_discovery

def main():
 try:
  workspace=ProductWorkspace(sys.argv[1]);review_id=sys.argv[2]
  private=json.loads(sys.stdin.buffer.read())
  if sys.argv[3:] == ['crash-before-child']:
   scoped_discovery.subprocess.run=lambda *args,**kwargs:os._exit(31)
  elif sys.argv[3:] == ['crash-after-http']:
   original=scoped_discovery.write_export
   def publish(path,raw):
    if path.name.startswith('discovery-result-'):os._exit(32)
    return original(path,raw)
   scoped_discovery.write_export=publish
  result=ProductWorkflow(workspace).discover_fixture(review_id,lambda ref:private[ref])
  sys.stdout.buffer.write(canonical_bytes(result));return 0
 except Exception:
  return 2
if __name__=='__main__':sys.exit(main())
