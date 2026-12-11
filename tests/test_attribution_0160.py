"""0.16.0: the company attribution standard's lead email (intent line, "Where this lead came from", "What they
did"), the nine channel rules and the platform, the intent score and its labels, the journey script, the lead record
(the eleven names, the new columns, spreadsheet-safe), the auto-reply's blocks and self-check's attribution class.
The browser and the server use the same rules: the script gets its lists and weights from the PHP config."""
import json
import os
import re
import shutil
import subprocess
import unittest

from helpers import path, run
from test_theme_kit import ATTRIBUTION, INC, MAIL, php

STUBS = r'''
const KITWP_BRAND_COLOUR = '#123456';
const KITWP_ATTRIBUTION_DAYS = 90;
const KITWP_ATTRIBUTION_CONSENT = 'auto';
const KITWP_THANK_YOU = '/thank-you/';
function wp_timezone() { return new DateTimeZone( 'Australia/Sydney' ); }
function wp_date( $format, $ts = null, $tz = null ) { return ( new DateTime( '@' . ( $ts ?? time() ) ) )->setTimezone( $tz ?? wp_timezone() )->format( $format ); }
function home_url( $p = '' ) { return 'https://example.org' . $p; }
function get_bloginfo( $k ) { return 'Acme Plumbing &amp; Gas'; }
function wp_specialchars_decode( $t, $q ) { return htmlspecialchars_decode( (string) $t, $q ); }
class Kit_CF7_Form { public function title() { return 'Quote Form'; } }
class WPCF7_Submission {
	public static function get_instance() { return new self(); }
	public function get_posted_data( $name = '' ) { return '' === $name ? $GLOBALS['posted'] : ( $GLOBALS['posted'][ $name ] ?? null ); }
	public function get_contact_form() { return new Kit_CF7_Form(); }
}
function kitwp_lead_fields() { return []; }
function kitwp_lead_data( $s ) { return [ 'page' => 'https://example.org/contact/', 'name' => (string) ( $GLOBALS['posted']['name'] ?? '' ) ]; }
function kitwp_lead_extras( $l ) { return []; }
'''
SITE = "const KITWP_ATTRIBUTION = [ 'referral_exclusions' => [ 'booking.example.net' ], " \
       "'page_names' => [ '/our-prices-2025/' => 'Pricing' ] ];\n"
FUNCS = ATTRIBUTION + [(MAIL, 'kitwp_lead_special_tags'), (MAIL, 'kitwp_mail_h')]
FORM_PAGE = 'https://example.org/contact/'
LABELS = ['Lead Source', 'Google Ads Campaign ID', 'Google Click ID', 'Landing Page', 'Referrer', 'Lead Source Date',
          'Form Submitted From', 'First Touch Source', 'First Visit Date', 'First Touch Landing Page',
          'First Touch Referrer']
COLUMNS = ['Lead Channel', 'Lead Platform', 'Intent Score', 'Visits', 'Engaged Seconds', 'Pages Viewed', 'Page Path',
           'Device', 'Previous Enquiries']
MESSAGE = 'Hi, could you send me a price for replacing the hot water system? We would like it done soon, any day suits us.'


def attr(code, extra=SITE):
    return php(FUNCS, code, STUBS + extra)


def j(value):
    """A PHP expression for a Python value."""
    return f'json_decode( {json.dumps(json.dumps(value))}, true )'


def posted(attribution=None, plain=None, referer=FORM_PAGE, extra=SITE):
    """kitwp_attribution_posted() on a post: the form's fields, the "attribution" JSON (None: no script) and any
    plain fields, as CF7 runs it."""
    post = dict({'your-name': 'Sam', 'msg': MESSAGE}, **(plain or {}))
    if attribution is not None:
        post['attribution'] = json.dumps(attribution)
    return attr(f'$_SERVER = [ "HTTP_REFERER" => {json.dumps(referer)} ]; '
                f'echo json_encode( kitwp_attribution_posted( {j(post)} ) );', extra)


def tag(post, name='_kitk_source', html=True, extra=SITE):
    return attr(f'$GLOBALS["posted"] = {j(post)}; echo json_encode( kitwp_lead_special_tags( null, "{name}", '
                f'{"true" if html else "false"} ) );', extra)


def rows(out):
    return [tuple(re.sub(r'<[^>]+>', '', c) for c in re.findall(r'<td[^>]*>(.*?)</td>', r))
            for r in re.findall(r'<tr>(.*?)</tr>', out)]


def sections(out):
    """{'Where this lead came from': {label: value}, 'What they did': {...}} from the email's HTML."""
    got, head = {}, None
    for r in rows(out):
        if len(r) == 1 and r[0] in ('Where this lead came from', 'What they did'):
            head = r[0]
            got[head] = {}
        elif len(r) == 1:
            got[head][''] = r[0]
        else:
            got[head][r[0].rstrip(':')] = r[1].replace('&amp;', '&')
    return got


def channel(touch, extra=SITE):
    return attr(f'echo json_encode( kitwp_attribution_channel( {j(touch)} ) );', extra)


FULL = {'utm_source': 'google', 'utm_medium': 'cpc', 'utm_campaign': 'Acme-Generic', 'utm_term': 'blocked drain',
        'utm_content': 'Banner-A', 'gclid': 'TEST',
        'landing_page': 'https://example.org/offer/?utm_source=google&utm_medium=cpc&gclid=TEST',
        'referrer': 'https://www.google.com/', 'last_seen': '2026-12-08 03:14',
        'first_referrer': 'https://www.bing.com/', 'first_landing_page': 'https://example.org/',
        'first_seen': '2026-11-26 01:00', 'visits': 3, 'engaged_seconds': 400, 'pages_viewed': 8,
        'page_path': ['Home', 'Services', 'Pricing', 'About', 'Reviews', 'Blocked drains', 'Pricing', 'Contact'],
        'device': 'mobile', 'sent_page': 'Contact', 'clicks': ['Phone'], 'previous_enquiries': ['2026-12-02 01:00']}


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class Channel(unittest.TestCase):
    """The standard's nine rules, top to bottom, first match wins; the platform from the click id."""

    CASES = [
        ({'gclid': 'TEST'}, 'Paid Search (Google Ads)'),
        ({'gbraid': 'TEST'}, 'Paid Search (Google Ads)'),
        ({'wbraid': 'TEST'}, 'Paid Search (Google Ads)'),
        ({'msclkid': 'TEST'}, 'Paid Search (Microsoft Ads)'),
        ({'utm_source': 'bing', 'utm_medium': 'ppc'}, 'Paid Search'),
        ({'utm_medium': 'cpc', 'referrer': 'https://www.facebook.com/'}, 'Paid Search'),  # rule 1 before rule 6
        ({'fbclid': 'TEST'}, 'Paid Social (Meta)'),
        ({'ttclid': 'TEST'}, 'Paid Social (TikTok Ads)'),
        ({'li_fat_id': 'TEST'}, 'Paid Social (LinkedIn Ads)'),
        ({'utm_source': 'fb', 'utm_medium': 'Paid-Social'}, 'Paid Social'),
        ({'utm_source': 'newsletter', 'utm_medium': 'email'}, 'Email'),
        ({'referrer': 'https://chatgpt.com/'}, 'AI Assistant (ChatGPT)'),
        ({'referrer': 'https://www.perplexity.ai/search'}, 'AI Assistant (Perplexity)'),
        ({'referrer': 'https://www.google.com.au/'}, 'Organic Search'),
        ({'referrer': 'https://duckduckgo.com/'}, 'Organic Search'),
        ({'referrer': 'https://l.instagram.com/'}, 'Organic Social'),
        ({'referrer': 'https://t.co/abc'}, 'Organic Social'),
        ({'utm_source': 'partner', 'utm_medium': 'banner'}, 'Other campaign (partner)'),
        ({'referrer': 'https://www.example.net/list'}, 'Referral'),
        ({}, 'Direct'),
    ]

    def test_nine_rules_and_platforms(self):
        touches = [c for c, _ in self.CASES]
        got = attr(f'echo json_encode( array_map( fn( $t ) => kitwp_attribution_channel( $t )["label"], {j(touches)} ) );')
        self.assertEqual(got, [label for _, label in self.CASES])

    def test_channel_and_platform_columns(self):
        ch = channel({'gclid': 'TEST'})
        self.assertEqual((ch['channel'], ch['platform']), ('Paid Search', 'Google Ads'))


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class Intent(unittest.TestCase):
    def score(self, a, message='', extra=SITE):
        return attr(f'echo json_encode( kitwp_attribution_intent( {j(a)}, {json.dumps(message)} ) );', extra)

    def header(self, a, extra=SITE):
        return attr(f'echo json_encode( kitwp_attribution_header( {j(a)} ) );', extra)

    def test_zero_mid_max(self):
        self.assertEqual(self.score({}), 0)
        self.assertEqual(self.score({'engaged_seconds': '150', 'pages_viewed': '3', 'visits': '2'}, MESSAGE), 45)
        top = {'engaged_seconds': '301', 'pages_viewed': '6', 'visits': '3'}
        self.assertEqual(self.score(top, 'ASAP ' + 'x' * 100), 65)  # the defaults' highest score
        self.assertEqual(self.score({'engaged_seconds': '300', 'pages_viewed': '5', 'visits': '1'}, 'x' * 100), 15)
        self.assertEqual(self.score({}, 'what is the PRICE'), 10)  # any case
        self.assertEqual(self.score({}, 'what is the $ figure'), 10)

    def test_cap_and_site_weights(self):
        weights = "const KITWP_ATTRIBUTION = [ 'intent_weights' => [ 'engaged_over_5_min' => 80, 'visit_3_plus' => 80 ] ];\n"
        self.assertEqual(self.score({'engaged_seconds': '400', 'visits': '4'}, '', weights), 100)

    def test_labels(self):
        for points, label in ((19, 'NEW LEAD'), (20, 'WARM LEAD'), (39, 'WARM LEAD'), (40, 'HOT LEAD')):
            extra = f"const KITWP_ATTRIBUTION = [ 'intent_weights' => [ 'engaged_2_5_min' => {points} ] ];\n"
            self.assertEqual(self.header({'engaged_seconds': '150'}, extra), f'{label} · Intent {points}/100')


JOURNEY = r'''
const fs = require('fs'), vm = require('vm');
const [data, recordPath, leadPath] = process.argv.slice(-3);
const D = JSON.parse(data);
const RECORD = fs.readFileSync(recordPath, 'utf8'), LEAD = fs.readFileSync(leadPath, 'utf8');
let clock = Date.UTC(2026, 10, 25, 9, 0);
class FakeDate extends Date {
  constructor(...a) { super(...(a.length ? a : [clock])); }
  static now() { return clock; }
}
function store() { const m = new Map(); return { m, getItem: (k) => (m.has(k) ? m.get(k) : null),
  setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) }; }
const browser = () => ({ session: store(), local: store() });
function page(b, url, o = {}) {
  const wh = {}, dh = {}, inputs = [];
  const on = (h) => (t, f) => { (h[t] = h[t] || []).push(f); };
  const fire = (h, t, e) => (h[t] || []).forEach((f) => f(e || {}));
  const form = { inputs, elements: { msg: { value: o.message || '' } },
    getAttribute: (n) => (n === 'data-form-name' ? 'Quote Form' : null),
    querySelector: (sel) => (sel === 'input[name="_wpcf7"]' ? {} :
      inputs.find((i) => sel === 'input[type="hidden"][name="' + i.name + '"]') || null),
    appendChild: (i) => inputs.push(i) };
  const window = { location: new URL(url), sessionStorage: b.session, localStorage: b.local,
    kitwpAttributionConfig: D.config, performance: { getEntriesByType: () => [{ type: o.nav || 'navigate' }] },
    screen: { width: 390, height: 844 }, matchMedia: () => ({ matches: true }), addEventListener: on(wh) };
  const document = { referrer: o.referrer || '', title: o.title || '', readyState: 'complete',
    visibilityState: 'visible', forms: [form], createElement: () => ({}), addEventListener: on(dh) };
  const ctx = vm.createContext({ window, document, URL, URLSearchParams, Date: FakeDate, JSON, decodeURIComponent });
  vm.runInContext(RECORD, ctx);
  vm.runInContext(LEAD, ctx);
  return { window,
    input: (ms) => { clock += ms; fire(wh, 'pointerdown'); },
    hide: () => { document.visibilityState = 'hidden'; fire(dh, 'visibilitychange'); },
    show: () => { document.visibilityState = 'visible'; fire(dh, 'visibilitychange'); },
    click: (detail) => fire(dh, 'aiims:click', { detail }),
    submit: () => fire(dh, 'submit', { target: form }),
    hidden: () => JSON.parse(inputs.find((i) => i.name === 'attribution').value),
    fields: () => JSON.parse(JSON.stringify(window.kitwpAttribution())) };
}
const MIN = 60e3, DAY = 864e5, out = {};
let b = browser();
page(b, 'https://example.org/', { title: 'Home | Acme Plumbing & Gas' });
clock += 10 * MIN;
const before = page(b, 'https://example.org/services/', { title: 'Services - Acme Plumbing & Gas' }).fields();
clock += 31 * MIN;
const after = page(b, 'https://example.org/our-prices-2025', { title: 'Our prices 2025 | Acme Plumbing & Gas' }).fields();
out.session = { before: [before.visits, before.pages_viewed], after: [after.visits, after.pages_viewed],
  path: after.page_path, device: after.device, sent: after.sent_page };

b = browser();
let p = page(b, 'https://example.org/');
p.input(10e3); p.input(60e3);   // 10 s, then a 60 s gap counts 30 s
p.hide(); p.input(120e3);       // hidden: nothing counts
p.show(); p.input(5e3);
const engaged = p.fields().engaged_seconds;
clock += 5 * MIN;               // idle: the last gap counts 30 s at most
out.engaged = [engaged, p.fields().engaged_seconds];

b = browser();
for (let i = 1; i <= 25; i++) { p = page(b, 'https://example.org/p' + i + '/', { title: 'Page ' + i + ' | Acme Plumbing & Gas' }); clock += MIN; }
out.path = { pages: p.fields().pages_viewed, path: p.fields().page_path };

b = browser();
page(b, 'https://example.org/a/', { title: 'A | Acme' });
clock += MIN; page(b, 'https://example.org/a/', { nav: 'reload' });
clock += MIN; p = page(b, 'https://example.org/a/', { nav: 'back_forward' });
out.reload = p.fields().pages_viewed;

b = browser();
page(b, 'https://example.org/', { referrer: 'https://www.facebook.com/' });
clock += 80 * DAY;
p = page(b, 'https://example.org/offer/?utm_source=google&utm_medium=cpc&gclid=TEST', { message: 'quote' });
p.submit();
page(b, 'https://example.org/thank-you/');
const keep = page(b, 'https://example.org/').fields();
clock += 20 * DAY;
out.expiry = { keep, later: page(b, 'https://example.org/').fields() };

out.own = [['https://example.org/', 'https://www.example.org/blog/'], ['https://www.example.org/', 'https://example.org/'],
  ['https://example.org/', 'https://pay.booking.example.net/x'], ['https://example.org/', 'https://other.example/a?b=1']]
  .map(([url, referrer]) => page(browser(), url, { referrer }).fields().referrer || '');

p = page(browser(), 'https://example.org/');
[{ type: 'phone' }, { type: 'phone' }, { event: 'quote_download' }, { event: 'Bad Name!' }, { type: '__proto__' },
  { type: 'directions' }].forEach((d) => p.click(d));
out.clicks = p.fields().clicks;

out.channels = D.cases.map(([url, referrer]) => {
  const b2 = browser();
  const q = page(b2, url, { referrer, message: D.message });
  q.submit();
  return { hidden: q.hidden(), dl: page(b2, 'https://example.org/thank-you/').window.dataLayer || [] };
});

b = browser();
page(b, 'https://example.org/');
clock += 31 * MIN;
page(b, 'https://example.org/services/');
p = page(b, 'https://example.org/contact/', { message: D.message });
for (let i = 0; i < 5; i++) p.input(30e3);
p.submit();
const thanks = page(b, 'https://example.org/thank-you/');
const refresh = page(b, 'https://example.org/thank-you/');
out.intent = { hidden: p.hidden(), dl: thanks.window.dataLayer, refresh: refresh.window.dataLayer || [],
  next: page(b, 'https://example.org/').fields() };

b = browser();  // a touch kept by 0.9.9 (source, medium, campaign under its own key) carries over once
b.local.setItem('kitwp_attr_first', JSON.stringify({ t: clock - 10 * DAY, source: 'google', medium: 'cpc',
  campaign: 'Spring-Sale', landing: 'https://example.org/offer/', referrer: '' }));
p = page(b, 'https://example.org/');
out.old = { fields: p.fields(), left: [b.local.getItem('kitwp_attr_first'), b.session.getItem('kitwp_attr_first')] };
console.log(JSON.stringify(out));
'''
CASES = [('https://example.org/?gclid=TEST', '', 'Paid Search (Google Ads)'),
         ('https://example.org/?msclkid=TEST', '', 'Paid Search (Microsoft Ads)'),
         ('https://example.org/?utm_source=bing&utm_medium=cpc', '', 'Paid Search'),
         ('https://example.org/?fbclid=TEST', '', 'Paid Social (Meta)'),
         ('https://example.org/?ttclid=TEST', '', 'Paid Social (TikTok Ads)'),
         ('https://example.org/?li_fat_id=TEST', '', 'Paid Social (LinkedIn Ads)'),
         ('https://example.org/?utm_source=fb&utm_medium=paid_social', '', 'Paid Social'),
         ('https://example.org/?utm_source=news&utm_medium=email', '', 'Email'),
         ('https://example.org/', 'https://chatgpt.com/', 'AI Assistant (ChatGPT)'),
         ('https://example.org/', 'https://gemini.google.com/app', 'AI Assistant (Gemini)'),
         ('https://example.org/', 'https://www.google.co.uk/', 'Organic Search'),
         ('https://example.org/', 'https://www.bing.com/search?q=x', 'Organic Search'),
         ('https://example.org/', 'https://m.facebook.com/', 'Organic Social'),
         ('https://example.org/?utm_source=partner', '', 'Other campaign (partner)'),
         ('https://example.org/', 'https://www.example.net/list', 'Referral'),
         ('https://example.org/', '', 'Direct')]


@unittest.skipUnless(shutil.which('node') and shutil.which('php'), 'needs Node and PHP')
class Journey(unittest.TestCase):
    """attribution.js and attribution-lead.js with a fake browser and clock, the settings from the PHP config."""

    @classmethod
    def setUpClass(cls):
        config = attr('echo json_encode( kitwp_attribution_script_config() );')
        data = json.dumps({'config': config, 'message': MESSAGE, 'cases': [[u, r] for u, r, _ in CASES]})
        r = subprocess.run(['node', '-e', JOURNEY, data, path('assets/theme/assets/attribution.js'),
                            path('assets/theme/assets/attribution-lead.js')], capture_output=True, text=True,
                           timeout=120)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.out = json.loads(r.stdout)
        cls.config = config

    def test_config_comes_from_php(self):
        self.assertEqual(self.config['siteName'], 'Acme Plumbing & Gas')
        self.assertEqual(self.config['weights']['visit_3_plus'], 15)
        self.assertEqual(self.config['referralExclusions'], ['booking.example.net'])
        self.assertEqual(self.config['thankYou'], 'https://example.org/thank-you/')

    def test_new_visit_after_30_minutes_and_page_names(self):
        s = self.out['session']
        self.assertEqual(s['before'], [1, 2])
        self.assertEqual(s['after'], [2, 3])
        self.assertEqual(s['path'], ['Home', 'Services', 'Pricing'])  # title minus site name; config by path
        self.assertEqual((s['device'], s['sent']), ('mobile', 'Pricing'))

    def test_engaged_time_visible_and_active_only(self):
        self.assertEqual(self.out['engaged'], [45, 75])

    def test_path_keeps_20(self):
        got = self.out['path']
        self.assertEqual(got['pages'], 25)
        self.assertEqual(len(got['path']), 20)
        self.assertEqual((got['path'][0], got['path'][-1]), ('Page 6', 'Page 25'))

    def test_reload_and_back_add_no_page(self):
        self.assertEqual(self.out['reload'], 1)

    def test_each_touch_expires_on_its_own(self):
        keep, later = self.out['expiry']['keep'], self.out['expiry']['later']
        self.assertEqual(keep['first_referrer'], 'https://www.facebook.com/')  # 80 days: both touches kept
        self.assertEqual(keep['gclid'], 'TEST')
        self.assertNotIn('first_referrer', later)  # 100 days: the first visit has gone, the paid touch (20) stays
        self.assertEqual((later['gclid'], later['first_gclid']), ('TEST', 'TEST'))
        self.assertEqual(len(later['previous_enquiries']), 1)  # the enquiry list survives the old first visit

    def test_own_host_with_or_without_www_and_exclusions_are_no_referrer(self):
        self.assertEqual(self.out['own'], ['', '', '', 'https://other.example/a'])

    def test_clicks(self):
        self.assertEqual(self.out['clicks'], ['Phone', 'quote_download', 'Directions'])

    def test_browser_and_server_channel_agree(self):
        for (url, ref, label), got in zip(CASES, self.out['channels']):
            server = posted(got['hidden'], referer=url)
            self.assertEqual(server['lead_source'], label, url + ' ' + ref)
            self.assertEqual(len(got['dl']), 1, url)
            self.assertEqual(got['dl'][0]['lead_channel'], server['lead_channel'], url + ' ' + ref)

    def test_browser_and_server_intent_agree(self):
        got = self.out['intent']
        self.assertEqual((got['hidden']['visits'], got['hidden']['pages_viewed'], got['hidden']['engaged_seconds']),
                         (2, 3, 150))
        server = posted(got['hidden'])
        self.assertEqual(server['intent_score'], '45')
        self.assertEqual(got['dl'], [{'event': 'generate_lead', 'form_name': 'Quote Form', 'lead_source': 'direct',
                                      'lead_medium': '', 'lead_channel': 'Direct', 'intent_score': 45}])
        self.assertEqual(got['refresh'], [])  # a refresh pushes nothing
        nxt = got['next']  # the enquiry starts a new journey and is remembered
        self.assertEqual((nxt['visits'], nxt['pages_viewed'], len(nxt['previous_enquiries'])), (1, 1, 1))

    def test_a_touch_kept_by_099_keeps_its_campaign(self):
        got = self.out['old']['fields']
        self.assertEqual((got['utm_source'], got['utm_medium'], got['utm_campaign']), ('google', 'cpc', 'Spring-Sale'))
        self.assertEqual((got['first_source'], got['first_campaign'], got['first_landing_page']),
                         ('google', 'Spring-Sale', 'https://example.org/offer/'))
        self.assertEqual(self.out['old']['left'], [None, None])  # the old keys are removed


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class LeadEmail(unittest.TestCase):
    def test_template(self):
        with open(path('assets/seed/lead-email.html'), encoding='utf-8') as fh:
            html = fh.read()
        self.assertLess(html.index('[_kitk_intent]'), html.index('Dear Team'))  # the header line comes first
        self.assertIn('</table>\n[_kitk_source]\n', html)
        for gone in ('Page:', 'Received:', '[_kitk_page]', '[_kitk_received]'):
            self.assertNotIn(gone, html)

    def test_header_line(self):
        post = posted(dict(FULL))
        self.assertEqual(tag(post, '_kitk_intent'), 'HOT LEAD · Intent 65/100')

    def test_row_order_and_values(self):
        got = sections(tag(posted(dict(FULL))))
        where, did = got['Where this lead came from'], got['What they did']
        self.assertEqual(list(where), ['Source', 'Campaign', 'Keyword', 'Ad', 'Landing page', 'Referral URL',
                                       'First visit'])
        self.assertEqual(where['Source'], 'Paid Search (Google Ads)')
        self.assertEqual((where['Campaign'], where['Keyword'], where['Ad']), ('Acme-Generic', 'blocked drain', 'Banner-A'))
        self.assertEqual(where['Landing page'], FULL['landing_page'])
        self.assertEqual(where['Referral URL'], 'https://www.google.com/')
        self.assertRegex(where['First visit'], r'^26 Nov \(\d+ days ago\) via Organic Search$')
        self.assertEqual(list(did), ['', 'Path', 'Device', 'Clicked', 'Sent from', 'Previous enquiry'])
        self.assertEqual(did[''], '3 visits · 6m 40s engaged · 8 pages')
        self.assertEqual(did['Path'], 'Home → Services → Pricing → About → Reviews → Blocked drains +2 more')
        self.assertEqual((did['Device'], did['Clicked'], did['Previous enquiry']), ('Mobile', 'Phone', '2 Dec'))
        self.assertRegex(did['Sent from'], r'^Contact page \(Quote Form\) · \w{3} \d{1,2} \w{3}, \d{1,2}:\d{2} [ap]m$')

    def test_rows_without_a_value_are_left_out(self):
        bare = {k: v for k, v in FULL.items() if k not in ('utm_term', 'clicks', 'previous_enquiries', 'referrer')}
        bare.update(first_seen=FULL['last_seen'], first_referrer='')
        got = sections(tag(posted(bare)))
        self.assertEqual(list(got['Where this lead came from']), ['Source', 'Campaign', 'Ad', 'Landing page'])
        self.assertEqual(list(got['What they did']), ['', 'Path', 'Device', 'Sent from'])
        organic = sections(tag(posted({'utm_source': 'news', 'utm_medium': 'email', 'utm_content': 'Banner-A',
                                       'last_seen': '2026-12-08 03:14'})))
        self.assertNotIn('Ad', organic['Where this lead came from'])  # the ad only for a paid channel

    def test_landing_page_link_only_on_the_own_host(self):
        own = tag(posted({'landing_page': 'https://www.example.org/offer/', 'last_seen': '2026-12-08 03:14'}))
        self.assertIn('<a href="https://www.example.org/offer/" style="color:#123456;">', own)
        off = tag(posted({'landing_page': 'https://evil.example/login', 'last_seen': '2026-12-08 03:14'}))
        self.assertNotIn('<a ', off)
        self.assertIn('https://evil.example/login', off)
        ref = tag(posted({'referrer': 'https://www.example.net/x', 'last_seen': '2026-12-08 03:14'}))
        self.assertNotIn('<a href="https://www.example.net', ref)  # the referral address is plain text

    def test_forged_plain_fields_are_ignored(self):
        got = posted({'utm_source': 'google', 'gclid': 'TEST', 'last_seen': '2026-12-08 03:14'},
                     plain={'lead_source': 'Forged', 'utm_source': 'evil', 'intent_score': '99', 'visits': '9',
                            'lead_channel': 'Email'})
        self.assertEqual((got['lead_source'], got['utm_source'], got['lead_channel']),
                         ('Paid Search (Google Ads)', 'google', 'Paid Search'))
        self.assertNotIn('visits', got)
        self.assertEqual(got['intent_score'], '20')  # the message only, not the posted 99
        self.assertNotIn('attribution', got)

    def test_no_script_data(self):
        got = posted(None, referer='')
        html = sections(tag(got))
        self.assertEqual(html['Where this lead came from'],
                         {'': "Not recorded (the visitor&#039;s browser did not run the page script)."})
        self.assertEqual(list(html['What they did']), ['Sent from'])
        self.assertEqual(got['lead_source'], 'Not recorded')
        text = tag(got, html=False).split('\n')
        self.assertEqual(text[0], '— Where this lead came from —')
        self.assertIn('— What they did —', text)

    def test_visitor_name_is_capped(self):
        self.assertEqual(len(tag({'name': 'N' * 90}, '_kitk_name')), 40)


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class Record(unittest.TestCase):
    def cfdb7(self, post):
        data = {'cfdb7_status': 'unread', 'your-name': 'Sam'}
        return attr(f'$GLOBALS["posted"] = {j(post)}; echo json_encode( kitwp_attribution_cfdb7( {j(data)} ) );')

    def test_eleven_then_the_new_columns(self):
        cols = self.cfdb7(posted(dict(FULL)))
        self.assertEqual(list(cols), ['cfdb7_status', 'your-name'] + LABELS + COLUMNS)
        self.assertEqual((cols['Lead Source'], cols['Google Click ID'], cols['Lead Channel'], cols['Lead Platform']),
                         ('Paid Search (Google Ads)', 'TEST', 'Paid Search', 'Google Ads'))
        self.assertEqual((cols['Intent Score'], cols['Visits'], cols['Engaged Seconds'], cols['Device']),
                         ('65', '3', '400', 'mobile'))
        self.assertEqual(cols['Previous Enquiries'], '2026-12-02 01:00')
        self.assertEqual(cols['Landing Page'], FULL['landing_page'].replace('&', '&amp;'))

    def test_spreadsheet_formulas_are_guarded(self):
        post = posted({'page_path': ['=SUM(1+1)', 'Contact'], 'utm_source': '-2+3', 'last_seen': '2026-12-08 03:14'})
        cols = self.cfdb7(post)
        self.assertTrue(cols['Page Path'].startswith('&#039;=SUM(1+1)'), cols['Page Path'])
        self.assertEqual(cols['Lead Platform'], '&#039;-2+3')
        safe = attr('echo json_encode( array_map( "kitwp_attribution_csv_safe", [ "=1", "+1", "-1", "@a", "\\t1", '
                    '"\\r1", "ok", "a=1" ] ) );')
        self.assertEqual(safe, ["'=1", "'+1", "'-1", "'@a", "'\t1", "'\r1", 'ok', 'a=1'])

    def test_the_forms_own_fields_are_guarded_too(self):
        data = {'cfdb7_status': 'unread', 'your-name': '=HYPERLINK("https://evil.example","x")', 'phone': '+61 400 000 000',
                'services': ['@SUM(1)', 'Drains'], 'quotecfdb7_file': '-plan.pdf'}
        cols = attr(f'$GLOBALS["posted"] = {j(posted(dict(FULL)))}; '
                    f'echo json_encode( kitwp_attribution_cfdb7( {j(data)} ) );')
        self.assertEqual(cols['your-name'], '\'=HYPERLINK("https://evil.example","x")')
        self.assertEqual((cols['phone'], cols['services']), ("'+61 400 000 000", ["'@SUM(1)", 'Drains']))
        self.assertEqual((cols['cfdb7_status'], cols['quotecfdb7_file']), ('unread', '-plan.pdf'))  # CFDB7's own


AUTO_STUBS = r'''
const KITWP_BRAND_COLOUR = '#123456';
function kitwp_setting( $n ) { return array_key_exists( $n, $GLOBALS['settings'] ) ? $GLOBALS['settings'][ $n ] : null; }
function get_posts( $args ) { $GLOBALS['args'] = $args; return $GLOBALS['wp_posts']; }
function get_the_title( $p ) { return $p['title']; }
function get_permalink( $p ) { return $p['link']; }
'''
AUTO = [(INC + 'forms-autoreply.php', n) for n in ('kitwp_autoreply_links', 'kitwp_autoreply_rating',
                                                     'kitwp_autoreply_services', 'kitwp_autoreply_posts')]


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class AutoReply(unittest.TestCase):
    def blocks(self, settings, posts=(), html=True):
        h = 'true' if html else 'false'
        body = (f'$GLOBALS["settings"] = {j(settings)}; $GLOBALS["wp_posts"] = {j(list(posts))}; echo json_encode( '
                f'[ kitwp_autoreply_rating( {h} ), kitwp_autoreply_services( {h} ), kitwp_autoreply_posts( {h} ) ] );')
        return php(AUTO, body, AUTO_STUBS)

    def test_each_block_hidden_when_empty(self):
        self.assertEqual(self.blocks({}), ['', '', ''])  # no posts: no blog block, even with the toggle unset
        self.assertEqual(self.blocks({'autoreply_services': False, 'review_link': 'javascript:alert(1)'}), ['', '', ''])
        posts = [{'title': 'Spring &#8217;s tips', 'link': 'https://example.org/spring/'}]
        self.assertEqual(self.blocks({'autoreply_posts': False}, posts)[2], '')  # switched off

    def test_blocks_with_content(self):
        services = [{'label': f'Service {i}', 'link': f'https://example.org/s{i}/'} for i in range(1, 6)]
        services[1]['link'] = ''
        posts = [{'title': 'Spring &#8217;s tips', 'link': 'https://example.org/spring/'},
                 {'title': 'Drains <b>101</b>', 'link': 'https://example.org/drains/'}]
        rating, svc, blog = self.blocks({'review_rating': 'Rated 4.9 on Google', 'review_link': 'https://g.example/r',
                                         'autoreply_services': services, 'autoreply_posts': True}, posts)
        self.assertEqual(rating, '<p style="margin:0 0 15px;font-size:14px;line-height:1.5;">Rated 4.9 on Google · '
                                 '<a href="https://g.example/r" style="color:#123456;">Read our reviews</a></p>')
        self.assertIn('<strong>Our services</strong>', svc)
        self.assertEqual(re.findall(r'>(Service \d)<', svc), ['Service 1', 'Service 3', 'Service 4'])  # first 4 rows
        self.assertEqual(re.findall(r'href="([^"]+)"', blog), ['https://example.org/spring/', 'https://example.org/drains/'])
        self.assertIn('Spring ’s tips', blog)
        self.assertIn('Drains &lt;b&gt;101&lt;/b&gt;', blog)
        only_text = self.blocks({'review_rating': 'Rated 4.9 on Google'})[0]
        self.assertNotIn('<a ', only_text)
        plain = self.blocks({'review_rating': 'Rated 4.9', 'review_link': 'https://g.example/r'}, html=False)[0]
        self.assertEqual(plain, 'Rated 4.9 · Read our reviews: https://g.example/r')

    def test_posts_query(self):
        got = php(AUTO, '$GLOBALS["settings"] = []; $GLOBALS["wp_posts"] = []; kitwp_autoreply_posts( true ); '
                        'echo json_encode( $GLOBALS["args"] );', AUTO_STUBS)
        self.assertEqual(got, {'numberposts': 2, 'post_type': 'post', 'post_status': 'publish'})

    def test_template_and_seed(self):
        with open(path('assets/seed/autoreply-email.html'), encoding='utf-8') as fh:
            lines = fh.read().splitlines()
        text = '\n'.join(lines)
        for t in ('[_kitk_logo]', '[_kitk_badge]', 'Hi [_kitk_name],'):
            self.assertIn(t, text)
        for t in ('[_kitk_rating]', '[_kitk_services]', '[_kitk_posts]'):
            self.assertIn(t, lines)  # its own line: "Exclude lines with blank mail-tags" drops it when empty
        with open(path('assets/seed/forms.json'), encoding='utf-8') as fh:
            forms = json.load(fh)
        for form in forms.values():
            self.assertNotRegex(form['autoreply_subject'], r'\[(name|your-name|_kitk_name)\]')
        with open(path(INC + 'seed-forms.php'), encoding='utf-8') as fh:
            seed = fh.read()
        self.assertRegex(seed.split("'mail_2' =>", 1)[1], r"'exclude_blank'\s*=> true")


class SelfCheck(unittest.TestCase):
    def lines(self, root):
        r = run('scripts/report/self-check.py', root, '--theme', 'shop', '-v')
        return [line for line in r.stdout.splitlines() if line.startswith('attribution:')]

    def test_pass_and_fail(self):
        from test_branding_0120 import kit_site
        root = kit_site()
        self.assertEqual(self.lines(root), [])
        seed = os.path.join(root, '_setup', 'seed', 'lead-email.html')
        with open(seed, encoding='utf-8') as fh:
            lead = fh.read()
        with open(seed, 'w', encoding='utf-8') as fh:
            fh.write(lead.replace('[_shop_intent]', ''))
        os.remove(os.path.join(root, 'wp-content', 'themes', 'shop', 'assets', 'attribution.js'))
        got = self.lines(root)
        shutil.rmtree(root, ignore_errors=True)
        self.assertEqual(len(got), 2, got)
        self.assertTrue(got[0].startswith('attribution: assets/attribution.js: no journey script'), got)
        self.assertEqual(got[1], 'attribution: _setup/seed/forms.json quote: lead email: no intent line mail-tag '
                                 "(the kit's lead-email.html)")


if __name__ == '__main__':
    unittest.main()
