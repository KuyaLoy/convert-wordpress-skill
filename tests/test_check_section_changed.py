"""0.20.0: check-section.py lints only the theme's PHP files changed since the last commit (plus untracked ones);
--full and a theme without git lint every file. The duplicate check still reads every file."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import path


def write(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)


def git(cwd, *args):
    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.org', '-c', 'core.autocrlf=false', *args],
                   cwd=cwd, capture_output=True, check=True)


@unittest.skipUnless(shutil.which('git') and shutil.which('php'), 'git and php needed')
class ChangedOnly(unittest.TestCase):
    def setUp(self):
        self.theme = os.path.join(tempfile.mkdtemp(prefix='cs-'), 'shop')
        self.parity = os.path.join(self.theme, 'tests', 'parity')
        shutil.copytree(path('scripts', 'parity'), self.parity,
                        ignore=shutil.ignore_patterns('__pycache__', 'node_modules', 'report'))
        with open(os.path.join(self.parity, 'parity.config.json'), encoding='utf-8') as fh:
            cfg = json.load(fh)
        cfg['wp'] = 'http://shop.test'
        write(os.path.join(self.parity, 'parity.config.json'), json.dumps(cfg))
        for name in ('a', 'b', 'c'):
            write(os.path.join(self.theme, 'includes', f'{name}.php'), f'<?php\nfunction shop_{name}() {{}}\n')
        git(self.theme, 'init', '-q')
        git(self.theme, 'add', '-A')
        git(self.theme, 'commit', '-q', '-m', 'base')

    def check(self, *extra):
        r = subprocess.run([sys.executable, os.path.join(self.parity, 'check-section.py'), '/', '--skip',
                            'pixel,dom,phpcs', *extra], capture_output=True, text=True, encoding='utf-8')
        return r, r.stdout.splitlines()[0]

    def test_only_changed_and_new_files(self):
        write(os.path.join(self.theme, 'includes', 'a.php'), '<?php\nfunction shop_a() { return 1; }\n')
        write(os.path.join(self.theme, 'template-parts', 'new.php'), '<?php\nfunction shop_new( {\n')
        r, first = self.check()
        self.assertIn('php -l 1/2 changed', first)
        self.assertIn('template-parts', r.stdout)
        r, first = self.check('--full')
        self.assertIn('php -l 3/4', first)
        self.assertNotIn('changed', first)

    def test_nothing_changed_lints_nothing_but_duplicates_read_all(self):
        write(os.path.join(self.theme, 'includes', 'd.php'), '<?php\nfunction shop_a() {}\n')
        r, first = self.check()
        self.assertIn('php -l 1/1 changed', first)
        self.assertIn('duplicates 1', first)
        git(self.theme, 'add', '-A')
        git(self.theme, 'commit', '-q', '-m', 'd')
        r, first = self.check()
        self.assertIn('php -l 0/0 changed', first)


if __name__ == '__main__':
    unittest.main()
