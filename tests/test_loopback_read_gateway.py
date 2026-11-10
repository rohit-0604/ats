"""Actual loopback HTTP and actual Node helper; no Docker/RealWorld/model effect."""
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import socket
import threading
import unittest

from app.core.loopback_read_gateway import LoopbackReadGateway, PrivatePipeRead
from app.product_contracts import ProductError


class LoopbackGatewayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hits = []; cls.mode = 'valid'
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self):
                cls.hits.append(self.path)
                fixture = getattr(cls, 'forward_fixture', None)
                if fixture is not None:
                    connection = http.client.HTTPConnection('127.0.0.1', fixture.server.server_port, timeout=3)
                    try:
                        connection.request('GET', self.path, headers={'Authorization':self.headers['Authorization']})
                        response = connection.getresponse(); raw = response.read()
                        self.send_response(response.status)
                        for key,value in response.getheaders():
                            if key.lower() in ('content-type','content-length'):self.send_header(key,value)
                        self.end_headers();self.wfile.write(raw)
                    finally:connection.close()
                    return
                raw = json.dumps({'received': self.path}).encode()
                status = 302 if cls.mode == 'redirect' else 200
                if cls.mode == 'large': raw = b'x' * 65537
                if cls.mode == 'twenty_k': raw = json.dumps({'body':'x'*20000}).encode()
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('X-Observed', 'preserved')
                if cls.mode == 'redirect': self.send_header('Location', 'http://127.0.0.2:1/escape')
                self.send_header('Content-Length', str(len(raw))); self.end_headers()
                try: self.wfile.write(raw)
                except OSError: pass
        # Helper's actual production destination is fixed; no configurable test bypass.
        cls.server = ThreadingHTTPServer(('127.0.0.1', 3000), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True); cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join(3)

    def setUp(self):
        self.__class__.mode = 'valid'; self.hits.clear()
        node = shutil.which('node'); self.assertIsNotNone(node)
        source = Path('examples/realworld/article-ownership/local-setup/read-pipe.mjs').read_text(encoding='utf8')
        environment = {k: os.environ[k] for k in ('SYSTEMROOT','WINDIR','PATH','PATHEXT','TEMP','TMP') if k in os.environ}
        self.pipe = PrivatePipeRead((node, '--input-type=module', '-e', source, '/api/articles/actual-slug'), environment)

    def start(self, forward=None, seconds=5):
        self.gateway = LoopbackReadGateway(('/api/user', '/api/articles/actual-slug'), forward or self.pipe, port=0, seconds=seconds)
        self.summary = None
        def serve(): self.summary = self.gateway.serve()
        self.worker = threading.Thread(target=serve, daemon=True); self.worker.start()
        self.addCleanup(self.finish)

    def finish(self):
        self.gateway.close(); self.worker.join(6)
        self.assertFalse(self.worker.is_alive())

    def get(self, path='/api/user', method='GET'):
        connection = http.client.HTTPConnection('127.0.0.1', self.gateway.port, timeout=6)
        self.addCleanup(connection.close)
        connection.request(method, path, headers={'Authorization': 'Token aaaaaaaa.bbbbbbbb.cccccccc', 'Connection': 'close'})
        return connection.getresponse()

    def test_real_helper_and_loopback_gateway_six_reads_preserve_headers_no_replay(self):
        self.start()
        for i in range(6):
            response = self.get('/api/user' if i % 2 == 0 else '/api/articles/actual-slug')
            self.assertEqual(200, response.status); self.assertEqual('preserved', response.getheader('X-Observed'))
            self.assertIn('received', json.loads(response.read()))
        self.worker.join(3)
        self.assertEqual(6, len(self.hits)); self.assertEqual('GATEWAY_REQUEST_LIMIT', self.summary['code'])
        self.assertEqual(0, self.summary['attempts_retried'])
        with self.assertRaises(OSError): self.get()
        self.assertEqual(6, len(self.hits))

    def test_unknown_paths_and_write_methods_never_reach_actual_upstream(self):
        for path, method in [('/other','GET'),('/api/articles/not-reviewed','GET'),('/api/user','POST')]:
            with self.subTest(path=path,method=method):
                self.start()
                with self.assertRaises((OSError,http.client.HTTPException)): self.get(path,method)
                self.worker.join(3); self.assertEqual([], self.hits)
                self.assertEqual('GATEWAY_ROUTE_OR_METHOD_DENIED', self.summary['code'])

    def test_real_redirect_and_oversize_response_stop_without_retry_or_follow(self):
        self.__class__.mode='redirect';self.start()
        response=self.get();self.assertEqual(302,response.status);self.assertEqual(b'',response.read())
        self.worker.join(3);self.assertEqual(['/api/user'],self.hits)
        self.assertEqual('GATEWAY_UPSTREAM_REJECTED',self.summary['code'])
        self.__class__.mode='large';self.hits.clear();self.start()
        with self.assertRaises((OSError,http.client.HTTPException)):self.get()
        self.worker.join(3);self.assertEqual(['/api/user'],self.hits)
        self.assertEqual('GATEWAY_PIPE_FAILED_NO_RETRY',self.summary['code'])

    def test_actual_twenty_k_body_is_not_subject_to_requirement_text_scalar_limit(self):
        self.__class__.mode='twenty_k'
        status,headers,body=self.pipe('/api/user','Token a.b.c',5)
        self.assertEqual(200,status);self.assertEqual(20000,len(json.loads(body)['body']))
        self.assertEqual(['/api/user'],self.hits)

    def test_duplicate_host_chunking_absolute_uri_and_private_parse_errors_send_nothing(self):
        for tail in (b'Host: other\r\n', b'Transfer-Encoding: chunked\r\n', b'Content-Length: 1\r\n'):
            self.start()
            with socket.create_connection(('127.0.0.1',self.gateway.port),timeout=3) as client:
                client.sendall(b'GET /api/user HTTP/1.1\r\nHost: 127.0.0.1:' + str(self.gateway.port).encode()
                    + b'\r\nAuthorization: Token a.b.c\r\n' + tail + b'\r\n')
                self.assertEqual(b'',client.recv(1))
            self.worker.join(3); self.assertEqual([],self.hits)

    def test_timeout_and_ambiguous_pipe_failure_have_no_automatic_attempt(self):
        calls=[]
        def fail(*args): calls.append(1); raise ProductError('GATEWAY_PIPE_FAILED_NO_RETRY')
        self.start(fail)
        with self.assertRaises((OSError,http.client.HTTPException)):self.get()
        self.worker.join(3);self.assertEqual([1],calls);self.assertEqual(0,self.summary['attempts_retried'])
        self.start(seconds=1);self.worker.join(3);self.assertIsNotNone(self.summary)
        self.assertEqual(0,self.summary['requests']);self.assertEqual([],self.hits)

    def test_invalid_scope_has_no_listener(self):
        for paths in (('/api/user','/api/articles/{guess}'),('/api/user','http://outside/'),('/api/user',)):
            with self.assertRaises(ProductError):LoopbackReadGateway(paths,self.pipe,port=0)

    def test_close_after_headers_cannot_dispatch_and_active_partial_client_is_stopped(self):
        calls=[]
        self.start(lambda *args:calls.append(1))
        original=self.gateway.receive
        def close_after_read(client):
            value=original(client);self.gateway.close();return value
        self.gateway.receive=close_after_read
        with self.assertRaises((OSError,http.client.HTTPException)):self.get()
        self.worker.join(3);self.assertEqual([],calls);self.assertEqual([],self.hits)
        self.start(lambda *args:calls.append(1))
        with socket.create_connection(('127.0.0.1',self.gateway.port),timeout=3) as client:
            client.sendall(b'GET /api/user HTTP/1.1\r\n')
            # close is safe even if accept races with cancellation.
            self.gateway.close();self.worker.join(3)
        self.assertFalse(self.worker.is_alive());self.assertEqual([],calls)

    def test_existing_product_admission_private_child_evidence_and_restart_through_gateway(self):
        from test_application_api_discovery import ApplicationAPIDiscoveryTests
        from app.core.application_api_discovery import prepare_view
        from app.core.product_workflow import ProductWorkflow
        from app.core.product_workspace import ProductWorkspace
        from unittest.mock import patch
        fixture=ApplicationAPIDiscoveryTests('test_real_http_two_token_actors_no_role_no_browser_and_replay_without_effects')
        fixture.setUp();self.addCleanup(fixture.doCleanups)
        self.__class__.forward_fixture=fixture
        self.addCleanup(lambda:setattr(self.__class__,'forward_fixture',None))
        # The helper remains fixed to port 3000; this test's fixture forwards to
        # the existing controlled identity/article server, never a real target.
        source=Path('examples/realworld/article-ownership/local-setup/read-pipe.mjs').read_text(encoding='utf8')
        pipe=PrivatePipeRead((self.pipe.command[0],'--input-type=module','-e',source,'/api/articles/returned-slug'),self.pipe.environment)
        from app.core.loopback_read_gateway import ReviewedPrivatePipeRead
        from types import SimpleNamespace
        cursor=SimpleNamespace(project_id=fixture.source['project_id'],baseline_digest=fixture.source['baseline_digest'])
        guarded=ReviewedPrivatePipeRead(fixture.workspace,cursor,fixture.review_id,
            lambda:list(fixture.private.values()),pipe)
        self.gateway=LoopbackReadGateway(('/api/user','/api/articles/returned-slug'),guarded,port=0,seconds=30)
        self.summary=None
        def serve():self.summary=self.gateway.serve()
        self.worker=threading.Thread(target=serve,daemon=True);self.worker.start();self.addCleanup(self.finish)
        origin='http://127.0.0.1:'+str(self.gateway.port)
        fixture.receipt['api_origin']=origin;fixture.receipt['setup']['api_origin']=origin
        prepared=prepare_view(fixture.source,fixture.receipt,fixture.workspace.snapshot(fixture.source['baseline_digest']))
        fixture.onboarding=prepared['onboarding'];fixture.scope=prepared['scope'];fixture.review()
        result=fixture.run_observation();self.assertEqual('completed',result['status'],result['code'])
        self.worker.join(3);self.assertEqual(6,len(fixture.hits));self.assertEqual(6,self.summary['requests'])
        self.assertEqual(0,result['browser_contexts']);self.assertFalse(result['criterion_pass_claimed'])
        self.assertEqual(2,len([e for e in result['events'] if e['code']=='API_PROJECTION_OBSERVED']))
        for token in fixture.sessions.values():self.assertNotIn(token[6:],json.dumps(result))
        reopened=ProductWorkflow(ProductWorkspace(fixture.workspace.root))
        with patch('app.core.application_api_discovery.subprocess.run',side_effect=AssertionError('REPLAY_PROCESS_DENIED')):
            replay=reopened.discover_application_api(fixture.review_id,lambda key:self.fail('REPLAY_RESOLVER_DENIED'))
        self.assertEqual(result,replay);self.assertEqual(6,len(fixture.hits))
        with self.assertRaises(ProductError) as denied:
            guarded('/api/user',fixture.sessions['member_a'],5)
        self.assertEqual('GATEWAY_ATTEMPT_TERMINAL',denied.exception.code)
        self.assertEqual(6,len(fixture.hits))
