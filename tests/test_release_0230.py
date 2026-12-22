"""0.23.0: a mega menu gets its own options page, every part editable (item 45); the best original of every image
goes into the Media Library, with a sharpness list (item 46); the login is hidden on live with WPS Hide Login,
Wordfence is the very last go-live step with Nova kept working, and the login page wears the site's design with the
agency badge footer (item 47)."""
import http.server
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse

from helpers import load, path, run

PLUGIN_CHECK = 'scripts/report/plugin-check.py'
LIVE_QA = 'scripts/report/live-qa.py'
ORIGINALS = 'scripts/seed/originals.py'
MEGA = 'assets/theme/includes/mega-menu.php'
LOGIN = 'assets/theme/includes/login.php'
SLUG = 'quiet-harbour-7'  # a made-up slug for the tests (the team's real one lives only in the developer's profile)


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


def php(code):
    f = write(os.path.join(tempfile.mkdtemp(), 'run.php'), code)
    return subprocess.run(['php', f], capture_output=True, text=True)


def new_site(root, **extra):
    from test_retro_0912 import site_json
    theme = os.path.join(root, 'wp-content', 'themes', 'shop')
    write(os.path.join(root, 'wp-includes', 'version.php'), "<?php $wp_version = '7.1';\n")
    write(os.path.join(theme, 'style.css'), '/*\nTheme Name: Barebones\nText Domain: barebones\n*/\n')
    return run('scripts/new-site.py', site_json(root, **extra))


# ---------------------------------------------------------------------------------------------------------------
# Item 45: the mega menu options page.

def build(mega):
    """Run the field group builder with MEGA_MENU filled (None: the raw kit file) and return (result, files)."""
    root = tempfile.mkdtemp()
    text = read('scripts/acf/build_field_groups.py').replace('{{THEME}}', 'shop')
    if mega is not None:
        text = text.replace('{{MEGA_MENU}}', mega)
    tool = write(os.path.join(root, '_plan', 'tools', 'acf', 'build_field_groups.py'), text)
    shutil.copy(path('scripts', 'acf', 'dev_words.py'), os.path.dirname(tool))
    os.makedirs(os.path.join(root, 'wp-content', 'themes', 'shop'))
    r = subprocess.run([sys.executable, tool], capture_output=True, text=True)
    out = os.path.join(root, 'wp-content', 'themes', 'shop', 'acf-json')
    return r, out, sorted(os.listdir(out)) if os.path.isdir(out) else []


def names(fields):
    return [x['name'] for x in fields if x.get('name')]


class MegaMenuFields(unittest.TestCase):
    def test_only_when_the_design_has_one(self):
        for mega in ('no', None):
            r, _, files = build(mega)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertNotIn('group_kitk_mega_menu.json', files)
            self.assertNotIn('ui_options_page_kitk_mega_menu.json', files)
            self.assertIn('group_kitk_theme_settings.json', files)

    def test_its_own_page_everything_editable(self):
        r, out, files = build('yes')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('group_kitk_mega_menu.json', files)
        with open(os.path.join(out, 'ui_options_page_kitk_mega_menu.json'), encoding='utf-8') as fh:
            page = json.load(fh)
        self.assertEqual(page['menu_slug'], 'kitk-mega-menu')
        self.assertEqual(page['parent_slug'], 'none')  # its own top-level page (0.23.1)
        self.assertEqual(page['title'], 'Mega Menu')
        with open(os.path.join(out, 'group_kitk_mega_menu.json'), encoding='utf-8') as fh:
            group = json.load(fh)
        self.assertEqual(group['location'], [[{'param': 'options_page', 'operator': '==', 'value': 'kitk-mega-menu'}]])
        panels = group['fields'][0]
        self.assertEqual((panels['name'], panels['type'], panels['key']), ('mega_panels', 'repeater', 'field_kitk_mm_mega_panels'))
        sub = {x['name']: x for x in panels['sub_fields'] if x.get('name')}
        for name in ('menu_item', 'columns', 'featured', 'footer_link'):
            self.assertIn(name, sub)
        columns = {x['name']: x for x in sub['columns']['sub_fields'] if x.get('name')}
        self.assertEqual(columns['links']['type'], 'repeater')
        self.assertEqual(sorted(names(columns['links']['sub_fields'])), ['description', 'image', 'link'])
        self.assertIn('heading', columns)
        self.assertEqual(sorted(names(sub['featured']['sub_fields'])), ['button', 'heading', 'image', 'show', 'text'])

    def test_new_site_turns_it_on(self):
        root = os.path.join(tempfile.mkdtemp(), 'shop')
        r = new_site(root, mega_menu=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        theme = os.path.join(root, 'wp-content', 'themes', 'shop')
        with open(os.path.join(theme, 'includes', 'config.php'), encoding='utf-8') as fh:
            self.assertIn('const SHOP_MEGA_MENU = true;', fh.read())
        with open(os.path.join(root, '_plan', 'tools', 'acf', 'build_field_groups.py'), encoding='utf-8') as fh:
            self.assertIn("MEGA_MENU = 'yes' == 'yes'", fh.read())
        self.assertTrue(os.path.isfile(os.path.join(theme, 'includes', 'mega-menu.php')))
        root = os.path.join(tempfile.mkdtemp(), 'shop')
        r = new_site(root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(root, 'wp-content', 'themes', 'shop', 'includes', 'config.php'), encoding='utf-8') as fh:
            self.assertIn('const SHOP_MEGA_MENU = false;', fh.read())

    def test_example_and_loader(self):
        self.assertIs(json.loads(read('assets/site.example.json'))['mega_menu'], False)
        self.assertIn("'mega-menu',", read('assets/theme/functions.php'))
        self.assertIn("'login',", read('assets/theme/functions.php'))
        self.assertIn('group_kitk_mega_menu.json', read('assets/theme/includes/seed-settings.php'))


MEGA_STUBS = r'''<?php
define( 'ABSPATH', '/' );
const KITWP_MEGA_MENU = %s;
$GLOBALS['reads'] = 0;
function add_action( ...$a ) {}
function add_filter( ...$a ) {}
function wp_strip_all_tags( $t ) { return strip_tags( $t ); }
function kitwp_rows( $v ) { return is_array( $v ) ? array_values( array_filter( $v, 'is_array' ) ) : []; }
function get_field( $key, $where ) {
	++$GLOBALS['reads'];
	return 'field_kitk_mm_mega_panels' === $key && 'option' === $where ? [
		[ 'menu_item' => ' Services ', 'columns' => [ [ 'heading' => 'Repairs', 'links' => [ [ 'link' => [ 'url' => '/a/', 'title' => 'A' ] ] ] ] ] ],
		[ 'menu_item' => 'About', 'columns' => [] ],
	] : null;
}
'''


class MegaMenuReader(unittest.TestCase):
    def run_php(self, on, body):
        code = MEGA_STUBS % ('true' if on else 'false') + read(MEGA).split('<?php', 1)[1] + '\n' + body
        r = php(code)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_lints(self):
        self.assertEqual(subprocess.run(['php', '-l', path(*MEGA.split('/'))], capture_output=True).returncode, 0)

    def test_panels_by_menu_item_one_read(self):
        out = self.run_php(True, (
            "echo count( kitwp_mega_menu() ), '|';\n"
            "$p = kitwp_mega_menu_panel( 'services' ); echo $p ? $p['columns'][0]['heading'] : 'none', '|';\n"
            "echo kitwp_mega_menu_panel( 'Contact' ) ? 'yes' : 'none', '|';\n"
            "echo kitwp_mega_menu_panel( 'About' ) ? 'yes' : 'none', '|', $GLOBALS['reads'];\n"))
        self.assertEqual(out, '1|Repairs|none|none|1')  # About has no columns: no panel; one read of the option

    def test_off_reads_nothing(self):
        out = self.run_php(False, "echo count( kitwp_mega_menu() ), '|', $GLOBALS['reads'];\n")
        self.assertEqual(out, '0|0')


# ---------------------------------------------------------------------------------------------------------------
# Item 46: the best original of each image, and the sharpness list.

def png(width, height=10):
    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 13) + b'IHDR' + ihdr + b'\0\0\0\0'


def jpeg(width, height=10):
    sof = b'\xff\xc0' + struct.pack('>HBHHB', 11, 8, height, width, 1) + b'\x01\x11\x00'
    return b'\xff\xd8' + b'\xff\xe0' + struct.pack('>H', 4) + b'\0\0' + sof + b'\xff\xd9'


def webp(width, height=10):
    vp8x = b'VP8X' + struct.pack('<I', 10) + b'\0\0\0\0' + (width - 1).to_bytes(3, 'little') + \
        (height - 1).to_bytes(3, 'little')
    return b'RIFF' + struct.pack('<I', 4 + len(vp8x)) + b'WEBP' + vp8x


class Originals(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.pub = os.path.join(self.tmp, 'public')
        self.seed = os.path.join(self.tmp, 'seed')
        self.client = os.path.join(self.tmp, 'client-files')
        files = {
            'public/images/hero.webp': webp(1200), 'public/images/hero.jpg': jpeg(2400),   # JPG beside the WebP
            'public/images/team.jpg': jpeg(900),                                          # plain JPG, big enough
            'public/images/van.png': png(500), 'client-files/photos/VAN.png': png(1600),  # a better client file
            'public/images/tiny.webp': webp(300),                                         # WebP only, too small
            'public/logo.svg': b'<svg xmlns="http://www.w3.org/2000/svg"/>',
        }
        for rel, data in files.items():
            write(os.path.join(self.tmp, *rel.split('/')), data, 'wb')
        variants = {'640': '/_img/x-640.webp'}
        media = [
            {'src': '/images/hero.webp', 'alt': 'Hero', 'width': 1200, 'priority': True, 'variants': variants},
            {'src': '/images/team.jpg', 'alt': 'Team', 'width': 800, 'variants': variants},
            {'src': '/images/van.png', 'alt': 'Van', 'width': 600, 'variants': variants},
            {'src': '/images/tiny.webp', 'alt': 'Tiny', 'shown': 640, 'variants': variants},
            {'src': '/logo.svg', 'alt': 'Logo'},
        ]
        for m in media:  # export.mjs copied the source files into <seed>/files/
            rel = m['src'].strip('/').split('/')
            os.makedirs(os.path.join(self.seed, 'files', *rel[:-1]), exist_ok=True)
            shutil.copyfile(os.path.join(self.pub, *rel), os.path.join(self.seed, 'files', *rel))
        write(os.path.join(self.seed, 'media.json'), json.dumps(media))

    def go(self, *extra):
        r = run(ORIGINALS, self.seed, '--public', self.pub, *extra)
        with open(os.path.join(self.seed, 'media.json'), encoding='utf-8') as fh:
            return r, {m['src']: m for m in json.load(fh)}

    def test_best_original_never_the_webp(self):
        r, media = self.go('--originals', self.client)
        hero, team, van, tiny = (media[k] for k in ('/images/hero.webp', '/images/team.jpg', '/images/van.png',
                                                    '/images/tiny.webp'))
        self.assertEqual(hero['original'], '/images/hero.jpg')
        self.assertEqual(hero['original_width'], 2400)
        self.assertEqual(hero['variants'], {})  # WordPress makes the sizes from the better original
        self.assertTrue(os.path.isfile(os.path.join(self.seed, 'files', 'images', 'hero.jpg')))
        self.assertEqual(team['original'], '/images/team.jpg')
        self.assertEqual(team['variants'], {'640': '/_img/x-640.webp'})  # same file: the static widths stay, 1:1
        self.assertEqual(van['original_width'], 1600)
        self.assertTrue(van['original'].endswith('VAN.png'))
        self.assertTrue(os.path.isfile(os.path.join(self.seed, 'files', *van['original'].strip('/').split('/'))))
        self.assertEqual(tiny['original'], '/images/tiny.webp')  # nothing better anywhere: kept, never upscaled
        self.assertNotIn('original', media['/logo.svg'])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(r.stdout.startswith('WARN originals: 4 images, 2 better originals, 1 too small'), r.stdout)
        self.assertIn('/images/tiny.webp: 300 px, shown at 640 px', r.stdout)
        with open(os.path.join(self.seed, 'sharpness.md'), encoding='utf-8') as fh:
            sharp = fh.read()
        self.assertIn('| /images/tiny.webp | 300 | 640 |', sharp)
        self.assertIn('higher-resolution', sharp)

    def test_hero_needs_twice_its_width(self):
        r, media = self.go()  # no client files: the van stays at 500 px, shown at 600
        self.assertIn('/images/van.png: 500 px, shown at 600 px', r.stdout)
        self.assertNotIn('/images/hero.webp:', r.stdout)  # 2400 >= 2 x 1200

    def test_all_sharp_is_ok_and_idempotent(self):
        os.remove(os.path.join(self.pub, 'images', 'tiny.webp'))
        with open(os.path.join(self.seed, 'media.json'), encoding='utf-8') as fh:
            media = [m for m in json.load(fh) if m['src'] != '/images/tiny.webp']
        write(os.path.join(self.seed, 'media.json'), json.dumps(media))
        r, first = self.go('--originals', self.client)
        self.assertTrue(r.stdout.startswith('OK originals: 3 images, 2 better originals, 0 too small'), r.stdout)
        r, again = self.go('--originals', self.client)
        self.assertEqual(first, again)

    def test_a_narrower_original_never_replaces_a_wider_file(self):
        write(os.path.join(self.pub, 'images', 'wide.webp'), webp(1600), 'wb')
        write(os.path.join(self.pub, 'images', 'wide.jpg'), jpeg(800), 'wb')  # a thumbnail, not the original
        write(os.path.join(self.seed, 'files', 'images', 'wide.webp'), webp(1600), 'wb')
        with open(os.path.join(self.seed, 'media.json'), encoding='utf-8') as fh:
            media = json.load(fh) + [{'src': '/images/wide.webp', 'alt': 'Wide', 'width': 800, 'variants': {'640': 'x'}}]
        write(os.path.join(self.seed, 'media.json'), json.dumps(media))
        r, media = self.go()
        self.assertEqual(media['/images/wide.webp']['original'], '/images/wide.webp')
        self.assertEqual(media['/images/wide.webp']['variants'], {'640': 'x'})

    def test_widths_of_every_format(self):
        m = load(ORIGINALS)
        d = tempfile.mkdtemp()
        sof2 = b'\xff\xc2' + struct.pack('>HBHHB', 11, 8, 10, 1234, 1) + b'\x01\x11\x00'
        vp8l = b'RIFF' + struct.pack('<I', 30) + b'WEBPVP8L' + struct.pack('<I', 10) + b'\x2f' + \
            struct.pack('<I', (777 - 1) | ((10 - 1) << 14)) + b'\0' * 10
        vp8 = b'RIFF' + struct.pack('<I', 30) + b'WEBPVP8 ' + struct.pack('<I', 10) + b'\0\0\0\x9d\x01\x2a' + \
            struct.pack('<HH', 640, 10) + b'\0' * 10
        cases = {'fill.jpg': (b'\xff\xd8\xff\xff\xff\xe0' + struct.pack('>H', 4) + b'\0\0' + sof2, 1234),
                 'vp8l.webp': (vp8l, 777), 'vp8.webp': (vp8, 640), 'a.gif': (b'GIF89a' + struct.pack('<HH', 99, 5), 99),
                 'bad.jpg': (b'\xff\xd8garbage', 0)}
        for name, (data, width) in cases.items():
            self.assertEqual(m.image_width(write(os.path.join(d, name), data, 'wb')), width, name)

    def test_seeder_uses_the_original(self):
        src = read('assets/theme/includes/seed-media.php')
        self.assertIn("(string) ( $item['original'] ?? $item['src'] )", src)
        loop = src.split("$id = media_handle_sideload(")[0].rsplit("if ( ! empty( $item['variants'] ) ) {", 1)
        self.assertEqual(len(loop), 2)  # the no-sizes filter is added only for an item with static widths
        after = src.split("$id = media_handle_sideload(")[1]
        self.assertLess(after.index("remove_filter( 'intermediate_image_sizes_advanced'"), after.index('is_wp_error'))


# ---------------------------------------------------------------------------------------------------------------
# Item 47: the login slug, live-only plugins, the login check, the branded login page.

class LoginSlug(unittest.TestCase):
    def test_profile_example_has_a_placeholder(self):
        prof = json.loads(read('profile.example.json'))
        self.assertIn('login_slug', prof)
        kp = load('scripts/kitprofile.py')
        self.assertIsNotNone(kp.login_slug_problem(prof['login_slug']))  # the placeholder is never used

    def test_bot_words_refused(self):
        kp = load('scripts/kitprofile.py')
        for bad in ('login', 'admin', 'my-admin', 'wp-dashboard', 'backend', 'signin', 'secure-login', 'a b', '',
                    'wp', 'x/y'):
            self.assertIsNotNone(kp.login_slug_problem(bad), bad)
        for good in (SLUG, 'harbour-desk-42'):
            self.assertIsNone(kp.login_slug_problem(good), good)

    def test_cli_prints_only_the_slug(self):
        r = run('scripts/kitprofile.py', '--login-slug', '--profile')  # no value: a FAIL line, not a traceback
        self.assertEqual(r.returncode, 1)
        self.assertNotIn('Traceback', r.stderr)
        for slug, code in ((SLUG, 0), ('wp-admin', 1)):
            prof = write(os.path.join(tempfile.mkdtemp(), 'profile.local.json'), json.dumps({'login_slug': slug}))
            r = run('scripts/kitprofile.py', '--login-slug', '--profile', prof)
            self.assertEqual(r.returncode, code, r.stderr)
            self.assertEqual(r.stdout, SLUG if code == 0 else '')  # nothing else: it goes into a command
            if code:
                self.assertNotIn(slug, r.stderr)


LIVE = ['advanced-custom-fields-pro', 'contact-form-7', 'wordpress-seo', 'contact-form-cfdb7',
        'webp-converter-for-media', 'litespeed-cache']


class LiveOnlySecurity(unittest.TestCase):
    def check(self, env, plugins, *extra):
        tmp = tempfile.mkdtemp()
        site = write(os.path.join(tmp, '_plan', 'site.json'), json.dumps({'site_name': 'Corner Shop'}))
        rows = [{'name': n, 'status': 'active', 'title': n, 'version': '1', 'update': 'none'} for n in plugins]
        lst = write(os.path.join(tmp, 'plugins.json'), json.dumps(rows))
        return run(PLUGIN_CHECK, site, '--env', env, '--list', lst, *extra)

    def test_never_on_local_or_staging(self):
        for env in ('local', 'staging'):
            base = ['advanced-custom-fields-pro', 'contact-form-7', 'wordpress-seo']
            r = self.check(env, base)
            self.assertEqual(r.returncode, 0, r.stdout)
            for plugin in ('wps-hide-login', 'wordfence'):
                r = self.check(env, base + [plugin])
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn('live only', r.stdout)

    def test_hide_login_on_live_wordfence_last(self):
        r = self.check('live', LIVE)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('WPS Hide Login', r.stdout)
        r = self.check('live', LIVE + ['wps-hide-login'])  # before the last step Wordfence may be missing
        self.assertEqual(r.returncode, 0, r.stdout)
        r = self.check('live', LIVE + ['wps-hide-login'], '--done')  # the last step: Wordfence must be there
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('Wordfence', r.stdout)
        r = self.check('live', LIVE + ['wps-hide-login', 'wordfence'], '--done')
        self.assertEqual(r.returncode, 0, r.stdout)


class LoginSite(http.server.BaseHTTPRequestHandler):
    """server.hidden (bool): WPS Hide Login active with SLUG."""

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
        form = '<form name="loginform" id="loginform" method="post"><input name="log"></form>'
        if p == '/':
            self.send(200, '<html><head><title>Home</title></head><body><h1>Home</h1></body></html>')
        elif p == '/wp-admin/admin-ajax.php':
            self.send(400, '0')
        elif self.server.hidden and p in ('/wp-admin/', '/wp-admin'):
            self.send(302, '', {'Location': '/404'})
        elif self.server.hidden and p == f'/{SLUG}/':
            self.send(200, form)
        elif not self.server.hidden and p == '/wp-login.php':
            self.send(200, form)
        elif not self.server.hidden and p.startswith('/wp-admin'):
            self.send(302, '', {'Location': '/wp-login.php?redirect_to=x'})
        else:
            self.send(404, '<html><body>Page not found</body></html>')


class LiveQaLogin(unittest.TestCase):
    OTHER = ('pages,missing,seo,content,local,redirects,hosts,private,tls,recaptcha,branding,assets,mixed,social,'
             'attribution,webp,cache,comments')

    def qa(self, hidden, profile_slug=SLUG, *args):
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), LoginSite)
        server.hidden = hidden
        threading.Thread(target=server.serve_forever, daemon=True).start()
        prof = write(os.path.join(tempfile.mkdtemp(), 'profile.local.json'),
                     json.dumps({'login_slug': profile_slug} if profile_slug is not None else {}))
        try:
            r = run(LIVE_QA, f'http://127.0.0.1:{server.server_port}', '-', '--routes', '/', '--skip', self.OTHER,
                    '--delay', '0', '--timeout', '5', '--profile', prof, *args, timeout=120)
        finally:
            server.shutdown()
            server.server_close()
        return r, r.stdout

    def test_hidden_login_passes_and_the_slug_is_never_printed(self):
        r, out = self.qa(True, SLUG, '-v')
        self.assertEqual(r.returncode, 0, out + r.stderr)
        self.assertIn('PASS Login: /wp-admin/ answers 404 (logged out)', out)
        self.assertIn('PASS Login: /wp-login.php answers 404', out)
        self.assertIn('PASS Login: /<login slug>/ answers 200 with the login form', out)
        self.assertIn('PASS Login: /wp-admin/admin-ajax.php answers 400', out)
        self.assertNotIn(SLUG, out + r.stderr)

    def test_open_login_fails(self):
        r, out = self.qa(False)
        self.assertEqual(r.returncode, 1, out)
        self.assertIn('FAIL Login: /wp-login.php answers 200 with the login form', out)
        self.assertIn('FAIL Login: /<login slug>/ answers 404', out)
        self.assertNotIn(SLUG, out + r.stderr)

    def test_notes(self):
        r, out = self.qa(False, None)
        self.assertIn('NOTE Login: no login_slug in the profile', out)
        r, out = self.qa(False, 'admin')
        self.assertIn('FAIL Login: the profile\'s login_slug', out)
        r, out = self.qa(False, SLUG, '--hidden')
        self.assertIn('NOTE Login: staging', out)
        self.assertIn('login', load(LIVE_QA).GROUPS)


LOGIN_STUBS = r'''<?php
define( 'ABSPATH', '/' );
const KITWP_BRAND_COLOUR = '#1F4E79';
$GLOBALS['hooks'] = [];
function add_action( $h, $f, $p = 10 ) { $GLOBALS['hooks'][ $h ][] = $f; }
function add_filter( $h, $f, $p = 10 ) { $GLOBALS['hooks'][ $h ][] = $f; }
function kitwp_setting( $n ) { return 'logo' === $n ? 7 : null; }
function wp_get_attachment_url( $id ) { return 7 === $id ? 'https://shop.example/wp-content/uploads/logo.svg' : ''; }
function home_url( $p = '' ) { return 'https://shop.example' . $p; }
function get_bloginfo( $s ) { return 'Corner Shop'; }
function get_stylesheet_directory() { return __DIR__; }
function kitwp_asset( $p ) { return 'https://shop.example/wp-content/themes/shop/' . $p; }
function wp_enqueue_style( ...$a ) { $GLOBALS['styles'][] = $a; }
function wp_add_inline_style( $h, $css ) { echo $css; }
function esc_url( $u ) { return $u; }
function esc_attr( $u ) { return $u; }
function esc_html( $u ) { return $u; }
function esc_html__( $t, $d ) { return $t; }
function __( $t, $d ) { return $t; }
function kitwp_agency_badge() { echo '<a data-kitwp-badge="agency">badge</a>'; }
function kitwp_head_tags() {}
'''


class LoginPage(unittest.TestCase):
    def test_lints_and_hooks(self):
        self.assertEqual(subprocess.run(['php', '-l', path(*LOGIN.split('/'))], capture_output=True).returncode, 0)
        code = LOGIN_STUBS + read(LOGIN).split('<?php', 1)[1] + textwrap_tail()
        r = php(code)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        out = r.stdout
        self.assertIn('url=https://shop.example/', out)          # the logo links home, not wordpress.org
        self.assertIn('text=Corner Shop', out)
        self.assertIn('uploads/logo.svg', out)                   # the client's logo from Theme Settings > Branding
        self.assertIn('#1F4E79', out)                            # the brand colour
        self.assertIn('data-kitwp-badge="agency"', out)          # the agency badge footer
        self.assertNotIn('Website by', out)                      # 0.26.2: the badge stands alone
        self.assertIn('head=kitwp_head_tags', out)               # the site's fonts and favicon on the login page

    def test_no_logo_yet_shows_the_site_name_never_wordpress(self):
        code = LOGIN_STUBS.replace("return 'logo' === $n ? 7 : null;", 'return null;') + \
            read(LOGIN).split('<?php', 1)[1] + textwrap_tail()
        r = php(code)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('#login h1 a{background-image:none;text-indent:0', r.stdout)

    def test_login_css_and_docs(self):
        self.assertTrue(os.path.isfile(path('assets', 'theme', 'assets', 'login.css')))
        css = read('assets/theme/assets/login.css')
        for var in ('--kitwp-login-bg', '--kitwp-login-brand', '--kitwp-login-font', '--kitwp-login-card'):
            self.assertIn(var, css)


def textwrap_tail():
    return '''
foreach ( [ 'login_headerurl', 'login_headertext' ] as $h ) {
	foreach ( $GLOBALS['hooks'][ $h ] as $f ) { echo explode( '_', $h )[1] === 'headerurl' ? 'url=' : 'text=', $f( 'x' ), "\\n"; }
}
foreach ( $GLOBALS['hooks']['login_enqueue_scripts'] as $f ) { $f(); }
foreach ( $GLOBALS['hooks']['login_footer'] as $f ) { $f(); }
foreach ( $GLOBALS['hooks']['login_head'] as $f ) { echo "\\nhead=", $f, "\\n"; }
'''


# ---------------------------------------------------------------------------------------------------------------
class Docs0230(unittest.TestCase):
    def test_mega_menu_rule(self):
        doc = flat(read('references/build.md').split('## Mega menu')[1].split('\n## ')[0])
        for s in ('Only when the design has one', 'site.json "mega_menu": true', 'Mega Menu', 'kitwp_mega_menu',
                  'mobile', 'nothing in the theme files'):
            self.assertIn(s, doc)

    def test_media_rule(self):
        doc = flat(read('references/build.md').split('## Media')[1].split('\n## ')[0])
        for s in ('originals.py', 'never the source\'s WebP', 'sharpness.md', 'no upscaling', 'higher-resolution'):
            self.assertIn(s, doc)

    def test_go_live_order(self):
        doc = flat(read('references/launch.md').split('## Go-live finish')[1].split('\n## ')[0])
        for s in ('WPS Hide Login', 'live only', 'login_slug', 'Do Not Cache URIs', 'Wordfence', 'very last',
                  'Disable WordPress application passwords', 'nova-ready.py', 'live-qa.py', '2FA'):
            self.assertIn(s, doc)
        self.assertLess(doc.index('Duplicator deleted'), doc.index('Wordfence installed'))
        self.assertLess(doc.index('Wordfence installed'), doc.index('--done'))
        runbook = read('assets/launch/RUNBOOK.template.md')
        for s in ('WPS Hide Login', 'Wordfence', 'nova-ready.py'):
            self.assertIn(s, runbook)

    def test_nova_names_wordfence_option(self):
        self.assertIn('Disable WordPress application passwords', read('scripts/report/nova-ready.py'))


if __name__ == '__main__':
    unittest.main()
