"""0.22.0: go-live finishes the plugins (an update left is a FAIL, WebP and the page cache proven, Duplicator deleted
as the last step before the report), comments off by default (the must-use file, new-site.py, live-qa's one empty
POST), the lead-email standard as pass/fail lines (lead_email_check.py on any saved email), the live WordPress traps
and DRY, KISS and SOLID (S) in the code-quality rules."""
import email.message
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import unittest
import urllib.parse

from helpers import SKILL_CAP, load, path, run

LIVE_QA = 'scripts/report/live-qa.py'
PLUGIN_CHECK = 'scripts/report/plugin-check.py'
LEAD_CHECK = 'scripts/report/lead_email_check.py'
MARKER = 'Comments are off on this site.'


def read(rel):
    with open(path(*rel.split('/')), encoding='utf-8') as fh:
        return fh.read()


def write(p, text, mode='w'):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, mode, **({} if 'b' in mode else {'encoding': 'utf-8', 'newline': '\n'})) as fh:
        fh.write(text)
    return p


def flat(text):
    return ' '.join(text.split())


# ---------------------------------------------------------------------------------------------------------------
# Item 33: plugin-check reads versions and updates; plugins, themes and core with an update left are a FAIL.

LIVE = ['advanced-custom-fields-pro', 'contact-form-7', 'wordpress-seo', 'contact-form-cfdb7',
        'webp-converter-for-media', 'litespeed-cache', 'wps-hide-login', 'wordfence']  # 0.23.0: both live only


class PluginUpdates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.site = write(os.path.join(self.tmp, '_plan', 'site.json'), json.dumps({'site_name': 'Corner Shop'}))

    def rows(self, update=None, env_names=LIVE):
        out = []
        for n in env_names:
            out.append({'name': n, 'status': 'active', 'title': n.replace('-', ' ').title(), 'version': '6.1',
                        'update': (update or {}).get(n, 'none')})
        return write(os.path.join(self.tmp, 'plugins.json'), json.dumps(out))

    def check(self, env, *more):
        return run(PLUGIN_CHECK, self.site, '--env', env, *more)

    def test_no_update_left(self):
        r = self.check('live', '--list', self.rows(), '-v')
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertTrue(r.stdout.startswith('OK plugin-check: live, 8 plugins as planned'), r.stdout)
        self.assertIn('contact-form-7 (active) 6.1', r.stdout)  # -v lists the versions for the report

    def test_a_plugin_update_left_is_a_fail_on_every_environment(self):
        r = self.check('live', '--list', self.rows({'contact-form-7': 'available'}))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('update left: Contact Form 7 6.1', r.stdout)
        staging = ['advanced-custom-fields-pro', 'contact-form-7', 'wordpress-seo']
        r = self.check('staging', '--list', self.rows({'wordpress-seo': 'available'}, staging))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('update left: Wordpress Seo 6.1', r.stdout)

    def test_themes(self):
        themes = write(os.path.join(self.tmp, 'themes.json'), json.dumps([
            {'name': 'shop', 'status': 'active', 'version': '1.0.0', 'update': 'none'},
            {'name': 'twentytwentyfive', 'status': 'inactive', 'version': '1.2', 'update': 'available'}]))
        r = self.check('live', '--list', self.rows(), '--themes', themes)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('update left: twentytwentyfive 1.2', r.stdout)
        write(themes, json.dumps([{'name': 'shop', 'status': 'active', 'version': '1.0.0', 'update': 'none'}]))
        self.assertEqual(self.check('live', '--list', self.rows(), '--themes', themes).returncode, 0)

    def test_core(self):
        core = os.path.join(self.tmp, 'core.txt')
        for current in ('', '[]', 'Success: WordPress is at the latest version.\n'):
            write(core, current)
            r = self.check('local', '--list', self.rows(env_names=LIVE[:3]), '--core', core)
            self.assertEqual(r.returncode, 0, f'{current!r}: {r.stdout}')
        write(core, json.dumps([{'version': '7.1.1', 'update_type': 'minor', 'package_url': 'https://x/7.1.1.zip'}]))
        r = self.check('local', '--list', self.rows(env_names=LIVE[:3]), '--core', core)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('update left: WordPress 7.1.1', r.stdout)

    def test_lists_without_the_fields_as_before(self):
        lst = write(os.path.join(self.tmp, 'p.json'), json.dumps([{'name': n, 'status': 'active'} for n in LIVE]))
        r = self.check('live', '--list', lst)
        self.assertEqual(r.stdout.splitlines()[0], 'OK plugin-check: live, 8 plugins as planned')

    def test_done_is_the_last_go_live_step_before_the_report(self):
        doc = load(PLUGIN_CHECK).__doc__
        self.assertIn('--themes', doc)
        self.assertIn('--core', doc)
        self.assertNotIn('the report is done', flat(doc))
        self.assertIn('before the report', flat(doc))


# ---------------------------------------------------------------------------------------------------------------
# Items 33 and 44: live-qa samples uploads images for WebP, proves the LiteSpeed page cache and the comment endpoint.

UPLOADS = ('<img src="/wp-content/uploads/2026/12/hero.jpg" srcset="/wp-content/uploads/2026/12/hero-640.jpg 640w, '
           '/wp-content/uploads/2026/12/hero-1280.jpg 1280w" alt=""><img src="https://cdn.example.net/x.jpg" alt="">'
           '<img src="/wp-content/uploads/2026/12/logo.svg" alt="">'
           '<img src="/wp-content/uploads/2026/12/spin.gif" alt="">')


class GoLiveSite(http.server.BaseHTTPRequestHandler):
    """server.webp (bool), server.cache ('hit', 'miss' or None: not LiteSpeed), server.comments ('off', 'open',
    'firewall'), server.images (bool: uploads images on the pages)."""

    def log_message(self, *args):
        pass

    def version_string(self):
        return 'LiteSpeed' if self.server.cache else 'nginx'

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
        p = urllib.parse.urlsplit(self.path).path
        if p == '/':
            extra = {}
            if self.server.cache:
                self.server.home_hits += 1
                extra['X-LiteSpeed-Cache'] = 'hit' if self.server.cache == 'hit' and self.server.home_hits > 1 else 'miss'
            imgs = UPLOADS if self.server.images else ''
            self.send(200, f'<html><head><title>Home</title></head><body><h1>Home</h1>{imgs}</body></html>',
                      headers=extra)
        elif p.startswith('/wp-content/uploads/') and p.endswith(('.svg', '.gif')):  # never made WebP
            self.send(200, 'img', 'image/svg+xml' if p.endswith('.svg') else 'image/gif')
        elif p.startswith('/wp-content/uploads/'):
            webp = self.server.webp and 'image/webp' in self.headers.get('Accept', '')
            self.send(200, 'img', 'image/webp' if webp else 'image/jpeg', {'Vary': 'Accept'})
        else:
            self.send(404, 'Not found')

    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0)
        self.server.posts.append((self.path, self.rfile.read(n)))
        mode = self.server.comments
        if mode == 'off':
            self.send(403, MARKER, 'text/plain; charset=utf-8')
        elif mode == 'firewall':
            self.send(403, '<html><body>Forbidden by the firewall</body></html>')
        else:
            self.send(200, '')


def go_live(webp=True, cache='hit', comments='off', images=True):
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), GoLiveSite)
    server.webp, server.cache, server.comments, server.images = webp, cache, comments, images
    server.posts, server.home_hits = [], 0
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def fake_wp_counts(hold, spam):
    """A stand-in for WP-CLI that answers `comment list --status=<s> --format=count`."""
    script = write(os.path.join(tempfile.mkdtemp(), 'fake-wp.py'),
                   'import sys\ncounts = %r\nstatus = [a.split("=")[1] for a in sys.argv if a.startswith("--status=")]\n'
                   'print(counts.get(status[0], 0) if "comment" in sys.argv and status else "")\n'
                   % {'hold': hold, 'spam': spam})
    return f'"{sys.executable.replace(os.sep, "/")}" "{script.replace(os.sep, "/")}"'


OTHER = 'pages,missing,seo,content,local,redirects,hosts,private,tls,recaptcha,branding,assets,mixed,social,attribution'


class LiveQaGoLive(unittest.TestCase):
    def qa(self, server, *args):
        try:
            r = run(LIVE_QA, f'http://127.0.0.1:{server.server_port}', '-', '--routes', '/', '--skip', OTHER,
                    '--delay', '0', '--timeout', '5', *args, timeout=120)
        finally:
            server.shutdown()
            server.server_close()
        return r, r.stdout

    def test_all_pass(self):
        server = go_live()
        r, out = self.qa(server)
        self.assertEqual(r.returncode, 0, out + r.stderr)
        self.assertIn('PASS WebP: 3 images under /wp-content/uploads/ on 1 pages, each answers WebP or AVIF', out)
        self.assertIn('PASS Cache: / answers x-litespeed-cache: hit on a second request', out)
        self.assertIn(f'PASS Comments off: /wp-comments-post.php answers 403 "{MARKER}"', out)
        self.assertNotIn('logo.svg', out)  # SVG and GIF are never converted: not sampled
        self.assertNotIn('spin.gif', out)
        self.assertEqual(server.posts, [('/wp-comments-post.php', b'')])  # one empty POST, nothing else

    def test_fails(self):
        r, out = self.qa(go_live(webp=False, cache='miss', comments='open'))
        self.assertEqual(r.returncode, 1, out)
        self.assertIn('FAIL WebP: /wp-content/uploads/2026/12/hero.jpg answers 200 image/jpeg, expected image/webp or '
                      'image/avif', out)
        self.assertIn('FAIL Cache: / answers x-litespeed-cache: miss on a second request, expected hit', out)
        self.assertIn('FAIL Comments off: /wp-comments-post.php answers 200: the comment endpoint is open', out)

    def test_a_403_without_the_marker_is_the_host(self):
        r, out = self.qa(go_live(comments='firewall'))
        self.assertIn('FAIL Comments off: /wp-comments-post.php answers 403 without "Comments are off on this site.": '
                      'a host firewall, not the site', out)

    def test_notes(self):
        r, out = self.qa(go_live(cache=None, images=False))
        self.assertEqual(r.returncode, 0, out)
        self.assertIn('NOTE WebP: no JPG or PNG under /wp-content/uploads/ on the checked pages', out)
        self.assertIn('NOTE Cache: the server is nginx, not LiteSpeed', out)
        r, out = self.qa(go_live(), '--image', '/wp-content/uploads/2026/12/hero.jpg')
        self.assertIn('PASS WebP: 3 images under /wp-content/uploads/ on 1 pages', out)  # --image is one of them
        r, out = self.qa(go_live(webp=False, cache='miss'), '--hidden')
        self.assertIn('NOTE WebP: staging', out)
        self.assertIn('NOTE Cache: staging', out)
        server = go_live(comments='open')
        r, out = self.qa(server, '--comments-open')
        self.assertIn('NOTE Comments off: comments are open on this site', out)
        self.assertEqual(server.posts, [])

    def test_held_comments_with_wp(self):
        r, out = self.qa(go_live(), '--wp', fake_wp_counts(2, 5))
        self.assertIn('FAIL Comments off: 2 held comments (wp comment list --status=hold)', out)
        self.assertIn('NOTE Comments off: 5 spam comments', out)
        r, out = self.qa(go_live(), '--wp', fake_wp_counts(0, 0))
        self.assertIn('PASS Comments off: 0 held comments', out)

    def test_groups_and_docstring(self):
        m = load(LIVE_QA)
        for g in ('webp', 'cache', 'comments'):
            self.assertIn(g, m.GROUPS)
        doc = flat(m.__doc__)
        self.assertIn('Read-only: GET only, plus one empty POST to wp-comments-post.php that cannot store anything',
                      doc)
        self.assertIn('x-litespeed-cache', doc)
        self.assertIn('Comments off', doc)


# ---------------------------------------------------------------------------------------------------------------
# Item 44: the must-use comments-off file, new-site.py, the client's wp-admin.

MU = 'assets/mu-plugin/kitwp-comments-off.php'
STUBS = r'''<?php
define( 'ABSPATH', '/' );
$GLOBALS['hooks'] = [];
$GLOBALS['sent'] = [];
function add_filter( $h, $f, $p = 10, $n = 1 ) { $GLOBALS['hooks'][ $h ][] = [ $f, $p ]; return true; }
function add_action( $h, $f, $p = 10, $n = 1 ) { return add_filter( $h, $f, $p, $n ); }
function remove_action( $h, $f, $p = 10 ) { $GLOBALS['removed'][] = $h; return true; }
function get_post_types() { return [ 'post' => 'post', 'page' => 'page' ]; }
function remove_post_type_support( $t, $f ) { $GLOBALS['unsupported'][] = $t . ':' . $f; }
function status_header( $c ) { $GLOBALS['sent'][] = $c; }
function __return_false() { return false; }
function wp_unslash( $v ) { return $v; }
function sanitize_text_field( $v ) { return trim( (string) $v ); }
function apply( $h, $v = null ) {
	foreach ( $GLOBALS['hooks'][ $h ] ?? [] as $x ) { $v = call_user_func( $x[0], $v ); }
	return $v;
}
'''


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class CommentsOffFile(unittest.TestCase):
    def php(self, body, script='/index.php'):
        code = STUBS + f"$_SERVER['SCRIPT_NAME'] = '{script}';\n" + read(MU).split('<?php', 1)[1] + '\n' + body
        f = write(os.path.join(tempfile.mkdtemp(), 'run.php'), code)
        return subprocess.run(['php', f], capture_output=True, text=True)

    def test_lints_and_header(self):
        src = read(MU)
        self.assertEqual(subprocess.run(['php', '-l', path(*MU.split('/'))], capture_output=True).returncode, 0)
        self.assertIn('Plugin Name: {{SITE_NAME}} comments off', src)
        self.assertIn("defined( 'ABSPATH' ) || exit;", src)
        self.assertIn("define( 'KITWP_COMMENTS_OFF', true );", src)

    def test_closed_everywhere(self):
        out = self.php(textwrap.dedent('''
            foreach ( [ 'init' ] as $h ) { usort( $GLOBALS['hooks'][ $h ], fn( $a, $b ) => $a[1] <=> $b[1] ); }
            foreach ( $GLOBALS['hooks']['init'] as $x ) { call_user_func( $x[0] ); }
            $m = apply( 'xmlrpc_methods', [ 'pingback.ping' => 1, 'pingback.extensions.getPingbacks' => 1, 'wp.getPosts' => 1 ] );
            echo json_encode( [
                'open' => apply( 'comments_open', true ), 'pings' => apply( 'pings_open', true ),
                'status' => apply( 'pre_option_default_comment_status', false ),
                'ping' => apply( 'pre_option_default_ping_status', false ),
                'flag' => apply( 'pre_option_default_pingback_flag', false ),
                'headers' => apply( 'wp_headers', [ 'X-Pingback' => 'x', 'X-Other' => 'y' ] ),
                'methods' => array_keys( $m ), 'feed' => apply( 'feed_links_show_comments_feed', true ),
                'unsupported' => $GLOBALS['unsupported'], 'defined' => defined( 'KITWP_COMMENTS_OFF' ),
            ] );'''))
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        got = json.loads(out.stdout)
        self.assertEqual((got['open'], got['pings'], got['feed']), (False, False, False))
        self.assertEqual((got['status'], got['ping'], got['flag']), ('closed', 'closed', '0'))
        self.assertEqual(got['headers'], {'X-Other': 'y'})
        self.assertEqual(got['methods'], ['wp.getPosts'])
        self.assertEqual(sorted(got['unsupported']), ['page:comments', 'page:trackbacks', 'post:comments',
                                                      'post:trackbacks'])
        self.assertTrue(got['defined'])

    def test_comment_post_answers_403_with_the_marker(self):
        body = ("register_shutdown_function( fn() => print( '|' . json_encode( $GLOBALS['sent'] ) ) );\n"
                "usort( $GLOBALS['hooks']['init'], fn( $a, $b ) => $a[1] <=> $b[1] );\n"
                "call_user_func( $GLOBALS['hooks']['init'][0][0] ); echo 'NOT STOPPED';")
        out = self.php(body, '/wp-comments-post.php')
        self.assertTrue(out.stdout.startswith(MARKER + '|[403]'), out.stdout + out.stderr)
        self.assertNotIn('NOT STOPPED', out.stdout)
        out = self.php(body, '/index.php')
        self.assertIn('NOT STOPPED', out.stdout)


def new_site(root, **extra):
    from test_retro_0912 import site_json
    theme = os.path.join(root, 'wp-content', 'themes', 'shop')
    write(os.path.join(root, 'wp-includes', 'version.php'), "<?php $wp_version = '7.1';\n")
    write(os.path.join(theme, 'style.css'), '/*\nTheme Name: Barebones\nText Domain: barebones\n*/\n')
    return run('scripts/new-site.py', site_json(root, **extra))


class NewSiteComments(unittest.TestCase):
    def test_off_by_default(self):
        root = os.path.join(tempfile.mkdtemp(), 'shop')
        r = new_site(root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        mu = os.path.join(root, 'wp-content', 'mu-plugins', 'shop-comments-off.php')
        self.assertTrue(os.path.isfile(mu), r.stdout)
        with open(mu, encoding='utf-8') as fh:
            src = fh.read()
        self.assertNotIn('kitwp', src.lower())
        self.assertIn("define( 'SHOP_COMMENTS_OFF', true );", src)
        self.assertIn('comments off', r.stdout)

    def test_open_when_the_site_needs_them(self):
        root = os.path.join(tempfile.mkdtemp(), 'shop')
        r = new_site(root, comments=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(os.path.exists(os.path.join(root, 'wp-content', 'mu-plugins', 'shop-comments-off.php')))
        self.assertIn('comments open', r.stdout)

    def test_example_and_plan(self):
        self.assertIs(json.loads(read('assets/site.example.json'))['comments'], False)
        self.assertRegex(read('assets/plan/PLAN.template.md'), r'(?m)^\| Comments \|')
        self.assertIn('comments', read('references/phases-and-qa.md').split('## All rules at the plan')[1][:900])

    def test_client_admin_hides_comments_when_off(self):
        src = read('assets/theme/includes/client-admin.php')
        self.assertGreaterEqual(src.count("defined( 'KITWP_COMMENTS_OFF' )"), 2)  # the menu and the toolbar


# ---------------------------------------------------------------------------------------------------------------
# Item 37: lead_email_check.py, on emails built from the kit's own templates and the real attribution rows.

SITE_VALUES = {'{{BRAND_COLOUR}}': '#1F4E79', '{{SITE_NAME}}': 'Example Co', '{{PHONE_TEL}}': '+15550100',
               '{{PHONE_DISPLAY}}': '+1 555 0100', '{{EMAIL}}': 'hello@example.com',
               '[_kitk_site]': 'https://example.org/', '[_kitk_logo]': 'https://example.org/logo.png',
               '[_kitk_badge]': '<a href="https://agency.example/" target="_blank"><img src="https://example.org/'
                                'badge.png" width="120" alt="Agency"></a>',
               '[_kitk_subject]': 'New enquiry', '[_kitk_preheader]': 'New enquiry from TEST Sam, Repairs',
               '[name]': 'TEST Sam', '[phone]': '0400 000 000', '[_kitk_tel]': '0400000000',
               '[_kitk_email]': 'sam@example.com', '[postcode]': '2000', '[service]': 'Repairs',
               '[_kitk_when]': 'This week', '[msg]': 'TEST please ignore', '[_kitk_via]': 'Contact page',
               '[_kitk_year]': '2026', '[_kitk_name]': 'Sam', '[_kitk_rating]': '', '[_kitk_services]': '',
               '[_kitk_posts]': ''}
JOURNEY = {'last_seen': '2026-12-18 01:00', 'visits': 1, 'engaged_seconds': 45, 'pages_viewed': 2,
           'page_path': ['Home', 'Contact'], 'device': 'desktop', 'sent_page': 'Contact'}
PAID_URL = 'https://example.org/contact/?utm_source=google&utm_medium=cpc&utm_campaign=Test&gclid=TEST'
PAID = dict(JOURNEY, utm_source='google', utm_medium='cpc', utm_campaign='Test', gclid='TEST', landing_page=PAID_URL)
DIRECT = dict(JOURNEY, landing_page='https://example.org/contact/')
OLD_LABELS = ['Lead Source', 'Google Ads Campaign ID', 'Google Click ID', 'Landing Page', 'Referrer',
              'Lead Source Date', 'Form Submitted From', 'First Touch Source', 'First Visit Date',
              'First Touch Landing Page', 'First Touch Referrer']
OLD_BLOCK = ('<table><tr><td colspan="2">Lead Attribution</td></tr>'
             + ''.join(f'<tr><td>{x}:</td><td>none</td></tr>' for x in OLD_LABELS)
             + '<tr><td>UTM Source:</td><td>google</td></tr></table>')


def kit_mail(template, intent='', source=''):
    text = read('assets/seed/' + template)
    for k, v in dict(SITE_VALUES, **{'[_kitk_intent]': intent, '[_kitk_source]': source}).items():
        text = text.replace(k, v)
    return text


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class LeadEmailCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from test_attribution_0160 import posted, tag
        cls.tmp = tempfile.mkdtemp(prefix='leadmail-')
        mails, parts = {}, {}
        for name, touch in (('paid', PAID), ('direct', DIRECT)):
            post = posted(dict(touch), referer=touch['landing_page'])
            parts[name] = (tag(post, '_kitk_intent'), tag(post))
            mails[name] = kit_mail('lead-email.html', *parts[name])
        cls.paid, cls.direct = mails['paid'], mails['direct']
        intent, source = parts['paid']
        t = lambda n: os.path.join(cls.tmp, n)
        write(t('paid.html'), '<!--\nTo: office@example.com\nSubject: New enquiry\n-->\n' + cls.paid)
        msg = email.message.EmailMessage()
        msg['To'], msg['Subject'] = 'office@example.com', 'New enquiry'
        msg.set_content('WARM LEAD\n\nLead record\nGoogle Click ID: TEST\nutm_source: google\n')  # a text part's record
        msg.add_alternative(cls.paid, subtype='html')
        write(t('paid.eml'), msg.as_bytes(), 'wb')
        write(t('direct.txt'), 'To: office@example.com\nSubject: New enquiry\nMIME-Version: 1.0\n'
                               'Content-Type: text/html; charset=utf-8\n\n' + cls.direct)
        write(t('direct.json'), json.dumps({'to': 'office@example.com', 'subject': 'New enquiry', 'html': cls.direct,
                                            'text': 'Lead record'}))
        write(t('old.html'), kit_mail('lead-email.html', intent, OLD_BLOCK))
        write(t('plain.html'), f'<html><body><p>{intent}</p>{source}</body></html>')  # no logo, no badge
        write(t('autoreply.html'), kit_mail('autoreply-email.html'))
        write(t('autoreply-left.html'), kit_mail('autoreply-email.html').replace('Thank you for contacting',
                                                                                  '[_kitk_rating] Thank you'))
        cls.t = staticmethod(t)

    def check(self, *args):
        r = run(LEAD_CHECK, *args)
        return r, r.stdout

    def test_paid_lead_in_two_formats(self):
        r, out = self.check(self.t('paid.html'), self.t('paid.eml'), '--expect', 'paid')
        self.assertEqual(r.returncode, 0, out + r.stderr)
        self.assertEqual(out.count('(lead email)'), 2, out)
        for group in ('Branded', 'Intent line', 'Where this lead came from', 'What they did', 'Old block',
                      'Expect paid'):
            self.assertIn(f'PASS {group}:', out)
        self.assertIn('Source "Paid Search (Google Ads)", Campaign "Test"', out)
        self.assertTrue(out.rstrip().splitlines()[-1].startswith('RESULT: ALL PASS'), out)

    def test_direct_lead_in_two_formats(self):
        r, out = self.check(self.t('direct.txt'), self.t('direct.json'), '--expect', 'direct')
        self.assertEqual(r.returncode, 0, out + r.stderr)
        self.assertIn('PASS Expect direct: Source "Direct"', out)

    def test_wrong_expectation_old_block_and_unbranded_fail(self):
        r, out = self.check(self.t('paid.html'), '--expect', 'direct')
        self.assertEqual(r.returncode, 1, out)
        self.assertIn('FAIL Expect direct: Source "Paid Search (Google Ads)", expected "Direct"', out)
        r, out = self.check(self.t('old.html'))
        self.assertEqual(r.returncode, 1, out)
        self.assertIn('FAIL Old block: the old "Lead Attribution" table', out)
        self.assertIn('FAIL Where this lead came from:', out)
        r, out = self.check(self.t('plain.html'))
        self.assertIn('FAIL Branded:', out)
        self.assertRegex(out, r'RESULT: \d+ FAIL')

    def test_auto_reply(self):
        r, out = self.check(self.t('autoreply.html'))
        self.assertEqual(r.returncode, 0, out + r.stderr)
        self.assertIn('(auto-reply)', out)
        self.assertIn('PASS Branded:', out)
        self.assertIn('PASS Leftovers:', out)
        r, out = self.check(self.t('autoreply-left.html'))
        self.assertEqual(r.returncode, 1, out)
        self.assertIn('FAIL Leftovers: [_kitk_rating]', out)

    def test_usage(self):
        self.assertEqual(self.check()[0].returncode, 2)
        self.assertEqual(self.check(self.t('none.html'))[0].returncode, 2)
        for name, body in (('empty.json', '[]'), ('nodicts.json', '["x", 1]')):  # no email read: never ALL PASS
            r, out = self.check(write(self.t(name), body))
            self.assertEqual(r.returncode, 2, out)
            self.assertNotIn('ALL PASS', out)

    def test_module_shared_with_forms_check(self):
        m = load(LEAD_CHECK, 'lead_email_check')
        self.assertEqual(m.branded_problem(self.paid), '')
        self.assertEqual(m.attribution_problems(self.paid, 'paid'), [])
        self.assertEqual(m.attribution_problems(self.direct, 'direct'), [])
        self.assertIn('import lead_email_check', read('scripts/report/forms-check.py'))
        self.assertNotIn('def branded_problem', read('scripts/report/forms-check.py'))


# ---------------------------------------------------------------------------------------------------------------
# The docs: one source per rule, the others point at it.

class Docs0220(unittest.TestCase):
    def test_go_live_finish(self):
        launch = read('references/launch.md')
        self.assertIn('- Go-live finish', launch.split('## Before the day')[0])
        sec = launch.split('## Go-live finish', 1)[1].split('\n## ', 1)[0]
        order = ['wp db export', 'wp core update', 'wp plugin update --all', 'wp theme update --all',
                 'wp converter-for-media regenerate', 'wp litespeed-presets apply essentials', 'wp litespeed-purge all',
                 'Comments off', 'plugin-check.py --env live --done --files']
        idx = [sec.find(x) for x in order]
        self.assertNotIn(-1, idx, dict(zip(order, idx)))
        self.assertEqual(idx, sorted(idx))
        self.assertIn('## Changes on live after launch', launch)

    def test_report_after_the_clean_up(self):
        for f in ('assets/launch/RUNBOOK.template.md', 'references/launch.md', 'references/qa-report.md',
                  'references/wordpress-essentials.md', 'scripts/report/plugin-check.py', 'SKILL.md',
                  'references/phase-steps.md'):
            self.assertNotIn('the report is done', flat(read(f)), f)

    def test_runbook(self):
        rb = read('assets/launch/RUNBOOK.template.md')
        for x in ('--fields=name,status,title,version,update', '--themes', '--core', 'wp converter-for-media regenerate',
                  'wp litespeed-presets apply essentials', 'max_input_vars', 'live-qa.py', 'forms-email.md > The '
                  'lead-email standard', 'lead_email_check.py'):
            self.assertIn(x, rb)
        five = flat(rb.split('## 5.', 1)[1].split('## 6.', 1)[0])
        self.assertRegex(five, r'\*\*Clean-up[^*]*the last step before the report')

    def test_comments_off_docs(self):
        sec = read('references/build.md').split('## Comments off', 1)[1].split('\n## ', 1)[0]
        for x in ('wp comment list --status=spam --format=count', 'wp db export', 'wp comment delete',
                  'KITWP_CLIENT_HIDE_POSTS', 'wp-comments-post.php', 'live-qa.py'):
            self.assertIn(x, sec)
        self.assertIn('Comments off', read('assets/launch/RUNBOOK.template.md'))
        self.assertIn('Comments off', read('references/qa-report.md'))

    def test_lead_email_standard(self):
        sec = read('references/forms-email.md').split('## The lead-email standard: pass/fail lines', 1)[1]
        sec = sec.split('\n## ', 1)[0]
        for x in ('forms-check.py', 'lead_email_check.py', 'lead-test.mjs', 'Paid Search (Google Ads)', 'Direct',
                  'Lead Attribution', 'Bcc'):
            self.assertIn(x, sec)
        for f in ('references/qa-run.md', 'references/qa-report.md'):
            self.assertIn('forms-email.md` > The lead-email standard', read(f), f)
        self.assertIn('lead_email_check.py', read('references/scripts.md'))

    def test_live_traps(self):
        sec = read('references/launch.md').split('## Changes on live after launch', 1)[1].split('\n## ', 1)[0]
        for x in ('max_input_vars', "document.querySelectorAll('#post [name]').length", 'File Manager', 'CRLF',
                  'cpanel_backup.js', 'zoho-command-center', 'wp db export'):
            self.assertIn(x, sec)
        gotchas = read('references/gotchas.md')
        self.assertIn('max_input_vars', gotchas)
        self.assertIn('File Manager', gotchas)

    def test_code_quality(self):
        sec = read('references/build.md').split('## Code quality', 1)[1].split('\n## ', 1)[0]
        self.assertEqual(re.findall(r'(?m)^(\d)\. \*\*', sec), ['1', '2', '3', '4', '5'])
        for x in ('DRY', 'KISS', 'SOLID', 'dup_check.py', 'code-quality.md` > DRY, KISS and SOLID (S)'):
            self.assertIn(x, flat(sec))
        rule = flat(read('SKILL.md').split('11. **Code:**', 1)[1].split('12. **', 1)[0])
        for x in ('DRY', 'KISS', 'SOLID'):
            self.assertIn(x, rule)
        row = [x for x in read('references/qa-run.md').splitlines() if x.startswith('| Code quality |')][0]
        for x in ('dup_check.py', 'one job per function'):
            self.assertIn(x, row)
        self.assertFalse(glob_any('dup_check.py'), 'no copied-block script of our own')

    def test_skill_trimmed(self):
        size = len(read('SKILL.md').encode('utf-8'))
        self.assertLessEqual(size, 15890)
        self.assertLessEqual(SKILL_CAP, 16100)
        self.assertIn('## [0.22.0] - 2026-12-18', read('CHANGELOG.md'))

    def test_no_bugherd(self):
        for root, dirs, files in os.walk(path()):
            dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules', 'site')]
            for f in files:
                if f.endswith(('.md', '.py', '.php', '.js', '.mjs', '.json', '.txt', '.html')) and f != os.path.basename(
                        __file__):
                    with open(os.path.join(root, f), encoding='utf-8', errors='replace') as fh:
                        self.assertNotIn('bugherd', fh.read().lower(), f)


def glob_any(name):
    return any(name in files for _, _, files in os.walk(path('scripts')))


if __name__ == '__main__':
    unittest.main()
