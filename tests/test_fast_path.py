"""0.24.0: the fast path for small conversions: the size switch in start.py, gate.py --fast, qa-fast.py (one
integration gate instead of a reader per phase) and the parity masks from site.json."""
import contextlib
import hashlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from helpers import load, path, run
from test_lean import static_site, write
from test_phases import board, close_p0, done_steps, set_phase

LINE = re.compile(r'^(PASS|FAIL) [\w-]+: .+ \[log: _plan/logs/qa-fast-[\w-]+\.log\]$')


class SizeSwitch(unittest.TestCase):
    def setUp(self):
        self.start = load('scripts/start.py', 'start_size')

    def test_routes_count_as_templates_and_pages(self):
        suburbs = [f'/locations/suburb-{i}/' for i in range(30)]
        found, counts = self.start.size_path(['/', '/about/', '/contact/', '/locations/'] + suburbs + ['/blog/[slug]/'],
                                             ['/blog/[slug]/'])
        self.assertEqual(found, 'fast')
        self.assertEqual((counts['templates'], counts['hand_built'], counts['routes']), (2, 4, 35))

    def test_big_shop_login_or_languages_go_full(self):
        many = [f'/page-{i}/' for i in range(16)]
        self.assertEqual(self.start.size_path(many, [])[0], 'full')
        self.assertEqual(self.start.size_path(many[:15], [])[0], 'fast')
        found, counts = self.start.size_path(['/', '/cart/', '/checkout/'], [])
        self.assertEqual((found, counts['shop']), ('full', ['cart', 'checkout']))
        self.assertEqual(self.start.size_path(['/', '/my-account/'], [])[0], 'full')
        found, counts = self.start.size_path(['/en/', '/fr/', '/en/about/', '/fr/about/'], [])
        self.assertEqual((found, counts['languages']), ('full', 2))

    def test_unprefixed_default_language_counts(self):
        found, counts = self.start.size_path(['/', '/about/', '/contact/', '/fr/', '/fr/about/', '/fr/contact/'], [])
        self.assertEqual((found, counts['languages']), ('full', 2))
        self.assertEqual(self.start.size_path(['/', '/en/', '/fr/'], [])[1]['languages'], 2)  # the root is no third
        self.assertEqual(self.start.size_path(['/', '/about/', '/contact/'], [])[1]['languages'], 1)

    def test_start_writes_path_and_keeps_the_developers_word(self):
        tmp = tempfile.mkdtemp()
        src = os.path.join(tmp, 'given')
        static_site(src)
        root = os.path.join(tmp, 'www', 'shop')
        r = run('scripts/start.py', src, '--root', root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('- path: fast (2 templates or hand-built pages', r.stdout)
        site_json = os.path.join(root, '_plan', 'site.json')
        with open(site_json, encoding='utf-8') as fh:
            site = json.load(fh)
        self.assertEqual(site['path'], 'fast')
        self.assertEqual((site['path_counts']['hand_built'], site['path_counts']['set_by']), (2, 'study'))
        self.assertEqual(site['starter'], 'barebones')  # the draft's other keys stay
        copy = os.path.join(tmp, 'www', 'given-source')
        r = run('scripts/start.py', copy, '--root', root, '--path', 'full')
        self.assertIn("- path: full (the developer's word; the study says fast", r.stdout)
        run('scripts/start.py', copy, '--root', root)  # a later run without --path keeps the developer's word
        with open(site_json, encoding='utf-8') as fh:
            site = json.load(fh)
        self.assertEqual((site['path'], site['path_counts']['set_by']), ('full', 'developer'))


def p1_ready(t):
    t = set_phase(close_p0(t), 0, 'Plan', 'DONE')
    return done_steps(set_phase(t, 1, 'Setup', 'IN PROGRESS'), 1)


def checks_md(folder, out, where=('_plan', 'checks.md')):
    """checks.md the way zoho-command-center's checks.py run writes it: a list line and a section with the output.
    Outside a Command Center task it sits in _plan/ (private), never next to BUILD-MAP.md in the web root."""
    p = os.path.join(folder, *where)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as fh:
        fh.write(f'# checks\n\nPass | qa-fast | ## qa-fast\n\n## qa-fast\n```\n$ python3 qa-fast.py\n{out}\n```\n')


class GateFast(unittest.TestCase):
    def test_p1_closes_on_qa_fast_lines_without_a_reader(self):
        tmp = tempfile.mkdtemp()
        p = board(tmp, p1_ready)
        r = run('scripts/build-map/gate.py', p)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('the phase QA run', r.stdout)  # the full path still needs the reader's run
        r = run('scripts/build-map/gate.py', p, '--fast')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('no checks.md', r.stdout)
        checks_md(tmp, 'PASS code: phpcs 0 errors [log: _plan/logs/qa-fast-code.log]\n'
                       'FAIL seeder: 2 changes: menus rebuilt 1 [log: _plan/logs/qa-fast-seeder.log]')
        r = run('scripts/build-map/gate.py', p, '--fast')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('qa-fast seeder: FAIL 2 changes', r.stdout)
        self.assertNotIn('the phase QA run', r.stdout)
        checks_md(tmp, 'FAIL seeder: 2 changes\nPASS code: phpcs 0 errors\nPASS seeder: 8 steps, nothing changed')
        r = run('scripts/build-map/gate.py', p, '--fast', os.path.join(tmp, '_plan', 'checks.md'), '--close')
        self.assertEqual(r.returncode, 0, r.stdout)  # the last line per check counts
        with open(p, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('## Phase 2: Pages (IN PROGRESS)', text)
        self.assertIn('fast path: qa-fast lines', text)

    def test_p2_needs_its_own_checks(self):
        tmp = tempfile.mkdtemp()
        p = board(tmp, lambda t: done_steps(set_phase(set_phase(p1_ready(t), 1, 'Setup', 'DONE'), 2, 'Pages',
                                                      'IN PROGRESS'), 2).replace('| todo |', '| checked |'))
        checks_md(tmp, 'PASS code: x\nPASS seeder: x\nPASS parity: 36/36\nPASS page-states: 12/12')
        r = run('scripts/build-map/gate.py', p, '--fast')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('qa-fast placeholders: no line in checks.md', r.stdout)

    def test_default_checks_md_is_private_in_plan(self):
        tmp = tempfile.mkdtemp()
        p = board(tmp, p1_ready)
        checks_md(tmp, 'PASS code: x\nPASS seeder: x', where=('checks.md',))  # the web root: never read
        r = run('scripts/build-map/gate.py', p, '--fast')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('no checks.md at ' + os.path.join(tmp, '_plan', 'checks.md'), r.stdout)
        checks_md(tmp, 'PASS code: x\nPASS seeder: x')
        self.assertEqual(run('scripts/build-map/gate.py', p, '--fast').returncode, 0)

    def test_fast_lets_forms_and_seo_steps_run_beside_p2(self):
        def step(num, status):
            return lambda t: re.sub(rf'(\| P{num}-01 \| [^|]+\| )TODO', rf'\g<1>{status}', t)
        tmp = tempfile.mkdtemp()
        p = board(tmp, lambda t: step(4, 'DONE')(step(3, 'IN PROGRESS')(p2_ready(t))))
        checks_md(tmp, 'PASS code: x\nPASS seeder: x\nPASS parity: x\nPASS page-states: x\nPASS placeholders: x')
        r = run('scripts/build-map/gate.py', p)
        self.assertEqual(r.returncode, 2, r.stdout)  # the full path keeps its order
        self.assertIn('no work ahead', r.stdout)
        r = run('scripts/build-map/gate.py', p, '--fast')
        self.assertEqual(r.returncode, 0, r.stdout)
        p = board(tmp, lambda t: step(5, 'IN PROGRESS')(p2_ready(t)))
        self.assertEqual(run('scripts/build-map/gate.py', p, '--fast').returncode, 2)  # P5 never starts early
        p = board(tmp, lambda t: step(3, 'IN PROGRESS')(p1_ready(t)))
        self.assertEqual(run('scripts/build-map/gate.py', p, '--fast').returncode, 2)  # not before P1 closes

    def test_gate_reads_the_phases_from_qa_fast(self):
        qa = load('scripts/report/qa-fast.py', 'qa_fast_phases')
        phases = {}
        for name, phase, _ in qa.CHECKS:
            phases.setdefault(phase, []).append(name)
        self.assertEqual(sorted(phases), ['P1', 'P2', 'P3', 'P4'])
        self.assertEqual(sorted(qa.RUNNERS), sorted(n for n, _, _ in qa.CHECKS))


def project(tmp, **extra):
    site = {'local_host': 'shop.test', 'theme': 'shop', 'prefix': 'shop', 'forms': ['the contact form']}
    site.update(extra)
    write(os.path.join(tmp, '_plan', 'site.json'), json.dumps(site))
    parity = os.path.join(tmp, 'wp-content', 'themes', 'shop', 'tests', 'parity')
    write(os.path.join(parity, 'routes.json'), json.dumps(['/', '/contact/']))
    os.makedirs(os.path.join(parity, 'node_modules'))
    write(os.path.join(tmp, 'wp-content', 'themes', 'shop', 'vendor', 'bin',
                       'phpcs' + ('.bat' if os.name == 'nt' else '')), '')
    return tmp


GOOD = {
    'phpcs': (0, 'A TOTAL OF 0 ERRORS AND 0 WARNINGS WERE FOUND'),
    'lint': (0, 'ok'),
    'eval-file': (0, json.dumps({'media': {'created': 0, 'same': 4}, 'menus': {'same': 2, 'kept': 0}})),
    'parity.mjs': (0, 'OK parity: 6 of 6 pass. Report: x'),
    'design-check.mjs': (0, 'OK design-check: 12 of 12 pass'),
    'text-check.py': (0, 'OK placeholders: 0 (each one a client to-do in the report)'),
    'forms-check.py': (0, 'PASS post\nRESULT: ALL PASS'),
    'seodiff.py': (0, 'OK seodiff: 2 of 2 routes SAME'),
    'live-qa.py': (0, 'PASS Private files: 22 private paths checked, none is public\n\nRESULT: ALL PASS (1 checks)'),
    'self-check.py': (0, 'OK self-check: 0 found'),
}


class QaFast(unittest.TestCase):
    def setUp(self):
        self.qa = load('scripts/report/qa-fast.py', 'qa_fast_test')
        self.answers = dict(GOOD)
        self.ran = []

        def fake_run(cmd, cwd):
            self.ran.append(cmd)
            names = {os.path.basename(c).replace('.bat', '') for c in cmd}
            return self.answers[next(k for k in self.answers if k in names)]

        self.qa.run = fake_run
        self.qa.fetch = lambda url: '<form class="wpcf7-form">' if url.endswith('/contact/') else '<p>hi</p>'
        self.qa.Site.ref = lambda s: 'http://shop-ref.test'

    def main(self, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = self.qa.main([str(a) for a in args])
        return code, buf.getvalue()

    def test_all_pass_lines_for_checks_md(self):
        root = project(tempfile.mkdtemp(), parity_masks={'*': ['footer .badge']})
        code, out = self.main(root)
        self.assertEqual(code, 0, out)
        lines = out.strip().splitlines()
        self.assertEqual(len(lines), 10, out)
        for line in lines[:-1]:
            self.assertRegex(line, LINE)
        self.assertEqual(lines[-1], 'OK qa-fast: 9 of 9 checks pass')
        self.assertIn('PASS parity: 6/6 pass at 1440, 768, 390 (pixel and text), site.json masks on 1 route keys', out)
        self.assertIn('PASS forms: 1/1 form pages pass', out)
        self.assertIn('PASS seeder: 2 steps, nothing changed', out)
        self.assertIn('PASS private-files: 22 private paths checked, none is public', out)
        self.assertTrue(os.path.exists(os.path.join(root, '_plan', 'logs', 'qa-fast-parity.log')))
        parity = next(c for c in self.ran if 'parity.mjs' in ' '.join(c))
        self.assertIn('--widths=390,768,1440', parity)
        forms = next(c for c in self.ran if 'forms-check.py' in ' '.join(c))
        self.assertIn('http://shop.test/contact/', forms)
        live = next(c for c in self.ran if 'live-qa.py' in ' '.join(c))
        self.assertNotIn('private', live[live.index('--skip') + 1].split(','))

    def test_a_failing_check_fails_the_run_and_the_gate(self):
        root = project(tempfile.mkdtemp())
        self.answers['parity.mjs'] = (1, 'FAIL / @390 diff 2.1%\nFAIL parity: 5 of 6 pass. Report: x')
        self.answers['eval-file'] = (0, json.dumps({'menus': {'rebuilt': 1, 'same': 1}}))
        code, out = self.main(root, '--only', 'seeder,parity')
        self.assertEqual(code, 1, out)
        self.assertIn('FAIL parity: 5/6 pass', out)
        self.assertIn('FAIL seeder: 1 changes: menus rebuilt 1', out)
        self.assertIn('FAIL qa-fast: 0 of 2 checks pass (failing: seeder, parity)', out)
        self.assertNotIn('code:', out)

    def test_forms_listed_but_no_form_page_fails(self):
        root = project(tempfile.mkdtemp())
        self.qa.fetch = lambda url: '<p>no form</p>'
        code, out = self.main(root, '--only', 'forms')
        self.assertEqual(code, 1, out)
        self.assertIn('FAIL forms: no page with a Contact Form 7 form (site.json lists 1 forms)', out)

    def test_forms_finds_the_kits_own_form_markup(self):
        """The kit prints CF7's form bare: class KITWP_FORM_CLASS, no wpcf7 class, CF7's _wpcf7 field kept."""
        kit = ('<form class="contact-form" action="" method="post"><input type="hidden" name="_wpcf7" value="12" />'
               '<input type="text" name="your-name" /></form>')
        self.qa.fetch = lambda url: kit if url.endswith('/contact/') else '<p>hi</p>'
        for forms in (['the contact form'], []):  # listed or not: the form page is found and posted
            self.ran = []
            code, out = self.main(project(tempfile.mkdtemp(), forms=forms), '--only', 'forms')
            self.assertEqual(code, 0, out)
            self.assertIn('PASS forms: 1/1 form pages pass', out)
            self.assertEqual(len([c for c in self.ran if 'forms-check.py' in ' '.join(c)]), 1, out)
        self.qa.fetch = lambda url: kit.replace('<input type="hidden" name="_wpcf7" value="12" />', '') \
            if url.endswith('/contact/') else ''
        self.ran = []
        code, out = self.main(project(tempfile.mkdtemp(), form_class='contact-form'), '--only', 'forms')
        self.assertEqual(len(self.ran), 1, out)  # the site's class alone: forms-check runs and says it is not CF7

    def test_wp_cli_is_found_on_the_path(self):
        fake = r'C:\Laragon Tools\bin\wp.BAT' if os.name == 'nt' else '/opt/wp tools/bin/wp'
        root = project(tempfile.mkdtemp())
        with mock.patch.object(self.qa.shutil, 'which', lambda n: fake if n == 'wp' else None):
            code, out = self.main(root, '--only', 'seeder,self-check')
        self.assertEqual(code, 0, out)
        seeder = next(c for c in self.ran if 'eval-file' in c)
        self.assertEqual(seeder[0], fake)
        self_check = next(c for c in self.ran if 'self-check.py' in ' '.join(c))
        given = shlex.split(self_check[self_check.index('--wp') + 1])  # self-check splits it the same way
        self.assertEqual(given, [fake.replace('\\', '/') if os.name == 'nt' else fake])
        self.ran = []
        with mock.patch.object(self.qa.shutil, 'which', lambda n: None):
            self.main(root, '--only', 'self-check')
        self.assertNotIn('--wp', self.ran[0])  # no WP-CLI anywhere: self-check looks for it itself

    def test_docblocks_leave_the_starters_untouched_files_out(self):
        root = project(tempfile.mkdtemp())
        theme = os.path.join(root, 'wp-content', 'themes', 'shop')
        write(os.path.join(theme, 'includes', 'setup.php'), '<?php\n// Barebones setup\n')
        write(os.path.join(theme, 'index.php'), '<?php\n// the build changed this one\n')
        with open(os.path.join(theme, 'includes', 'setup.php'), 'rb') as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
        write(os.path.join(root, '_setup', 'starter-files.json'),
              json.dumps({'files': {'includes/setup.php': digest, 'index.php': digest}}))
        code, out = self.main(root, '--only', 'code')
        self.assertEqual(code, 0, out)
        docs = next(c for c in self.ran if '--standard=WordPress-Docs' in c)
        ignore = next(c for c in docs if c.startswith('--ignore=')).split('=', 1)[1].split(',')
        self.assertIn('*/shop/includes/setup.php', ignore)
        self.assertNotIn('*/shop/index.php', ignore)  # changed by the build: checked
        self.assertIn('1 starter files as they came left out', out)

    def test_dry_run_list_and_usage(self):
        root = project(tempfile.mkdtemp())
        r = run('scripts/report/qa-fast.py', root, '--dry-run')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(re.findall(r'(?m)^DRY [\w-]+: ', r.stdout)), 9, r.stdout)
        self.assertIn('seodiff.py <ref> http://shop.test', r.stdout)
        self.assertFalse(os.path.exists(os.path.join(root, '_plan', 'logs')))  # nothing run, nothing written
        r = run('scripts/report/qa-fast.py', '--list')
        self.assertEqual(r.returncode, 0)
        self.assertEqual(len(r.stdout.strip().splitlines()), 9)
        self.assertEqual(run('scripts/report/qa-fast.py', root, '--only', 'pixels').returncode, 2)
        r = run('scripts/report/qa-fast.py', tempfile.mkdtemp())
        self.assertEqual(r.returncode, 2)
        self.assertIn('no readable _plan/site.json', r.stdout)

    def test_output_closes_p1_through_the_gate(self):
        root = project(tempfile.mkdtemp())
        code, out = self.main(root, '--only', 'code,seeder')
        self.assertEqual(code, 0, out)
        tmp = tempfile.mkdtemp()
        p = board(tmp, p1_ready)
        checks_md(tmp, out.strip())
        r = run('scripts/build-map/gate.py', p, '--fast')
        self.assertEqual(r.returncode, 0, r.stdout)


FIGMA_SKIP = {'parity': 'Figma build: no source site; 1:1 proof is check.mjs --responsive',
              'page-states': 'Figma build: no source site', 'seo': 'Figma build: no source site'}


class QaFastSkip(unittest.TestCase):
    """site.json qa_fast_skip: a build with no source site (figma-to-wordpress) skips the checks that need one."""
    setUp, main = QaFast.setUp, QaFast.main

    def test_skipped_checks_print_skip_and_do_not_fail(self):
        root = project(tempfile.mkdtemp(), qa_fast_skip=FIGMA_SKIP)
        code, out = self.main(root)
        self.assertEqual(code, 0, out)
        self.assertIn('SKIP parity: Figma build: no source site; 1:1 proof is check.mjs --responsive\n', out)
        self.assertIn('SKIP seo: Figma build: no source site\n', out)
        self.assertEqual(out.strip().splitlines()[-1],
                         'OK qa-fast: 6 of 6 checks pass, 3 skipped by site.json qa_fast_skip')
        ran = ' '.join(' '.join(c) for c in self.ran)
        for tool_name in ('parity.mjs', 'design-check.mjs', 'seodiff.py'):
            self.assertNotIn(tool_name, ran)
        self.assertFalse(os.path.exists(os.path.join(root, '_plan', 'logs', 'qa-fast-parity.log')))
        self.answers['eval-file'] = (0, json.dumps({'menus': {'rebuilt': 1}}))
        code, out = self.main(root, '--only', 'seeder,parity')
        self.assertEqual(code, 1, out)
        self.assertIn('FAIL qa-fast: 0 of 1 checks pass, 1 skipped by site.json qa_fast_skip (failing: seeder)', out)
        r = run('scripts/report/qa-fast.py', root, '--dry-run', '--only', 'parity,code')
        self.assertIn('SKIP parity: Figma build', r.stdout)
        self.assertIn('DRY code: ', r.stdout)

    def test_a_bad_skip_list_is_a_usage_error(self):
        for bad in ({'pixels': 'no such check'}, {'parity': ''}, ['parity']):
            code, out = self.main(project(tempfile.mkdtemp(), qa_fast_skip=bad))
            self.assertEqual(code, 2, out)
            self.assertIn('site.json qa_fast_skip', out)
        self.assertEqual(self.ran, [])

    def test_no_key_nothing_changes(self):
        code, out = self.main(project(tempfile.mkdtemp()), '--only', 'parity')
        self.assertEqual((code, out.strip().splitlines()[-1]), (0, 'OK qa-fast: 1 of 1 checks pass'))
        self.assertNotIn('SKIP', out)


def p2_ready(t):
    return done_steps(set_phase(set_phase(p1_ready(t), 1, 'Setup', 'DONE'), 2, 'Pages', 'IN PROGRESS'),
                      2).replace('| todo |', '| checked |')


class GateFastSkip(unittest.TestCase):
    P2_LINES = ('PASS code: x\nPASS seeder: x\nSKIP parity: Figma build: no source site\n'
                'SKIP page-states: Figma build: no source site\nPASS placeholders: 0 in the theme')

    def test_skip_lines_count_only_for_checks_site_json_lists(self):
        tmp = tempfile.mkdtemp()
        p = board(tmp, p2_ready)
        checks_md(tmp, self.P2_LINES)
        r = run('scripts/build-map/gate.py', p, '--fast')  # no site.json: a SKIP line fails the gate
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('qa-fast parity: SKIP in checks.md but site.json qa_fast_skip does not list it', r.stdout)
        write(os.path.join(tmp, '_plan', 'site.json'), json.dumps({'qa_fast_skip': {'parity': 'Figma build'}}))
        r = run('scripts/build-map/gate.py', p, '--fast')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertNotIn('qa-fast parity:', r.stdout)
        self.assertIn('qa-fast page-states: SKIP in checks.md but site.json qa_fast_skip does not list it', r.stdout)
        write(os.path.join(tmp, '_plan', 'site.json'), json.dumps({'qa_fast_skip': FIGMA_SKIP}))
        r = run('scripts/build-map/gate.py', p, '--fast', '--close')
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('Closed P2', r.stdout)

    def test_a_listed_skip_still_needs_its_line(self):
        tmp = tempfile.mkdtemp()
        p = board(tmp, p2_ready)
        write(os.path.join(tmp, '_plan', 'site.json'), json.dumps({'qa_fast_skip': FIGMA_SKIP}))
        checks_md(tmp, 'PASS code: x\nPASS seeder: x\nPASS placeholders: 0\nSKIP parity: Figma build')
        r = run('scripts/build-map/gate.py', p, '--fast')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('qa-fast page-states: no line in checks.md', r.stdout)


def doc(*parts):
    with open(path(*parts), encoding='utf-8') as fh:
        return re.sub(r'\s+', ' ', fh.read())


class FastDocs(unittest.TestCase):
    """The fast path's wiring as the docs give it: where checks.md lives, the time limit, re-runs, the board."""

    def test_phase_steps_wiring(self):
        text = doc('references', 'phase-steps.md')
        self.assertNotIn('checks.md` next to BUILD-MAP.md', text)
        self.assertIn('`_plan/checks.md`', text)
        self.assertIn('--timeout 1800', text)
        self.assertIn('"qa-fast forms"', text)
        self.assertIn('P3 and P4 steps go IN PROGRESS', text)

    def test_code_review_cadence_matches_rule_11(self):
        for parts in (('references', 'build.md'), ('references', 'wordpress-essentials.md')):
            text = doc(*parts)
            self.assertNotIn('at every phase gate, not only the first', text, parts)
            self.assertIn('on the fast path, once, by the P5 reader', text, parts)


@unittest.skipUnless(shutil.which('node'), 'Node.js not installed')
class ParityMasks(unittest.TestCase):
    def node(self, code, env=None):
        url = 'file:///' + path('scripts', 'parity', 'masks.mjs').replace('\\', '/').lstrip('/')
        e = dict(os.environ, **(env or {}))
        return subprocess.run(['node', '--input-type=module', '-e', f"import * as m from '{url}';\n{code}"],
                              capture_output=True, text=True, env=e, timeout=60, stdin=subprocess.DEVNULL)

    def test_route_masks_from_site_json(self):
        tmp = tempfile.mkdtemp()
        write(os.path.join(tmp, '_plan', 'site.json'), json.dumps({'parity_masks': {
            '*': ['footer .badge'], '/about/': ['.team img', {'x': 1, 'y': 1, 'width': 2, 'height': 1}]}}))
        parity = os.path.join(tmp, 'wp-content', 'themes', 'shop', 'tests', 'parity')
        os.makedirs(parity)
        r = self.node(f"const k = m.loadMasks({json.dumps(parity)});\n"
                      "console.log(JSON.stringify([m.routeMasks(k, '/about/'), m.routeMasks(k, '/')]));\n"
                      "const png = { width: 4, height: 3, data: new Uint8Array(48) };\n"
                      "m.paintRects(png, m.routeMasks(k, '/about/').rects);\n"
                      "console.log([...png.data].filter((v) => v === 128).length);")
        self.assertEqual(r.returncode, 0, r.stderr)
        first, painted = r.stdout.strip().splitlines()
        about, home = json.loads(first)
        self.assertEqual(about['selectors'], ['footer .badge', '.team img'])
        self.assertEqual(about['rects'], [{'x': 1, 'y': 1, 'width': 2, 'height': 1}])
        self.assertEqual(home, {'selectors': ['footer .badge'], 'rects': []})
        self.assertEqual(painted, '6')  # two pixels, three colour channels each
        r = self.node("console.log(JSON.stringify(m.loadMasks('.')));", {'SITE_JSON': os.path.join(tmp, 'none.json')})
        self.assertEqual(r.stdout.strip(), '{}')  # no site.json: no masks, parity runs as before

    def test_parity_uses_the_masks(self):
        with open(path('scripts', 'parity', 'parity.mjs'), encoding='utf-8') as fh:
            text = fh.read()
        for part in ("from './masks.mjs'", 'routeMasks(MASKS, route)', 'compareImages(ref.shot, wp.shot, masks.rects)'):
            self.assertIn(part, text)
        r = subprocess.run(['node', '--check', path('scripts', 'parity', 'parity.mjs')], capture_output=True,
                           text=True, timeout=60, stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == '__main__':
    unittest.main()
