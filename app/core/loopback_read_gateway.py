"""Trusted, finite read-only ingress. No import-time effects or approval authority.

The operator supplies exact reviewed paths and a pinned private-pipe transport.
This does not qualify Docker networking, a worker, or generated-code execution.
"""
from __future__ import annotations

import base64
import json
import re
import socket
import subprocess
import threading
import time
from collections.abc import Callable

from app.baseline_contracts import parse_json
from app.product_contracts import ProductError


class ReviewedPrivatePipeRead:
    """Fence the *actual* upstream send with the existing review/claim authority."""

    def __init__(self, workspace, cursor, review_id, resolved_sessions, pipe):
        self.workspace, self.cursor, self.review_id = workspace, cursor, review_id
        self.resolved_sessions, self.pipe = resolved_sessions, pipe

    def __call__(self, path, authorization, seconds, max_bytes=65536):
        from app.application_api_contracts import ApplicationAPIClaimV1
        from app.baseline_contracts import canonical_bytes, validate_model
        from app.core.application_api_discovery import load_review, validate_sessions
        from app.core.baseline_files import read_bounded
        from app.core.lifecycle_service import authority_guards
        with authority_guards(self.workspace.baseline, self.workspace.reviews):
            record, _, scope, _, _ = load_review(self.workspace, self.cursor, self.review_id)
            claim = validate_model(ApplicationAPIClaimV1, parse_json(read_bounded(
                self.workspace.path('application-api-claim-' + record.review_id + '.json'))))
            launched = validate_model(ApplicationAPIClaimV1, parse_json(read_bounded(
                self.workspace.path('application-api-launch-' + record.review_id + '.json'))))
            if canonical_bytes(claim.review) != canonical_bytes(record) or canonical_bytes(launched) != canonical_bytes(claim):
                raise ProductError('GATEWAY_ORIGINAL_LAUNCH_REQUIRED')
            remaining = (claim.deadline_counter_ns - time.perf_counter_ns()) / 1e9
            if remaining <= 0:
                raise ProductError('GATEWAY_ORIGINAL_DEADLINE')
            if self.workspace.path('application-api-result-' + record.review_id + '.json').exists():
                raise ProductError('GATEWAY_ATTEMPT_TERMINAL')
            # Supplied from the original post-claim resolver's memory cache only;
            # this callable must never discover or refresh a credential.
            sessions = self.resolved_sessions()
            validate_sessions(scope, sessions)
            matches = [s for s in sessions if s['header_value'] == authorization]
            if (len(matches) != 1 or matches[0]['expires_at'] <= time.time()
                    or not any(r.actor_ref == matches[0]['actor_ref'] and r.path == path for r in scope.reads)):
                raise ProductError('GATEWAY_SESSION_AUDIENCE_DENIED')
            return self.pipe(path, authorization, min(seconds, remaining), max_bytes)


class PrivatePipeRead:
    """One helper invocation per GET; no shell, credentials in args, or retries."""

    def __init__(self, command: tuple[str, ...], environment: dict[str, str]):
        self.command = command
        self.environment = environment

    def __call__(self, path: str, authorization: str, seconds: float, max_bytes=65536) -> tuple[int, list, bytes]:
        try:
            result = subprocess.run(self.command, input=json.dumps(
                {'path': path, 'authorization': authorization, 'max_bytes': max_bytes}).encode(),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=self.environment,
                timeout=min(5, seconds), shell=False)
            if result.returncode or result.stderr or len(result.stdout) > 110000:
                raise ValueError()
            def unique(pairs):
                value = {}
                for key, item in pairs:
                    if key in value: raise ValueError()
                    value[key] = item
                return value
            # The fixed IPC permits a 64-KiB body encoded as base64. M0's
            # requirement-text scalar limit is intentionally not this wire limit.
            value = json.loads(result.stdout, object_pairs_hook=unique)
            if (type(value) is not dict or set(value) != {'status', 'headers', 'body'}
                    or type(value['status']) is not int or not 100 <= value['status'] <= 599
                    or type(value['body']) is not str or type(value['headers']) is not list
                    or len(value['headers']) > 100):
                raise ValueError()
            for row in value['headers']:
                if (type(row) is not list or len(row) != 2 or any(type(v) is not str for v in row)
                        or not re.fullmatch(r'[A-Za-z0-9-]+', row[0])
                        or any(ord(c) < 32 or ord(c) > 126 for c in row[1])):
                    raise ValueError()
            if sum(len(k) + len(v) for k, v in value['headers']) > 8192:
                raise ValueError()
            body = base64.b64decode(value['body'], validate=True)
            if type(max_bytes) is not int or not 1 <= max_bytes <= 65536 or len(body) > max_bytes:
                raise ValueError()
            return value['status'], value['headers'], body
        except Exception:
            raise ProductError('GATEWAY_PIPE_FAILED_NO_RETRY') from None


class LoopbackReadGateway:
    """Single-connection HTTP/1 ingress; fixed loopback, finite independent limits."""

    def __init__(self, paths: tuple[str, ...], forward: Callable,
                 *, port: int = 43000, seconds: int = 30):
        if (type(paths) is not tuple or len(paths) != 2 or paths[0] != '/api/user'
                or not re.fullmatch(r'/api/articles/[A-Za-z0-9_-]{1,256}', paths[1])
                or type(seconds) is not int or not 1 <= seconds <= 30
                or type(port) is not int or not 0 <= port <= 65535):
            raise ProductError('GATEWAY_REVIEWED_PATHS_REQUIRED')
        self.paths, self.forward = paths, forward
        self.deadline = time.monotonic() + seconds
        self.requests = self.connections = self.response_bytes = 0
        self.stop_code = 'GATEWAY_STOPPED'
        self.stopped = threading.Event()
        self.dispatch_lock = threading.RLock()
        self.active_client = None
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            # Never reuse a foreign listener or bind to a wildcard/IPv6 address.
            if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            self.socket.bind(('127.0.0.1', port))
            self.socket.listen(1)
            self.port = self.socket.getsockname()[1]
        except Exception:
            self.socket.close()
            raise ProductError('GATEWAY_LOOPBACK_BIND_FAILED') from None

    def close(self):
        self.stopped.set()
        if self.active_client is not None:
            try: self.active_client.shutdown(socket.SHUT_RDWR)
            except OSError: pass
        try: self.socket.shutdown(socket.SHUT_RDWR)
        except OSError: pass
        self.socket.close()
        # Wait for an already-admitted bounded pipe; no later dispatch can start.
        with self.dispatch_lock:
            pass

    def remaining(self):
        if self.stopped.is_set():
            raise ProductError('GATEWAY_STOPPED')
        seconds = self.deadline - time.monotonic()
        if seconds <= 0:
            raise ProductError('GATEWAY_DEADLINE')
        return seconds

    def receive(self, client):
        raw = bytearray()
        while b'\r\n\r\n' not in raw:
            client.settimeout(min(2, self.remaining()))
            chunk = client.recv(min(1024, 8193 - len(raw)))
            if not chunk or len(raw) + len(chunk) > 8192:
                raise ProductError('GATEWAY_HTTP_DENIED')
            raw.extend(chunk)
        head, body = bytes(raw).split(b'\r\n\r\n', 1)
        lines = head.decode('ascii', 'strict').split('\r\n')
        parts = lines[0].split(' ')
        if (len(parts) != 3 or parts[0] != 'GET' or parts[1] not in self.paths
                or parts[2] not in ('HTTP/1.0', 'HTTP/1.1') or body):
            raise ProductError('GATEWAY_ROUTE_OR_METHOD_DENIED')
        headers = {}
        for line in lines[1:]:
            key, separator, value = line.partition(':')
            key = key.lower()
            if (not separator or key in headers or key not in
                    ('host', 'authorization', 'accept-encoding', 'connection')):
                raise ProductError('GATEWAY_HTTP_DENIED')
            headers[key] = value.strip()
        if (headers.get('host') != f'127.0.0.1:{self.port}'
                or headers.get('accept-encoding', 'identity') != 'identity'
                or headers.get('connection', 'close').lower() != 'close'
                or not re.fullmatch(r'Token [A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+',
                                    headers.get('authorization', ''))):
            raise ProductError('GATEWAY_AUTH_OR_HOST_DENIED')
        return parts[1], headers['authorization']

    def serve(self):
        try:
            while self.requests < 6 and self.connections < 12:
                self.socket.settimeout(self.remaining())
                client, peer = self.socket.accept()
                self.active_client = client
                self.connections += 1
                with client:
                    if peer[0] != '127.0.0.1':
                        raise ProductError('GATEWAY_PEER_DENIED')
                    path, authorization = self.receive(client)
                    available = min(65536, 262144 - self.response_bytes)
                    if available <= 0:
                        raise ProductError('GATEWAY_RESPONSE_BUDGET')
                    # Count before the only upstream effect. Never replay a failure.
                    with self.dispatch_lock:
                        seconds = self.remaining()
                        self.requests += 1
                        status, headers, body = self.forward(path, authorization, seconds, available)
                    self.remaining()
                    self.response_bytes += len(body)
                    if len(body) > 65536 or self.response_bytes > 262144:
                        raise ProductError('GATEWAY_RESPONSE_BUDGET')
                    client.settimeout(self.remaining())
                    # Preserve response metadata for the existing ATS privacy,
                    # download and encoding checks. Only transport framing changes.
                    public_headers = b''.join(f'{k}: {v}\r\n'.encode('ascii') for k, v in headers
                        if k.lower() not in ('content-length', 'transfer-encoding', 'connection'))
                    client.sendall(f'HTTP/1.1 {status} Upstream\r\n'.encode() + public_headers
                        + f'Content-Length: {len(body)}\r\nConnection: close\r\n\r\n'.encode() + body)
                    if status != 200:
                        raise ProductError('GATEWAY_UPSTREAM_REJECTED')
            self.stop_code = 'GATEWAY_REQUEST_LIMIT'
        except ProductError as error:
            self.stop_code = error.code
        except Exception:
            self.stop_code = 'GATEWAY_TRANSPORT_STOPPED'
        finally:
            self.close()
        return dict(code=self.stop_code, requests=self.requests, connections=self.connections,
                    response_bytes=self.response_bytes, attempts_retried=0)
