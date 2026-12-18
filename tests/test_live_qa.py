import http.server
import json
import os
import tempfile
import threading
import time
import unittest
import urllib.parse

from helpers import load, run
from test_branding_0120 import BRANDED, fake_wp

TOOL = 'scripts/report/live-qa.py'
PAGES = {'/': 'Home', '/about/': 'About', '/thank-you/': 'Thanks', '/contact/': 'Contact'}


class Site(http.server.BaseHTTPRequestHandler):
    """A tiny live site: pages, a sitemap, robots.txt, two old links and an image. server.leaky makes it fail."""

    def log_message(self, *args):
        pass

    def send(self, code, body='', ctype='text/html; charset=utf-8', headers=None):
        data = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        p, q = url.path, url.query
        base = f'http://127.0.0.1:{self.server.server_port}'
        leaky = self.server.leaky
        if p in PAGES:
            robots = 'noindex, follow' if p == '/thank-you/' else 'index, follow'
            local = '<a href="http://shop.test/old/">old</a>' if leaky else ''
            # 0.12.0: the agency badge in the footer (the leaky site has none).
            local += '' if leaky else ('<footer><a href="https://agency.example/" data-shop-badge="agency">'
                                       '<img src="/badge.svg" alt="Agency"></a></footer>')
            if p == '/contact/':  # a CF7 form; the clean site loads reCAPTCHA, the leaky one has no keys
                local += '<form class="wpcf7-form init"></form>' + (
                    '' if leaky else '<script src="https://www.google.com/recaptcha/api.js?render=abc&ver=3.0"></script>')
                # 0.21.0: the attribution scripts on a form page (the leaky site has none).
                local += '' if leaky else ('<script id="acme-attribution-js-before">window.acmeAttributionConfig={};'
                                           '</script><script src="/wp-content/themes/acme/assets/attribution.js?ver=1">'
                                           '</script><script src="/wp-content/themes/acme/assets/attribution-lead.js'
                                           '?ver=1"></script>')
            # 0.21.0: assets and og:image (the leaky site: a missing image, no og:image).
            assets = ('<link rel="stylesheet" href="/style.css?ver=1"><script src="/app.js" defer></script>'
                      + ('' if leaky else f'<meta property="og:image" content="{base}/og.jpg">'))
            local += '<img src="/missing.png" alt="">' if leaky else ''
            self.send(200, f'<!doctype html><html><head><title>{PAGES[p]}</title>'
                           f'<meta name="description" content="{PAGES[p]} page">'
                           f'<meta name="robots" content="{robots}"><link rel="canonical" href="{base}{p}">{assets}'
                           f'</head><body><h1>{PAGES[p]}</h1>{local}</body></html>')
        elif p in ('/badge.svg', '/style.css', '/app.js', '/og.jpg'):
            self.send(200, 'x', {'/badge.svg': 'image/svg+xml', '/style.css': 'text/css', '/app.js': 'text/javascript',
                                 '/og.jpg': 'image/jpeg'}[p])
        elif p.startswith('/slow/'):
            time.sleep(0.5)
            self.send(200, 'slow')
        elif p == '/old-page/':
            self.send(301, headers={'Location': base + '/about/' + ('?' + q if q else '')})
        elif p == '/old-drops-query/':
            self.send(301, headers={'Location': base + '/about/'})
        elif p == '/robots.txt':
            self.send(200, f'User-agent: *\nDisallow:\n\nSitemap: {base}/sitemap_index.xml\n', 'text/plain')
        elif p == '/sitemap_index.xml':
            self.send(200, f'<sitemapindex><sitemap><loc>{base}/page-sitemap.xml</loc></sitemap></sitemapindex>',
                      'application/xml')
        elif p == '/page-sitemap.xml':
            self.send(200, f'<urlset><url><loc>{base}/</loc></url><url><loc>{base}/about/</loc></url></urlset>',
                      'application/xml')
        elif p == '/hero.jpg':
            webp = 'image/webp' in self.headers.get('Accept', '')
            self.send(200, 'img', 'image/webp' if webp else 'image/jpeg', {'Vary': 'Accept'})
        elif p == '/handoff.md' and leaky:
            self.send(200, '# notes', 'text/markdown')
        elif p == '/_plan/':
            self.send(403, 'Forbidden')
        else:
            self.send(404, '<html><head><meta name="robots" content="noindex"></head><body>Not found</body></html>')

    def do_POST(self):  # 0.22.0: the comment endpoint, off on the clean site, open on the leaky one
        if self.server.leaky:
            self.send(200, '')
        else:
            self.send(403, 'Comments are off on this site.', 'text/plain; charset=utf-8')


class Source(Site):
    """The source site for --source: the same head tags (server.leaky: the about page's title differs)."""

    def do_GET(self):
        p = urllib.parse.urlsplit(self.path).path
        if p not in PAGES:
            self.send(404, 'Not found')
            return
        title = 'About us' if p == '/about/' and self.server.leaky else PAGES[p]
        robots = 'noindex' if p == '/thank-you/' else 'index, follow'
        self.send(200, f'<html><head><title>{title}</title><meta name="description" content="{PAGES[p]} page">'
                       f'<meta name="robots" content="{robots}"><link rel="canonical" href="https://old.example{p}">'
                       f'</head><body><h1>{PAGES[p]}</h1></body></html>')


def serve(leaky, handler=Site):
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    server.leaky = leaky
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class LiveQa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clean, cls.leaky = serve(False), serve(True)
        cls.source, cls.source_off = serve(False, Source), serve(True, Source)
        cls.tmp = tempfile.mkdtemp(prefix='liveqa-')
        cls.redirects = os.path.join(cls.tmp, 'redirects.json')
        with open(cls.redirects, 'w', encoding='utf-8') as fh:
            json.dump([{'from': '/old-page/', 'to': '/about/'}, {'from': '^/old(/.*)?$', 'to': '/', 'regex': True}], fh)

    @classmethod
    def tearDownClass(cls):
        for s in (cls.clean, cls.leaky, cls.source, cls.source_off):
            s.shutdown()
            s.server_close()

    def qa(self, server, *args):
        site = f'http://127.0.0.1:{server.server_port}'
        r = run(TOOL, site, '-', *args, '--delay', '0', '--timeout', '5', timeout=120)
        return r, r.stdout

    def test_clean_site_all_pass(self):
        out_json = os.path.join(self.tmp, 'clean.json')
        r, out = self.qa(self.clean, '--redirects', self.redirects, '--routes', '/,/about/', '--image', '/hero.jpg',
                         '--json', out_json, '--wp', fake_wp(self.tmp, BRANDED))
        self.assertEqual(r.returncode, 0, out + r.stderr)
        self.assertIn('PASS Pages: 3 pages checked, each answers 200', out)
        self.assertIn('PASS Missing page: a made-up path answers 404 twice', out)
        self.assertIn('PASS Old links: 1 old URLs checked, each one 301 to the right page, query kept', out)
        self.assertIn('NOTE Old links: regex rule', out)
        self.assertIn('PASS Private files: 22 private paths checked, none is public', out)
        self.assertIn('PASS WebP:', out)
        self.assertIn('SKIP Host rules', out)
        self.assertIn('PASS Agency badge: 3 pages checked, each has the agency badge, linked', out)
        self.assertIn('PASS Branded emails: 2 emails and auto-replies use the branded HTML template', out)
        # 0.21.0 rows
        self.assertIn('PASS Assets: 3 files (images, CSS, JS) on 3 pages, each answers 200', out)
        self.assertIn('SKIP Mixed content: the site is not https', out)
        self.assertIn('PASS Social image: 2 pages checked, each has an og:image that loads', out)
        self.assertIn('NOTE Form attribution: no Contact Form 7 form on the checked pages', out)
        self.assertTrue(out.rstrip().splitlines()[-2].startswith('RESULT: ALL PASS'), out)
        with open(out_json, encoding='utf-8') as fh:
            data = json.load(fh)
        self.assertEqual(data['result'], 'ALL PASS')
        self.assertEqual(data['fail_count'], 0)

    def test_problems_fail(self):
        bad = os.path.join(self.tmp, 'bad.json')
        with open(bad, 'w', encoding='utf-8') as fh:
            json.dump([{'from': '/old-drops-query/', 'to': '/about/'}, {'from': '/never-set/', 'to': '/about/'}], fh)
        r, out = self.qa(self.leaky, '--redirects', bad, '--routes', '/,/about/,/gone/')
        self.assertEqual(r.returncode, 1, out)
        self.assertIn('FAIL Pages: /gone/ answers 404 (expected 200)', out)
        self.assertIn('FAIL Old links: /old-drops-query/?utm_source=qa goes to /about/: the query string is lost', out)
        self.assertIn('FAIL Old links: /never-set/ answers 404 (expected 301 to /about/)', out)
        self.assertIn('FAIL Private files: /handoff.md is public (200)', out)
        self.assertIn('FAIL Local leftovers: / still links to a local address: http://shop.test', out)
        self.assertIn('FAIL Agency badge: / no agency badge in the footer', out)
        self.assertIn('FAIL Branded emails: not checked: pass --wp', out)
        self.assertRegex(out, r'RESULT: \d+ FAIL')

    def test_hidden_flips_robots(self):
        r, out = self.qa(self.clean, '--routes', '/', '--hidden', '-v')
        self.assertEqual(r.returncode, 1, out)
        self.assertIn('robots.txt does not block everything', out)
        self.assertIn('FAIL Search engines: / robots meta is index, expected noindex', out)
        self.assertIn('PASS Search engines: /thank-you/ noindex', out)
        self.assertIn('PASS Private files: /_plan/ answers 403', out)

    def test_recaptcha_on_form_pages(self):
        r, out = self.qa(self.clean, '--routes', '/,/contact/', '--skip', 'seo')
        self.assertIn('PASS reCAPTCHA: 1 form pages checked, each loads the reCAPTCHA script', out)
        r, out = self.qa(self.leaky, '--routes', '/contact/', '--skip', 'seo,local,private')
        self.assertIn('FAIL reCAPTCHA: /contact/ has a form but no reCAPTCHA script', out)
        r, out = self.qa(self.clean, '--routes', '/contact/', '--hidden', '--skip', 'seo')
        self.assertIn('FAIL reCAPTCHA: /contact/ loads reCAPTCHA: staging gets no keys', out)
        r, out = self.qa(self.clean, '--routes', '/', '--skip', 'seo')
        self.assertIn('NOTE reCAPTCHA: no Contact Form 7 form', out)

    def test_new_rows_0210(self):
        src = f'http://127.0.0.1:{self.source.server_port}'
        r, out = self.qa(self.clean, '--routes', '/,/contact/', '--source', src, '--skip', 'about')
        self.assertIn('Unknown --skip name: about', out)
        r, out = self.qa(self.clean, '--routes', '/,/contact/', '--source', src, '--skip', 'branding,private')
        self.assertIn('PASS Form attribution: 1 form pages checked, each loads the attribution scripts', out)
        self.assertIn('PASS SEO vs source: 4 pages checked, title, description, canonical and robots as the source',
                      out)
        off = f'http://127.0.0.1:{self.source_off.server_port}'
        r, out = self.qa(self.clean, '--routes', '/about/', '--source', off, '--skip', 'branding,private')
        self.assertIn('FAIL SEO vs source: /about/ title "About" (the source: "About us")', out)
        r, out = self.qa(self.leaky, '--routes', '/,/contact/', '--skip', 'branding,private,local,seo,pages', '-v')
        self.assertEqual(r.returncode, 1, out)
        self.assertIn('FAIL Assets: /missing.png answers 404 (on /)', out)
        self.assertIn('FAIL Social image: / has no og:image', out)
        self.assertIn('FAIL Form attribution: /contact/ has a form but not the attribution scripts', out)

    def test_mixed_content(self):
        m = load(TOOL)
        page = ('<img src="http://cdn.example/a.png" srcset="https://x/1.png 1x, http://x/2.png 2x">'
                '<a href="http://example.org/">a link is fine</a><link rel="stylesheet" href="http://x/s.css">'
                '<script src="//x/ok.js"></script><iframe src="http://maps.example/"></iframe>')
        self.assertEqual(m.mixed_content(page), ['http://cdn.example/a.png', 'http://x/2.png', 'http://x/s.css',
                                                 'http://maps.example/'])

    def test_requests_run_in_parallel(self):
        m = load(TOOL)
        base = f'http://127.0.0.1:{self.clean.server_port}/slow/'
        c = m.Client(0, 5, workers=4)
        start = time.time()
        got = c.get_many([base + str(i) for i in range(8)])
        took = time.time() - start
        self.assertEqual([r.status for r in got.values()], [200] * 8)
        self.assertLess(took, 2.5, f'8 slow pages took {took:.1f} s: not parallel')

    def test_helpers(self):
        m = load(TOOL)
        self.assertTrue(m.covers('www.example.com', ['example.com', '*.example.com']))
        self.assertFalse(m.covers('example.com', ['*.example.com']))
        self.assertTrue(m.LOCAL_RE.search('src="http://site.test/a.png"'))
        self.assertTrue(m.LOCAL_RE.search('"url":"https:\\/\\/localhost:8080\\/"'))
        self.assertFalse(m.LOCAL_RE.search('https://example.com/test/ and site.tester.com'))
        self.assertTrue(m.robots_meta('<meta content="noindex, follow" name="ROBOTS">', {}))
        self.assertEqual(m.canonical("<link href='https://a.com/x/' rel='canonical'>"), 'https://a.com/x/')


if __name__ == '__main__':
    unittest.main()


class LeadsCheck(unittest.TestCase):
    """0.9.4: leads-check.py proves the endpoint and key with a GET and never prints the key."""

    KEY = 'lk_live_DUMMY_never_printed_42'

    @classmethod
    def setUpClass(cls):
        key = cls.KEY

        class Portal(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                ok_path = self.path == '/ingest/demo'
                code = 404 if not ok_path else (200 if self.headers.get('Authorization') == 'Bearer ' + key else 401)
                self.send_response(code)
                self.end_headers()

            def do_POST(self):
                self.server.posted = True
                self.send_response(500)
                self.end_headers()

        cls.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Portal)
        cls.server.posted = False
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def check(self, path, key):
        return run('scripts/report/leads-check.py', '--endpoint', self.base + path, env={'KITWP_LEADS_KEY': key})

    def test_answers(self):
        ok = self.check('/ingest/demo', self.KEY)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertTrue(ok.stdout.startswith('OK leads-check:'), ok.stdout)
        wrong = self.check('/ingest/demo', 'lk_live_wrong_key')
        self.assertEqual(wrong.returncode, 1)
        self.assertIn('HTTP 401: the key is wrong', wrong.stdout)
        missing = self.check('/ingest/nope', self.KEY)
        self.assertIn('HTTP 404: no project at this endpoint', missing.stdout)
        for r in (ok, wrong, missing):
            self.assertNotIn('DUMMY_never_printed', r.stdout + r.stderr)
            self.assertNotIn('lk_live_wrong_key', r.stdout + r.stderr)
        self.assertFalse(self.server.posted, 'leads-check must never POST')

    def test_needs_https(self):
        r = run('scripts/report/leads-check.py', '--endpoint', 'http://portal.example.org/ingest/x',
                env={'KITWP_LEADS_KEY': self.KEY})
        self.assertEqual(r.returncode, 2)
        self.assertNotIn('DUMMY', r.stdout + r.stderr)
