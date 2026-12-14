"""0.20.0: Playwright comes from the project, then NODE_PATH, then `npm root -g`; when none has it, the script exits 2
(could not run) with the FIX line instead of a stack trace. Runs in temp folders with an empty npm prefix."""
import os
import shutil
import subprocess
import tempfile
import unittest

from helpers import path

CALLER = "import { chromium } from './pw.mjs';\nconst c = await chromium();\nconsole.log(typeof c.launch);\n"


def node_env(**extra):
    e = dict(os.environ, NODE_PATH='')
    e.update(extra)
    return e


@unittest.skipUnless(shutil.which('node') and shutil.which('npm'), 'node and npm needed')
class Loader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='pw-')
        shutil.copy(path('scripts', 'report', 'pw.mjs'), self.tmp)
        with open(os.path.join(self.tmp, 'caller.mjs'), 'w', encoding='utf-8') as fh:
            fh.write(CALLER)

    def run_caller(self, env):
        return subprocess.run(['node', 'caller.mjs'], cwd=self.tmp, capture_output=True, text=True, encoding='utf-8',
                              errors='replace', env=env, timeout=120)

    def test_not_found_exits_2_with_the_fix_line(self):
        prefix = tempfile.mkdtemp(prefix='npm-prefix-')  # `npm root -g` points into an empty folder
        r = self.run_caller(node_env(npm_config_prefix=prefix))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn('FIX: npm i -g playwright && npx playwright install chromium', r.stderr)
        self.assertNotIn('    at ', r.stderr)  # no stack trace

    def test_global_install_is_found(self):
        root = subprocess.run('npm root -g', shell=True, capture_output=True, text=True).stdout.strip()
        if not os.path.isfile(os.path.join(root, 'playwright', 'index.mjs')):
            self.skipTest('no global Playwright on this machine')
        r = self.run_caller(node_env())
        self.assertEqual((r.returncode, r.stdout.strip()), (0, 'function'), r.stderr)

    def test_one_loader_in_both_folders(self):
        with open(path('scripts', 'report', 'pw.mjs'), 'rb') as a, open(path('scripts', 'parity', 'pw.mjs'), 'rb') as b:
            self.assertEqual(a.read(), b.read())

    def test_design_check_exits_2_without_playwright(self):
        parity = os.path.join(self.tmp, 'parity')
        shutil.copytree(path('scripts', 'parity'), parity, ignore=shutil.ignore_patterns('node_modules', 'report'))
        prefix = tempfile.mkdtemp(prefix='npm-prefix-')
        r = subprocess.run(['node', 'design-check.mjs', '--states'], cwd=parity, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', env=node_env(npm_config_prefix=prefix), timeout=120)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn('FIX: npm i -g playwright', r.stderr)

    def test_parity_and_region_check_exit_2_without_playwright(self):
        # 0.21.0: both resolve Playwright through pw.mjs (as design-check.mjs), pngjs and pixelmatch after it.
        parity = os.path.join(self.tmp, 'parity')
        shutil.copytree(path('scripts', 'parity'), parity, ignore=shutil.ignore_patterns('node_modules', 'report'))
        prefix = tempfile.mkdtemp(prefix='npm-prefix-')
        for script, args in (('parity.mjs', ['--routes=/']), ('region-check.mjs', ['http://a.test', 'http://b.test'])):
            r = subprocess.run(['node', script, *args], cwd=parity, capture_output=True, text=True, encoding='utf-8',
                               errors='replace', env=node_env(npm_config_prefix=prefix), timeout=120)
            self.assertEqual(r.returncode, 2, script + ': ' + r.stdout + r.stderr)
            self.assertIn('FIX: npm i -g playwright', r.stderr, script)
            self.assertNotIn('    at ', r.stderr, script)

    def test_no_script_imports_playwright_directly(self):
        for folder in ('parity', 'report'):
            for f in os.listdir(path('scripts', folder)):
                if f.endswith('.mjs') and f != 'pw.mjs':
                    with open(path('scripts', folder, f), encoding='utf-8') as fh:
                        self.assertNotRegex(fh.read(), r"from 'playwright'|import\('playwright'\)", f'{folder}/{f}')


if __name__ == '__main__':
    unittest.main()
