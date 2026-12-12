"""0.20.0: QA's responsive rows come from scripts/report/responsive.mjs (figma-to-wordpress owns it; this kit carries
the same file): a fixture page with a planted overflow and a tiny tap target gives exit 1 and both rows; no
Playwright gives exit 2 with the FIX line. Temp folders and a local server only."""
import functools
import http.server
import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest

from helpers import path

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Fixture</title>
<style>body{margin:0;font:16px/1.4 Arial,sans-serif}.wide{width:1600px;height:40px;background:#eee}
.tiny{width:10px;height:10px;padding:0;border:0;display:block}</style></head>
<body><main><section data-section="hero"><h1>Fixture</h1><div class="wide">wide</div>
<button class="tiny" aria-label="x"></button></section></main></body></html>
"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def node(args, cwd, env=None):
    return subprocess.run(['node', *args], cwd=cwd, capture_output=True, text=True, encoding='utf-8',
                          errors='replace', env=env or dict(os.environ), timeout=300)


@unittest.skipUnless(shutil.which('node') and shutil.which('npm'), 'node and npm needed')
class Responsive(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='resp-')
        shutil.copy(path('scripts', 'report', 'responsive.mjs'), self.tmp)

    def test_without_playwright_exits_2_with_the_fix_line(self):
        env = dict(os.environ, NODE_PATH='', npm_config_prefix=tempfile.mkdtemp(prefix='npm-prefix-'))
        r = node(['responsive.mjs', '--base', 'http://127.0.0.1:9', '--route', '/'], self.tmp, env)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn('FIX: npm i -g playwright', r.stdout + r.stderr)

    def test_fixture_page_rows(self):
        site = os.path.join(self.tmp, 'site')
        os.makedirs(site)
        with open(os.path.join(site, 'index.html'), 'w', encoding='utf-8') as fh:
            fh.write(PAGE)
        handler = functools.partial(Quiet, directory=site)
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        out = os.path.join(self.tmp, 'out')
        r = node(['responsive.mjs', '--base', f'http://127.0.0.1:{server.server_address[1]}', '--route', '/',
                  '--widths', '390', '--out', out], self.tmp)
        if r.returncode == 2:
            self.skipTest('Playwright or its browser is not on this machine: ' + (r.stdout + r.stderr)[-200:])
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('overflow', r.stdout)
        self.assertIn('tap', r.stdout)
        with open(os.path.join(out, 'responsive.json'), encoding='utf-8') as fh:
            rows = json.load(fh)
        self.assertTrue(rows)

    def test_the_qa_reference_points_to_it(self):
        with open(path('references', 'qa-run.md'), encoding='utf-8') as fh:
            qa = fh.read()
        section = qa.split('## Responsive QA', 1)[1].split('\n## ', 1)[0]
        self.assertIn('_plan/tools/report/responsive.mjs --base', section)
        self.assertNotIn('getBoundingClientRect', section)  # the pasted snippet is gone; its heading points here


if __name__ == '__main__':
    unittest.main()
