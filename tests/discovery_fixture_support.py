"""Controlled local application and real-store fixture; no real credentials/targets."""
from contextlib import contextmanager
import copy
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time
from uuid import uuid4

from app.baseline_contracts import canonical_bytes
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.core.scoped_discovery import packet_digest


class LocalApplication:
    def __init__(self):
        self.sessions = {'member_a':'sid='+uuid4().hex, 'member_b':'sid='+uuid4().hex}
        self.hits = []; self.mutations = 0; self.mode = 'plain'; self.identity_mode = 'valid'
        self.sentinel_hits = []
        self.on_page = None
        app = self
        class Sentinel(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self):
                app.sentinel_hits.append((self.command, self.path)); self.send_response(200); self.end_headers()
            def do_POST(self): self.do_GET()
        self.sentinel = ThreadingHTTPServer(('127.0.0.1', 0), Sentinel)
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_POST(self):
                app.hits.append((self.command,self.path,None)); app.mutations += 1
                self.send_response(200); self.end_headers()
            def do_GET(self):
                subject = next((a for a,c in app.sessions.items() if c == self.headers.get('Cookie')), None)
                app.hits.append((self.command,self.path,subject))
                if self.path == '/mutating-get': app.mutations += 1
                if not subject: return self.reply(401, 'application/json', {'error':'authentication required'})
                if self.path == '/identity':
                    mode = app.identity_mode
                    if mode == 'failed': return self.reply(401, 'application/json', {'error':'failed login'})
                    if mode == 'redirect': return self.redirect()
                    if mode == 'challenge': return self.reply(200, 'text/html', '<input type="password">')
                    return self.reply(200, 'application/json', {'subject': 'someone_else' if mode=='wrong-subject' else subject,
                        'role':'administrator' if mode=='wrong-role' else 'member'})
                if self.path == '/api/article':
                    return self.reply(200,'application/json',{'article':{'title':'Controlled fixture article','observer':subject}})
                if self.path == '/page':
                    if app.on_page:
                        callback=app.on_page;app.on_page=None;callback()
                    mode = app.mode
                    if mode == 'slow-headers':
                        try:
                            self.wfile.write(b'HTTP/1.1 200 OK\r\nX-Slow: '); self.wfile.flush()
                            for _ in range(100):self.wfile.write(b'x');self.wfile.flush();time.sleep(.2)
                        except (ConnectionError,OSError):pass
                        return
                    if mode == 'redirect': return self.redirect()
                    if mode == 'download': return self.reply(200,'text/html','file',{'Content-Disposition':'attachment; filename=fixture.html'})
                    if mode == 'header-echo': return self.reply(200,'text/html','ok',{'X-Echo':app.sessions[subject]})
                    if mode == 'slow':
                        self.send_response(200); self.send_header('Content-Type','text/html'); self.send_header('Content-Length','10000'); self.end_headers()
                        try:
                            for _ in range(10000): self.wfile.write(b'x'); self.wfile.flush(); time.sleep(.1)
                        except (ConnectionError,OSError): pass
                        return
                    extra = ''
                    target=f'http://127.0.0.1:{app.sentinel.server_port}/forbidden'
                    if mode == 'iframe': extra=f'<iframe src="{target}"></iframe>'
                    if mode == 'image': extra=f'<img src="{target}">'
                    if mode == 'resource-hint': extra=f'<link rel="dns-prefetch" href="{target}">'
                    if mode == 'refresh': extra=f'<meta http-equiv="refresh" content="0;url={target}">'
                    if mode == 'challenge': extra='<input type="password">'
                    if mode == 'duplicate-refresh': extra=f'<meta http-equiv="refresh" http-equiv="ignored" content="0;url={target}">'
                    if mode == 'echo': extra=app.sessions[subject]
                    if mode == 'script': extra=f'''<script>
                      document.body.insertAdjacentHTML('beforeend','<button id="script-ran">bad</button>');
                      fetch('{target}',{{method:'POST'}}); new WebSocket('ws://127.0.0.1:{app.sentinel.server_port}/ws');
                      navigator.serviceWorker.register('{target}');
                      new RTCPeerConnection({{iceServers:[{{urls:'stun:127.0.0.1:{app.sentinel.server_port}'}}]}});
                      window.open('{target}');
                      </script>'''
                    if mode == 'oversize': extra='x'*70000
                    return self.reply(200,'text/html',f'<html><body><h1>Fixture</h1><form method="post" action="{target}"><input name="quantity" type="number"></form>{extra}</body></html>')
                return self.reply(404,'application/json',{'error':'unknown'})
            def redirect(self):
                self.send_response(302); self.send_header('Location',f'http://127.0.0.1:{app.sentinel.server_port}/escape'); self.end_headers()
            def reply(self,status,kind,value,headers=None):
                raw=json.dumps(value).encode() if kind=='application/json' else value.encode()
                self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(raw)))
                for key,val in (headers or {}).items(): self.send_header(key,val)
                self.end_headers()
                try: self.wfile.write(raw)
                except (ConnectionError,OSError): pass
        self.server = ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.threads = []

    def __enter__(self):
        for server in (self.server,self.sentinel):
            thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start(); self.threads.append(thread)
        return self

    def __exit__(self,*args):
        for server in (self.server,self.sentinel): server.shutdown(); server.server_close()
        for thread in self.threads: thread.join(timeout=3)


class FixtureProject:
    def __init__(self, folder, application):
        self.root=Path(folder); self.app=application
        self.workspace=ProductWorkspace.initialize(self.root/'project','Controlled fixture operator',str(uuid4()))
        self.flow=ProductWorkflow(self.workspace); project=self.workspace.binding.project.project_id
        req=str(uuid4()); evidence=str(uuid4()); criteria=[str(uuid4()),str(uuid4())]
        source=canonical_bytes(dict(fixture='role-bound read-only local observations',expectation='No business mutation'))
        self.write('source.json',source,raw=True)
        draft=dict(schema_version=1,project_id=project,parent_digest=None,
            requirements=[dict(requirement_id=req,title='Controlled discovery fixture',description='Read actor-specific fixture without mutation',source_ids=[evidence],dependency_ids=[],legacy=None)],
            criteria=[dict(criterion_id=c,requirement_id=req,preconditions=['Dedicated synthetic member session'],action='Observe fixture',expected_outcome='Attributable read-only observation',origin='inferred',clarity='specified',unresolved_reason=None,automation_support='supported',support_reason=None,source_ids=[evidence]) for c in criteria],
            sources=[dict(evidence_id=evidence,kind='document',reference='Controlled local fixture',content_digest='sha256:'+hashlib.sha256(source).hexdigest(),excerpt='Fixture-only read and identity isolation; no human audit or RealWorld approval')])
        self.write('baseline.json',draft)
        imported=self.flow.import_requirements(str(self.root/'source.json'),str(self.root/'baseline.json'))
        self.flow.review('baseline',dict(schema_version=1,project_id=project,subject_digest=imported['baseline_digest'],decision='approve',request_id=str(uuid4()),reason='User-authorized controlled fixture review only; not RealWorld/human audit',expected_sequence=0))
        self.private={}; actors=[]; bindings=[]; journeys=[]; reads=[]; visits=[]
        for index,actor in enumerate(('member_a','member_b')):
            identity=str(uuid4()); session=str(uuid4()); key=actor.replace('_','-')
            actors.append(dict(actor_ref=actor,application_role='member',identity_ref=identity,session_ref=session))
            bindings.append(dict(actor_ref=actor,identity_ref=identity,session_ref=session,identity_rule_id=key+'-identity',subject_pointer='/subject',role_pointer='/role',expected_subject=actor))
            self.private[session]=dict(actor_ref=actor,identity_ref=identity,session_ref=session,header_name='Cookie',header_value=application.sessions[actor],expires_at=int(time.time())+120)
            steps=[]
            for suffix,path,action,kind in [('page','/page','navigate','document'),('article','/api/article','observe','api')]:
                step=key+'-'+suffix
                steps.append(dict(step_id=step,target_ref='app',path_template=path,method='GET',action=action,actor_ref=actor,phase='exploration'))
                reads.append(dict(rule_id=step,actor_ref=actor,target_ref='app',path=path,method='GET',action=action,phase='exploration',reviewed_semantics='nonmutating_read',classification=kind,step_id=step,projection=['/article/title','/article/observer'] if kind=='api' else []))
                visits.append(step)
            reads.append(dict(rule_id=key+'-identity',actor_ref=actor,target_ref='app',path='/identity',method='GET',action='observe',phase='exploration',reviewed_semantics='nonmutating_read',classification='identity',step_id=None,projection=[]))
            journeys.append(dict(journey_id=key,criterion_ids=[criteria[index]],predecessor_ids=['member-a'] if index else [],steps=steps))
        self.onboarding=dict(schema_version=1,project_id=project,baseline_digest=imported['baseline_digest'],application_ref='controlled-fixture',mode='black_box',environment_kind='local',environment_ref='loopback-fixture',build_digest=None,dataset_digest=None,reset_policy_digest=None,scope_status='proposed',targets=[dict(target_ref='app',origin=f'http://discovery.fixture.invalid:{application.server.server_port}')],actors=actors,journeys=journeys,selected_journey_ids=['member-b'],discovery_limits=dict(pages=4,depth=2,interactions=0,seconds=30),optional_context=[])
        self.scope=dict(schema_version=1,profile='fixture-loopback-static-v1',project_id=project,baseline_digest=imported['baseline_digest'],onboarding_digest='sha256:'+hashlib.sha256(canonical_bytes(self.onboarding)).hexdigest(),pins=[dict(target_ref='app',ipv4='127.0.0.1')],actors=bindings,reads=reads,visit_rule_ids=visits,max_requests=20,max_response_bytes=16384,max_total_bytes=65536,seconds=20)

    def write(self,name,value,raw=False):
        path=self.root/name; path.write_bytes(value if raw else canonical_bytes(value)); return str(path)

    def review(self):
        self.review_id=str(uuid4())
        digest=packet_digest(self.onboarding,self.scope)
        self.record=self.flow.review_fixture_discovery(self.write('onboarding.json',self.onboarding),self.write('scope.json',self.scope),digest,self.review_id)
        return self.record

    def run(self):
        return self.flow.discover_fixture(self.review_id,lambda ref:copy.deepcopy(self.private[ref]))
