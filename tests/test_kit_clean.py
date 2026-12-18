"""The starter kit ships clean: what a project does not ask for is not copied, examples never seed in "Run all".

Quote form and chat parts only when site.json asks ("quote", "chat"); the seeder's Run all skips any step whose
seed file is still the kit's example; the package leaves out the Command Center files; email images are PNG or JPG
at the logo's own height; local mail goes to a file unless the developer asks to send; the _tw lint config knows
the browser.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

from helpers import load, path, run

pkg = load('scripts/launch/package.py', 'launch_package_kit_clean')
INC = 'assets/theme/includes/'


def read(p):
    with open(p, encoding='utf-8') as fh:
        return fh.read()


def write(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    return p


def sha(p):
    with open(p, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def site_json(root, **extra):
    site = json.loads(read(path('assets', 'site.example.json')))
    site.update(site_name='Corner Shop', domain='cornershop.example.org', wp_root=root, local_host='shop.test',
                site_dir='shop', theme='shop', prefix='shop', key='cs', starter='barebones')
    site.update(extra)
    return write(os.path.join(root, '_plan', 'site.json'), json.dumps(site))


def barebones(**extra):
    """A WordPress folder with a Barebones starter, after new-site.py. Returns (result, root, theme)."""
    root = os.path.join(tempfile.mkdtemp(), 'shop')
    theme = os.path.join(root, 'wp-content', 'themes', 'shop')
    write(os.path.join(root, 'wp-includes', 'version.php'), "<?php $wp_version = '7.1';\n")
    write(os.path.join(theme, 'style.css'), '/*\nTheme Name: Barebones\nText Domain: barebones\n*/\n')
    r = run('scripts/new-site.py', site_json(root, **extra))
    return r, root, theme


def theme_settings(root):
    """Build the field groups from the project's own copy of the builder; the Theme Settings fields."""
    tool = os.path.join(root, '_plan', 'tools', 'acf', 'build_field_groups.py')
    r = subprocess.run([sys.executable, tool], capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        raise AssertionError(r.stdout + r.stderr)
    out = os.path.join(root, 'wp-content', 'themes', 'shop', 'acf-json', 'group_cs_theme_settings.json')
    return json.loads(read(out))['fields']


def php_function(file, name):
    m = re.search(r'^function ' + re.escape(name) + r'\(.*?^}\n', read(path(file)), re.S | re.M)
    if not m:
        raise AssertionError(f'{name} not found in {file}')
    return m.group(0)


def run_php(stubs, functions, body):
    code = '<?php\n' + stubs + '\n' + '\n'.join(php_function(f, n) for f, n in functions) + '\n' + body
    f = write(os.path.join(tempfile.mkdtemp(), 'run.php'), code)
    out = subprocess.run(['php', f], capture_output=True, text=True, timeout=60)
    if out.returncode:
        raise AssertionError(out.stdout + out.stderr)
    return json.loads(out.stdout)


class QuoteAndChatOnlyWhenAsked(unittest.TestCase):
    """The quote form (Theme Settings tab, pop-up, seed example) and the chat example are off by default."""

    @classmethod
    def setUpClass(cls):
        cls.r, cls.root, cls.theme = barebones()

    def test_default_copies_no_quote_or_chat_parts(self):
        self.assertEqual(self.r.returncode, 0, self.r.stdout + self.r.stderr)
        seed = os.path.join(self.root, '_setup', 'seed')
        for f in ('quote-form.txt', 'chat-form.txt'):
            self.assertFalse(os.path.exists(os.path.join(seed, f)), f)
        forms = json.loads(read(os.path.join(seed, 'forms.json')))
        self.assertNotIn('quote', forms)
        self.assertNotIn('chat', forms)
        self.assertNotIn('qf_service_options', json.loads(read(os.path.join(seed, 'settings.json'))))
        self.assertFalse(os.path.exists(os.path.join(self.theme, 'template-parts', 'sections', 'lead-form.php')))
        self.assertFalse(os.path.exists(os.path.join(self.theme, 'assets', 'chat-save.js')))
        self.assertIn("const SHOP_QUOTE_POPUP = 'true' === 'false';",
                      read(os.path.join(self.theme, 'includes', 'config.php')))

    def test_default_theme_settings_have_no_quote_tab(self):
        fields = theme_settings(self.root)
        self.assertNotIn('Quote form', [x['label'] for x in fields if x['type'] == 'tab'])
        self.assertNotIn('qf_service_options', [x['name'] for x in fields])

    def test_site_json_asks_for_them(self):
        r, root, theme = barebones(quote=True, chat=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        seed = os.path.join(root, '_setup', 'seed')
        for f in ('quote-form.txt', 'chat-form.txt'):
            self.assertTrue(os.path.exists(os.path.join(seed, f)), f)
        forms = json.loads(read(os.path.join(seed, 'forms.json')))
        self.assertEqual(sorted(k for k in forms if not k.startswith('_')), ['chat', 'quote'])
        self.assertIn('qf_service_options', json.loads(read(os.path.join(seed, 'settings.json'))))
        self.assertTrue(os.path.exists(os.path.join(theme, 'template-parts', 'sections', 'lead-form.php')))
        self.assertTrue(os.path.exists(os.path.join(theme, 'assets', 'chat-save.js')))
        self.assertIn("const SHOP_QUOTE_POPUP = 'true' === 'true';", read(os.path.join(theme, 'includes', 'config.php')))
        fields = theme_settings(root)
        self.assertIn('Quote form', [x['label'] for x in fields if x['type'] == 'tab'])
        self.assertIn('qf_service_options', [x['name'] for x in fields])

    def test_popup_hooked_only_when_on(self):
        forms = read(path(INC + 'forms.php'))
        self.assertNotRegex(forms, r"(?m)^add_action\( 'kitwp_quote_form'")
        self.assertIn("if ( defined( 'KITWP_QUOTE_POPUP' ) && KITWP_QUOTE_POPUP ) {\n"
                      "\tadd_action( 'kitwp_quote_form', 'kitwp_popup_form' );\n}", forms)
        self.assertIn("const KITWP_QUOTE_POPUP = 'true' === '{{QUOTE_POPUP}}';", read(path(INC + 'config.php')))

    def test_example_site_json_has_the_switch_off(self):
        site = json.loads(read(path('assets', 'site.example.json')))
        self.assertIs(site.get('quote'), False)
        self.assertIs(site.get('chat'), False)


class RunAllSkipsExamples(unittest.TestCase):
    """The seeder's Run all never applies a seed file that is still the kit's example; a step run on its own does."""

    @classmethod
    def setUpClass(cls):
        cls.r, cls.root, cls.theme = barebones()
        cls.seed = os.path.join(cls.root, '_setup', 'seed')

    def test_new_site_records_the_examples(self):
        self.assertEqual(self.r.returncode, 0, self.r.stdout + self.r.stderr)
        files = json.loads(read(os.path.join(self.seed, 'examples.json')))['files']
        for f in ('pages.json', 'seo.json', 'forms.json', 'media.json', 'menus.json', 'settings.json',
                  'template-pages.json', 'og-images.json', 'redirects.json'):
            self.assertEqual(files.get(f), sha(os.path.join(self.seed, f)), f)
        for f in ('lead-email.html', 'autoreply-email.html'):  # the email templates are the site's, not examples
            self.assertNotIn(f, files)

    def test_quote_and_chat_examples_recorded_when_copied(self):
        r, root, _ = barebones(quote=True, chat=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        files = json.loads(read(os.path.join(root, '_setup', 'seed', 'examples.json')))['files']
        self.assertIn('quote-form.txt', files)
        self.assertIn('chat-form.txt', files)

    def test_rerun_never_marks_a_real_file(self):
        r, root, _ = barebones()
        pages = os.path.join(root, '_setup', 'seed', 'pages.json')
        write(pages, '[]\n')
        r = run('scripts/new-site.py', os.path.join(root, '_plan', 'site.json'))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        files = json.loads(read(os.path.join(root, '_setup', 'seed', 'examples.json')))['files']
        self.assertNotEqual(files.get('pages.json'), sha(pages))

    def test_runner_uses_the_plan(self):
        seed = read(path(INC + 'seed.php'))
        self.assertIn('kitwp_seed_run_plan( array_keys( $steps ), $run )', seed)
        self.assertNotIn("'all' === $run || $step === $run", seed)

    @unittest.skipUnless(shutil.which('php'), 'needs PHP')
    def test_run_all_skips_example_steps(self):
        tmp = tempfile.mkdtemp()
        example = '[ { "slug": "about", "title": "About" } ]\n'
        write(os.path.join(tmp, 'pages.json'), example)
        write(os.path.join(tmp, 'settings.json'), '{ "business_name": "Corner Shop" }\n')
        write(os.path.join(tmp, 'forms.json'), '{ "contact": { "form_file": "quote-form.txt" } }\n')
        write(os.path.join(tmp, 'quote-form.txt'), '[text* name]\n')
        write(os.path.join(tmp, 'seo.json'), '{}\n')
        write(os.path.join(tmp, 'og-images.json'), '{ "/": "/x.jpg" }\n')
        files = {f: sha(os.path.join(tmp, f)) for f in ('pages.json', 'quote-form.txt', 'og-images.json')}
        files['settings.json'] = '0' * 64  # changed since new-site.py wrote it: the site's own data
        write(os.path.join(tmp, 'examples.json'), json.dumps({'files': files}))
        stubs = ("define( 'KITWP_SEED_DIR', " + json.dumps(tmp.replace('\\', '/')) + ' );\n'
                 "function trailingslashit( $s ) { return rtrim( $s, '/\\\\' ) . '/'; }\n"
                 "function sanitize_file_name( $s ) { return basename( (string) $s ); }\n"
                 "function apply_filters( $hook, $value ) { return $value; }\n")
        funcs = [(INC + 'seed.php', n) for n in ('kitwp_seed_dir', 'kitwp_seed_json', 'kitwp_seed_step_files',
                                                  'kitwp_seed_example_files', 'kitwp_seed_run_plan')]
        steps = "[ 'media', 'settings', 'forms', 'flex_pages', 'seo', 'redirects' ]"
        got = run_php(stubs, funcs, f'echo json_encode( [ kitwp_seed_run_plan( {steps}, "all" ), '
                                    f'kitwp_seed_run_plan( {steps}, "flex_pages" ), '
                                    f'kitwp_seed_example_files( "forms" ) ] );')
        every, alone, forms = got
        self.assertEqual(every['run'], ['media', 'settings', 'redirects'])
        self.assertEqual(every['skipped'], {'forms': ['quote-form.txt'], 'flex_pages': ['pages.json'],
                                            'seo': ['og-images.json']})
        self.assertEqual(alone['run'], ['flex_pages'])  # asked for by name: the example runs
        self.assertFalse(alone['skipped'])
        self.assertEqual(forms, ['quote-form.txt'])


class PackageLeavesOutTheBoard(unittest.TestCase):
    def test_filters_list_board_tasks_eod(self):
        r = run('scripts/launch/duplicator-filters.py', 'C:/sites/shop', 'shop')
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.splitlines()
        for p in ('board.md', 'tasks', 'eod', 'handoff.md', 'ai-handoff-summary.md'):
            self.assertIn(f'C:/sites/shop/{p};', lines, p)

    def test_archive_check_refuses_the_board(self):
        fd, z = tempfile.mkstemp(suffix='_archive.zip')
        os.close(fd)
        with zipfile.ZipFile(z, 'w') as zf:
            for n in ('index.php', 'board.md', 'wp-content/themes/shop/style.css'):
                zf.writestr(n, 'x')
        self.assertEqual(pkg.check_archive(z, 'shop')['hits'], ['board.md'])


class StarterFilesRecorded(unittest.TestCase):
    """new-site.py records the starter's own PHP files as it left them (_setup/starter-files.json): qa-fast's
    WordPress-Docs run leaves a file out while it is unchanged; the kit's files are never in the record."""

    def test_record_lists_the_starter_files_once(self):
        root = os.path.join(tempfile.mkdtemp(), 'shop')
        theme = os.path.join(root, 'wp-content', 'themes', 'shop')
        write(os.path.join(root, 'wp-includes', 'version.php'), "<?php $wp_version = '7.1';\n")
        write(os.path.join(theme, 'style.css'), '/*\nTheme Name: Barebones\nText Domain: barebones\n*/\n')
        write(os.path.join(theme, 'index.php'), "<?php\nget_header();\nget_footer();\n")
        write(os.path.join(theme, 'includes', 'setup.php'), "<?php\nfunction barebones_setup() {}\n")
        r = run('scripts/new-site.py', site_json(root))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        rec_path = os.path.join(root, '_setup', 'starter-files.json')
        files = json.loads(read(rec_path))['files']
        self.assertEqual(sorted(files), ['includes/setup.php', 'index.php'])
        self.assertEqual(files['includes/setup.php'], sha(os.path.join(theme, 'includes', 'setup.php')))
        write(os.path.join(theme, 'index.php'), '<?php\n// the build\'s own now\n')
        run('scripts/new-site.py', site_json(root))  # a re-run keeps the first record
        self.assertEqual(json.loads(read(rec_path))['files'], files)


class EmailImages(unittest.TestCase):
    """The logo keeps its own shape (width-bound, height auto), and email images are PNG or JPG, never WebP."""

    def test_logo_height_not_fixed(self):
        for name in ('lead-email.html', 'autoreply-email.html'):
            text = read(path('assets', 'seed', name))
            img = re.search(r'<img src="\[_kitk_logo\]"[^>]*>', text)
            self.assertTrue(img, name)
            self.assertNotRegex(img.group(0), r'\sheight=', name)
            self.assertIn('height:auto', img.group(0), name)

    def test_no_webp_in_the_email_templates(self):
        for name in ('lead-email.html', 'autoreply-email.html'):
            self.assertNotIn('.webp', read(path('assets', 'seed', name)).lower(), name)

    def test_logo_and_badge_go_through_the_email_image_check(self):
        media = read(path(INC + 'media.php'))
        for fn in ('kitwp_email_logo_url', 'kitwp_email_badge'):
            body = php_function(INC + 'forms-mail.php', fn)
            self.assertIn('kitwp_email_image_url(', body, fn)
            self.assertNotIn('wp_get_attachment_url', body, fn)
        self.assertIn('function kitwp_email_image_url(', media)

    @unittest.skipUnless(shutil.which('php'), 'needs PHP')
    def test_email_image_url_never_webp(self):
        stubs = ("function wp_get_attachment_url( $id ) { return $GLOBALS['att'][ $id ][0] ?? false; }\n"
                 "function wp_get_original_image_url( $id ) { return $GLOBALS['att'][ $id ][1] ?? false; }\n"
                 "function wp_parse_url( $u, $c = -1 ) { return parse_url( $u, $c ); }\n"
                 "$GLOBALS['att'] = [\n"
                 "  1 => [ 'https://x.test/logo.png', 'https://x.test/logo.png' ],\n"
                 "  2 => [ 'https://x.test/logo-scaled.webp', 'https://x.test/logo.png' ],\n"
                 "  3 => [ 'https://x.test/logo.webp', 'https://x.test/logo.webp' ],\n"
                 "  4 => [ 'https://x.test/photo.JPG?ver=2', false ],\n"
                 "  5 => [ 'https://x.test/logo.svg', false ],\n"
                 "];\n")
        got = run_php(stubs, [(INC + 'media.php', 'kitwp_email_image_url'),
                              (INC + 'media.php', 'kitwp_email_image_ok')],
                      'echo json_encode( array_map( "kitwp_email_image_url", [ 1, 2, 3, 4, 5, 0 ] ) );')
        self.assertEqual(got, ['https://x.test/logo.png', 'https://x.test/logo.png', '', 'https://x.test/photo.JPG?ver=2',
                               '', ''])


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class LocalMailToFile(unittest.TestCase):
    """A local copy keeps every email in _setup/mail/ and sends nothing, even with a working sendmail."""

    def decide(self, env, ready, send):
        stubs = (f"function wp_get_environment_type() {{ return '{env}'; }}\n"
                 f"function kitwp_local_mailer_ready() {{ return {ready}; }}\n"
                 "function apply_filters( $hook, $value ) { return 'kitwp_mail_to_file' === $hook && null !== "
                 "$GLOBALS['to_file'] ? $GLOBALS['to_file'] : $value; }\n"
                 f'$GLOBALS["to_file"] = {send};\n')
        return run_php(stubs, [(INC + 'forms-local-mail.php', 'kitwp_local_mail_to_file')],
                       'echo json_encode( kitwp_local_mail_to_file( null, [] ) );')

    def test_file_only_by_default(self):
        self.assertIs(self.decide('local', 'true', 'null'), True)  # a sendmail that could send: still the file

    def test_sending_only_when_asked_and_possible(self):
        self.assertIsNone(self.decide('local', 'true', 'false'))
        self.assertIs(self.decide('local', 'false', 'false'), True)

    def test_not_local_untouched(self):
        self.assertIsNone(self.decide('production', 'true', 'null'))


TW_ESLINT = """import globals from 'globals';
import js from '@eslint/js';

export default [
	{
		ignores: ['**/*.min.js', '**/vendor/'],
	},
	{
		files: ['javascript/**/*.js'],
		languageOptions: {
			globals: {
				...globals.browser,
			},
		},
	},
];
"""


class LintBrowserGlobals(unittest.TestCase):
    def test_kit_config_lets_a_caught_error_go_unused(self):
        cfg = read(path('assets', 'lint', 'eslint.config.js'))
        self.assertIn("caughtErrors: 'none'", cfg)
        self.assertIn('globals: browser', cfg)

    def test_tw_config_gets_browser_globals_for_the_theme_scripts(self):
        tmp = tempfile.mkdtemp()
        root = os.path.join(tmp, 'shop')
        tr = os.path.join(root, 'wp-content', 'themes', 'shop')
        write(os.path.join(root, 'wp-includes', 'version.php'), "<?php $wp_version = '7.1';\n")
        write(os.path.join(tr, 'theme', 'style.css'), '/*\nTheme Name: Shop\nText Domain: shop\n*/\n')
        write(os.path.join(tr, 'theme', 'functions.php'), '<?php\nfunction shop_setup() {}\n')
        cfg = write(os.path.join(tr, 'eslint.config.js'), TW_ESLINT)
        sj = site_json(root, starter='tw')
        r = run('scripts/new-site.py', sj)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = read(cfg)
        self.assertIn("files: ['theme/assets/**/*.js', 'theme/js/**/*.js']", text)
        self.assertEqual(text.count('...globals.browser'), 2)
        self.assertIn("caughtErrors: 'none'", text)
        self.assertTrue(text.rstrip().endswith('];'))
        run('scripts/new-site.py', sj)
        self.assertEqual(read(cfg), text)  # once


def phpcs():
    """PHPCS with WordPress-Docs: KITWP_PHPCS (a phpcs path) or phpcs on the PATH."""
    found = os.environ.get('KITWP_PHPCS') or shutil.which('phpcs')
    return found if found and os.path.exists(found) else None


@unittest.skipUnless(phpcs() and shutil.which('php'), 'needs PHPCS with WordPress-Docs (KITWP_PHPCS)')
class DocComments(unittest.TestCase):
    def test_kit_php_passes_wordpress_docs(self):
        theme = path('assets', 'theme')
        r = subprocess.run(['php', phpcs(), '--standard=WordPress-Docs', '--report=summary', '-q',
                            os.path.join(theme, 'includes'), os.path.join(theme, 'template-parts'),
                            os.path.join(theme, 'functions.php'), path('assets', 'mu-plugin')],
                           capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
