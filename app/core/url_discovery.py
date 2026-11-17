"""Finite observation entry beside the static crawler; no model/agent dispatcher.

Fresh anonymous Chromium, offline browser networking and the existing numeric HTTP
broker pattern. Only reviewed local reads reach a target. Host trusted code only;
this is not an isolated generated-code runner or authority for external websites.
"""
from __future__ import annotations

from datetime import datetime, timezone
from contextlib import contextmanager
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import threading
from urllib.parse import urljoin, urlsplit

from app.baseline_contracts import canonical_bytes, parse_json, validate_model
from app.browser_discovery_contracts import BrowserDiscoveryPacketV1, BrowserDiscoveryApprovalV1, BrowserDiscoveryResultV1
from app.core.baseline_files import read_bounded, validate_path, write_export
from app.core.product_workspace import byte_digest
from app.core.browser_evidence import check_binding, observe_elements, recipe_locator, redact, render_report
from app.product_contracts import ProductError

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ('app/browser_discovery_contracts.py', 'app/core/browser_evidence.py',
           'app/core/url_discovery.py', 'app/core/scoped_discovery.py', 'app/discovery_child.py',
           'app/core/baseline_files.py', 'scripts/discover_url.py')


def file_digest(path):
    return byte_digest(read_bounded(path, 300 * 1024 * 1024))


def contained_file(relative):
    if not isinstance(relative, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*', relative):
        raise ProductError('DISCOVERY_SOURCE_PATH_DENIED')
    path = validate_path(ROOT / relative, exists=True)
    if not path.is_relative_to(ROOT) or path.stat().st_nlink != 1:
        raise ProductError('DISCOVERY_SOURCE_PATH_DENIED')
    return path


def admit(packet, approval):
    packet = validate_model(BrowserDiscoveryPacketV1, packet)
    approval = validate_model(BrowserDiscoveryApprovalV1, approval)
    if approval.packet_digest != byte_digest(canonical_bytes(packet)):
        raise ProductError('DISCOVERY_REVIEW_DIGEST_MISMATCH')
    if set(packet.source_hashes) != set(SOURCES):
        raise ProductError('DISCOVERY_SOURCE_INVENTORY_MISMATCH')
    for name, digest in {**packet.source_hashes, **packet.fixture_source_hashes}.items():
        if file_digest(contained_file(name)) != digest:
            raise ProductError('DISCOVERY_SOURCE_CHANGED')
    if packet.playwright_version != importlib.metadata.version('playwright'):
        raise ProductError('DISCOVERY_RUNTIME_CHANGED')
    if file_digest(validate_path(packet.browser_executable, exists=True)) != packet.browser_sha256:
        raise ProductError('DISCOVERY_RUNTIME_CHANGED')
    if (set(packet.fixture_routes) != set(packet.scope.navigation_paths + packet.scope.read_paths)
            or set(packet.fixture_routes.values()) != set(packet.fixture_source_hashes)):
        raise ProductError('DISCOVERY_FIXTURE_SCOPE_MISMATCH')
    return packet, approval


def safe_destination(scope, url, *, navigation=False):
    """Exact paths, no ambient query, userinfo, alternate encodings or redirects."""
    parsed = urlsplit(url)
    paths = scope.navigation_paths if navigation else scope.navigation_paths + scope.read_paths
    return (parsed.scheme + '://' + parsed.netloc == scope.allowed_origin and not parsed.query
            and not parsed.username and not parsed.password and parsed.path in paths
            and (not parsed.fragment or bool(re.fullmatch(r'[A-Za-z0-9_-]{1,64}', parsed.fragment))))


def execute(packet_path, approval_path, output_dir):
    """Single-use claim before launch; replay is inspection, never another send."""
    packet, approval = admit(parse_json(read_bounded(packet_path)), parse_json(read_bounded(approval_path)))
    output = Path(output_dir).absolute()
    if not output.resolve().is_relative_to(ROOT / 'artifacts' / 'url-discovery'):
        raise ProductError('DISCOVERY_OUTPUT_PATH_DENIED')
    # The directory must already exist and be private to this run.
    validate_path(output / 'claim.json')
    claim = output / 'claim.json'; result_path = output / 'result.json'
    packet_digest = byte_digest(canonical_bytes(packet))
    if claim.exists():
        old = parse_json(read_bounded(claim))
        if old['packet_digest'] != packet_digest or old['approval'] != approval.model_dump(mode='json'):
            raise ProductError('DISCOVERY_CLAIM_CONFLICT')
        if not result_path.exists():
            raise ProductError('DISCOVERY_PREVIOUS_ATTEMPT_UNKNOWN')
        result = validate_model(BrowserDiscoveryResultV1, parse_json(read_bounded(result_path)))
        if result.packet_digest != packet_digest or result.run_id != packet.run_id:
            raise ProductError('DISCOVERY_SUBJECT_MISMATCH')
        ref = parse_json(read_bounded(output / 'result-reference.json'))
        if ref != {'packet_digest': packet_digest, 'result_digest': file_digest(result_path)}:
            raise ProductError('DISCOVERY_RESULT_INTEGRITY')
        return result.model_dump(mode='json')
    deadline = time.perf_counter_ns() + packet.scope.seconds * 1000000000
    write_export(claim, canonical_bytes(dict(packet_digest=packet_digest,
        approval=approval.model_dump(mode='json'), deadline=deadline)))
    env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'COMSPEC', 'PATH', 'PATHEXT', 'TEMP', 'TMP', 'LOCALAPPDATA') if k in os.environ}
    try:
        child = subprocess.run([sys.executable, '-B', '-m', 'app.core.url_discovery', '--child'], cwd=ROOT,
            input=canonical_bytes(dict(packet=packet, approval=approval, output=str(output), deadline=deadline)),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=packet.scope.seconds + 10)
        if child.returncode or child.stderr or len(child.stdout) > 4*1024*1024:
            raise ProductError('DISCOVERY_CHILD_FAILED')
        result = validate_model(BrowserDiscoveryResultV1, parse_json(child.stdout))
        if result.packet_digest != packet_digest or result.run_id != packet.run_id:
            raise ProductError('DISCOVERY_SUBJECT_MISMATCH')
    except Exception:
        # Claim/launch remain consumed. No exception text, retry or target fallback.
        result = validate_model(BrowserDiscoveryResultV1, dict(schema_version=1, run_id=packet.run_id,
            packet_digest=packet_digest, status='unknown', states=[], edges=[], network=[],
            unknowns=['Child failed or timed out; effect and shutdown status need inspection. No retry permitted.'], counts={},
            observation_only=True, business_expectations='none_inferred_or_approved',
            containment='sandboxed_chromium_offline_context_numeric_broker_not_os_worker'))
    raw = canonical_bytes(result)
    write_export(result_path, raw)
    write_export(output / 'result-reference.json', canonical_bytes(dict(packet_digest=packet_digest, result_digest=byte_digest(raw))))
    write_export(output / 'report.html', render_report(result.model_dump(mode='json')))
    return result.model_dump(mode='json')


def attach_process_job():
    """Windows kill-on-close job contains this trusted child and its browser tree."""
    if sys.platform != 'win32':
        raise ProductError('DISCOVERY_PLATFORM_UNQUALIFIED')
    import ctypes
    from ctypes import wintypes as w
    class Basic(ctypes.Structure):
        _fields_ = [('process_time', ctypes.c_longlong), ('job_time', ctypes.c_longlong), ('flags', w.DWORD),
                    ('minimum', ctypes.c_size_t), ('maximum', ctypes.c_size_t), ('active', w.DWORD),
                    ('affinity', ctypes.c_size_t), ('priority', w.DWORD), ('scheduling', w.DWORD)]
    class IO(ctypes.Structure):
        _fields_ = [(name, ctypes.c_ulonglong) for name in ('read_ops','write_ops','other_ops','read_bytes','write_bytes','other_bytes')]
    class Extended(ctypes.Structure):
        _fields_ = [('basic', Basic), ('io', IO), ('process_memory', ctypes.c_size_t), ('job_memory', ctypes.c_size_t),
                    ('peak_process', ctypes.c_size_t), ('peak_job', ctypes.c_size_t)]
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]; kernel.CreateJobObjectW.restype = w.HANDLE
    kernel.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    kernel.GetCurrentProcess.restype = w.HANDLE
    kernel.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    handle = kernel.CreateJobObjectW(None, None)
    limits = Extended(); limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not handle or not kernel.SetInformationJobObject(handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)) or not kernel.AssignProcessToJobObject(handle, kernel.GetCurrentProcess()):
        raise ProductError('DISCOVERY_PROCESS_CONTAINMENT_FAILED')
    # Keep an un-inherited handle alive until process exit; OS closes it then.
    return handle


class BrowserJourney:
    def __init__(self, packet, deadline):
        self.packet = packet; self.scope = packet.scope; self.deadline = deadline
        self.states = []; self.edges = []; self.network = []; self.unknowns = []
        self.requests = 0; self.total_bytes = 0; self.interactions = 0
        self.routes = set(); self.failure = None; self.served = {}

    def remaining(self):
        if time.perf_counter_ns() >= self.deadline:
            raise ProductError('DISCOVERY_DEADLINE')
        if self.failure:
            raise ProductError(self.failure)
        return max(1, (self.deadline-time.perf_counter_ns())//1000000)

    def unknown(self, message):
        if message not in self.unknowns and len(self.unknowns) < 64:
            self.unknowns.append(message)

    def record_network(self, **fields):
        if len(self.network) >= 128:
            self.failure = 'DISCOVERY_NETWORK_EVENT_BUDGET'
            raise ProductError(self.failure)
        self.network.append(fields)

    def route(self, route):
        request = route.request
        try:
            self.remaining()
            is_document = request.resource_type == 'document'
            if (request.method != 'GET' or not safe_destination(self.scope, request.url, navigation=is_document)
                    or request.frame.parent_frame is not None or request.resource_type not in ('document','fetch','xhr','script','stylesheet','image')):
                self.record_network(method=request.method if request.method in ('GET','POST','PUT','PATCH','DELETE') else 'other',
                    path='[destination redacted]', disposition='blocked_before_send', resource_type=request.resource_type)
                route.abort('blockedbyclient'); return
            path = urlsplit(request.url).path
            if self.requests >= self.scope.request_budget:
                raise ProductError('DISCOVERY_REQUEST_BUDGET')
            # Reuse exact numeric transport; never route.continue/fetch or ambient browser credentials.
            from app.discovery_child import NumericConnection
            connection = NumericConnection('127.0.0.1', urlsplit(self.scope.allowed_origin).port, timeout=self.remaining()/1000)
            try:
                self.requests += 1
                connection.request('GET', path, headers={'Host': urlsplit(self.scope.allowed_origin).netloc,
                    'Accept-Encoding': 'identity', 'Connection': 'close'})
                response = connection.getresponse()
                headers = response.getheaders()
                if (300 <= response.status < 400 or response.getheader('Content-Disposition')
                        or response.getheader('Content-Encoding') not in (None, 'identity')
                        or response.getheader('Set-Cookie')):
                    self.record_network(method='GET', path=path, status=response.status, disposition='redirect_cookie_or_download_blocked')
                    route.abort('blockedbyclient'); return
                body = bytearray()
                while True:
                    self.remaining()
                    if connection.sock: connection.sock.settimeout(self.remaining()/1000)
                    chunk = response.read1(min(8192, 65537-len(body)))
                    if not chunk: break
                    body.extend(chunk); self.total_bytes += len(chunk)
                    if len(body) > 65536 or self.total_bytes > 512*1024:
                        raise ProductError('DISCOVERY_RESPONSE_BUDGET')
                content_type = response.getheader('Content-Type', '').split(';')[0].lower()
                if content_type not in ('text/html','application/json','text/javascript','application/javascript','text/css','image/svg+xml'):
                    raise ProductError('DISCOVERY_CONTENT_TYPE_DENIED')
                self.record_network(method='GET', path=path, status=response.status, bytes=len(body),
                    resource_type=request.resource_type, disposition='observed', body_digest=byte_digest(bytes(body)))
                self.served[path] = response.status
                csp = "default-src 'none'; script-src 'unsafe-inline' 'self'; style-src 'unsafe-inline' 'self'; connect-src 'self'; img-src 'self'; frame-src 'none'; worker-src 'none'; form-action 'none'; base-uri 'none'; object-src 'none'"
                # The containment CSP is disclosed as an observation perturbation.
                route.fulfill(status=response.status, body=bytes(body), headers={'Content-Type': content_type,
                    'Content-Security-Policy': csp, 'Referrer-Policy':'no-referrer', 'Cache-Control':'no-store'})
            finally:
                connection.close()
        except Exception as error:
            self.failure = error.code if isinstance(error, ProductError) else 'DISCOVERY_READ_FAILED'
            route.abort('blockedbyclient')

    def capture(self, page):
        self.remaining()
        if not safe_destination(self.scope, page.url, navigation=True):
            raise ProductError('DISCOVERY_URL_OUTSIDE_SCOPE')
        path = urlsplit(page.url).path
        if path not in self.routes and len(self.routes) >= self.scope.route_budget:
            self.unknown('Route budget reached; remaining routes unexplored.'); return None, []
        accessibility = redact(page.locator('body').aria_snapshot(timeout=min(2000,self.remaining())), 32768)
        page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
        second = redact(page.locator('body').aria_snapshot(timeout=min(2000,self.remaining())), 32768)
        elements, links, truncated = observe_elements(page, self.scope.element_budget, self.remaining)
        fingerprint = byte_digest(canonical_bytes(dict(url=page.url, accessibility=second, elements=elements)))
        existing = next((s for s in self.states if s['fingerprint']==fingerprint), None)
        if existing:
            return existing, links
        if len(self.states) >= self.scope.state_budget:
            self.unknown('State budget reached; remaining UI states unexplored.'); return None, []
        state = dict(state_id=f's{len(self.states)+1}', url=page.url,
            observed_at=datetime.now(timezone.utc).isoformat(), title=redact(page.title(),256),
            accessibility=second, fingerprint=fingerprint, elements=elements, truncated=truncated,
            stability='two_animation_frames_only' if accessibility==second else 'changed_during_observation')
        self.states.append(state); self.routes.add(path)
        if truncated: self.unknown('Element budget reached in '+state['state_id'])
        if accessibility != second: self.unknown('DOM changed during observation in '+state['state_id'])
        return state, links

    def interact(self):
        if self.interactions >= self.scope.interaction_budget:
            self.unknown('Interaction budget reached; remaining links/states unexplored.'); return False
        self.interactions += 1; self.remaining(); return True

    def explore(self, page, depth=0):
        state, links = self.capture(page)
        if state is None: return None
        if self.served.get(urlsplit(page.url).path) in (401,403) or page.locator('input[type=password]').count():
            self.unknown('Authentication or challenge encountered; no login attempted at '+page.url)
            return state
        for action in self.scope.state_actions:
            if action.path != urlsplit(state['url']).path: continue
            loc = recipe_locator(page, action.locator)
            if loc.count() != 1 or not loc.is_visible():
                self.unknown('Approved UI control missing or ambiguous at '+state['url']); continue
            target = loc.element_handle(timeout=1000)
            if check_binding(page, action.locator, target)['status'] != 'verified':
                self.unknown('Approved UI control unstable at '+state['url']); continue
            if not self.interact(): break
            before = page.evaluate('performance.timeOrigin')
            loc.click(timeout=min(3000,self.remaining()), no_wait_after=True)
            observed, _ = self.capture(page)
            if observed:
                self.edges.append(dict(**{'from':state['state_id'],'to':observed['state_id']}, status='observed',
                    transition='ui_state' if before==page.evaluate('performance.timeOrigin') else 'document', action='approved_nonmutating_control'))
            # Restore reviewed source URL rather than clicking a second unapproved control.
            page.goto(state['url'], wait_until='domcontentloaded', timeout=self.remaining())
        for link in links:
            self.remaining()
            destination = urljoin(state['url'], link['href'])
            if not safe_destination(self.scope, destination, navigation=True):
                self.edges.append(dict(**{'from':state['state_id'],'to':'[unreviewed destination]'}, element_id=link['element_id'],status='blocked_scope'))
                self.unknown('Unreviewed destination from '+state['state_id']+'/'+link['element_id']+' not visited (may require login or mutate state).')
                continue
            path = urlsplit(destination).path
            if path in self.routes:
                target_state = next(s for s in self.states if urlsplit(s['url']).path==path)
                self.edges.append(dict(**{'from':state['state_id'],'to':target_state['state_id']},status='visible_link_only'))
                continue
            if depth >= self.scope.depth_budget or len(self.routes) >= self.scope.route_budget:
                self.unknown('Depth/route budget leaves '+destination+' unexplored.'); continue
            if not link['recipe']:
                self.unknown('Navigation locator unresolved in '+state['state_id']+'/'+link['element_id']); continue
            if page.url != state['url'] or self.scope.state_actions:
                page.goto(state['url'], wait_until='domcontentloaded', timeout=self.remaining())
            loc = recipe_locator(page, link['recipe'])
            if loc.count() != 1 or loc.get_attribute('href') != link['href'] or not loc.is_visible():
                self.unknown('Navigation binding changed in '+state['state_id']); continue
            if not self.interact(): break
            before = page.evaluate('performance.timeOrigin')
            loc.click(timeout=min(3000,self.remaining()), no_wait_after=True)
            page.wait_for_url(destination, timeout=min(3000,self.remaining()))
            page.wait_for_load_state('domcontentloaded', timeout=self.remaining())
            transition = 'client_side_route' if before==page.evaluate('performance.timeOrigin') else 'document_navigation'
            child = self.explore(page, depth+1)
            if child:
                self.edges.append(dict(**{'from':state['state_id'],'to':child['state_id']},element_id=link['element_id'],status='observed',transition=transition))
        return state

    def run(self):
        from playwright.sync_api import sync_playwright
        status = 'completed'
        self.unknown('Anonymous scope only; authentication and unapproved controls remain unexplored.')
        self.unknown('Containment CSP/offline networking may suppress application behavior; traffic is not complete API discovery.')
        self.unknown('Locators are state-bound observations, not cross-run stability or approved business expectations.')
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=self.packet.browser_executable, headless=True,
                    chromium_sandbox=True, timeout=self.remaining(),
                    proxy={'server':'http://127.0.0.1:9','bypass':'<-loopback>'},
                    args=['--disable-background-networking','--disable-quic','--host-resolver-rules=MAP * ~NOTFOUND','--force-webrtc-ip-handling-policy=disable_non_proxied_udp'])
                try:
                    context = browser.new_context(offline=True, service_workers='block', accept_downloads=False,
                        permissions=[], viewport={'width':1100,'height':800})
                    context.route('**/*', self.route)
                    context.route_web_socket('**/*', lambda ws: ws.close())
                    page = context.new_page()
                    page.on('dialog', lambda dialog: dialog.dismiss())
                    page.on('download', lambda download: download.cancel())
                    context.on('page', lambda popup: popup.close())
                    page.goto(self.scope.starting_url, wait_until='domcontentloaded', timeout=self.remaining())
                    self.explore(page)
                    self.remaining()
                finally:
                    browser.close()
        except Exception as error:
            status = 'partial' if self.states else 'failed'
            self.unknown(error.code if isinstance(error, ProductError) else 'Browser observation failed; no retry attempted.')
        return validate_model(BrowserDiscoveryResultV1, dict(schema_version=1, run_id=self.packet.run_id,
            packet_digest=byte_digest(canonical_bytes(self.packet)), status=status, states=self.states,
            edges=self.edges[:256], network=self.network, unknowns=self.unknowns,
            counts=dict(routes=len(self.routes), states=len(self.states), requests=self.requests,
                response_bytes=self.total_bytes, interactions=self.interactions,
                verified_elements=sum(e['verified'] for s in self.states for e in s['elements']),
                unresolved_elements=sum(not e['verified'] for s in self.states for e in s['elements'])),
            observation_only=True, business_expectations='none_inferred_or_approved',
            containment='sandboxed_chromium_offline_context_numeric_broker_not_os_worker'))


def child_main():
    job_handle = attach_process_job()  # Before any browser/target start.
    payload = parse_json(sys.stdin.buffer.read(4*1024*1024))
    packet, approval = admit(payload['packet'], payload['approval'])
    output = Path(payload['output'])
    claim = parse_json(read_bounded(output/'claim.json'))
    if (claim != dict(packet_digest=byte_digest(canonical_bytes(packet)), approval=approval.model_dump(mode='json'), deadline=payload['deadline'])
            or type(payload['deadline']) is not int or time.perf_counter_ns() >= payload['deadline']):
        raise ProductError('DISCOVERY_CLAIM_CONFLICT')
    write_export(output/'launch.json', canonical_bytes(claim))
    with controlled_fixture(packet, output):
        result = BrowserJourney(packet, payload['deadline']).run()
    sys.stdout.buffer.write(canonical_bytes(result)); sys.stdout.buffer.flush()
    return 0


@contextmanager
def controlled_fixture(packet, output):
    """Data-driven synthetic fixture host, never a generated application adapter."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import mimetypes
    from urllib.parse import urlsplit
    hits = []; blocked_methods = []
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_GET(self):
            path = self.path
            source = packet.fixture_routes.get(path)
            hits.append(dict(method='GET', path=path if source else '[unreviewed]', status=200 if source else 404))
            if not source:
                self.send_response(404); self.end_headers(); return
            raw = read_bounded(contained_file(source), 65536)
            if byte_digest(raw) != packet.fixture_source_hashes[source]:
                self.send_response(409); self.end_headers(); return
            self.send_response(200)
            self.send_header('Content-Type', mimetypes.guess_type(source)[0] or 'application/octet-stream')
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers(); self.wfile.write(raw)
        def reject(self):
            blocked_methods.append(self.command)
            self.send_response(405); self.end_headers()
        do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = do_OPTIONS = reject
    server = ThreadingHTTPServer(('127.0.0.1', urlsplit(packet.scope.allowed_origin).port), Handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    try:
        yield
    finally:
        server.shutdown(); server.server_close(); thread.join(timeout=2)
        write_export(output/'target-receipt.json', canonical_bytes(dict(
            requests=hits, rejected_methods=blocked_methods, business_mutations=0,
            stopped=not thread.is_alive(), fixture_kind='hash_pinned_static_files_no_write_handler')))


if __name__ == '__main__':
    try:
        if sys.argv[1:] != ['--child']: raise ProductError('INVALID_ARGUMENTS')
        sys.exit(child_main())
    except Exception:
        sys.exit(2)
