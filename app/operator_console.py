"""Local read-only operator console. Start with python -m app.operator_console."""
from __future__ import annotations

import argparse
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets

from app.core.operator_read_model import OperatorReadModel

STATIC = Path(__file__).parent / 'operator_static'
MODULES = ('app', 'models', 'ui', 'project', 'executions', 'traceability', 'investigations', 'reviews')
ICONS = ('activity', 'arrow-left', 'arrow-right', 'check', 'check-check', 'chevron-down',
    'chevron-right', 'circle-check', 'circle-help', 'circle-minus', 'circle-x', 'clock-3',
    'copy', 'file-code-2', 'file-text', 'filter', 'git-branch', 'layers', 'list-checks',
    'lock-keyhole', 'panel-left', 'search', 'shield-check', 'terminal', 'triangle-alert',
    'workflow', 'x', 'refresh-cw', 'external-link', 'scan-line')
ASSETS = {'/': ('index.html', 'text/html'), '/style.css': ('style.css', 'text/css'),
    **{'/' + name + '.js': (name + '.js', 'text/javascript') for name in MODULES},
    **{'/icons/' + name + '.svg': ('icons/' + name + '.svg', 'image/svg+xml') for name in ICONS}}


class ConsoleServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, port, reader):
        self.reader = reader
        self.session = secrets.token_urlsafe(32)
        super().__init__(('127.0.0.1', port), ConsoleHandler)
        self.origin = 'http://127.0.0.1:' + str(self.server_port)

    def handle_error(self, request, client_address):
        # Never write tracebacks, request targets, bodies or credentials to logs.
        pass


class ConsoleHandler(BaseHTTPRequestHandler):
    server_version = 'ATSConsole'
    sys_version = ''

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, format, *args):
        pass

    def send_error(self, code, message=None, explain=None):
        self.respond(code, b'{"error":"REQUEST_DENIED"}', 'application/json')

    def respond(self, status, raw, mime, cookie=False):
        self.send_response(status)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'")
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
        self.send_header('Connection', 'close')
        if cookie:
            self.send_header('Set-Cookie', 'ats_console=' + self.server.session + '; HttpOnly; SameSite=Strict; Path=/')
        self.end_headers()
        self.wfile.write(raw)
        self.close_connection = True

    def trusted_request(self):
        if (len(self.path) > 256 or self.headers.get_all('Host') != [self.server.origin[7:]]
                or self.headers.get('Origin', self.server.origin) != self.server.origin
                or self.headers.get('Sec-Fetch-Site', 'none') not in ('none', 'same-origin')
                or self.headers.get('Content-Length', '0') != '0' or self.headers.get('Transfer-Encoding')):
            return False
        return True

    def has_session(self):
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get('Cookie', ''))
            return 'ats_console' in cookie and secrets.compare_digest(cookie['ats_console'].value, self.server.session)
        except (ValueError, TypeError):
            return False

    def do_GET(self):
        if not self.trusted_request():
            return self.send_error(403)
        if self.path in ASSETS:
            name, mime = ASSETS[self.path]
            return self.respond(200, (STATIC / name).read_bytes(), mime, cookie=self.path == '/')
        if self.path == '/api/snapshot':
            if not self.has_session():
                return self.send_error(403)
            try:
                value = self.server.reader.snapshot()
            except Exception:
                return self.respond(503, b'{"error":"PRODUCT_STATE_UNAVAILABLE","message":"The project or its review stores could not be verified. No cached success is displayed."}', 'application/json')
            return self.respond(200, json.dumps(value, ensure_ascii=True, allow_nan=False).encode('utf-8'), 'application/json')
        # No file downloads, exports, URL proxy, legacy endpoints or action routes.
        self.send_error(404)

    def deny(self):
        self.send_error(405)

    do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = do_HEAD = do_TRACE = do_CONNECT = deny


def main():
    parser = argparse.ArgumentParser(description='ATS local read-only operator console')
    parser.add_argument('--workspace', required=True, help='Existing trusted local product workspace')
    parser.add_argument('--catalog', default='docs/operator-console/sources.json', help='Local custody manifest index (not execution authority)')
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error('Invalid port')
    server = ConsoleServer(args.port, OperatorReadModel(args.workspace, args.catalog))
    print('ATS operator console: ' + server.origin + ' (read only)', flush=True)
    try:
        server.serve_forever(poll_interval=.2)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
