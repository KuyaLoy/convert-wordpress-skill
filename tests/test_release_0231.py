"""0.23.1: the Mega Menu options page is its own top-level wp-admin menu, right after Theme Settings, never a sub-page
of Theme Settings (item 48); the client keeps it. Still only with site.json "mega_menu": true."""
import json
import os
import subprocess
import unittest

from helpers import path
from test_release_0230 import MEGA, build, php, read

STUBS = r'''<?php
define( 'ABSPATH', '/' );
const KITWP_MEGA_MENU = %s;
$GLOBALS['pages'] = [];
$GLOBALS['filters'] = [];
function add_action( ...$a ) {}
function add_filter( $hook, $cb, ...$a ) { $GLOBALS['filters'][] = $hook; }
function __( $t, $d = '' ) { return $t; }
function acf_get_options_page( $slug ) { return false; }
function acf_add_options_page( $args ) { $GLOBALS['pages'][] = $args; }
'''


def run_mega(on, body):
    r = php(STUBS % ('true' if on else 'false') + read(MEGA).split('<?php', 1)[1] + '\n' + body)
    assert r.returncode == 0, r.stdout + r.stderr
    return json.loads(r.stdout)


class TopLevelPage(unittest.TestCase):
    def test_builder_writes_a_top_level_page(self):
        r, out, files = build('yes')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(out, 'ui_options_page_kitk_mega_menu.json'), encoding='utf-8') as fh:
            page = json.load(fh)
        self.assertEqual(page['menu_slug'], 'kitk-mega-menu')
        self.assertEqual(page['parent_slug'], 'none')
        self.assertEqual(page['menu_icon'], {'type': 'dashicons', 'value': 'dashicons-menu-alt3'})
        with open(os.path.join(out, 'ui_options_page_kitk_theme_settings.json'), encoding='utf-8') as fh:
            settings = json.load(fh)
        self.assertEqual(page['position'], settings['position'])  # same spot; mega-menu.php orders the two
        self.assertNotIn('ui_options_page_kitk_mega_menu.json', build('no')[2])

    def test_fallback_registers_a_top_level_page(self):
        self.assertNotIn('acf_add_options_sub_page', read(MEGA))
        got = run_mega(True, "kitwp_mega_menu_options_page(); echo json_encode( [ $GLOBALS['pages'], $GLOBALS['filters'] ] );")
        pages, filters = got
        self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0]['menu_slug'], 'kitk-mega-menu')
        self.assertNotIn('parent_slug', pages[0])
        self.assertEqual(pages[0]['icon_url'], 'dashicons-menu-alt3')
        self.assertEqual(filters, ['custom_menu_order', 'menu_order'])
        off = run_mega(False, "kitwp_mega_menu_options_page(); echo json_encode( [ $GLOBALS['pages'], $GLOBALS['filters'] ] );")
        self.assertEqual(off, [[], []])

    def test_right_after_theme_settings(self):
        body = '''echo json_encode( [
            kitwp_mega_menu_order( [ 'index.php', 'kitk-mega-menu', 'separator2', 'kitk-theme-settings', 'themes.php' ] ),
            kitwp_mega_menu_order( [ 'index.php', 'separator2', 'kitk-theme-settings', 'themes.php', 'kitk-mega-menu' ] ),
            kitwp_mega_menu_order( [ 'index.php', 'kitk-mega-menu', 'themes.php' ] ),
            kitwp_mega_menu_order( [ 'index.php', 'kitk-theme-settings', 'themes.php' ] ),
        ] );'''
        moved, moved_back, no_settings, no_mega = run_mega(True, body)
        want = ['index.php', 'separator2', 'kitk-theme-settings', 'kitk-mega-menu', 'themes.php']
        self.assertEqual(moved, want)
        self.assertEqual(moved_back, want)
        self.assertEqual(no_settings, ['index.php', 'kitk-mega-menu', 'themes.php'])  # nothing to follow: unchanged
        self.assertEqual(no_mega, ['index.php', 'kitk-theme-settings', 'themes.php'])

    def test_client_keeps_it(self):
        admin = read('assets/theme/includes/client-admin.php')
        self.assertIn("if ( KITWP_MEGA_MENU ) {\n\t\t$keep[] = 'kitk-mega-menu';", admin)

    def test_no_doc_says_under_theme_settings(self):
        for rel in ('assets/plan/CONTENT-MODEL.template.md', 'references/build.md', 'assets/theme/includes/config.php',
                    MEGA, 'scripts/acf/build_field_groups.py'):
            text = ' '.join(read(rel).replace('*', '').split())
            self.assertNotIn('Theme Settings > Mega Menu', text, rel)
            self.assertNotIn("parent=f'{KEY}-theme-settings'", text, rel)

    def test_lints(self):
        for rel in (MEGA, 'assets/theme/includes/client-admin.php'):
            self.assertEqual(subprocess.run(['php', '-l', path(*rel.split('/'))], capture_output=True).returncode, 0, rel)


if __name__ == '__main__':
    unittest.main()
