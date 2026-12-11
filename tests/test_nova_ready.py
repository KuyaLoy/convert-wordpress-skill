"""nova-ready.py: the live site's REST API, application passwords, the bridge's recovery endpoint and the user's role,
read-only against a local server; the lead alone confirms Nova, so nothing shipped claims it."""
import http.server
import json
import os
import re
import sys
import tempfile
import threading
import unittest
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # also runs as tests.test_nova_ready
from helpers import KIT, load, run  # noqa: E402

TOOL = 'scripts/report/nova-ready.py'
RECOVERY = '/wp-content/mu-plugins/bridge-recovery/recover.php'  # any path: the real one stays in the profile
CLAIM = re.compile(r'nova (is )?connected', re.I)


def index(app_passwords=True):
    auth = {'application-passwords': {'endpoints': {'authorization': '/wp-admin/authorize-application.php'}}}
    return json.dumps({'name': 'Site', 'namespaces': ['oembed/1.0', 'wp/v2'],
                       'authentication': auth if app_passwords else []})


class Site(http.server.BaseHTTPRequestHandler):
    """Each first path segment is a fixture: /ok, /noapp (no application passwords), /rest403, /norecovery."""

    def log_message(self, *args):
        pass

    def send(self, code, body, ctype='application/json'):
        data = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        mode, _, rest = url.path.lstrip('/').partition('/')
        rest = '/' + rest
        rest_call = rest == '/wp-json/' or (rest == '/' and url.query == 'rest_route=/')
        if rest_call:
            if mode == 'rest403':
                self.send(403, '<html>Forbidden</html>', 'text/html')
            else:
                self.send(200, index(mode != 'noapp'))
        elif rest == RECOVERY and mode != 'norecovery':
            self.send(400, '{"error":"missing token"}')
        else:
            self.send(404, '<html>Not found</html>', 'text/html')


FAKE_WP = '''import sys
login = sys.argv[sys.argv.index('get') + 1]
print('administrator' if login == 'boss' else 'editor')
'''


class NovaReady(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Site)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.tmp = tempfile.mkdtemp(prefix='nova-')
        fake = os.path.join(cls.tmp, 'fake_wp.py')
        with open(fake, 'w', encoding='utf-8') as fh:
            fh.write(FAKE_WP)
        cls.wp = f'"{sys.executable}" "{fake}"'.replace('\\', '/')
        cls.profile = os.path.join(cls.tmp, 'profile.local.json')
        with open(cls.profile, 'w', encoding='utf-8') as fh:
            json.dump({'developer': 'Dana', 'extra_plugins': [{'name': 'Bridge', 'live_note': 'keep '
                                                                 + RECOVERY[1:] + ' reachable'}]}, fh)
        cls.outputs = []

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def check(self, mode, *args):
        r = run(TOOL, f'http://127.0.0.1:{self.server.server_port}/{mode}', *args, timeout=120)
        self.outputs.append(r.stdout + r.stderr)
        self.assertEqual(r.stderr, '')
        return r, r.stdout.splitlines()

    def test_all_ok(self):
        r, lines = self.check('ok', '--profile', self.profile, '-v')
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(lines[0], 'OK nova-ready: 0 found')
        self.assertIn('rest: ok: /wp-json/ answers the REST index (2 namespaces)', lines)
        self.assertIn(f'recovery: ok: {RECOVERY} answers 400', lines)
        self.assertEqual(lines[-1], 'Nova: Dana connects and confirms.')

    def test_no_application_passwords_on_http(self):
        r, lines = self.check('noapp')
        self.assertEqual(r.returncode, 1)
        self.assertEqual(lines[0], 'FAIL nova-ready: 1 found (app-passwords)')
        cause = lines[1]
        self.assertTrue(cause.startswith('app-passwords: the REST index has no application-passwords: '), cause)
        self.assertLess(cause.index('not on HTTPS'), cause.index('Wordfence'))
        self.assertIn('wp_is_application_passwords_available', cause)
        self.assertEqual(lines[-1], 'Nova: the lead connects and confirms.')

    def test_no_application_passwords_on_https_names_wordfence_first(self):
        mod = load(TOOL)
        out = []
        mod.check_app_passwords({'authentication': [], '_final': 'https://example.com/wp-json/'}, out, [])
        self.assertEqual(len(out), 1)
        self.assertNotIn('HTTPS', out[0][2])
        self.assertIn('look for: Wordfence', out[0][2])

    def test_rest_blocked(self):
        r, lines = self.check('rest403')
        self.assertEqual(r.returncode, 1)
        self.assertEqual(lines[0], 'FAIL nova-ready: 1 found (rest)')
        self.assertTrue(lines[1].startswith('rest: /wp-json/ answers 403: REST API blocked by a security plugin'))
        self.assertIn('Wordfence', lines[1])
        self.assertIn('firewall/WAF', lines[1])

    def test_recovery_only_with_a_path(self):
        r, lines = self.check('ok', '-v')
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('recovery: not checked (no path: --recovery-path or --profile)', lines)
        self.assertFalse([x for x in lines if x.startswith('recovery: ok')])

    def test_recovery_missing(self):
        r, lines = self.check('norecovery', '--recovery-path', RECOVERY[1:])
        self.assertEqual(r.returncode, 1)
        self.assertEqual(lines[0], 'FAIL nova-ready: 1 found (recovery)')
        self.assertTrue(lines[1].startswith(f'recovery: {RECOVERY} answers 404: '), lines[1])

    def test_role(self):
        r, lines = self.check('ok', '--wp', self.wp, '--user', 'boss', '-v')
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('role: ok: boss is an administrator', lines)
        r, lines = self.check('ok', '--wp', self.wp, '--user', 'client')
        self.assertEqual(r.returncode, 1)
        self.assertEqual(lines[0], 'FAIL nova-ready: 1 found (role)')
        self.assertIn("role: editor: Nova's user needs the Administrator role", lines)
        r, lines = self.check('ok', '--wp', self.wp)
        self.assertEqual(r.returncode, 0)
        self.assertIn('role: not checked (no --user)', lines)

    def test_unreachable_is_a_finding(self):
        import socket
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
        s.close()  # nothing listens here now
        r = run(TOOL, f'http://127.0.0.1:{port}', timeout=120)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout.splitlines()[0], 'FAIL nova-ready: 1 found (connect)')

    def test_zz_never_claims_nova_is_connected(self):
        for out in self.outputs:
            self.assertIsNone(CLAIM.search(out), out)
        for d, dirs, names in os.walk(KIT):
            dirs[:] = [x for x in dirs if x not in ('.git', 'tests', 'node_modules')]
            for n in names:
                with open(os.path.join(d, n), encoding='utf-8', errors='ignore') as fh:
                    self.assertIsNone(CLAIM.search(fh.read()), os.path.join(d, n))


if __name__ == '__main__':
    unittest.main()
