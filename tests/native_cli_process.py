"""Operator demo launcher: deny real key lookup and socket connects in every child."""
import asyncio
import os
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
if sys.argv[1:2]==['--overlay']:
    sys.path.insert(0,sys.argv[2]);sys.argv[1:3]=[]
original_get=os.environ.get
def guarded_get(name,default=None):
    if name=='ATS_GROQ_FIRST_CALL_KEY':raise AssertionError('REAL_CREDENTIAL_LOOKUP_DENIED')
    return original_get(name,default)

with asyncio.Runner() as runner:
    runner.get_loop()  # Windows asyncio's internal socketpair, before denial.
    def deny(event,args):
        if event=='socket.connect':raise AssertionError('EXTERNAL_CONNECT_DENIED')
    sys.addaudithook(deny)
    with patch.object(os.environ,'get',side_effect=guarded_get),patch.object(asyncio,'run',side_effect=runner.run):
        sys.argv=['app.product_cli',*sys.argv[1:]]
        runpy.run_module('app.product_cli',run_name='__main__')
