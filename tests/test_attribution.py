"""0.9.9: form attribution on every lead form: browser capture, server checks, the email block, the portal fields
and generate_lead."""
import json
import shutil
import subprocess
import unittest

from helpers import path
from test_attribution_0160 import STUBS, attr, j
from test_theme_kit import ATTRIBUTION, FORMS, INC, PORTAL, PORTAL_STUBS, php

# 0.16.0: the functions live in four includes (forms-attribution, -lead-source, -lead-record, -lead-email).
PAID = {'utm_source': 'google', 'utm_medium': 'cpc', 'utm_campaign': 'spring', 'gclid': 'TEST',
        'landing_page': 'https://example.org/offer/?email=a@b.example', 'referrer': 'https://www.google.com/',
        'first_source': 'newsletter', 'first_medium': 'email', 'first_seen': '2026-11-01',
        'first_landing_page': 'https://example.org/'}


def clean(posted, referer=''):
    return attr(f'echo json_encode( kitwp_attribution_clean( {j(posted)}, {json.dumps(referer)} ) );')


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class ServerChecks(unittest.TestCase):
    def test_allow_list_caps_and_addresses(self):
        got = clean(dict(PAID, utm_term='k' * 900, injected='x', utm_content=['array'], first_seen='yesterday',
                         first_referrer='javascript:alert(1)', landing_page='https://example.org/' + 'p' * 1200))
        self.assertEqual(len(got['utm_term']), 200)
        self.assertEqual(len(got['landing_page']), 1000)  # 0.12.0: with its query
        for gone in ('injected', 'utm_content', 'first_seen', 'first_referrer'):
            self.assertNotIn(gone, got)
        self.assertEqual(clean(PAID)['landing_page'], 'https://example.org/offer/')  # an email parameter goes
        own = clean({'referrer': 'https://www.example.org/blog/', 'first_referrer': 'https://example.org/'})
        self.assertFalse(own)  # 0.16.0: the site itself, with or without www, is never a referrer

    def test_journey_values(self):
        got = clean({'visits': '3', 'engaged_seconds': '99999999', 'pages_viewed': 'x', 'device': 'fridge',
                     'page_path': ['Home', 'a@b.example', 'Pricing → 2025', 5], 'clicks': 'Phone, Email, Phone',
                     'previous_enquiries': ['2026-12-01 10:00', 'not a date'], 'sent_page': ' Contact '})
        self.assertEqual(got, {'visits': '3', 'engaged_seconds': '9999999', 'page_path': 'Home → Pricing - 2025 → 5',
                               'clicks': 'Phone, Email', 'previous_enquiries': '2026-12-01 10:00',
                               'sent_page': 'Contact'})

    def test_no_javascript_takes_the_form_page_address(self):
        got = clean({}, 'https://example.org/contact/?utm_source=bing&utm_medium=cpc&msclkid=abc&name=Sam')
        self.assertEqual((got['utm_source'], got['msclkid'], got['landing_page']),  # 0.12.0: with its query;
                         ('bing', 'abc', 'https://example.org/contact/?utm_source=bing&utm_medium=cpc&msclkid=abc'))
        self.assertNotIn('name', got)  # 0.16.0: a parameter named for a person's details is left out
        self.assertEqual(clean({'utm_source': 'x'}, 'https://example.org/?utm_source=y')['utm_source'], 'x')

    def test_posted_filter_reads_the_json_and_drops_plain_fields(self):
        body = ('$_SERVER = []; echo json_encode( kitwp_attribution_posted( [ "your-name" => "Sam", "utm_source" => '
                '"forged", "attribution" => json_encode( [ "utm_source" => " google ", "utm_term" => str_repeat( "t", '
                '300 ), "gclid" => [ "x" ], "last_seen" => "2026-12-01 10:00" ] ) ] ) );')
        got = attr(body)
        self.assertEqual((got['your-name'], got['utm_source'], len(got['utm_term'])), ('Sam', 'google', 200))
        self.assertNotIn('gclid', got)
        self.assertNotIn('attribution', got)
        self.assertEqual(got['google_click_id'], 'none')  # 0.12.0: the standard's values are added
        self.assertEqual(got['lead_source'], 'Other campaign (google)')  # 0.16.0: the channel label


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class EmailBlock(unittest.TestCase):
    """0.16.0: the sections themselves are tested in test_attribution_0160."""

    def test_template_has_the_sections_tag(self):
        with open(path('assets/seed/lead-email.html'), encoding='utf-8') as fh:
            html = fh.read()
        self.assertIn('</table>\n[_kitk_source]\n', html)
        self.assertNotIn('Where this lead came from', html)  # printed by the tag


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class PortalFields(unittest.TestCase):
    FUNCS = [(PORTAL, 'kitwp_leads_tracking'), (PORTAL, 'kitwp_leads_allowed_fields'), (PORTAL, 'kitwp_leads_send'),
             (PORTAL, 'kitwp_leads_settings'), (FORMS, 'kitwp_lead_fields')] + ATTRIBUTION

    def test_attribution_goes_to_the_portal(self):
        stubs = PORTAL_STUBS + STUBS.split('class Kit_CF7_Form', 1)[0]
        body = (f'$_SERVER = [ "REMOTE_ADDR" => "8.8.4.4", "HTTP_REFERER" => "https://example.org/contact/" ]; '
                f'$GLOBALS["posted"] = kitwp_attribution_posted( [ "your-name" => "Sam", "attribution" => '
                f'json_encode( {j(dict(PAID, utm_term="x" * 400, last_seen="2026-12-01 10:00", page_path=["=cmd"]))} ) ] ); '
                f'kitwp_leads_send( new Kit_Form() ); echo json_encode( $GLOBALS["posts"] );')
        lead = php(self.FUNCS, body, stubs)[0]
        self.assertEqual((lead['utm_source'], lead['utm_medium'], lead['gclid']), ('google', 'cpc', 'TEST'))
        self.assertEqual(lead['landing_page'], 'https://example.org/offer/')
        self.assertEqual((lead['first_source'], lead['first_seen']), ('newsletter', '2026-11-01'))
        self.assertEqual(len(lead['utm_term']), 200)
        self.assertEqual(lead['your-name'], 'Sam')
        self.assertEqual((lead['lead_source'], lead['lead_channel'], lead['lead_platform']),
                         ('Paid Search (Google Ads)', 'Paid Search', 'Google Ads'))
        self.assertEqual((lead['google_ads_campaign_id'], lead['intent_score']), ('none', '0'))
        self.assertEqual(lead['page_path'], "'=cmd")  # spreadsheet-safe

    def test_every_portal_value_is_spreadsheet_safe(self):
        stubs = PORTAL_STUBS + STUBS.split('class Kit_CF7_Form', 1)[0]
        body = ('$_SERVER = [ "REMOTE_ADDR" => "8.8.4.4" ]; $_COOKIE = [ "_fbp" => "=fbp", "_fbc" => "+fbc" ]; '
                '$_REQUEST = [ "gclid" => "@g" ]; $GLOBALS["posted"] = kitwp_attribution_posted( [ "your-name" => '
                '"=HYPERLINK(\\"https://evil.example\\",\\"x\\")", "notes" => "-1+1" ] ); '
                'kitwp_leads_send( new Kit_Form() ); echo json_encode( $GLOBALS["posts"] );')
        lead = php(self.FUNCS, body, stubs)[0]
        self.assertEqual(lead['your-name'], '\'=HYPERLINK("https://evil.example","x")')
        self.assertEqual((lead['notes'], lead['gclid'], lead['fbp'], lead['fbc']), ("'-1+1", "'@g", "'=fbp", "'+fbc"))


JS_HARNESS = r'''
const fs = require('fs'), vm = require('vm');
const [recordPath, leadPath] = process.argv.slice(-2);
const code = fs.readFileSync(recordPath, 'utf8') + '\n' + fs.readFileSync(leadPath, 'utf8');
function store() { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null),
  setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) }; }
const session = store(), local = store(), out = [];
function load(url, referrer) {
  const handlers = {}, inputs = [];
  const form = { inputs, attrs: { 'data-form-name': 'Quote form' },
    getAttribute: (n) => form.attrs[n] || null,
    querySelector: (sel) => sel === 'input[name="_wpcf7"]' ? {} :
      inputs.find((i) => sel === 'input[type="hidden"][name="' + i.name + '"]') || null,
    appendChild: (i) => inputs.push(i) };
  const window = { location: new URL(url), sessionStorage: session, localStorage: local, addEventListener: () => {},
    kitwpAttributionConfig: { days: '90', thankYou: 'https://example.org/thank-you/', searchHosts: ['google.*'] } };
  const document = { referrer, readyState: 'complete', forms: [form],
    createElement: () => ({}), addEventListener: (t, f) => { handlers[t] = f; } };
  window.document = document;
  vm.runInNewContext(code, { window, document, URL, URLSearchParams, Date, JSON, Object, Array, parseInt, isNaN, decodeURIComponent });
  return { window, form, handlers };
}
const a = load('https://example.org/offer/?utm_source=google&utm_medium=cpc&gclid=G1&email=a@b.example',
               'https://www.google.com/search?q=x');
out.push(a.form.inputs.map((i) => [i.name, JSON.parse(i.value)]));
const b = load('https://example.org/contact/', 'https://example.org/offer/');
out.push(b.window.kitwpAttribution());
b.handlers.submit({ target: b.form });
out.push(b.form.inputs.length);
const t = load('https://example.org/thank-you/', 'https://example.org/contact/');
out.push(t.window.dataLayer || []);
const t2 = load('https://example.org/thank-you/', '');
out.push(t2.window.dataLayer || []);
console.log(JSON.stringify(out));
'''
SCRIPTS = [path('assets/theme/assets/attribution.js'), path('assets/theme/assets/attribution-lead.js')]


@unittest.skipUnless(shutil.which('node'), 'needs Node')
class BrowserCapture(unittest.TestCase):
    def test_capture_fill_and_generate_lead(self):
        r = subprocess.run(['node', '-e', JS_HARNESS] + SCRIPTS, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        inputs, later, count, thanks, refresh = json.loads(r.stdout)
        self.assertEqual([n for n, _ in inputs], ['attribution'])  # 0.16.0: one JSON field, no tags to add
        filled = inputs[0][1]
        self.assertEqual((filled['utm_source'], filled['utm_medium'], filled['gclid']), ('google', 'cpc', 'G1'))
        self.assertEqual(filled['landing_page'],  # 0.12.0: with its query, the email parameter left out
                         'https://example.org/offer/?utm_source=google&utm_medium=cpc&gclid=G1')
        self.assertEqual(filled['referrer'], 'https://www.google.com/search')
        self.assertNotIn('email', filled)
        self.assertRegex(filled['first_seen'], r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$')  # UTC
        self.assertEqual(filled['first_seen'], filled['last_seen'])  # one visit: first and latest are the same
        self.assertEqual(later['utm_source'], 'google')  # the visit keeps its campaign on later pages
        self.assertEqual(later['first_source'], 'google')
        self.assertEqual(later['pages_viewed'], 2)
        self.assertEqual(count, 1)  # the submit updates the field in place
        self.assertEqual(thanks, [{'event': 'generate_lead', 'form_name': 'Quote form', 'lead_source': 'google',
                                   'lead_medium': 'cpc', 'lead_channel': 'Paid Search', 'intent_score': 0}])
        self.assertEqual(refresh, [])  # a refresh pushes nothing


CONSENT_HARNESS = r'''
const fs = require('fs'), vm = require('vm');
const code = fs.readFileSync(process.argv[process.argv.length - 1], 'utf8');
function store() { const m = new Map(); return { m, getItem: (k) => (m.has(k) ? m.get(k) : null),
  setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) }; }
function cm(kind, state) { return { 0: 'consent', 1: kind, 2: { ad_storage: state, analytics_storage: state } }; }
function visit(local, session, mode, dataLayer, after) {
  const handlers = {};
  const window = { location: new URL('https://example.org/?utm_source=google&utm_medium=cpc&gclid=G1'),
    sessionStorage: session, localStorage: local, dataLayer, addEventListener: () => {},
    kitwpAttributionConfig: { days: '90', consent: mode, thankYou: 'https://example.org/thank-you/' } };
  const document = { referrer: '', readyState: 'complete', forms: [], createElement: () => ({}),
    addEventListener: (t, f) => { handlers[t] = f; } };
  vm.runInNewContext(code, { window, document, URL, URLSearchParams, Date, JSON, Object, Array, parseInt, isNaN, decodeURIComponent });
  if (after) after(window, handlers);
  return { stored: local.m.has('kitwp_attr'), visit: session.m.has('kitwp_attr'),
           fields: JSON.parse(JSON.stringify(window.kitwpAttribution())) };
}
const out = {};
out.none = visit(store(), store(), 'auto', []);
const L = store();
out.pending = visit(L, store(), 'auto', [cm('default', 'denied')]);
out.accepted = visit(L, store(), 'auto', [cm('default', 'denied'), cm('update', 'granted')]);
out.declined = visit(L, store(), 'auto', [cm('default', 'denied'), cm('update', 'denied')]);
const B = store();
out.banner_wait = visit(B, store(), 'banner', []);
out.banner_yes = visit(B, store(), 'banner', [], (w) => w.kitwpConsent(true));
out.banner_no = visit(B, store(), 'banner', [], (w, h) => h['kitwp:consent']({ detail: false }));
const M = store(), S = store();  // 0.15.x kept two keys: carried over once, then removed
M.setItem('kitwp_attr_first', JSON.stringify({ t: Date.now() - 864e5, landing: 'https://example.org/old/', utm_source: 'newsletter' }));
out.migrated = visit(M, S, 'none', []);
out.migrated.old = M.m.has('kitwp_attr_first');
console.log(JSON.stringify(out));
'''


@unittest.skipUnless(shutil.which('node'), 'needs Node')
class Consent(unittest.TestCase):
    """With a consent banner the record is stored only after an accept; a decline removes it."""

    def test_each_case(self):
        r = subprocess.run(['node', '-e', CONSENT_HARNESS, SCRIPTS[0]], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        got = json.loads(r.stdout)
        migrated = got.pop('migrated')
        self.assertTrue(got['none']['stored'])  # no banner: as before
        self.assertFalse(got['pending']['stored'])  # banner, no choice yet: this visit only
        self.assertTrue(got['pending']['visit'])
        self.assertTrue(got['accepted']['stored'])
        self.assertFalse(got['declined']['stored'])  # declined after an accept: the stored record goes
        self.assertFalse(got['banner_wait']['stored'])
        self.assertTrue(got['banner_yes']['stored'])
        self.assertFalse(got['banner_no']['stored'])
        for case in got.values():  # the form still gets this visit's values in every case
            self.assertEqual((case['fields']['utm_source'], case['fields']['gclid']), ('google', 'G1'))
        self.assertEqual((migrated['fields']['first_source'], migrated['fields']['first_landing_page']),
                         ('newsletter', 'https://example.org/old/'))
        self.assertFalse(migrated['old'])


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class TitleColours(unittest.TestCase):
    """The title row takes the email's brand colour; its text is black or white, whichever reads better."""

    def test_contrast(self):
        body = ('echo json_encode( array_map( "kitwp_attribution_title_colours", [ "#fef151", "#1F4E79", "fff", '
                '"#00a0e0", "nonsense", "" ] ) );')
        got = php([(INC + 'forms-lead-email.php', 'kitwp_attribution_title_colours')], body)
        self.assertEqual(got, [['#fef151', '#1a1a1a'], ['#1f4e79', '#ffffff'], ['#ffffff', '#1a1a1a'],
                               ['#00a0e0', '#1a1a1a'], ['#28292D', '#ffffff'], ['#28292D', '#ffffff']])


if __name__ == '__main__':
    unittest.main()
