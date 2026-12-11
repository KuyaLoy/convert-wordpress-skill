"""0.9.10: the Lead source must-use plugin for a WordPress site the kit did not build."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

from helpers import run
from test_theme_kit import php
from test_theme_php import php_function

STUBS = r'''
const KITWP_BRAND_COLOUR = '#123456';
class WPCF7_Submission {
	public static function get_instance() { return new self(); }
	public function get_posted_data( $name = '' ) { return []; }
	public function get_meta( $k ) { return 'https://example.org/contact-us/'; }
}
class Kit_Mail { public $n; public function __construct( $n ) { $this->n = $n; } public function name() { return $this->n; } }
class Kit_Form { public $html; public function __construct( $h ) { $this->html = $h; } public function prop( $p ) { return [ 'use_html' => $this->html ]; } }
function kitwp_attribution_header( $p ) { return 'NEW LEAD · Intent 0/100'; }
function kitwp_attribution_table( $a, $page, $html, $title ) {
	if ( ! empty( $GLOBALS['boom'] ) ) { throw new RuntimeException( 'x' ); }
	return $html ? '<table>LS ' . $page . '</table>' : "Lead source\nForm sent from: " . $page;
}
'''


class LeadSourcePlugin(unittest.TestCase):
    def build(self, *args):
        out = tempfile.mkdtemp()
        return out, run('scripts/launch/lead-source-plugin.py', out, *args)

    def test_builds_the_plugin_from_the_kit_files(self):
        out, r = self.build('--brand', '#fef151', '--days', '30', '--consent', 'banner')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(r.stdout.startswith('OK lead-source-plugin:'), r.stdout)
        loader = os.path.join(out, 'kitwp-lead-source.php')
        with open(loader, encoding='utf-8') as fh:
            text = fh.read()
        self.assertNotIn('{{', text)
        self.assertIn("'#fef151'", text)
        self.assertIn("(int) '30'", text)
        self.assertIn("'banner'", text)
        self.assertRegex(text, r'Version: \d+\.\d+\.\d+')
        folder = os.path.join(out, 'kitwp-lead-source')
        self.assertEqual(sorted(os.listdir(folder)),  # 0.16.0: the record, the email and the lead script too
                         ['attribution-lead.js', 'attribution.js', 'forms-attribution.php', 'forms-lead-email.php',
                          'forms-lead-record.php', 'forms-lead-source.php'])
        self.assertIn('kitwp_attribution_script_config()', text)  # the same settings as a kit theme
        if shutil.which('php'):
            for p in [loader] + [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith('.php')]:
                self.assertEqual(subprocess.run(['php', '-l', p], capture_output=True).returncode, 0, p)

    @unittest.skipUnless(shutil.which('php'), 'needs PHP')
    def test_loads_and_prints_the_scripts_with_their_settings(self):
        out, r = self.build('--days', '30', '--consent', 'none')
        stubs = r'''
define( 'ABSPATH', '/' );
$GLOBALS['hooks'] = []; $GLOBALS['scripts'] = []; $GLOBALS['inline'] = [];
function add_action( $h, $f ) { $GLOBALS['hooks'][] = $h; }
function add_filter( $h, $f ) { $GLOBALS['hooks'][] = $h; }
function content_url( $p ) { return 'https://example.org/wp-content/' . $p; }
function wp_enqueue_script( $h, $src, $deps ) { $GLOBALS['scripts'][] = [ $h, $src, $deps ]; }
function wp_add_inline_script( $h, $js, $pos ) { $GLOBALS['inline'][] = [ $h, $js, $pos ]; }
function home_url( $p = '' ) { return 'https://example.org' . $p; }
function get_bloginfo( $k ) { return 'Acme'; }
function wp_specialchars_decode( $t, $q ) { return $t; }
function wp_json_encode( $v ) { return json_encode( $v ); }
'''
        body = (f"require {repr(os.path.join(out, 'kitwp-lead-source.php').replace(os.sep, '/'))}; "
                "kitwp_lead_source_load(); kitwp_lead_source_script(); echo json_encode( [ $GLOBALS['hooks'], "
                "$GLOBALS['scripts'], $GLOBALS['inline'] ] );")
        hooks, scripts, inline = php([], body, stubs)
        for hook in ('wpcf7_posted_data', 'cfdb7_before_save_data', 'wpcf7_mail_components'):
            self.assertIn(hook, hooks)
        self.assertEqual([(h, src.rsplit('/', 1)[1], deps) for h, src, deps in scripts],
                         [('kitwp-attribution', 'attribution.js', []),
                          ('kitwp-attribution-lead', 'attribution-lead.js', ['kitwp-attribution'])])
        handle, js, pos = inline[0]
        self.assertEqual((handle, pos), ('kitwp-attribution', 'before'))
        config = json.loads(js[len('window.kitwpAttributionConfig='):-1])
        self.assertEqual((config['days'], config['consent'], config['thankYou']),
                         (30, 'none', 'https://example.org/thank-you/'))
        self.assertEqual(config['weights']['visit_2'], 10)

    def test_refuses_bad_values(self):
        for args in (('--brand', 'yellow'), ('--days', '-1'), ('--thank-you', 'thanks"><script>')):
            out, r = self.build(*args)
            self.assertEqual(r.returncode, 2, args)
            self.assertTrue(r.stdout.startswith('FAIL lead-source-plugin:'), r.stdout)

    @unittest.skipUnless(shutil.which('php'), 'needs PHP')
    def test_mail_filter_places_the_table_and_never_breaks_the_email(self):
        out, r = self.build()
        loader = os.path.join(out, 'kitwp-lead-source.php')
        fn = [(loader, 'kitwp_lead_source_mail')]
        body = r'''
$cases = [];
$m = new Kit_Mail( 'mail' );
$cases[] = kitwp_lead_source_mail( [ 'body' => '<html><body><table>x</table><!-- kitwp-lead-source --><p>end</p></body></html>' ], new Kit_Form( true ), $m )['body'];
$cases[] = kitwp_lead_source_mail( [ 'body' => '<html><body><p>hi</p></body></html>' ], new Kit_Form( true ), $m )['body'];
$cases[] = kitwp_lead_source_mail( [ 'body' => 'Name: Sam' ], new Kit_Form( false ), $m )['body'];
$cases[] = kitwp_lead_source_mail( [ 'body' => 'copy' ], new Kit_Form( false ), new Kit_Mail( 'mail_2' ) )['body'];
$GLOBALS['boom'] = true;
$cases[] = kitwp_lead_source_mail( [ 'body' => '<p>keep</p></body>' ], new Kit_Form( true ), $m )['body'];
echo json_encode( $cases );'''
        marker, before_end, plain, copy, broken = php(fn, body, STUBS)
        head = ('<p style="margin:16px 0 0;padding:10px;border-left:4px solid #123456;background-color:#fafafa;'
                'font-size:16px;font-weight:bold;">NEW LEAD · Intent 0/100</p>')
        self.assertEqual(marker, '<html><body><table>x</table>' + head + '<table>LS https://example.org/contact-us/'
                                 '</table><p>end</p></body></html>')
        self.assertTrue(before_end.endswith('<p>hi</p>' + head + '<table>LS https://example.org/contact-us/</table>'
                                            '</body></html>'))
        self.assertEqual(plain, 'Name: Sam\n\nNEW LEAD · Intent 0/100\n\nLead source\nForm sent from: '
                                'https://example.org/contact-us/\n')
        self.assertEqual(copy, 'copy')  # the copy to the visitor gets nothing
        self.assertEqual(broken, '<p>keep</p></body>')  # an error leaves the email as it was


if __name__ == '__main__':
    unittest.main()
