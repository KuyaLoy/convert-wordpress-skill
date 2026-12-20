"""The skill text, by behaviour instead of by sentence (0.20.0): size caps; every "file.md > Section" pointer lands on
a real file and heading (or bold label); every script the docs name exists; every Python script writes UTF-8 to a
piped stdout on Windows (cp1252); a short must-keep list of the hard-rule words. Wording may change freely."""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

from helpers import KIT, SKILL_CAP, path

# Byte caps: SKILL.md (helpers.SKILL_CAP) and the per-phase read (the core of phases-and-qa.md).
CORE_CAP = 9000
# The hard rules (SKILL.md > Rules (always)): one operative phrase each. Everything else may be reworded.
MUST_KEEP = [
    '1. **1:1 above all.**',
    '2. **Static first, then dynamic.**',
    '3. **The task decides.**',
    '4. **Two gates, then straight through.**',
    '5. **Never type a password, licence key or API key**',
    '6. **One phase at a time; QA only logs.**',
    '7. **Manual steps**',
    '8. **Handoff files**',
    '9. **Private:**',
    '10. **Read only:** the source folder and the golden master.',
    '11. **Code:** every global prefixed',
    '12. **Live:** surgical changes only',
    '13. **Replies** follow the profile\'s `level`',
    '14. **Spend less:**',
    '15. **Never stop silently.**',
    '16. **Kit files as shipped; checks with their output.**',
    '17. **Leads: CFDB7 only.** Leads are stored only by Contact Form CFDB7',
    '18. **Long output to a log.**',
    '19. **1:1 build:** never load or follow impeccable, unslop-anything or hallmark',
]
# Project files a pointer may name: the kit template they are made from.
PROJECT_FILES = {'PLAN.md': 'assets/plan/PLAN.template.md', 'BUILD-MAP.md': 'assets/build-map/BUILD-MAP.template.md',
                 'handoff.md': 'assets/handoff/handoff.template.md'}
# Scripts other skills or the project own (named on purpose, not shipped here).
NOT_OURS = {'board.py', 'checks.py', 'doc_check.py', 'hard_rules.py', 'content.mjs', 'dup_check.py', 'lead-test.mjs',
            'check.mjs'}  # 0.26.1: figma-to-wordpress's, named in the shared qa-widths block
# A pointer into another skill ("zoho-command-center's `references/context-watch.md` > ...") is that skill's to keep.
OTHER_SKILLS = ('zoho-command-center', 'figma-to-wordpress', 'landing-page')
# Blocks every build skill carries word for word (the release's shared texts): the owner file here, the text.
SHARED = {
    # 0.24.0: the shared SCOPE_LINE (landing-page 0.11.0, figma-to-wordpress 0.16.0 carry the same words).
    'references/qa-run.md': (
        'Scope of findings: the task\'s change only; report only what breaks a check, the plan, the source or a hard '
        'rule. Unrelated minor findings are not reported; paperwork (task-file wording, code comments, style, '
        'Info-level items) is never a finding. A pass 2 (a blocker or major only) re-checks only those items plus '
        '`scripts/checks.py` (zoho-command-center) where the task has a task folder; a one-off script that already '
        'ran gets no QA pass.'),
    'references/phases-and-qa.md': (
        'Rule lists at plan time: when the task has a rule list (banned words, compliance phrases, PII patterns), the '
        'plan writes the full list into checks.md as one grep check over the whole scope, run after each section. The '
        'attribution and PII cleaner comes from the landing-page starter (its attribution code and lead-test cases), '
        'never rewritten per project.'),
}
# The 0.19.0 headings of phases-and-qa.md (other files point at them): each stays, as itself or as a "Moved to" line.
OLD_HEADINGS = ['Contents', 'The phases', 'All rules at the plan', 'QA after each phase: it only logs',
                'The self-check before every QA run', 'The fix loop: one full run, then re-check what changed',
                'Clones of a proven template', 'The QA checklist', 'QA scope: fixed before pass 1',
                'Responsive QA: three widths', 'The read-only QA check', 'The progress page',
                "The developer's two gates", 'The stop report: never stop silently', 'Context and new chats',
                'Talking to the developer and to stakeholders']
# Values the shared process rules replaced (zoho-command-center owns them): none may come back in the docs.
OLD_VALUES = [r'\b50 ?%', r'\b75 ?%', r'(?i)open a new (tab|chat)', r'(?i)\bsonnet\b', r'(?i)faster model',
              r'(?i)applies at the next', r'(?i)never posts? (in|to) zoho', r'\b250 lines',
              r'(?i)checkpoint or new chat', r'(?i)for the developer; they post them',
              # 0.24.0 (the lean rules): context in tokens, no list of unrelated findings, one reader pass.
              r'\b(60|70|80|85) ?%', r'"Findings \(not touched\)"(?! list)', r'Seen after pass 1',
              r'(?i)a pass 3 only', r'(?i)after (every|any) significant change']
POINTER = re.compile(r'`?((?:[\w.-]+/)*[\w.-]+\.md)`?\s*>\s*([A-Z0-9"][^\n`|]*)')
DATED = re.compile(r'learned \d|\b\d{1,2} (Nov|Dec) 2026|2026-1\d-\d\d(?!T)', re.I)  # an ISO time is sample data


def read(rel):
    with open(path(*rel.split('/')), encoding='utf-8') as fh:
        return fh.read()


def flat(text):
    return ' '.join(text.split())


def docs(code=False):
    out = ['SKILL.md'] + sorted('references/' + f for f in os.listdir(path('references')) if f.endswith('.md'))
    out += sorted(os.path.relpath(p, KIT).replace(os.sep, '/') for p in glob.glob(path('assets', '**', '*.md'),
                                                                                    recursive=True))
    out += sorted(os.path.relpath(p, KIT).replace(os.sep, '/') for p in glob.glob(path('scripts', '**', '*.md'),
                                                                                    recursive=True))
    if code:
        out += python_scripts()
    return out


def python_scripts():
    return sorted(os.path.relpath(p, KIT).replace(os.sep, '/')
                  for p in glob.glob(path('scripts', '**', '*.py'), recursive=True))


FILES = {os.path.relpath(p, KIT).replace(os.sep, '/') for p in glob.glob(path('**', '*'), recursive=True)}


def target_file(name, src):
    """The kit file a pointer names (case-sensitive, so agents.md is never AGENTS.md on Windows)."""
    base = os.path.basename(name)
    if base in PROJECT_FILES and name not in FILES:
        return PROJECT_FILES[base]
    for c in (name, 'references/' + base, os.path.dirname(src) + '/' + name):
        if c.lstrip('/') in FILES:
            return c.lstrip('/')
    return None


def labels(rel):
    text = read(rel)
    heads = [re.sub(r'^\d+\.\s+', '', h.strip()) for h in re.findall(r'(?m)^#{1,6} (.+)$', text)]
    bold = [b.strip().rstrip('.:') for b in re.findall(r'\*\*([^*\n]+)\*\*', text)]
    return [x.lower() for x in heads + bold]


def starts(text, head):
    return len(head) >= 3 and text.startswith(head) and (len(text) == len(head) or not text[len(head)].isalnum())


def resolves(part, names):
    """The pointer's words start with a heading or bold label (or its part before ":" or " ("), or name the first
    words of one ("Clones" for "Clones of a proven template")."""
    part = part.lower().strip().rstrip(').;:,"')
    for h in names:
        for core in {h, h.split(':')[0].strip(), h.split(' (')[0].strip()}:
            if starts(part, core) or (len(part) >= 5 and starts(core, part)):
                return True
    return False


def pointers():
    """(doc:line, file, target part) for every "file.md > Section" pointer (a pointer may wrap to the next line);
    parts after a comma are checked when they start with a capital letter (a list of sections)."""
    out = []
    for d in docs(code=True):
        lines = read(d).splitlines() + ['']
        for n, line in enumerate(lines[:-1], 1):
            for m in POINTER.finditer(line + ' ' + lines[n].strip().lstrip('#').strip()):
                if m.start() >= len(line) or any(s in line[max(0, m.start() - 40):m.start()] for s in OTHER_SKILLS):
                    continue
                first = re.split(r'[);]', m.group(2))[0]
                parts = [p.strip() for p in first.split(', ')]
                out.append((f'{d}:{n}', m.group(1), [parts[0]] + [p for p in parts[1:] if p[:1].isupper()]))
    return out


class SizeCaps(unittest.TestCase):
    def test_skill_md(self):
        skill = read('SKILL.md')
        self.assertLessEqual(len(skill.encode('utf-8')), SKILL_CAP)
        self.assertLess(len(skill.splitlines()), 500)
        desc = re.search(r'^description: (.*)$', skill, re.M).group(1)
        self.assertLessEqual(len(desc), 1024)

    def test_per_phase_read(self):
        self.assertLessEqual(len(read('references/phases-and-qa.md').encode('utf-8')), CORE_CAP)

    def test_no_dated_tags(self):
        for f in ['SKILL.md'] + [d for d in docs() if d.startswith('references/')]:
            for n, line in enumerate(read(f).splitlines(), 1):
                self.assertIsNone(DATED.search(line), f'{f}:{n}: {line}')


class Pointers(unittest.TestCase):
    def test_every_pointer_resolves(self):
        found, bad = 0, []
        for where, name, parts in pointers():
            f = target_file(name, where.split(':')[0])
            if f is None:
                bad.append(f'{where}: no file {name}')
                continue
            names = labels(f)
            for p in parts:
                found += 1
                if not resolves(p, names):
                    bad.append(f'{where}: {name} > {p}')
        self.assertGreater(found, 40)
        self.assertEqual(bad, [])

    def test_every_named_script_exists(self):
        have = {os.path.basename(p) for p in glob.glob(path('**', '*'), recursive=True)}
        missing = []
        for d in docs():
            for m in re.finditer(r'(?<![\w/.-])([\w-]+\.(?:py|mjs))\b', read(d)):
                if m.group(1) not in have and m.group(1) not in NOT_OURS:
                    missing.append(f'{d}: {m.group(1)}')
        self.assertEqual(missing, [])

    def test_old_headings_stay_or_point(self):
        text = read('references/phases-and-qa.md')
        heads = re.findall(r'(?m)^## (.+)$', text)
        for h in OLD_HEADINGS:
            self.assertIn(h, heads)
        for m in re.finditer(r'(?m)^## (.+)\n\nMoved to `([\w.-]+)` > (.+)\.$', text):
            self.assertEqual(m.group(1), m.group(3))
            self.assertIn(m.group(1).lower(), labels('references/' + m.group(2)))

    def test_resolver_catches_a_broken_pointer(self):
        self.assertTrue(resolves('The fix loop', labels('references/phases-and-qa.md')))
        self.assertFalse(resolves('No such heading', labels('references/phases-and-qa.md')))


class SharedBlocks(unittest.TestCase):
    def test_carried_whole(self):
        for owner, block in SHARED.items():
            self.assertIn(flat(block), flat(read(owner)), owner)
            head = block.split(':')[0] + ':'
            for d in docs():
                if head in read(d):
                    self.assertIn(flat(block), flat(read(d)), f'{d}: a partial copy of "{head}"; copy it whole')

    def test_old_values_gone(self):
        hits = []
        for d in docs():  # 0.25.0: the pinned lean block (60% and 80% of the window) is left out
            body = re.sub(r'<!-- lean-rules:start.*?<!-- lean-rules:end -->', lambda m: '\n' * m.group(0).count('\n'),
                          read(d), flags=re.S)
            for n, line in enumerate(body.splitlines(), 1):
                hits += [f'{d}:{n}: {line.strip()}' for v in OLD_VALUES if re.search(v, line)]
        self.assertEqual(hits, [])


class HardRules(unittest.TestCase):
    def test_must_keep(self):
        rules = flat(read('SKILL.md').split('## Rules (always)', 1)[1].split('\n## ', 1)[0])
        for phrase in MUST_KEEP:
            self.assertIn(phrase, rules)
        self.assertEqual(re.findall(r'(?m)^(\d+)\. \*\*', read('SKILL.md').split('## The phases')[0])[-1], '19')


class WindowsStdout(unittest.TestCase):
    """Windows pipes stdout as cp1252: a character outside it (a site's own text, an arrow) must never crash a
    script after its work is saved."""

    def test_every_script_writes_utf8(self):
        guard = re.compile(r"(?m)^if hasattr\(sys\.stdout, 'reconfigure'\):\n    sys\.stdout\.reconfigure\(encoding='utf-8'\)")
        missing = [s for s in python_scripts() if not guard.search(read(s))]
        self.assertEqual(missing, [])

    def test_every_script_starts_under_cp1252(self):
        env = dict(os.environ, PYTHONIOENCODING='cp1252', PYTHONDONTWRITEBYTECODE='1')
        tmp = tempfile.mkdtemp(prefix='cp1252-')
        # Run with no arguments (a usage line) or --help: never a script that writes or serves on its own.
        skip = {'scripts/acf/build_field_groups.py', 'scripts/parity/serve.py', 'scripts/build-map/live.py',
                'scripts/report/branding_check.py', 'scripts/launch/duplicator-filters.py'}
        for s in python_scripts():
            if s in skip:
                continue
            args = ['--help'] if 'argparse' in read(s) else []
            r = subprocess.run([sys.executable, path(*s.split('/')), *args], capture_output=True, cwd=tmp, env=env,
                               timeout=120, stdin=subprocess.DEVNULL)
            err = r.stderr.decode('utf-8', 'replace')
            self.assertNotIn('UnicodeEncodeError', err, s)

    def test_gate_prints_a_finding_outside_cp1252(self):
        from test_phases import board, close_p0, done_steps, finding, set_phase

        def p1(t):
            t = set_phase(close_p0(t), 0, 'Plan', 'DONE')
            t = set_phase(t, 1, 'Setup', 'IN PROGRESS')
            return finding(done_steps(t, 1), '| F-001 | P1 | Home → Hero ✓ 東京 | white screen | blocker | open |')
        p = board(tempfile.mkdtemp(), p1)
        r = subprocess.run([sys.executable, path('scripts', 'build-map', 'gate.py'), p], capture_output=True,
                           env=dict(os.environ, PYTHONIOENCODING='cp1252'))
        out, err = r.stdout.decode('utf-8', 'replace'), r.stderr.decode('utf-8', 'replace')
        self.assertNotIn('UnicodeEncodeError', err)
        self.assertEqual(r.returncode, 1, out + err)
        self.assertIn('blocker F-001 (Home → Hero ✓ 東京)', out)


# Release 7's shared rules (zoho-command-center owns them; copied with the prefix swap only).
CONNECTED = (
    'Connected work: work connected to the task that we can do ourselves (no client, SEO team or CXM needed) is done '
    'inside the task, even when it is not badly needed (fewer edit rounds). Seen at the plan: list it under its own '
    'plan heading "Connected work", so the go covers it. Seen after the go, small and reversible: do it, log it in '
    'notes.md and in the report under "Connected fixes". Big, live-risky or needing a new decision: RE-PLAN first. '
    'Not connected: not reported (lean rule 1), unless serious or major (one line). Needs the client, SEO team or '
    'CXM: the comment or reply draft. A hacked site or malware: unchanged.')  # 0.24.0: the shared CONNECTED end
READERS = ('QA readers keep their scope lock (they report; they never fix). The task tab may take a connected item a '
           'reader named into its fix pass when it is small and reversible; its script re-checks it like any fix.')
CONTEXT_WATCH = ('Read the context also after each helper or subagent returns and about every 10 tool calls inside '
                 'one long step, not only between plan steps; past 320k stop at the next safe point, even mid-step '
                 '(helpers first reach a safe point).')  # 0.24.0: the shared CONTEXT_LONG (was 80%)
TAP = ('Tap targets, one rule: under 24x24 px is a hard fail (WCAG 2.2 AA, what responsive.mjs and check.mjs test); '
       'under 44 px is a look note only, never a fail.')  # 0.26.1: the shared qa-widths block's words


class SharedRules0210(unittest.TestCase):
    """Where cwp says only the task: the connected-work rule; when it reads the context: inside long steps too; tap
    targets one rule; the description says what the skill is not for; the new scripts are named where the hand
    steps were."""

    def test_connected_work(self):
        self.assertIn(flat(CONNECTED), flat(read('references/qa-run.md')))
        self.assertIn(flat(READERS), flat(read('references/qa-run.md')))
        self.assertIn('## Connected work', read('assets/plan/PLAN.template.md'))
        self.assertIn('Connected work', read('assets/build-map/BUILD-MAP.template.md'))
        self.assertIn('Connected work', read('SKILL.md'))
        # The reader's brief keeps its scope lock.
        self.assertIn('QA scope (check only this; nothing outside it', read('references/qa-run.md'))

    def test_context_watch_inside_long_steps(self):
        self.assertIn(flat(CONTEXT_WATCH), flat(read('references/phases-and-qa.md')))
        for f in ('SKILL.md', 'references/agents.md'):
            self.assertIn('inside long steps', flat(read(f)), f)

    def test_tap_targets_one_rule(self):
        self.assertIn(flat(TAP), flat(read('references/qa-run.md')))
        for d in docs():
            for n, line in enumerate(read(d).splitlines(), 1):
                self.assertNotRegex(line, r'(?i)tap targets? under 44 ?px (fail|is a fail)', f'{d}:{n}')

    def test_description_says_not_for(self):
        desc = re.search(r'^description: (.*)$', read('SKILL.md'), re.M).group(1)
        self.assertIn('Not for:', desc)

    def test_new_scripts_named(self):
        self.assertIn('forms-check.py', read('SKILL.md'))
        self.assertIn('speed.py', read('SKILL.md'))
        self.assertIn('forms-check.py', read('references/qa-run.md'))
        self.assertIn('speed.py', read('references/qa-report.md'))
        self.assertIn('analyze-source.py', read('references/phase-steps.md').split('P0-03')[1].split('P0-04')[0])
        for f in ('forms-check.py', 'speed.py'):
            self.assertIn(f, read('references/scripts.md'))


class Config(unittest.TestCase):
    def test_width_defaults(self):
        cfg = json.loads(read('scripts/parity/parity.config.json'))
        self.assertEqual(cfg['widths'], {'quick': [390, 768, 1440], 'full': [390, 768, 1440]})
        self.assertEqual(cfg['breakpointsFromCss'], '')
        self.assertEqual(json.loads(read('scripts/parity/design-check.config.json'))['longWidths'], [390, 768, 1440])

    def test_logs_stay_private(self):
        for f in ('assets/launch/htaccess-live.txt', 'assets/launch/htaccess-local.txt'):
            self.assertRegex(read(f), r'RedirectMatch 403 \^/\(_plan\|')
        self.assertIn("'_plan'", read('scripts/launch/package.py'))


if __name__ == '__main__':
    unittest.main()
