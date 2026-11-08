"""Read the pre-patch behavior against disposable stores and fake HTTP only."""
import json
from pathlib import Path
import sqlite3
import sys
import subprocess
import tempfile
from contextlib import closing
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
if len(sys.argv)>2 and sys.argv[1]=='--historical-root':
    sys.path.insert(0,sys.argv[2])
import httpx
from test_model_effects import ModelEffectsTests
from app.core.generation_proposal import proposal_bytes
from app.core.groq_proposal_transport import HTTPObservation, GroqOneShotTransport
from app.generation_contracts import GenerationError


def probe():
    results = {}
    for name in ('audit', 'registration', 'usage', 'late', 'elapsed', 'http_error'):
        case = ModelEffectsTests()
        case.setUp()
        try:
            case.create()
            service, rid, context = case.service, case.request_id, case.context
            if name == 'audit':
                service.reserve(rid, str(uuid4()), context)
                with closing(sqlite3.connect(service.path)) as con:
                    count = con.execute('SELECT count(*) FROM events').fetchone()[0]
                    template = json.loads(con.execute('SELECT content FROM events LIMIT 1').fetchone()[0])
                    for sequence in range(count+1, 4096):
                        template.update(sequence=sequence, command_id=str(uuid4()))
                        con.execute('INSERT INTO events VALUES(?,?)', (sequence, proposal_bytes(template)))
                    con.commit()
                try:
                    service.launch(rid, str(uuid4()), context)
                    service.stop(rid, str(uuid4()), context)
                    results[name] = 'cancel_succeeded'
                except GenerationError as error:
                    results[name] = error.code
            elif name == 'registration':
                case.simulate()
                with case.flow.session() as (graph, _):
                    cursor = case.flow._cursor(graph)
                parent = service._parent
                def revoke(request):
                    service.stop(rid, str(uuid4()), context, revoke=True)
                    return parent(request)
                service._parent = revoke
                selected = service.register(cursor, rid)
                results[name] = dict(revoked=service.inspect(rid)['revoked'],
                    selected=selected.plan_input_digest is not None)
            elif name == 'usage':
                service.reserve(rid, str(uuid4()), context)
                launched, _ = service.launch(rid, str(uuid4()), context)
                service._receipt(rid, launched['owner_epoch'], HTTPObservation(
                    Path(case.response).read_bytes(), 'HTTP_RESPONSE_RECEIVED', 1), context)
                case.revoke_baseline()
                service._finish(rid, context)
                results[name] = service.inspect(rid)['state']['usage']['input_tokens']
            elif name == 'late':
                service.reserve(rid, str(uuid4()), context)
                launched, _ = service.launch(rid, str(uuid4()), context)
                service.recover(rid, str(uuid4()), context)
                try:
                    service._receipt(rid, launched['owner_epoch'], HTTPObservation(
                        Path(case.response).read_bytes(), 'HTTP_RESPONSE_RECEIVED', 1), context)
                except GenerationError as error:
                    with closing(sqlite3.connect(service.path)) as con:
                        results[name] = dict(code=error.code, receipts=con.execute(
                            'SELECT count(*) FROM receipts').fetchone()[0])
            elif name == 'elapsed':
                service.reserve(rid, str(uuid4()), context)
                launched, _ = service.launch(rid, str(uuid4()), context)
                service._receipt(rid, launched['owner_epoch'], HTTPObservation(
                    Path(case.response).read_bytes(), 'HTTP_RESPONSE_RECEIVED', 60001), context)
                service._finish(rid, context)
                results[name] = service.inspect(rid)['state']['consumed']['runtime_ms']
            else:
                request = service.inspect(rid)['request']
                observation = GroqOneShotTransport().simulate(request['policy'],
                    service.workspace.get(request['wire_digest']), httpx.MockTransport(lambda _: httpx.Response(
                        429, json={'id':'chatcmpl-probe','error':{'code':'rate_limit_exceeded'}})))
                results[name] = dict(code=observation.code, evidence=observation.body is not None)
        finally:
            case.doCleanups()
    return results


if __name__ == '__main__':
    if len(sys.argv)>2 and sys.argv[1]=='--historical-root':
        print(json.dumps(probe(),sort_keys=True))
    else:
        root=Path(__file__).resolve().parents[1]
        base='008c5a71f51b0639a3b0b3178bd5d16cd09de52d'
        with tempfile.TemporaryDirectory(prefix='ats_c36_defect_probe_') as directory:
            old=Path(directory)
            (old/'app/core').mkdir(parents=True)
            for namespace in ('app','app/core'):
                (old/namespace/'__init__.py').write_text('__path__.append('+repr(str(root/namespace))+')\n',encoding='utf-8')
            for name in ('app/core/model_effects.py','app/core/groq_proposal_transport.py',
                         'app/model_effect_contracts.py','app/core/product_workflow.py'):
                (old/name).write_bytes(subprocess.check_output(['git','show',base+':'+name],cwd=root,timeout=15))
            result=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--historical-root',str(old)],
                cwd=root,capture_output=True,text=True,timeout=60)
            assert result.returncode==0,result.stderr
            print(result.stdout.strip())
