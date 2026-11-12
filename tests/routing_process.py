"""Authored qualification helper: actual process/SQLite race, fake HTTP only."""
import json,os,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import httpx
from app.core.product_workspace import ProductWorkspace
from app.core.model_routing import RoutedModelEffects
from app.core.routing_fixtures import fixtures
from app.product_contracts import ProductError

workspace,route_id,script,name=sys.argv[1:]
w=ProductWorkspace(workspace);root=w.root.parent
try:
    transports,availability=fixtures(Path(script).read_bytes())
    for key,original in list(transports.items()):
        def handle(request,key=key,original=original):
            with (root/'routing-calls.txt').open('a',encoding='ascii') as witness:witness.write(key+'\n')
            time.sleep(.1)
            return original.handle_request(request)
        transports[key]=httpx.MockTransport(handle)
    (root/('ready-'+name)).write_text('ready')
    deadline=time.monotonic()+20
    while not (root/'go').exists():
        if time.monotonic()>deadline:raise RuntimeError('barrier timeout')
        time.sleep(.02)
    service=RoutedModelEffects(w);result=service.run_route(route_id,transports,availability,service.operator_context())
    print(json.dumps({'outcome':result['result']['outcome']}))
except ProductError as error:
    print(json.dumps({'code':error.code}));raise SystemExit(2)
