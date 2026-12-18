"""0.24.0: what a human QA reader found that the build's own checks missed: every head meta tag in seodiff.py (missing,
different or empty), <img> without width and height and ticket or step labels in code comments in self-check.py, and
in forms-check.py the forms found by the site's own class and the no-JavaScript lead source a real browser sends."""
import contextlib
import http.server
import io
import json
import os
import re
import tempfile
import threading
import unittest
import urllib.parse
from unittest import mock

import test_forms_check as fc
import test_qa_tools as qa
import test_self_check as sc
from helpers import load, run

SEODIFF = 'scripts/parity/seodiff.py'
SELF_CHECK = 'scripts/report/self-check.py'
FORMS_CHECK = 'scripts/report/forms-check.py'


def head(metas):
    tags = ''.join(f'<meta {k}="{n}" content="{v}">' for k, n, v in metas)
    return (f'<!doctype html><html><head><meta charset="utf-8"><title>Home</title>{tags}'
            '<link rel="canonical" href="BASE/"></head><body><main>Hi</main></body></html>')


REF_META = [('name', 'description', 'Plumbing in town'), ('name', 'author', 'Acme'),
            ('http-equiv', 'X-UA-Compatible', 'IE=edge'), ('property', 'og:title', 'Home'),
            ('property', 'og:image', 'BASE/og.png'), ('property', 'article:published_time', '2024-01-01'),
            ('name', 'twitter:card', 'summary')]


class SeoDiffMeta(unittest.TestCase):
    """Every head meta tag: name=, property= (og:, article:), http-equiv and twitter:, by value."""

    def diff(self, ref_meta, wp_meta):
        ref, rb = qa.serve({'/': head(ref_meta)})
        wp, wb = qa.serve({'/': head(wp_meta)})
        try:
            return run(SEODIFF, rb, wb, '/', '-v')
        finally:
            for s in (ref, wp):
                s.shutdown()
                s.server_close()

    def test_same_meta_is_same(self):
        r = self.diff(REF_META, REF_META)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('/: SAME', r.stdout)

    def test_missing_different_and_empty_tags(self):
        wp = [('name', 'description', 'Plumbing in town'), ('property', 'og:title', 'Home page'),
              ('property', 'og:image', ''), ('name', 'twitter:card', 'summary')]
        r = self.diff(REF_META, wp)
        self.assertEqual(r.returncode, 1, r.stdout)
        line = next(x for x in r.stdout.splitlines() if x.startswith('/: DIFF'))
        for key in ('article:published_time', 'author', 'http-equiv:x-ua-compatible', 'og:image (empty)', 'og:title'):
            self.assertIn(key, line, r.stdout)
        self.assertIn('author: ["Acme"] | "<missing>"', r.stdout)

    def test_empty_on_both_sides_is_still_found(self):
        meta = REF_META + [('property', 'og:description', '')]
        r = self.diff(meta, meta)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('/: DIFF og:description (empty)', r.stdout)
        self.assertIn('og:description: empty content on WordPress', r.stdout)


def theme_file(root, rel, text):
    p = os.path.join(root, 'wp-content', 'themes', 'acme', rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='') as fh:
        fh.write(text)


TEMPLATE = sc.GUARD + ('?>\n<div class="hero">\n<img src="<?php echo esc_url( $u ); ?>" alt="Hero">\n'
                       '<img src="a.png" width="10" height="10" alt="">\n'
                       '<img src="b.png" <?php echo $dims; ?> alt="">\n</div>\n')
COMMENTS_BAD = sc.GUARD + ("// ABC-T12: the header fix.\n$a = 1; /* Phase 2 only. */\n# step 4\n"
                           "// P3 form check.\n$b = 2; // Done for ABCD-123\n?>\n<!-- task 7 hero -->\n<?php\n")
COMMENTS_OK = sc.GUARD + ("$label = 'P3'; // Keeps the label short because the card is narrow.\n"
                          "echo \"Step 4 of 5 and ABC-T12\"; /* UTF-8 bytes: the mail header needs them. */\n"
                          "$url = 'https://example.com/#phase-2';\n"
                          "?>\n<p>Phase 2 starts soon, don't wait.</p>\n<?php\n")


class SelfCheckImgAndComments(unittest.TestCase):
    def lines(self, root, rule, *extra):
        r = run(SELF_CHECK, root, '-v', *extra)
        return r, [x for x in r.stdout.splitlines() if x.startswith(rule + ': ')]

    def test_img_without_width_and_height_in_a_template(self):
        root = sc.site(False)
        theme_file(root, 'template-parts/hero.php', TEMPLATE)
        r, lines = self.lines(root, 'img-dims')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('img-dims', r.stdout.splitlines()[0])
        self.assertEqual([x.split(': ')[1] for x in lines], ['template-parts/hero.php:9'], r.stdout)

    def test_img_with_both_attributes_is_clean(self):
        root = sc.site(False)
        theme_file(root, 'template-parts/hero.php', TEMPLATE.replace('alt="Hero"', 'width="1" height="1" alt="Hero"'))
        r, lines = self.lines(root, 'img-dims')
        self.assertEqual(lines, [], r.stdout)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_img_in_the_rendered_home_page(self):
        home = ('<html><body><img src="/a.png" alt=""><img src="/b.png" width="4" height="3" alt="">'
                '<img src="/c.svg" style="display:block;height:24px;width:auto" alt=""></body></html>')
        site, base = qa.serve({'/': home})
        try:
            root = sc.site(False)
            r, lines = self.lines(root, 'img-dims', '--url', base)
        finally:
            site.shutdown()
            site.server_close()
        self.assertEqual(len(lines), 1, r.stdout)
        self.assertTrue(lines[0].startswith(f'img-dims: {base}/: <img src="/a.png"> has no width and height'), lines)

    def test_ticket_and_step_labels_in_comments(self):
        root = sc.site(False)
        theme_file(root, 'includes/extra.php', COMMENTS_BAD)
        theme_file(root, 'assets/site.js', "const a = 'P3'; // ABCD-123 done\n/* keeps the menu open */\n")
        theme_file(root, 'assets/site.css', '.a { color: #ABC123; } /* task 7: new colours */\n')
        r, lines = self.lines(root, 'comment-id')
        self.assertEqual(r.returncode, 1, r.stdout)
        where = [x.split(': ')[1] for x in lines]
        self.assertEqual(sorted(where), sorted(['includes/extra.php:7', 'includes/extra.php:8', 'includes/extra.php:9',
                                                'includes/extra.php:10', 'includes/extra.php:11',
                                                'includes/extra.php:13', 'assets/site.js:1', 'assets/site.css:1']),
                         r.stdout)
        self.assertIn('comment-id: includes/extra.php:7: "ABC-T12" in a comment', r.stdout)

    def test_labels_outside_comments_and_why_comments_are_clean(self):
        root = sc.site(False)
        theme_file(root, 'includes/extra.php', COMMENTS_OK)
        theme_file(root, 'assets/site.css', '.a { color: #ABC123; } /* #D3D3D3 keeps the contrast */\n')
        r, lines = self.lines(root, 'comment-id')
        self.assertEqual(lines, [], r.stdout)
        self.assertEqual(r.returncode, 0, r.stdout)


KIT_FORM = re.sub(r'<form action="[^"]*" method="post"\s+class="wpcf7-form[^>]*>',
                  '<form class="contact-form" action="" method="post">', fc.FORM)
NOT_CF7 = KIT_FORM.replace('<input type="hidden" name="_wpcf7" value="12" />', '')


class Gaps(fc.Site):
    def do_GET(self):
        parts = urllib.parse.urlsplit(self.path)
        page = self.server.page
        if parts.path != '/contact/':
            self.send(200, '<html><body>Thanks</body></html>')
        elif page == 'strip' and parts.query:  # a redirect that drops the ad tags
            self.send(301, headers={'Location': '/contact/'})
        else:
            policy = {'policy': 'origin', 'policy-ok': 'strict-origin-when-cross-origin'}.get(page)
            html = {'kitform': KIT_FORM, 'notcf7': NOT_CF7}.get(page, fc.FORM)
            self.send(200, html, {'Referrer-Policy': policy} if policy else None)


def serve(page, form_class=''):
    root = tempfile.mkdtemp(prefix='wp-')
    os.makedirs(os.path.join(root, '_setup', 'mail'))
    if form_class:
        os.makedirs(os.path.join(root, '_plan'))
        with open(os.path.join(root, '_plan', 'site.json'), 'w', encoding='utf-8') as fh:
            json.dump({'form_class': form_class}, fh)
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Gaps)
    server.mode, server.page, server.posted = 'good', page, []
    server.mail_dir = os.path.join(root, '_setup', 'mail')
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class FormsCheckGaps(unittest.TestCase):
    def check(self, page, form_class=''):
        server = serve(page, form_class)
        try:
            url = f'http://127.0.0.1:{server.server_port}/contact/'
            return run(FORMS_CHECK, url, '--mail-dir', server.mail_dir, '--wait', '3', timeout=120), server
        finally:
            server.shutdown()
            server.server_close()

    def test_says_what_the_no_js_check_cannot_see(self):
        r, _ = self.check('policy-ok')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('NOTE Attribution without JavaScript:', r.stdout)
        self.assertIn('PASS Attribution: form 1 lead email has the intent line, Source "Paid Search (Google Ads)"',
                      r.stdout)

    def test_referrer_policy_that_drops_the_tags_fails(self):
        r, server = self.check('policy')
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('Referrer-Policy "origin"', r.stdout)
        self.assertIn('FAIL Attribution: form 1 lead email has Source "Direct"', r.stdout)

    def test_redirect_that_drops_the_tags_fails(self):
        r, _ = self.check('strip')
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('redirected to /contact/ without the ad tags', r.stdout)
        self.assertIn('FAIL Attribution: form 1 lead email has Source "Direct"', r.stdout)

    def test_a_form_with_the_site_class_and_no_cf7_wrapper_is_found(self):
        r, server = self.check('kitform')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('(1 Contact Form 7 forms on the page)', r.stdout)
        self.assertIn('PASS Post without JavaScript: form 1 answers 303 to /thank-you/', r.stdout)
        self.assertEqual(len(server.posted), 2)  # the paid post and the plain visit's

    def test_a_site_class_form_that_is_not_cf7_fails(self):
        r, server = self.check('notcf7', form_class='contact-form')
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('FAIL Form page: form 1 (class "contact-form") has no _wpcf7 field: not a Contact Form 7 form',
                      r.stdout)
        self.assertEqual(server.posted, [])
        r, _ = self.check('notcf7')  # without site.json's form_class: not a lead form at all
        self.assertIn('no Contact Form 7 form found', r.stdout)


class LiveRedirect:
    """urlopen's answer for a local page that redirected to the live site (home = the live domain)."""
    headers = {}

    def __init__(self, req, timeout=None):
        self.url = 'https://www.live-site.example/contact/?' + req.full_url.split('?', 1)[1]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return KIT_FORM.encode()

    def geturl(self):
        return self.url


class FormsCheckLocalAfterRedirects(unittest.TestCase):
    def test_a_redirect_off_the_local_host_sends_no_lead(self):
        mod = load(FORMS_CHECK, 'forms_check_redirect')
        mail = os.path.join(tempfile.mkdtemp(), '_setup', 'mail')
        os.makedirs(mail)
        posted = []

        class Opener:
            def open(self, req, timeout=None):
                posted.append(req.full_url)
                raise OSError('no network in this test')

        buf = io.StringIO()
        with mock.patch.object(mod.urllib.request, 'urlopen', LiveRedirect), \
                mock.patch.object(mod.urllib.request, 'build_opener', lambda *a: Opener()), \
                contextlib.redirect_stdout(buf):
            code = mod.main(['http://site.test/contact/', '--mail-dir', mail, '--wait', '0'])
        self.assertEqual((code, posted), (2, []), buf.getvalue())
        self.assertIn('www.live-site.example, not a local site', buf.getvalue())


if __name__ == '__main__':
    unittest.main()
