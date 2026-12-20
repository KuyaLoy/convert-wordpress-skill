"""0.26.0: location / suburb pages at scale (item 50), a kit feature behind site.json "location_pages": one page per
page type x suburb from one Default text, each page editable on its own (empty box = the default), {location} and
[location] filled everywhere the kit fills tokens, Add suburbs, bin = 301, plain words for the client."""
import json
import os
import re
import sys
import tempfile
import unittest

from helpers import path
from test_release_0230 import build, php, read, write

sys.path.insert(0, path('scripts', 'acf'))
import dev_words  # noqa: E402

LOC = 'assets/theme/includes/location-pages.php'
PARTS = ('words', 'fields', 'make', 'admin', 'seo')  # location-pages-<part>.php, loaded by LOC when the feature is on
LOC_FILES = [LOC] + ['assets/theme/includes/location-pages-%s.php' % p for p in PARTS]
TOKENS = 'assets/theme/includes/helpers-tokens.php'

STUBS = r'''<?php
define( 'ABSPATH', '/' );
const KITWP_LOCATION_PAGES = %s;
const KITWP_LOCATION_BASE = '';
const KITWP_LOCATION_TYPES = [];
$GLOBALS['hooks'] = [];
function add_action( $hook, ...$a ) { $GLOBALS['hooks'][] = $hook; }
function add_filter( $hook, $cb = null, ...$a ) { $GLOBALS['hooks'][] = $hook; $GLOBALS['cb'][ $hook ][] = $cb; }
function apply_filters( $hook, $value, ...$a ) { foreach ( $GLOBALS['cb'][ $hook ] ?? [] as $cb ) { $value = $cb( $value, ...$a ); } return $value; }
function __( $t, $d = '' ) { return $t; }
'''


def run_loc(on, body, extra=''):
    # location-pages.php ends with a top-level return when the feature is off: require it from its own file, so that
    # return only leaves that file and the test body still runs.
    tmp = tempfile.mkdtemp()
    requires = ''
    for rel in LOC_FILES:  # in functions.php's order
        loc = write(os.path.join(tmp, os.path.basename(rel)), read(rel))
        requires += 'require ' + json.dumps(loc.replace('\\', '/')) + ';\n'
    code = STUBS % ('true' if on else 'false') + extra + read(TOKENS).split('<?php', 1)[1] + '\n' + requires + body
    r = php(code)
    assert r.returncode == 0, r.stdout + r.stderr
    return json.loads(r.stdout)


def loc_text():
    """The feature's PHP: the loader and its parts."""
    return '\n'.join(read(rel) for rel in LOC_FILES)


def screen_words(text):
    """The words of every __(), esc_html__(), esc_attr_e() and _n() string in a PHP file."""
    return re.findall(r"(?:__|esc_html__|esc_attr_e|esc_html_e|_n)\(\s*'((?:[^'\\]|\\.)*)'", text)


class Wiring(unittest.TestCase):
    def test_files_and_order(self):
        for rel in LOC_FILES:
            self.assertTrue(os.path.isfile(path(rel)), rel)
            self.assertLessEqual(read(rel).count('\n'), 300, rel)
            self.assertIn("if ( ! KITWP_LOCATION_PAGES ) {\n\treturn;\n}", read(rel), rel)
        self.assertTrue(os.path.isfile(path('assets', 'theme', 'template-parts', 'location-page.php')))
        fn = read('assets/theme/functions.php')
        self.assertIn("\t'mega-menu',\n\t'location-pages',\n" + ''.join("\t'location-pages-%s',\n" % p for p in PARTS), fn)
        self.assertLess(fn.index("'helpers-tokens'"), fn.index("'location-pages'"))
        config = read('assets/theme/includes/config.php')
        for const in ('KITWP_LOCATION_PAGES = {{LOCATION_PAGES_ON}}', "KITWP_LOCATION_BASE = '{{LOCATION_BASE}}'",
                      'KITWP_LOCATION_TYPES = {{LOCATION_TYPES}}'):
            self.assertIn(const, config)
        self.assertIn("if ( KITWP_LOCATION_PAGES ) {\n\t\t$keep[] = 'edit.php?post_type=' . KITWP_LOC_PAGE;",
                      read('assets/theme/includes/client-admin.php'))
        site = json.loads(read('assets/site.example.json'))
        self.assertIs(site['location_pages'], False)

    def test_off_registers_nothing(self):
        self.assertEqual(run_loc(False, "echo json_encode( $GLOBALS['hooks'] );"), [])

    def test_on_registers_the_feature(self):
        hooks = set(run_loc(True, "echo json_encode( $GLOBALS['hooks'] );"))
        for hook in ('init', 'acf/pre_load_value', 'acf/load_reference', 'acf/prepare_field', 'kitwp_tokens',
                     'kitwp_token_aliases', 'wp_trash_post', 'untrashed_post', 'rewrite_rules_array', 'post_type_link',
                     'request', 'wpseo_register_extra_replacements', 'wpseo_metadesc', 'kitwp_schema_blocks',
                     'template_include', 'admin_notices', 'acf/save_post'):
            self.assertIn(hook, hooks)


class Tokens(unittest.TestCase):
    def test_square_alias_only_for_location_names(self):
        got = run_loc(True, '''echo json_encode( [
            kitwp_token_replace( 'A {location}, [location], [suburb], [phone], {phone}', [ 'location' => 'Bondi', 'suburb' => 'Bondi', 'phone' => '02' ] ),
            kitwp_token_has( 'only [location]' ),
        ] );''')
        self.assertEqual(got, ['A Bondi, Bondi, Bondi, [phone], 02', True])

    def test_no_alias_without_the_feature(self):
        got = run_loc(False, "echo json_encode( [ kitwp_token_replace( '[location] {location}', [ 'location' => 'X' ] ), kitwp_token_has( '[x]' ) ] );")
        self.assertEqual(got, ['[location] X', False])

    def test_typo_closest_word(self):
        got = run_loc(True, "echo json_encode( [ kitwp_loc_closest( 'locaton', kitwp_loc_names() ), kitwp_loc_closest( 'Postcod', kitwp_loc_names() ), kitwp_loc_closest( 'banana', kitwp_loc_names() ) ] );")
        self.assertEqual(got, ['location', 'postcode', ''])


class Addresses(unittest.TestCase):
    def test_root_rule_only_with_fixed_words(self):
        got = run_loc(True, '''echo json_encode( [
            kitwp_loc_pattern_regex( 'dental-{location}' ),
            kitwp_loc_pattern_regex( '{location}-orthodontist' ),
            kitwp_loc_pattern_regex( '{location}' ),
            kitwp_loc_pattern_regex( 'Dental Care {location}' ),
        ] );''')
        self.assertEqual(got[2], '')
        for regex, slug in ((got[0], 'dental-bondi-beach'), (got[1], 'bondi-beach-orthodontist'),
                            (got[3], 'dental-care-bondi')):
            self.assertRegex(slug, '^(' + regex + ')$')
        self.assertNotRegex('dental-bondi/child', '^(' + got[0] + ')$')


class QaPassOne(unittest.TestCase):
    """The fresh reader's pass 1: a blog post at the root wins, an earlier address pattern keeps its pages, the
    suburb's local proof reaches the page, nearby links have a tap area."""

    def test_old_patterns_keep_their_rule(self):
        got = run_loc(True, """
            function get_post_meta( $id, $key, $single ) { return '_kitk_loc_old_addresses' === $key ? [ 'dental-{location}', '' ] : 'dentist-{location}'; }
            echo json_encode( kitwp_loc_address_patterns( 7 ) );""")
        self.assertEqual(got, ['dentist-{location}', 'dental-{location}'])
        make = read('assets/theme/includes/location-pages-make.php')
        self.assertIn('foreach ( kitwp_loc_address_patterns( $id ) as $pattern )', make)
        self.assertIn("get_page_by_path( $name, OBJECT, [ 'page', 'post' ] )", make)
        self.assertIn("[ 'name' => $name ]", make)
        self.assertIn("preg_match( '#^(?:' . $regex . ')$#', $post->post_name )", make)  # QA pass 2: bare {location}
        loader = read(LOC)
        self.assertIn("add_action( 'acf/save_post', 'kitwp_loc_keep_old_address', 5 );", loader)

    def test_local_proof_and_tap_area(self):
        self.assertIn('function kitwp_loc_local(', loc_text())
        tpl = read('assets/theme/template-parts/location-page.php')
        self.assertIn('$kitwp_local   = kitwp_loc_local();', tpl)
        self.assertIn('style="display:inline-block;padding:0.75rem 1rem 0.75rem 0"', tpl)


class Builder(unittest.TestCase):
    def build_loc(self, on):
        import shutil
        import subprocess
        import tempfile
        root = tempfile.mkdtemp()
        text = read('scripts/acf/build_field_groups.py').replace('{{THEME}}', 'shop').replace('{{LOCATION_PAGES}}', on)
        tool = os.path.join(root, '_plan', 'tools', 'acf', 'build_field_groups.py')
        os.makedirs(os.path.dirname(tool))
        with open(tool, 'w', encoding='utf-8') as fh:
            fh.write(text)
        shutil.copy(path('scripts', 'acf', 'dev_words.py'), os.path.dirname(tool))
        os.makedirs(os.path.join(root, 'wp-content', 'themes', 'shop'))
        r = subprocess.run([sys.executable, tool], capture_output=True, text=True)
        out = os.path.join(root, 'wp-content', 'themes', 'shop', 'acf-json')
        return r, out

    def test_three_groups_only_when_on(self):
        r, out = self.build_loc('yes')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)  # the plain-words check passed too
        files = os.listdir(out)
        for name in ('group_kitk_location_page.json', 'group_kitk_location_settings.json', 'group_kitk_suburb.json'):
            self.assertIn(name, files)
        r, out = self.build_loc('no')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse([f for f in os.listdir(out) if 'location' in f or 'suburb' in f])
        self.assertEqual(build('no')[0].returncode, 0)  # the mega menu test's builder still runs

    def test_fields_match_what_the_php_reads(self):
        r, out = self.build_loc('yes')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(out, 'group_kitk_location_page.json'), encoding='utf-8') as fh:
            page = json.load(fh)
        with open(os.path.join(out, 'group_kitk_location_settings.json'), encoding='utf-8') as fh:
            settings = json.load(fh)
        with open(os.path.join(out, 'group_kitk_suburb.json'), encoding='utf-8') as fh:
            suburb = json.load(fh)
        self.assertEqual(page['fields'][0]['key'], 'field_kitk_lp_hint')
        self.assertTrue(all(f['key'].startswith('field_kitk_lp_') for f in page['fields']))
        self.assertEqual(page['location'], [[{'param': 'post_type', 'operator': '==', 'value': 'kitk_location'}],
                                            [{'param': 'post_type', 'operator': '==', 'value': 'kitk_loc_default'}]])
        loc = loc_text()
        for f in settings['fields']:
            self.assertTrue(f['name'].startswith('loc_'))
            self.assertIn("'loc_' . $which", loc) if f['name'] in ('loc_title', 'loc_address') else \
                self.assertIn("'" + f['name'] + "'", loc)
        self.assertIn("'field_kitk_lpset_loc_' . $which", loc)
        for name in ('state', 'postcode', 'nearby'):
            self.assertIn(name, [f['name'] for f in suburb['fields']])
            self.assertIn("'field_kitk_sub_' . $field", loc)


class Words(unittest.TestCase):
    def test_client_screens_use_plain_words(self):
        words = screen_words(loc_text()) + screen_words(read('assets/theme/template-parts/location-page.php'))
        self.assertGreater(len(words), 30)
        for text in words:
            self.assertIsNone(dev_words.DEV_WORDS_RE.search(text), text)
            for bad in ('override', 'CPT', 'custom post'):
                self.assertNotIn(bad.lower(), text.lower(), text)
        loc = loc_text()
        for label in ("'Location Pages'", "'All location pages'", "'Suburbs'", "'Default text'", "'Add suburbs'",
                      "'Default text for all location pages'", "'Web address'"):
            self.assertIn(label, loc)
        self.assertIn('Write {location} where the suburb name should appear.', loc)


class NewSite(unittest.TestCase):
    def test_types_literal_and_template_only_when_on(self):
        src = read('scripts/new-site.py')
        start = src.index('def location_types_php')
        ns = {}
        exec(src[start:src.index('\nvalues = {', start)], ns)  # noqa: S102 the function alone
        fn = ns['location_types_php']
        self.assertEqual(fn(False), '[]')
        self.assertEqual(fn({'types': [{'name': "O'Brien", 'title': 'T {location}', 'address': 'o-{location}'}]}),
                         "[ [ 'name' => 'O\\'Brien', 'title' => 'T {location}', 'address' => 'o-{location}' ] ]")
        for key in ("'LOCATION_PAGES':", "'LOCATION_PAGES_ON':", "'LOCATION_BASE':", "'LOCATION_TYPES':"):
            self.assertIn(key, src)
        self.assertIn("os.path.join('template-parts', 'location-page.php')", src)


class Docs(unittest.TestCase):
    def test_build_md_section(self):
        build_md = read('references/build.md')
        self.assertIn('\n## Location pages\n', build_md)
        self.assertIn('- Location pages\n', build_md.split('## Static first')[0])
        flat = ' '.join(build_md.split())
        for words in ('doorway-pages policy', 'Default text', '[location]', '%%location%%', 'locations import',
                      'bin makes a 301', 'Redirection'):
            self.assertIn(words, flat)
        self.assertIn('build.md > Location pages', ' '.join(read('assets/plan/CONTENT-MODEL.template.md').split()))
        self.assertIn('[0.26.0]', read('CHANGELOG.md'))


if __name__ == '__main__':
    unittest.main()
