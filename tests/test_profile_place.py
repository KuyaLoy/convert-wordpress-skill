"""0.20.0: the profile lives outside the skill folder (~/.config/convert-to-wordpress/profile.local.json). One
resolver (scripts/kitprofile.py) for every script with --profile: the given path, KITWP_PROFILE, the new folder,
then the old <kit>/profile.local.json (still read, one "moved" line). A plan's old --profile path still works after
the move. Temp folders and a fake home only: never the real profile, never a value printed."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

from helpers import path, run

KEY = 'DUMMY-acf-key-0123456789'
SAMPLE = """<?php
define( 'DB_NAME', 'database_name_here' );
define( 'DB_USER', 'username_here' );
define( 'DB_PASSWORD', 'password_here' );
define( 'DB_HOST', 'localhost' );
$table_prefix = 'wp_';

/* That's all, stop editing! Happy publishing. */
require_once ABSPATH . 'wp-settings.php';
"""


def write(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as fh:
        fh.write(text)


def read(p):
    with open(p, encoding='utf-8') as fh:
        return fh.read()


class Place(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='prof-')
        self.home = os.path.join(self.tmp, 'home')
        self.new = os.path.join(self.home, '.config', 'convert-to-wordpress', 'profile.local.json')
        # A kit copy: SKILL.md beside the old profile place, the scripts below it.
        self.kit = os.path.join(self.tmp, 'kit')
        shutil.copytree(path('scripts'), os.path.join(self.kit, 'scripts'),
                        ignore=shutil.ignore_patterns('__pycache__', 'node_modules', 'report'))
        write(os.path.join(self.kit, 'SKILL.md'), '---\nname: convert-to-wordpress\n---\n')
        self.old = os.path.join(self.kit, 'profile.local.json')
        self.env = dict(os.environ, HOME=self.home, USERPROFILE=self.home, KITWP_PROFILE='',
                        PYTHONDONTWRITEBYTECODE='1')

    def find(self, given='', **env):
        code = ('import sys; sys.path.insert(0, sys.argv[1]); import kitprofile; '
                'p = kitprofile.find(sys.argv[2] or None); print(p or "none")')
        r = subprocess.run([sys.executable, '-c', code, os.path.join(self.kit, 'scripts'), given],
                           capture_output=True, text=True, encoding='utf-8', env={**self.env, **env})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(KEY, r.stdout + r.stderr)
        return r.stdout.strip(), r.stderr.strip()

    def test_order(self):
        given = os.path.join(self.tmp, 'mine.json')
        envp = os.path.join(self.tmp, 'env.json')
        for p in (given, envp, self.new, self.old):
            write(p, json.dumps({'acf_pro_license': KEY}))
        self.assertEqual(self.find(given)[0], given)
        self.assertEqual(self.find(KITWP_PROFILE=envp)[0], envp)
        self.assertEqual(self.find()[0], self.new)
        os.remove(self.new)
        found, err = self.find()
        self.assertEqual(found, self.old)
        self.assertEqual(err, 'profile.local.json moved: put it in ~/.config/convert-to-wordpress/ (outside the skill '
                              'folder)')
        os.remove(self.old)
        self.assertEqual(self.find(), ('none', ''))

    def test_old_plan_path_after_the_move(self):
        write(self.new, json.dumps({'acf_pro_license': KEY}))
        self.assertEqual(self.find(self.old), (self.new, ''))  # the plan says <kit>/profile.local.json; it moved

    def test_tilde_path_as_the_docs_write_it(self):
        write(self.new, json.dumps({'acf_pro_license': KEY}))
        given = os.path.join(self.tmp, 'given.json')
        write(given, '{}')
        norm = os.path.normpath
        self.assertEqual(norm(self.find('~/.config/convert-to-wordpress/profile.local.json')[0]), norm(self.new))
        self.assertEqual(norm(self.find(KITWP_PROFILE='~/../given.json')[0]), norm(given))

    def test_doctor_where_reads_a_tilde_env_as_find_does(self):
        given = os.path.join(self.tmp, 'given.json')
        write(given, '{}')
        code = ('import sys, os; sys.path.insert(0, sys.argv[1]); import kitprofile; '
                'print(kitprofile.where()[0])')
        r = subprocess.run([sys.executable, '-c', code, os.path.join(self.kit, 'scripts')], capture_output=True,
                           text=True, encoding='utf-8', env={**self.env, 'KITWP_PROFILE': '~/../given.json'})
        self.assertEqual(r.stdout.strip(), 'env', r.stderr)

    def test_make_wp_config_finds_the_moved_profile(self):
        write(self.new, json.dumps({'acf_pro_license': KEY}))
        site = os.path.join(self.tmp, 'site')
        write(os.path.join(site, 'wp-config-sample.php'), SAMPLE)
        r = run('scripts/setup/make-wp-config.py', site, '--db', 'db_test', '--profile', self.old,
                env={'HOME': self.home, 'USERPROFILE': self.home})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(f"define( 'ACF_PRO_LICENSE', '{KEY}' );", read(os.path.join(site, 'wp-config.php')))
        self.assertNotIn(KEY, r.stdout + r.stderr)

    def test_assets_next_to_the_moved_profile(self):
        assets = os.path.join(os.path.dirname(self.new), 'profile.local.assets')
        os.makedirs(assets)
        with zipfile.ZipFile(os.path.join(assets, 'tracker.zip'), 'w') as z:
            z.writestr('tracker/tracker.php', "<?php\n/**\n * Plugin Name: Example Tracker\n * Version: 2.4.1\n */\n")
        write(self.new, json.dumps({'plugin_zips': {'tracker': 'profile.local.assets/tracker.zip'}}))
        r = run('scripts/launch/plugin-versions.py', '--profile', self.old,
                env={'HOME': self.home, 'USERPROFILE': self.home})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('- tracker: Example Tracker 2.4.1', r.stdout)

    def test_doctor_offers_the_new_place(self):
        out = os.path.join(self.tmp, 'doctor.json')
        r = run('scripts/doctor.py', '--home', self.home, '--root', self.tmp, '--json', out)
        self.assertIn('Profile: none yet: write it at ' + self.home.replace('\\', '/')
                      + '/.config/convert-to-wordpress/profile.local.json', r.stdout)
        write(self.new, json.dumps({'acf_pro_license': KEY}))
        r = run('scripts/doctor.py', '--home', self.home, '--root', self.tmp, '--json', out)
        self.assertIn('Profile: ' + self.new.replace('\\', '/'), r.stdout)
        self.assertNotIn(KEY, r.stdout + r.stderr)
        self.assertEqual(json.loads(read(out))['profile']['where'], 'new')

    def test_project_tools_carry_the_resolver(self):
        root = os.path.join(self.tmp, 'shop')
        with open(path('assets', 'site.example.json'), encoding='utf-8') as fh:
            site = json.load(fh)
        site.update(site_name='Corner Shop', domain='cornershop.example.org', wp_root=root, local_host='shop.test',
                    site_dir='shop', theme='shop', prefix='shop', key='cs')
        write(os.path.join(root, '_plan', 'site.json'), json.dumps(site))
        r = run('scripts/new-site.py', os.path.join(root, '_plan', 'site.json'), '--plan-only')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        tools = os.path.join(root, '_plan', 'tools')
        self.assertTrue(os.path.isfile(os.path.join(tools, 'kitprofile.py')))
        for script in (('setup', 'install-wp.py'), ('setup', 'make-wp-config.py'), ('report', 'self-check.py')):
            r = subprocess.run([sys.executable, os.path.join(tools, *script), '--help'], capture_output=True,
                               text=True, encoding='utf-8', env=self.env)
            self.assertNotIn('ModuleNotFoundError', r.stderr, script)


if __name__ == '__main__':
    unittest.main()
