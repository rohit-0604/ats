"""Fixed private-IPC discovery child. Never accepts code or a live destination pin."""
from __future__ import annotations

import base64
from html import unescape
from html.parser import HTMLParser
import http.client
import json
import re
import socket
import sys
import time
from urllib.parse import urlsplit

from app.baseline_contracts import canonical_bytes, parse_json, validate_model
from app.discovery_contracts import DiscoveryScopeV1, DiscoveryResultV1, FixtureDiscoveryReviewV1, DiscoveryClaimV1
from app.product_contracts import ApplicationOnboardingV1, ProductError


def contains_private(raw, sessions):
    from app.core.groq_proposal_transport import _contains_credential
    text = raw.decode('utf-8', 'replace') if isinstance(raw, bytes) else str(raw)
    for session in sessions:
        value = session['header_value']
        variants = (value, value.partition('=')[2] if '=' in value else value,
                    value.partition(' ')[2] if ' ' in value else value)
        for secret in variants:
            if len(secret) < 8: continue
            if (_contains_credential(unescape(text), secret) or base64.b64encode(secret.encode()).decode() in text
                    or secret.encode().hex() in text): return True
    return False


def pointer(value, path):
    try:
        for key in path[1:].split('/'):
            value = value[key]
        return value
    except (KeyError, TypeError):
        raise ProductError('DISCOVERY_PROJECTION_UNAVAILABLE') from None


class StaticHTMLGuard(HTMLParser):
    def handle_starttag(self, tag, attrs):
        if len({key for key,_ in attrs}) != len(attrs):
            raise ProductError('DISCOVERY_HTML_AMBIGUOUS')
        attrs = dict(attrs)
        if tag in ('iframe','frame','object','embed','img','link','audio','video','source','track','base') or tag == 'script' and attrs.get('src'):
            raise ProductError('DISCOVERY_INCIDENTAL_RESOURCE_UNSUPPORTED')
        if tag == 'meta' and attrs.get('http-equiv', '').strip().lower() == 'refresh':
            raise ProductError('DISCOVERY_REDIRECT_DENIED')
        if tag == 'input' and (attrs.get('type', '').strip().lower() == 'password'
                or re.search('password|captcha|otp', attrs.get('name', ''), re.I)):
            raise ProductError('DISCOVERY_AUTHENTICATION_CHALLENGE')


class NumericConnection(http.client.HTTPConnection):
    def connect(self):
        # No getaddrinfo, ambient proxy, resolver cache or browser DNS is used.
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(('127.0.0.1', self.port))
        if self.sock.getpeername() != ('127.0.0.1', self.port):
            raise ProductError('DISCOVERY_PEER_MISMATCH')


class Observation:
    def __init__(self, payload):
        self.review = validate_model(FixtureDiscoveryReviewV1, payload['review'])
        from app.core.product_workspace import ProductWorkspace
        self.workspace = ProductWorkspace(payload['workspace_root'])
        self.onboarding = validate_model(ApplicationOnboardingV1, payload['onboarding'])
        self.scope = validate_model(DiscoveryScopeV1, payload['scope'])
        self.sessions = {s['actor_ref']: s for s in payload['sessions']}
        self.actors = {a.actor_ref: a for a in self.scope.actors}
        self.roles = {a.actor_ref: a.application_role for a in self.onboarding.actors}
        self.origins = {t.target_ref: t.origin for t in self.onboarding.targets}
        self.rules = {r.rule_id: r for r in self.scope.reads}
        self.deadline = min(time.perf_counter_ns() + self.scope.seconds*1000000000, payload['deadline_counter_ns'])
        self.events = []; self.requests = 0; self.bytes = 0; self.context_count = 0
        self.failure = None; self.current_rule = None; self.document_served = False

    def event(self, kind, actor, rule, code, status=None, projection=None, selectors=()):
        if len(self.events) >= 255:
            raise ProductError('DISCOVERY_EVIDENCE_LIMIT')
        self.events.append(dict(kind=kind, actor_ref=actor, rule_id=rule, code=code,
            status=status, projection=projection or {}, selectors=selectors))

    def remaining(self):
        remaining = (self.deadline - time.perf_counter_ns())/1000000000
        if self.failure: raise ProductError(self.failure)
        if remaining <= 0: raise ProductError('DISCOVERY_DEADLINE')
        return remaining

    def get(self, rule):
        remaining = self.remaining()
        session = self.sessions[rule.actor_ref]
        if type(session['expires_at']) not in (int, float) or session['expires_at'] <= time.time():
            raise ProductError('DISCOVERY_SESSION_EXPIRED')
        if self.requests >= self.scope.max_requests:
            raise ProductError('DISCOVERY_REQUEST_BUDGET')
        origin = urlsplit(self.origins[rule.target_ref])
        if origin.scheme != 'http' or {p.ipv4 for p in self.scope.pins} != {'127.0.0.1'}:
            raise ProductError('DISCOVERY_FIXTURE_PROFILE_REQUIRED')
        connection = NumericConnection('127.0.0.1', origin.port, timeout=remaining)
        try:
            # Reuse the existing M0/M2-R rollback read guards at the actual send
            # linearization point; a committed revoke/reapprove fences this review.
            from app.core.lifecycle_service import authority_guards
            with authority_guards(self.workspace.baseline, self.workspace.reviews):
                current = self.workspace.baseline.inspect(self.review.project_id, self.review.baseline_digest).review
                if (current.status != 'approved' or current.active_digest != self.review.baseline_digest
                        or current.project_sequence != self.review.m0_sequence):
                    raise ProductError('DISCOVERY_BASELINE_AUTHORITY_CHANGED')
                connection.timeout = self.remaining()
                if session['expires_at'] <= time.time():
                    raise ProductError('DISCOVERY_SESSION_EXPIRED')
                self.requests += 1
                connection.request('GET', rule.path, headers={'Host': origin.netloc,
                    session['header_name']: session['header_value'], 'Accept-Encoding': 'identity', 'Connection': 'close'})
            response = connection.getresponse()
            self.remaining()
            if 300 <= response.status <= 399: raise ProductError('DISCOVERY_REDIRECT_DENIED')
            if response.status in (401, 403): raise ProductError('DISCOVERY_AUTHENTICATION_REQUIRED')
            if response.status != 200: raise ProductError('DISCOVERY_RESPONSE_REJECTED')
            headers = response.getheaders()
            if contains_private(json.dumps(headers), list(self.sessions.values())):
                raise ProductError('DISCOVERY_PRIVATE_HEADER_DENIED')
            if response.getheader('Content-Disposition') or response.getheader('Content-Encoding') not in (None, 'identity'):
                raise ProductError('DISCOVERY_DOWNLOAD_OR_ENCODING_DENIED')
            body = bytearray()
            while True:
                connection.sock.settimeout(self.remaining()) if connection.sock else None
                chunk = response.read1(min(8192, self.scope.max_response_bytes + 1 - len(body),
                    self.scope.max_total_bytes + 1 - self.bytes))
                self.remaining()
                if not chunk: break
                body.extend(chunk); self.bytes += len(chunk)
                if len(body) > self.scope.max_response_bytes or self.bytes > self.scope.max_total_bytes:
                    raise ProductError('DISCOVERY_RESPONSE_BUDGET')
            content_type = response.getheader('Content-Type', '').split(';')[0].strip().lower()
            value = self.decode_public_body(rule, bytes(body), content_type)
            self.event('http', rule.actor_ref, rule.rule_id, 'READ_OBSERVED', status=200)
            return value
        finally:
            connection.close()

    def decode_public_body(self, rule, body, content_type):
        if contains_private(body, list(self.sessions.values())):
            raise ProductError('DISCOVERY_PRIVATE_BODY_DENIED')
        if rule.classification == 'document':
            if content_type != 'text/html': raise ProductError('DISCOVERY_CONTENT_TYPE_DENIED')
            StaticHTMLGuard().feed(body.decode('utf-8', 'strict'))
            value = body
        else:
            if content_type != 'application/json': raise ProductError('DISCOVERY_AUTHENTICATION_CHALLENGE')
            value = json.loads(body)
        return value

    def verify(self, actor_ref):
        actor = self.actors[actor_ref]
        value = self.get(self.rules[actor.identity_rule_id])
        if pointer(value, actor.subject_pointer) != actor.expected_subject or pointer(value, actor.role_pointer) != self.roles[actor_ref]:
            raise ProductError('DISCOVERY_IDENTITY_MISMATCH')
        self.event('identity', actor_ref, actor.identity_rule_id, 'IDENTITY_VERIFIED')

    def deny(self, code, actor=None, rule=None):
        if self.failure is None:
            self.failure = code
            self.event('deny', actor, rule, code)

    def run(self):
        status = 'completed'; code = 'DISCOVERY_COMPLETED'; browser = None
        try:
            # No protected request or browser context before all identities verify.
            for actor in self.scope.actors: self.verify(actor.actor_ref)
            from playwright.sync_api import sync_playwright
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True, chromium_sandbox=True,
                    proxy={'server': 'http://127.0.0.1:9', 'bypass': '<-loopback>'},
                    args=['--disable-background-networking', '--disable-quic', '--host-resolver-rules=MAP * ~NOTFOUND'])
                try:
                    pages = {}
                    for actor in self.scope.actors:
                        context = browser.new_context(offline=True, java_script_enabled=False,
                            service_workers='block', accept_downloads=False, permissions=[])
                        self.context_count += 1
                        # Created before any page. Never connect a websocket upstream.
                        context.route_web_socket('**/*', lambda ws: (self.deny('DISCOVERY_WEBSOCKET_DENIED'), ws.close()))
                        page = context.new_page()
                        context.route('**/*', (lambda actor_ref, bound_page: lambda route:
                            self.route(route, actor_ref, bound_page))(actor.actor_ref, page))
                        page.on('download', lambda download: (self.deny('DISCOVERY_DOWNLOAD_DENIED'), download.cancel()))
                        context.on('page', lambda unexpected: (self.deny('DISCOVERY_POPUP_DENIED'), unexpected.close()))
                        pages[actor.actor_ref] = page
                    for rule_id in self.scope.visit_rule_ids:
                        self.current_rule = self.rules[rule_id]
                        rule = self.current_rule
                        self.verify(rule.actor_ref)
                        if rule.classification == 'document':
                            self.document_served = False
                            page = pages[rule.actor_ref]
                            page.goto(self.origins[rule.target_ref] + rule.path, wait_until='load', timeout=max(1, int(self.remaining()*1000)))
                            self.remaining()
                            from app.core.scoped_discovery import observe_static_selectors
                            selectors = observe_static_selectors(page)
                            if contains_private(canonical_bytes(selectors), list(self.sessions.values())):
                                raise ProductError('DISCOVERY_PRIVATE_BODY_DENIED')
                            self.event('dom', rule.actor_ref, rule.rule_id, 'STATIC_DOM_OBSERVED', selectors=selectors)
                        else:
                            value = self.get(rule)
                            projection = {path: pointer(value, path) for path in rule.projection}
                            if any(type(v) not in (str, int, bool, type(None)) or isinstance(v, str) and len(v) > 512 for v in projection.values()):
                                raise ProductError('DISCOVERY_PROJECTION_DENIED')
                            self.event('http', rule.actor_ref, rule.rule_id, 'API_PROJECTION_OBSERVED', projection=projection)
                    self.remaining()
                finally:
                    browser.close()
        except ProductError as error:
            self.deny(error.code, self.current_rule.actor_ref if self.current_rule else None,
                self.current_rule.rule_id if self.current_rule else None)
            status = 'denied'; code = self.failure
        except Exception:
            code = self.failure or 'DISCOVERY_RUNTIME_FAILED'
            status = 'denied' if self.failure else 'failed'
            self.deny(code)
        return validate_model(DiscoveryResultV1, dict(schema_version=1, review_id=self.review.review_id,
            packet_digest=self.review.packet_digest, status=status, code=code, events=self.events,
            requests_sent=self.requests, response_bytes=self.bytes, browser_contexts=self.context_count,
            containment='pinned_loopback_http_offline_static_browser_not_os_isolation', live_authority=False))

    def route(self, route, actor_ref, bound_page):
        try:
            self.remaining()
            request = route.request
            rule = self.current_rule
            if (rule is None or rule.actor_ref != actor_ref or request.frame.page != bound_page
                    or self.document_served or request.method != 'GET'
                    or request.resource_type != 'document' or not request.is_navigation_request()
                    or request.frame.parent_frame is not None
                    or request.url != self.origins[rule.target_ref] + rule.path):
                raise ProductError('DISCOVERY_UNDECLARED_BROWSER_REQUEST')
            self.document_served = True
            body = self.get(rule)
            route.fulfill(status=200, body=body, headers={'Content-Type': 'text/html; charset=utf-8',
                'Content-Security-Policy': "default-src 'none'; script-src 'none'; frame-src 'none'; connect-src 'none'; worker-src 'none'; form-action 'none'; base-uri 'none'",
                'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-store'})
        except Exception as error:
            self.deny(error.code if isinstance(error, ProductError) else 'DISCOVERY_ROUTE_FAILED')
            route.abort('blockedbyclient')


def main():
    try:
        raw = sys.stdin.buffer.read(1048577)
        if len(raw) > 1048576: return 2
        payload = parse_json(raw)
        # Public JSON is not admission. Recheck existing M0, immutable fixture
        # review/claim and exact bytes; exclusive launch prevents direct-child replay.
        from types import SimpleNamespace
        from app.core.product_workspace import ProductWorkspace
        from app.core.baseline_files import read_bounded, write_export
        from app.core.scoped_discovery import load_review, validate_private
        workspace = ProductWorkspace(payload['workspace_root'])
        supplied = validate_model(FixtureDiscoveryReviewV1, payload['review'])
        record, onboarding, scope = load_review(workspace,
            SimpleNamespace(project_id=supplied.project_id, baseline_digest=supplied.baseline_digest), supplied.review_id)
        claim = validate_model(DiscoveryClaimV1, parse_json(read_bounded(workspace.path('discovery-claim-' + record.review_id + '.json'))))
        if (canonical_bytes(record) != canonical_bytes(supplied) or canonical_bytes(onboarding) != canonical_bytes(payload['onboarding'])
                or canonical_bytes(scope) != canonical_bytes(payload['scope'])
                or canonical_bytes(claim.review) != canonical_bytes(record)
                or type(payload['deadline_counter_ns']) is not int or payload['deadline_counter_ns'] != claim.deadline_counter_ns):
            return 2
        validate_private(scope, payload['sessions'])
        write_export(workspace.path('discovery-launch-' + record.review_id + '.json'), canonical_bytes(claim))
        result = Observation(payload).run()
        output = canonical_bytes(result)
        if contains_private(output, payload['sessions']): return 2
        sys.stdout.buffer.write(output)
        return 0
    except Exception:
        return 2


if __name__ == '__main__':
    sys.exit(main())
