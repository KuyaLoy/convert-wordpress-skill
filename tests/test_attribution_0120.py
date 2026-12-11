"""0.12.0: the company attribution standard (eleven labelled fields, in order, in CFDB7 and the posted names a CRM
maps; 0.16.0: the email shows the standard's sections instead, test_attribution_0160), Google Ads Campaign ID, dates in the site's time zone, landing pages with their query, the
connector's live checklist box, and the kit's default form layout (form-layout.mjs)."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

from helpers import path
from test_attribution_0160 import COLUMNS, LABELS, attr, j, posted as post_json, sections, tag

# 0.16.0: the eleven stay the lead record's names and labels (CFDB7, the portal, a CRM mapping); the email shows the
# standard's sections instead (test_attribution_0160).
NAMES = ['lead_source', 'google_ads_campaign_id', 'google_click_id', 'landing_page', 'referrer', 'lead_source_date',
         'form_submitted_from', 'first_touch_source', 'first_visit_date', 'first_touch_landing_page',
         'first_touch_referrer']
# What the browser posts after a visit to /offer/?gad_campaignid=123&gclid=TEST&utm_source=google from Google. The
# site's time zone is Australia/Sydney (UTC+11 in November): 2026-11-25 20:30 UTC is 2026-11-26 there.
TEST_VISIT = {'utm_source': 'google', 'gclid': 'TEST', 'gad_campaignid': '123',
              'landing_page': 'https://example.org/offer/?gad_campaignid=123&gclid=TEST&utm_source=google',
              'referrer': 'https://www.google.com/', 'last_seen': '2026-11-25 20:30',
              'first_source': 'google', 'first_gclid': 'TEST', 'first_gad_campaignid': '123',
              'first_landing_page': 'https://example.org/offer/?gad_campaignid=123&gclid=TEST&utm_source=google',
              'first_referrer': 'https://www.google.com/', 'first_seen': '2026-11-25 20:30'}
PLAIN_VISIT = {'first_landing_page': 'https://example.org/', 'first_seen': '2026-11-26 01:00'}
FORM_PAGE = 'https://example.org/contact/?from=menu'


def posted(fields, referer=FORM_PAGE, plain=None):
    """kitwp_attribution_posted() on a post whose "attribution" field holds these values, as CF7 would run it."""
    return post_json(fields, plain, referer)


def record(post):
    return attr(f'echo json_encode( kitwp_attribution_record( {j(post)} ) );')


def cfdb7(post):
    """kitwp_attribution_cfdb7() as CFDB7 1.4.2 calls it: its data holds only the form's own tags (cfdb7_strict_keys
    is on by default), the attribution comes from the CF7 submission."""
    data = {'cfdb7_status': 'unread', 'your-name': post['your-name']}
    return attr(f'$GLOBALS["posted"] = {j(post)}; echo json_encode( kitwp_attribution_cfdb7( {j(data)} ) );')


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class Standard(unittest.TestCase):
    def test_test_lead_has_the_eleven_in_order_with_values(self):
        values = record(posted(TEST_VISIT))
        self.assertEqual(list(values)[:11], NAMES)
        self.assertEqual(values['lead_source'], 'Paid Search (Google Ads)')  # 0.16.0: the channel label
        self.assertEqual(values['google_ads_campaign_id'], '123')
        self.assertEqual(values['google_click_id'], 'TEST')
        self.assertEqual(values['landing_page'],
                         'https://example.org/offer/?gad_campaignid=123&gclid=TEST&utm_source=google')
        self.assertEqual(values['referrer'], 'https://www.google.com/')
        self.assertEqual(values['lead_source_date'], '2026-11-26')  # the site's time zone, not UTC
        self.assertEqual(values['form_submitted_from'], FORM_PAGE)
        self.assertEqual(values['first_touch_source'], 'Paid Search (Google Ads)')
        self.assertEqual(values['first_visit_date'], '2026-11-26')
        self.assertNotIn('none', [values[n] for n in NAMES])

    def test_cfdb7_columns_are_the_labels_in_order(self):
        cols = cfdb7(posted(TEST_VISIT))
        keys = list(cols)
        self.assertEqual(keys[:2], ['cfdb7_status', 'your-name'])  # the form's own fields first
        self.assertEqual(keys[2:13], LABELS)
        self.assertEqual(keys[13:], COLUMNS)  # 0.16.0: the new columns; no UTM rows (the landing page has them)
        self.assertEqual((cols['Lead Source'], cols['Google Ads Campaign ID'], cols['Google Click ID']),
                         ('Paid Search (Google Ads)', '123', 'TEST'))
        for raw in ('first_seen', 'last_seen', 'gclid', 'lead_source', 'first_landing_page', 'attribution'):
            self.assertNotIn(raw, cols)

    def test_cfdb7_values_are_escaped_and_off_without_a_submission(self):
        cols = cfdb7(posted({'utm_source': '<b>x</b>', 'last_seen': '2026-11-25 20:30'}))
        self.assertEqual((cols['Lead Source'], cols['Lead Platform']),
                         ('Other campaign (&lt;b&gt;x&lt;/b&gt;)', '&lt;b&gt;x&lt;/b&gt;'))
        same = attr('$GLOBALS["posted"] = []; echo json_encode( kitwp_attribution_cfdb7( [ "a" => "b" ] ) );')
        self.assertEqual(same, {'a': 'b'})  # another plugin's save, or no attribution: left as it was

    def test_plain_visit_says_direct_and_none(self):
        values = record(posted(PLAIN_VISIT, 'https://example.org/contact/'))
        self.assertEqual((values['lead_source'], values['first_touch_source']), ('Direct', 'Direct'))
        for name in ('google_ads_campaign_id', 'google_click_id', 'referrer', 'first_touch_referrer'):
            self.assertEqual(values[name], 'none')
        self.assertEqual(values['landing_page'], 'https://example.org/')  # the latest touch is the first visit
        self.assertEqual(values['lead_source_date'], '2026-11-26')
        self.assertEqual(sections(tag(posted(PLAIN_VISIT)))['Where this lead came from']['Source'], 'Direct')

    def test_no_script_data(self):
        values = record(posted(None, ''))
        self.assertEqual(values['lead_source'], 'Not recorded')
        self.assertEqual([values[n] for n in NAMES[1:]], ['none'] * 10)

    def test_campaign_id_sources_and_posted_names_are_replaced(self):
        def campaign(fields):
            return posted(dict(fields, last_seen='2026-11-25 20:30'))['google_ads_campaign_id']
        self.assertEqual(campaign({'utm_source': 'google', 'utm_id': '777', 'utm_campaign': '555'}), '777')
        self.assertEqual(campaign({'utm_source': 'google', 'utm_campaign': '555'}), '555')
        self.assertEqual(campaign({'utm_source': 'google', 'utm_campaign': 'spring'}), 'none')
        forged = posted(PLAIN_VISIT, plain={'lead_source': 'Forged', 'google_click_id': 'x'})
        self.assertEqual((forged['lead_source'], forged['google_click_id']), ('Direct', 'none'))

    def test_landing_page_keeps_its_query_but_never_an_email(self):
        got = posted({'landing_page': 'https://example.org/a/?utm_source=x&email=sam%40example.org&q=1#top',
                      'referrer': 'https://other.example/path/?secret=1', 'last_seen': '2026-11-25 20:30'})
        self.assertEqual(got['landing_page'], 'https://example.org/a/?utm_source=x&q=1')
        self.assertEqual(got['referrer'], 'https://other.example/path/')
        self.assertEqual(got['lead_source'], 'Referral')

    def test_a_different_first_touch(self):
        got = posted({'msclkid': 'M1', 'utm_source': 'bing', 'last_seen': '2026-11-25 20:30',
                      'first_source': 'newsletter', 'first_medium': 'email', 'first_seen': '2026-11-01 00:00'})
        self.assertEqual((got['lead_source'], got['first_touch_source']), ('Paid Search (Microsoft Ads)', 'Email'))
        where = sections(tag(got))['Where this lead came from']
        self.assertRegex(where['First visit'], r'^1 Nov \(\d+ days ago\) via Email$')


@unittest.skipUnless(shutil.which('node'), 'needs Node')
class BrowserCapture(unittest.TestCase):
    HARNESS = r"""
const fs = require('fs'), vm = require('vm');
const code = fs.readFileSync(process.argv[process.argv.length - 1], 'utf8');
function store() { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null),
  setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) }; }
const window = { location: new URL('https://example.org/offer/?gad_campaignid=123&gclid=TEST&utm_source=google&utm_id=9&e=a%40b.example#x'),
  sessionStorage: store(), localStorage: store(), addEventListener: () => {}, kitwpAttributionConfig: { days: '90' } };
const document = { referrer: 'https://www.google.com/', readyState: 'complete', forms: [],
  createElement: () => ({}), addEventListener: () => {} };
vm.runInNewContext(code, { window, document, URL, URLSearchParams, Date, JSON, Object, Array, parseInt, isNaN, decodeURIComponent });
console.log(JSON.stringify(window.kitwpAttribution()));
"""

    def test_campaign_id_utm_id_and_landing_query(self):
        r = subprocess.run(['node', '-e', self.HARNESS, path('assets/theme/assets/attribution.js')],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        f = json.loads(r.stdout)
        self.assertEqual((f['gad_campaignid'], f['utm_id'], f['first_gad_campaignid'], f['first_id']),
                         ('123', '9', '123', '9'))
        self.assertEqual(f['landing_page'], 'https://example.org/offer/?gad_campaignid=123&gclid=TEST&utm_source=google&utm_id=9')
        self.assertEqual(f['referrer'], 'https://www.google.com/')


@unittest.skipUnless(shutil.which('node') and shutil.which('php'), 'needs Node and PHP')
class EndToEnd(unittest.TestCase):
    """The brief's TEST lead through the real code: attribution.js on the ad's landing page, then the form page,
    its JSON posted through kitwp_attribution_posted(), then the email and the CFDB7 columns."""
    HARNESS = r"""
const fs = require('fs'), vm = require('vm');
const code = fs.readFileSync(process.argv[process.argv.length - 1], 'utf8');
function store() { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null),
  setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) }; }
const session = store(), local = store();
function visit(url, referrer) {
  const window = { location: new URL(url), sessionStorage: session, localStorage: local, addEventListener: () => {},
    kitwpAttributionConfig: { days: '90' } };
  const document = { referrer, readyState: 'complete', forms: [], createElement: () => ({}), addEventListener: () => {} };
  vm.runInNewContext(code, { window, document, URL, URLSearchParams, Date, JSON, Object, Array, parseInt, isNaN, decodeURIComponent });
  return window.kitwpAttribution();
}
visit(process.argv[1], process.argv[2]);  // node -e: argv[1] is the first argument
console.log(JSON.stringify(visit('https://example.org/contact/', 'https://example.org/offer/')));
"""

    def run_lead(self, landing, referrer='', form_page='https://example.org/contact/'):
        r = subprocess.run(['node', '-e', self.HARNESS, landing, referrer, path('assets/theme/assets/attribution.js')],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        post = posted(json.loads(r.stdout), form_page)
        return sections(tag(post)), cfdb7(post)

    def test_test_lead_from_the_ad_url(self):
        email, cols = self.run_lead('https://example.org/?utm_source=google&utm_medium=cpc&utm_campaign=Test&gclid=TEST',
                                    'https://www.google.com/')
        where, did = email['Where this lead came from'], email['What they did']
        self.assertEqual((where['Source'], where['Campaign']), ('Paid Search (Google Ads)', 'Test'))
        self.assertEqual(where['Landing page'],
                         'https://example.org/?utm_source=google&utm_medium=cpc&utm_campaign=Test&gclid=TEST')
        self.assertEqual(did[''], '1 visit · 0s engaged · 2 pages')
        self.assertEqual(list(cols)[2:13], LABELS)
        self.assertEqual([cols[k] for k in LABELS[:3]], ['Paid Search (Google Ads)', 'none', 'TEST'])
        self.assertEqual(cols['Form Submitted From'], 'https://example.org/contact/')
        self.assertRegex(cols['Lead Source Date'], r'^\d{4}-\d{2}-\d{2}$')

    def test_plain_visit(self):
        email, cols = self.run_lead('https://example.org/')
        self.assertEqual(email['Where this lead came from']['Source'], 'Direct')
        self.assertEqual([cols[k] for k in ('Google Ads Campaign ID', 'Google Click ID', 'Referrer')],
                         ['none', 'none', 'none'])
        self.assertEqual(cols['Lead Source'], 'Direct')


class Checklist(unittest.TestCase):
    def test_lead_forms_box_in_the_live_checklist(self):
        from helpers import run
        tmp = tempfile.mkdtemp()
        root = os.path.join(tmp, 'shop')
        prof = os.path.join(tmp, 'profile.local.json')
        with open(prof, 'w', encoding='utf-8') as fh:
            json.dump({'extra_plugins': [{'name': 'Example Connector', 'required': True, 'where': 'live',
                                          'zip': 'connector', 'lead_forms': True},
                                         {'name': 'Example Tracker', 'live': True}]}, fh)
        with open(path('assets', 'site.example.json'), encoding='utf-8') as fh:
            site = json.load(fh)
        site.update(site_name='Corner Shop', domain='cornershop.example.org', wp_root=root, local_host='shop.test',
                    site_dir='shop', theme='shop', prefix='shop', key='cs')
        os.makedirs(os.path.join(root, '_plan'))
        with open(os.path.join(root, '_plan', 'site.json'), 'w', encoding='utf-8') as fh:
            json.dump(site, fh)
        r = run('scripts/new-site.py', os.path.join(root, '_plan', 'site.json'), '--plan-only', '--profile', prof)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(root, '_setup', 'launch', 'RUNBOOK.md'), encoding='utf-8') as fh:
            rb = fh.read()
        shutil.rmtree(tmp, ignore_errors=True)
        box = rb.index('Example Connector: from your plugin folder')
        self.assertIn('     - [ ] Every lead form mapped in the app it connects to, with the eleven attribution fields',
                      rb[box:box + 400])
        self.assertEqual(rb.count('Every lead form mapped in the app'), 1)  # not under Example Tracker


class Docs(unittest.TestCase):
    def test_forms_email_lists_the_record_and_the_channel_rules(self):
        with open(path('references/forms-email.md'), encoding='utf-8') as fh:
            doc = fh.read()
        record = doc.split('### The lead record', 1)[1]
        table = re.findall(r'^\| ([^|`]+) \| `', record, re.M)
        self.assertEqual([t.strip() for t in table][:11], LABELS)
        channels = re.findall(r'^\| (\d) \| ([^|]+) \|', doc, re.M)
        self.assertEqual([c.strip() for _, c in channels], ['Paid Search', 'Paid Social', 'Email', 'AI Assistant',
                                                             'Organic Search', 'Organic Social', 'Other campaign',
                                                             'Referral', 'Direct'])
        self.assertIn('## Upgrading a site on the 11-field block', doc)
        self.assertIn('?utm_source=google&utm_medium=cpc&utm_campaign=Test&gclid=TEST', doc)
        self.assertIn('## Form layout', doc)


FORM = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><style>{css}</style>
<style>.btn{{background:#123456;color:#fff;border:0;padding:12px 24px;border-radius:6px}}</style></head>
<body style="font-family:Arial,sans-serif;margin:24px">
<form data-form-name="Quote Form" class="kitwp-form" action="#" method="post">
<input type="hidden" name="source" value="home">
<label class="hp" aria-hidden="true">Leave this empty<input type="text" tabindex="-1" autocomplete="off" name="company"></label>
<div class="field"><label for="name">Your Name</label><input id="name" type="text" placeholder="e.g. Sam Lee" required autocomplete="name" name="name"></div>
<div class="field"><label for="phone">Phone</label><input id="phone" type="tel" placeholder="Your phone number" required autocomplete="tel" name="phone"></div>
<div class="field"><label for="email">Email</label><input id="email" type="email" placeholder="you@example.com" autocomplete="email" name="email"></div>
<div class="field"><label for="service">Service</label><select id="service" name="service" required><option value="" disabled selected>Select a service</option><option>Repairs</option></select></div>
<div class="field"><label for="msg">How can we help?</label><textarea id="msg" name="msg" placeholder="Tell us a little about the job"></textarea></div>
<button type="submit" class="btn">Send</button>
</form></body></html>'''


@unittest.skipUnless(shutil.which('node'), 'needs Node')
class FormLayout(unittest.TestCase):
    """The kit default on a form without a design passes form-layout.mjs; the same form unstyled fails it."""

    def check(self, css):
        tmp = tempfile.mkdtemp(prefix='form-')
        page = os.path.join(tmp, 'form.html')
        with open(page, 'w', encoding='utf-8') as fh:
            fh.write(FORM.format(css=css))
        r = subprocess.run(['node', path('scripts/report/form-layout.mjs'), page], capture_output=True, text=True,
                           timeout=180)
        shutil.rmtree(tmp, ignore_errors=True)
        if 'Playwright not found' in r.stdout + r.stderr:
            self.skipTest('needs Playwright')
        return r

    def test_default_layout_passes_and_unstyled_fails(self):
        with open(path('assets/theme/assets/form-default.css'), encoding='utf-8') as fh:
            r = self.check(fh.read())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(r.stdout.startswith('OK form-layout:'), r.stdout)
        self.assertIn('1280px 5 fields, 2 per row', r.stdout)
        self.assertIn('390px 5 fields, 1 per row', r.stdout)
        bad = self.check('')
        self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
        self.assertTrue(bad.stdout.startswith('FAIL form-layout:'), bad.stdout)

    def test_fixture_matches_the_seeded_form(self):
        with open(path('assets/seed/quote-form.txt'), encoding='utf-8') as fh:
            seed = fh.read()
        self.assertEqual(re.findall(r'id:(\w+)', seed), re.findall(r'<div class="field"><label for="(\w+)"', FORM))


if __name__ == '__main__':
    unittest.main()
