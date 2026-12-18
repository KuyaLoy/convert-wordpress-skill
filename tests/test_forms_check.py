"""0.21.0: forms-check.py proves a lead form in one run on a local site: the post without JavaScript gets the 303 to
/thank-you/, the email and the auto-reply are the branded HTML template, the lead email has the attribution lines.
It posts a test lead, so it refuses any host that is not local."""
import http.server
import os
import random
import tempfile
import threading
import time
import unittest
import urllib.parse

from helpers import run

TOOL = 'scripts/report/forms-check.py'

FORM = '''<!doctype html><html><head><title>Contact</title></head><body><main><h1>Contact</h1>
<div class="wpcf7 no-js" id="wpcf7-f12-o1"><form action="/contact/#wpcf7-f12-o1" method="post"
 class="wpcf7-form init" aria-label="Contact form" novalidate="novalidate" data-status="init" enctype="multipart/form-data">
<fieldset class="hidden-fields-container"><input type="hidden" name="_wpcf7" value="12" />
<input type="hidden" name="_wpcf7_unit_tag" value="wpcf7-f12-o1" /></fieldset>
<input type="hidden" name="source" value="Contact page" />
<label class="hp" aria-hidden="true">Leave this empty<span class="wpcf7-form-control-wrap" data-name="company">
<input size="40" class="wpcf7-form-control wpcf7-text" autocomplete="off" tabindex="-1" value="" type="text" name="company" /></span></label>
<input class="wpcf7-form-control wpcf7-text wpcf7-validates-as-required" aria-required="true" type="text" name="name" value="" />
<input class="wpcf7-form-control wpcf7-tel wpcf7-validates-as-required" aria-required="true" type="tel" name="phone" />
<input class="wpcf7-form-control wpcf7-email" type="email" name="email" />
<select class="wpcf7-form-control wpcf7-select wpcf7-validates-as-required" aria-required="true" name="service">
<option value="">Select a service</option><option value="Repairs">Repairs</option></select>
<textarea class="wpcf7-form-control wpcf7-textarea" name="msg"></textarea>
<button type="submit" class="btn">Send</button></form></div></main></body></html>'''


def mail(body_rows, branded=True):
    logo = '<a href="http://site.test/"><img src="http://site.test/logo.png" alt="Site"></a>' if branded else ''
    badge = '<a href="https://agency.example/"><img src="http://site.test/badge.png" alt="Agency"></a>' if branded else ''
    return ('<!--\nTo: admin@site.test\nSubject: New enquiry\n-->\n<!DOCTYPE html><html><body><table><tr><td>'
            f'{logo}</td></tr><tr><td>{body_rows}</td></tr><tr><td>{badge}<p>All rights reserved.</p></td></tr>'
            '</table></body></html>')


class Site(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, body='', headers=None):
        data = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        p = urllib.parse.urlsplit(self.path).path
        form = FORM[FORM.index('<div class="wpcf7'):FORM.index('</main>')]
        offsite = form.replace('action="/contact/', 'action="https://www.example.com/contact/')
        page = FORM if self.server.mode != 'offsite' else FORM.replace('</main>', offsite + '</main>')  # local, then off-site
        self.send(200, page if p == '/contact/' else '<html><body>Thanks</body></html>')

    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0))
        data = urllib.parse.parse_qs(self.rfile.read(n).decode())
        self.server.posted.append(data)
        paid = 'gclid=TEST' in self.headers.get('Referer', '')
        good = self.server.mode == 'good'
        source = 'Paid Search (Google Ads)' if paid else 'Direct'
        if data.get('company', [''])[0] or not data.get('name') or data.get('service', [''])[0] != 'Repairs':
            self.send(200, '<div class="wpcf7-response-output">One or more fields have an error.</div>')
            return
        # 0.22.0: what the kit's lead email carries for a post without JavaScript (the Referer's tags).
        landing = self.headers.get('Referer', '')
        campaign = '<tr><td>Campaign:</td><td>Test</td></tr>' if paid else ''
        lead = ('<p>WARM LEAD · Intent 25/100</p><table><tr><td>Name:</td><td>' + data['name'][0] + '</td></tr></table>'
                '<h3>Where this lead came from</h3><table><tr><td>Source:</td><td>' + source + '</td></tr>' + campaign
                + '<tr><td>Landing page:</td><td><a href="' + landing + '">' + landing + '</a></td></tr></table>'
                '<h3>What they did</h3><table><tr><td colspan="2">1 visit</td></tr>'
                '<tr><td>Sent from:</td><td>Contact page</td></tr></table>')
        if self.server.mode == 'oldblock':
            lead += '<table><tr><td colspan="2">Lead Attribution</td></tr><tr><td>Lead Source:</td><td>' + source + \
                    '</td></tr><tr><td>Google Click ID:</td><td>TEST</td></tr></table>'
        if not good and self.server.mode != 'oldblock':
            lead = '<p>Name: ' + data['name'][0] + '</p><p>[_kitk_source]</p>'
        good = good or self.server.mode == 'oldblock'
        stamp = time.strftime('%Y%m%d-%H%M%S') + '-' + '%06x' % random.randrange(16 ** 6)  # as the kit names them
        with open(os.path.join(self.server.mail_dir, stamp + '-a.html'), 'w', encoding='utf-8') as fh:
            fh.write(mail(lead, branded=good))
        if good:
            with open(os.path.join(self.server.mail_dir, stamp + '-b.html'), 'w', encoding='utf-8') as fh:
                fh.write(mail('<p>Thanks for your enquiry.</p>'))
            self.send(303, headers={'Location': f'http://127.0.0.1:{self.server.server_port}/thank-you/'})
        else:
            self.send(200, '<div class="wpcf7-response-output">Please enable JavaScript.</div>')


def serve(mode):
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Site)
    server.mode, server.posted, server.mail_dir = mode, [], tempfile.mkdtemp(prefix='mail-')
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class FormsCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good, cls.bad, cls.offsite, cls.old = serve('good'), serve('bad'), serve('offsite'), serve('oldblock')

    @classmethod
    def tearDownClass(cls):
        for s in (cls.good, cls.bad, cls.offsite, cls.old):
            s.shutdown()
            s.server_close()

    def check(self, server, *args):
        url = f'http://127.0.0.1:{server.server_port}/contact/'
        return run(TOOL, url, '--mail-dir', server.mail_dir, '--wait', '3', *args, timeout=120)

    def test_good_form_all_pass(self):
        r = self.check(self.good)
        out = r.stdout
        self.assertEqual(r.returncode, 0, out + r.stderr)
        self.assertIn('PASS Post without JavaScript: form 1 (Contact form) answers 303 to /thank-you/', out)
        self.assertIn('PASS Branded email: form 1 lead email is the branded HTML template', out)
        self.assertIn('PASS Branded email: form 1 auto-reply is the branded HTML template', out)
        self.assertIn('PASS Attribution: form 1 lead email has the intent line, Source "Paid Search (Google Ads)", '
                      '"Where this lead came from", "What they did" and "Sent from"', out)
        self.assertTrue(out.rstrip().splitlines()[-1].startswith('RESULT: ALL PASS'), out)
        posted = self.good.posted[-1]
        self.assertNotIn('company', {k for k, v in posted.items() if v[0]})  # the honeypot stays empty
        self.assertEqual(posted['_wpcf7'], ['12'])
        self.assertEqual(posted['service'], ['Repairs'])
        self.assertTrue(posted['email'][0].endswith('@example.com'))

    def test_bad_form_fails(self):
        r = self.check(self.bad)
        out = r.stdout
        self.assertEqual(r.returncode, 1, out + r.stderr)
        self.assertIn('FAIL Post without JavaScript: form 1 (Contact form) answers 200: "Please enable JavaScript." '
                      '(expected 303 to /thank-you/)', out)
        self.assertIn('FAIL Branded email: form 1 lead email is not the branded template', out)
        self.assertIn('FAIL Branded email: form 1 no auto-reply', out)
        self.assertIn('FAIL Attribution: form 1 lead email has no intent line', out)
        self.assertRegex(out, r'RESULT: \d+ FAIL')

    def test_live_host_refused(self):
        r = run(TOOL, 'https://www.example.com/contact/', timeout=60)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn('local sites only', r.stdout)

    def test_form_posting_to_another_host_refused(self):  # QA pass 1: the post target is checked, not only the page
        r = self.check(self.offsite)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn('Form 2 posts to www.example.com, not a local site: no test lead sent', r.stdout)
        self.assertEqual(self.offsite.posted, [])  # QA pass 2: the local form 1 sent nothing either

    def test_no_mail_folder_is_a_fail_with_the_fix(self):
        url = f'http://127.0.0.1:{self.good.server_port}/contact/'
        r = run(TOOL, url, '--mail-dir', os.path.join(tempfile.mkdtemp(), 'none'), timeout=60)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('FAIL Branded email: no mail folder', r.stdout)

    def test_a_plain_visit_lead_says_direct(self):  # 0.22.0: the second post, from the page opened with no tags
        r = self.check(self.good)
        self.assertIn('PASS Post without JavaScript: form 1 (Contact form) from a plain visit answers 303 to '
                      '/thank-you/', r.stdout)
        self.assertIn('PASS Attribution: form 1 plain-visit lead email has Source "Direct"', r.stdout)
        self.assertNotIn('gclid', self.good.posted[-1].get('_wpcf7_referer', [''])[0])

    def test_the_old_eleven_row_block_fails(self):
        r = self.check(self.old)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('FAIL Attribution: form 1 lead email has the old "Lead Attribution" table', r.stdout)


if __name__ == '__main__':
    unittest.main()
