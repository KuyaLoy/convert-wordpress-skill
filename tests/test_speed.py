"""0.21.0: speed.py reads PageSpeed Insights through its API: LCP, CLS, INP and the score per URL and strategy. The
optional key (PSI_API_KEY) is never printed; when the API fails the script exits 2 with the browser check line.
A fake API answers here (PSI_ENDPOINT points at it)."""
import http.server
import json
import threading
import unittest
import urllib.parse

from helpers import run

TOOL = 'scripts/report/speed.py'
KEY = 'TESTKEY-0123456789-never-printed'


def answer(strategy):
    lab = {'mobile': (2300.0, 0.02, 310.0, 0.91), 'desktop': (900.0, 0.0, 40.0, 0.99)}[strategy]
    out = {'lighthouseResult': {
        'categories': {'performance': {'score': lab[3]}},
        'audits': {'largest-contentful-paint': {'numericValue': lab[0]},
                   'cumulative-layout-shift': {'numericValue': lab[1]},
                   'total-blocking-time': {'numericValue': lab[2]}}}}
    if strategy == 'mobile':
        out['loadingExperience'] = {'metrics': {'INTERACTION_TO_NEXT_PAINT': {'percentile': 180, 'category': 'FAST'}}}
    return out


class Api(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        self.server.seen.append(q)
        if self.server.fail:
            body, code = json.dumps({'error': {'code': 429, 'message': 'Quota exceeded for key ' + KEY}}), 429
        else:
            body, code = json.dumps(answer(q['strategy'][0])), 200
        data = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def serve(fail):
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Api)
    server.fail, server.seen = fail, []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class Speed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ok, cls.bad = serve(False), serve(True)

    @classmethod
    def tearDownClass(cls):
        for s in (cls.ok, cls.bad):
            s.shutdown()
            s.server_close()

    def speed(self, server, *args, key=''):
        env = {'PSI_ENDPOINT': f'http://127.0.0.1:{server.server_port}/runPagespeed', 'PSI_API_KEY': key}
        return run(TOOL, *args, env=env, timeout=120)

    def test_rows_per_url_and_strategy(self):
        before = len(self.ok.seen)
        r = self.speed(self.ok, 'https://example.com/', 'https://example.com/contact/')
        out = r.stdout
        self.assertEqual(r.returncode, 0, out + r.stderr)
        self.assertIn('mobile  https://example.com/  score 91  LCP 2.3 s (good)  CLS 0.02 (good)  '
                      'INP 180 ms (good, field)', out)
        self.assertIn('desktop  https://example.com/contact/  score 99  LCP 0.9 s (good)  CLS 0.00 (good)  '
                      'INP no field data (TBT 40 ms, lab)', out)
        self.assertIn('RESULT: 4 measured', out)
        self.assertEqual(len(self.ok.seen) - before, 4)
        self.assertEqual(self.ok.seen[-1]['category'], ['performance'])
        self.assertNotIn('key', self.ok.seen[-1])  # no key set: none sent

    def test_key_sent_but_never_printed(self):
        r = self.speed(self.ok, 'https://example.com/', '--strategy', 'mobile', key=KEY)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.ok.seen[-1]['key'], [KEY])
        self.assertNotIn(KEY, r.stdout + r.stderr)

    def test_api_failure_exits_2_with_the_browser_line(self):
        r = self.speed(self.bad, 'https://example.com/', key=KEY)
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 2, out)
        self.assertIn('use the browser check', out)
        self.assertIn('pagespeed.web.dev', out)
        self.assertNotIn(KEY, out)

    def test_bad_url_is_a_usage_error(self):
        r = self.speed(self.ok, 'example.com')
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
