"""2.1: global values. kitwp_token_map() is the one list of {name} tokens (built-ins, Theme Settings > Global values,
the kitwp_tokens filter); kitwp_tokens() and the front-end filters read it. Run with small WordPress stubs."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import path
from test_theme_php import php_function

INC = 'assets/theme/includes/'
HELPERS = INC + 'helpers.php'
TOKENS = INC + 'helpers-tokens.php'
GLOBAL = INC + 'global-values.php'

STUBS = r'''
error_reporting( E_ALL );
set_error_handler( function ( $no, $str ) { fwrite( STDERR, "PHP: $str\n" ); exit( 3 ); } );
$GLOBALS['settings'] = [];
$GLOBALS['filters']  = [];
$GLOBALS['admin']    = false;
function kitwp_setting( $name ) { $GLOBALS['reads'][] = $name; return $GLOBALS['settings'][ $name ] ?? null; }
function wp_date( $f ) { return '2026'; }
function esc_html( $t ) { return htmlspecialchars( (string) $t, ENT_QUOTES, 'UTF-8' ); }
function apply_filters( $hook, $value ) {
	foreach ( $GLOBALS['filters'][ $hook ] ?? [] as $cb ) { $value = $cb( $value ); }
	return $value;
}
function is_admin() { return $GLOBALS['admin']; }
function wp_doing_ajax() { return false; }
'''
FUNCS = [(HELPERS, n) for n in ('kitwp_opt', 'kitwp_phone', 'kitwp_tel', 'kitwp_tokens', 'kitwp_rows')] + \
        [(TOKENS, n) for n in ('kitwp_token_aliases', 'kitwp_token_has', 'kitwp_token_tag', 'kitwp_token_name', 'kitwp_token_builtins', 'kitwp_token_custom',
                               'kitwp_token_map', 'kitwp_token_replace', 'kitwp_tokens_html')] + \
        [(GLOBAL, n) for n in ('kitwp_tokens_front', 'kitwp_tokens_front_html', 'kitwp_tokens_front_plain',
                               'kitwp_global_value_name_save', 'kitwp_tokens_deep', 'kitwp_tokens_schema')]
SETTINGS = r'''
$GLOBALS['settings'] = [
	'phone_display' => '0400 000 000',
	'phone_tel'     => '+61 400 000 000',
	'email'         => 'hello@example.test',
	'legal_name'    => 'Example & Sons Pty Ltd',
	'global_values' => [
		[ 'name' => 'price_day_pass', 'value' => '$25' ],
		[ 'name' => 'phone', 'value' => 'NOT THE PHONE' ],
		[ 'name' => 'Opening Hours!', 'value' => '9 <b>to</b> 5' ],
		[ 'name' => '', 'value' => 'no name' ],
	],
];
'''


def php(body):
    code = '<?php\n' + STUBS + ''.join(php_function(f, n) for f, n in FUNCS) + SETTINGS + body
    with tempfile.NamedTemporaryFile('w', suffix='.php', delete=False, encoding='utf-8') as fh:
        fh.write(code)
    try:
        out = subprocess.run(['php', fh.name], capture_output=True, text=True, timeout=60)
    finally:
        os.unlink(fh.name)
    if out.returncode or out.stderr.strip():
        raise AssertionError(out.stdout + out.stderr)
    return json.loads(out.stdout)


@unittest.skipUnless(shutil.which('php'), 'needs PHP')
class TokenMap(unittest.TestCase):
    def test_replacements(self):
        got = php(r'''echo json_encode( [
	'builtin' => kitwp_tokens( 'Call {phone} ({tel}) or {email}, (c) {year} {legal_name}' ),
	'custom'  => kitwp_tokens( 'Day pass {price_day_pass}' ),
	'wins'    => kitwp_tokens( '{phone}' ),
	'unknown' => kitwp_tokens( 'Ask {unknown_x} or {Phone} or { phone }' ),
	'clean'   => kitwp_tokens( 'Opens {opening_hours}' ),
	'css'     => kitwp_tokens( 'a{color:red} {"phone":1}' ),
	'html'    => kitwp_tokens_html( '<p>{legal_name}: {opening_hours}</p>' ),
	'plain'   => kitwp_tokens( '{legal_name}' ),
	'extra'   => kitwp_tokens( '{name} {phone}', [ 'name' => 'Pool', 'phone' => 'per call' ] ),
	'map'     => kitwp_token_map(),
] );''')
        self.assertEqual(got['builtin'], 'Call 0400 000 000 (+61400000000) or hello@example.test, (c) 2026 '
                                         'Example & Sons Pty Ltd')
        self.assertEqual(got['custom'], 'Day pass $25')
        self.assertEqual(got['wins'], '0400 000 000')  # a built-in wins over a row with its name
        self.assertEqual(got['unknown'], 'Ask {unknown_x} or {Phone} or { phone }')  # never blanked
        self.assertEqual(got['clean'], 'Opens 9 <b>to</b> 5')  # "Opening Hours!" read as opening_hours
        self.assertEqual(got['css'], 'a{color:red} {"phone":1}')
        self.assertEqual(got['html'], '<p>Example &amp; Sons Pty Ltd: 9 &lt;b&gt;to&lt;/b&gt; 5</p>')  # escaped
        self.assertEqual(got['plain'], 'Example & Sons Pty Ltd')  # kitwp_tokens() stays raw, as before
        self.assertEqual(got['extra'], 'Pool per call')  # $extra still overrides per call
        self.assertEqual(list(got['map'])[:7], ['phone', 'tel', 'email', 'year', 'legal_name', 'company_number',
                                                'registration'])
        self.assertNotIn('', got['map'])

    def test_no_brace_is_untouched_and_reads_nothing(self):
        got = php(r'''$GLOBALS['reads'] = [];
$s = "Plain text, no tokens & <b>HTML</b>";
echo json_encode( [ kitwp_tokens( $s ) === $s, kitwp_tokens_html( $s ) === $s, $GLOBALS['reads'] ] );''')
        self.assertEqual(got, [True, True, []])

    def test_filter_kept_and_settings_read_once(self):
        got = php(r'''$GLOBALS['filters']['kitwp_tokens'][] = function ( $t ) { $t['brand'] = 'Acme'; $t['phone'] = 'F'; return $t; };
$GLOBALS['reads'] = [];
$a = kitwp_tokens( '{brand} {phone}' );
$n = count( $GLOBALS['reads'] );
kitwp_tokens( '{brand}' );
echo json_encode( [ $a, $n === count( $GLOBALS['reads'] ) ] );''')
        self.assertEqual(got, ['Acme F', True])  # the filter overrides, as it did; settings cached per request

    def test_front_end_only_and_name_cleaned(self):
        got = php(r'''$front = kitwp_tokens_front_html( '<p>{phone}</p>' );
$seo   = kitwp_tokens_front_plain( '{legal_name} | Home' );
$GLOBALS['admin'] = true;
echo json_encode( [ $front, $seo, kitwp_tokens_front_html( '<p>{phone}</p>' ), kitwp_tokens_front_plain( '{phone}' ),
	kitwp_tokens_front_plain( false ), kitwp_global_value_name_save( ' Day Pass-2! ' ) ] );''')
        self.assertEqual(got, ['<p>0400 000 000</p>', 'Example & Sons Pty Ltd | Home', '<p>{phone}</p>', '{phone}',
                               False, 'day_pass_2'])


def builtin_names():
    body = php_function(TOKENS, 'kitwp_token_builtins')
    return re.findall(r"^\t\t'([a-z0-9_]+)'\s*=>", body, re.M)


class Docs(unittest.TestCase):
    def test_every_builtin_is_in_the_theme_agents_md(self):
        names = builtin_names()
        self.assertGreaterEqual(len(names), 7)
        with open(path('assets', 'theme', 'AGENTS.md'), encoding='utf-8') as fh:
            text = fh.read()
        for name in names:
            self.assertIn('{' + name + '}', text, name)

    def test_hooks_cover_the_front_end_filters(self):
        with open(path(GLOBAL), encoding='utf-8') as fh:
            text = fh.read()
        for hook in ('the_content', 'widget_text', 'widget_text_content', 'widget_block_content', 'wpseo_title',
                     'wpseo_metadesc', 'wpseo_opengraph_title', 'wpseo_opengraph_desc', 'wpseo_twitter_title',
                     'wpseo_twitter_description', "'text', 'textarea', 'wysiwyg'", 'kitwp_schema_org',
                     'kitwp_schema_blocks', 'wpseo_schema_graph'):
            self.assertIn(hook, text)

    def test_schema_tokens_plain_and_deep(self):
        got = php(r'''$block = [ '@type' => 'FAQPage', 'mainEntity' => [ [ 'name' => 'Price?',
	'acceptedAnswer' => [ 'text' => 'Day pass {price_day_pass}, call {phone}. {unknown_x}' ] ] ], 'n' => 3 ];
echo json_encode( kitwp_tokens_schema( $block ) );''')
        data = got
        self.assertEqual(data['mainEntity'][0]['acceptedAnswer']['text'], 'Day pass $25, call 0400 000 000. {unknown_x}')
        self.assertEqual(data['n'], 3)


class FieldGroup(unittest.TestCase):
    def test_global_values_tab(self):
        root = tempfile.mkdtemp()
        tool = os.path.join(root, '_plan', 'tools', 'acf', 'build_field_groups.py')
        os.makedirs(os.path.dirname(tool))
        os.makedirs(os.path.join(root, 'wp-content', 'themes', 'shop'))
        with open(path('scripts', 'acf', 'build_field_groups.py'), encoding='utf-8') as fh:
            src = fh.read().replace('{{THEME}}', 'shop')
        with open(tool, 'w', encoding='utf-8') as fh:
            fh.write(src)
        shutil.copy(path('scripts', 'acf', 'dev_words.py'), os.path.dirname(tool))  # new-site.py copies the folder
        r = subprocess.run([sys.executable, tool], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(root, 'wp-content', 'themes', 'shop', 'acf-json', 'group_kitk_theme_settings.json'),
                  encoding='utf-8') as fh:
            fields = {f['key']: f for f in json.load(fh)['fields']}
        self.assertEqual(fields['field_kitk_ts_tab_global_values']['label'], 'Global values')
        rep = fields['field_kitk_ts_global_values']
        self.assertEqual((rep['type'], rep['name']), ('repeater', 'global_values'))
        self.assertEqual([(s['key'], s['name']) for s in rep['sub_fields']],
                         [('field_kitk_ts_global_values_name', 'name'), ('field_kitk_ts_global_values_value', 'value')])
        self.assertEqual(fields['field_kitk_ts_global_values_builtin']['type'], 'message')
        with open(path(GLOBAL), encoding='utf-8') as fh:
            text = fh.read()
        for key in ('field_kitk_ts_global_values_name', 'field_kitk_ts_global_values_builtin'):
            self.assertIn(key, text)  # the PHP hooks use the generator's keys


if __name__ == '__main__':
    unittest.main()
