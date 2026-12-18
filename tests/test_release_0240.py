"""0.24.0: the lean rules block (the same in every build skill), the shared QA texts, and two paths by size: fast (15
templates or hand-built pages or fewer, no shop, no member login, one language: builders in parallel, qa-fast.py and
gate.py --fast close P1 to P4, one reader at the end) and full (the phases as before). Context in tokens (240k, 320k),
handoff files at milestones, one reader pass."""
import hashlib
import json
import re
import unittest

from helpers import SKILL_CAP, path

# sha256 of the master block (the lean rules, start and end markers included); every skill pins the same value.
LEAN_SHA256 = '75462f200e96a32124497f32ac70d96a5ca14825f7c62eb6ddb2279e3ab49786'
BLOCK = re.compile(r'<!-- lean-rules:start.*?<!-- lean-rules:end -->', re.S)
SCOPE_LINE = (
    'Scope of findings: the task\'s change only; report only what breaks a check, the plan, the source or a hard rule. '
    'Unrelated minor findings are not reported; paperwork (task-file wording, code comments, style, Info-level items) '
    'is never a finding. A pass 2 (a blocker or major only) re-checks only those items plus `scripts/checks.py` '
    '(zoho-command-center) where the task has a task folder; a one-off script that already ran gets no QA pass.')
CONNECTED_END = (
    'Big, live-risky or needing a new decision: RE-PLAN first. Not connected: not reported (lean rule 1), unless '
    'serious or major (one line). Needs the client, SEO team or CXM: the comment or reply draft. A hacked site or '
    'malware: unchanged.')
READERS_LOCK = (
    'QA readers keep their scope lock (they report; they never fix). The task tab may take a connected item a reader '
    'named into its fix pass when it is small and reversible; its script re-checks it like any fix.')
CONTEXT_LONG = (
    'Read the context also after each helper or subagent returns and about every 10 tool calls inside one long step, '
    'not only between plan steps; past 320k stop at the next safe point, even mid-step (helpers first reach a safe '
    'point).')


def read(rel):
    with open(path(*rel.split('/')), encoding='utf-8', newline='') as fh:
        return fh.read()


def flat(text):
    return ' '.join(text.split())


def section(text, head):
    return text.split(head, 1)[1].split('\n## ', 1)[0]


class LeanBlock(unittest.TestCase):
    def test_one_block_equal_to_the_master(self):
        skill = read('SKILL.md')
        blocks = BLOCK.findall(skill)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(hashlib.sha256(blocks[0].encode('utf-8')).hexdigest(), LEAN_SHA256)
        self.assertLess(skill.index('<!-- lean-rules:start'), skill.index('## Rules (always)'))
        self.assertNotIn('\r\n', skill)

    def test_skill_md_kept_its_size(self):
        self.assertLessEqual(len(read('SKILL.md').encode('utf-8')), min(SKILL_CAP, 15770))  # 0.25.0: + 69 bytes, lean rule 8

    def test_old_rules_follow_the_block(self):
        rules = flat(section(read('SKILL.md'), '## Rules (always)'))
        six = rules.split('6. **', 1)[1].split('7. **', 1)[0]
        self.assertIn('fast', six)
        self.assertIn('full', six)
        eight = rules.split('8. **', 1)[1].split('9. **', 1)[0]
        self.assertIn('at milestones', eight)
        self.assertIn('session end', eight)
        fourteen = rules.split('14. **', 1)[1].split('15. **', 1)[0]
        for x in ('240k', '320k', 'inside long steps'):
            self.assertIn(x, fourteen)
        phases = flat(read('references/phases-and-qa.md'))
        for x in ('240k', 'Past 320k', 'No subagent works past 250k', 'Context 320k: checkpoint saved'):
            self.assertIn(x, phases)
        self.assertIn('never a shell job', flat(read('references/progress-page.md')))


class SharedTexts(unittest.TestCase):
    def test_word_for_word(self):
        qa = flat(read('references/qa-run.md'))
        self.assertEqual(qa.count(flat(SCOPE_LINE)), 2)  # the reader section and its brief
        self.assertIn(flat(CONNECTED_END), qa)
        self.assertIn(flat(READERS_LOCK), qa)
        self.assertIn(flat(CONTEXT_LONG), flat(read('references/phases-and-qa.md')))

    def test_one_reader_pass(self):
        qa = flat(read('references/qa-run.md'))
        self.assertIn('A second reader only for a blocker or major', qa)
        self.assertIn('each fix is proven by its check line', qa)
        self.assertNotIn('Seen after pass 1', qa)
        self.assertIn('path <fast | full>', qa)


class TwoPaths(unittest.TestCase):
    def test_skill_md(self):
        skill = read('SKILL.md')
        size = flat(section(skill, '## Size: fast or full'))
        for x in ('15 templates or hand-built pages or fewer', 'one template plus data', 'no shop, no member login, '
                  'one language', '"full path"', 'up to 4 builders', 'one owner per file', '`gate.py --fast --close`',
                  'one full qa-fast before P5', 'one fresh reader', 'a second reader only for a blocker or major',
                  'staging quick QA', 'The Go-live stays its own gate', 'phase-steps.md` > The two paths'):
            self.assertIn(x, size)
        table = section(skill, '## The phases')
        self.assertIn('fast: full qa-fast, then one reader', table)

    def test_phase_steps(self):
        steps = read('references/phase-steps.md')
        two = flat(section(steps, '## The two paths: fast or full'))
        for x in ('15 templates or hand-built pages or fewer', 'up to 4 builders', '**layout**', '**pages**',
                  '**forms**', '**SEO**', 'check-section.py', 'self-check.py', 'qa-fast.py <wp_root> --only',
                  'gate.py BUILD-MAP.md --fast --close', 'qa_fast_skip', 'one full qa-fast run',
                  'One fix pass', 'A second reader only for a blocker or major', 'package.py', '--env staging',
                  '**Go-live** stays its own gate'):
            self.assertIn(x, two)
        self.assertIn('## What each phase must prove', steps)
        self.assertIn('forms-check.py', section(steps, '## What each phase must prove'))
        self.assertIn('where the build ends', flat(section(steps, '## Start: intake')))

    def test_agents_and_phases(self):
        sub = flat(section(read('references/agents.md'), '## Subagents'))
        for x in ('at most 4 in parallel', 'one owner per file', 'on the fast path once, at P5'):
            self.assertIn(x, sub)
        self.assertIn('gate.py --fast', read('references/phases-and-qa.md'))


class Intake(unittest.TestCase):
    def test_ask_once(self):
        intake = flat(section(read('references/setup.md'), '## Intake: what to ask'))
        for x in ('Where does this build end', 'staging archive', 'staging host', 'cPanel, WP admin',
                  'design reference'):
            self.assertIn(x, intake)

    def test_site_json_keys(self):
        site = json.loads(read('assets/site.example.json'))
        self.assertIs(site['quote'], False)
        self.assertEqual(site['parity_masks'], {})
        self.assertEqual(site['qa_fast_skip'], {})
        keys = section(read('references/setup.md'), '## site.json and the profile')
        for x in ('`chat`, `quote`', '`path`, `path_counts`', '`parity_masks`', '"footer .agency-badge"',
                  '`qa_fast_skip`'):
            self.assertIn(x, keys)


class Lessons(unittest.TestCase):
    def test_gotchas(self):
        g = flat(read('references/gotchas.md'))
        for x in ('`wp ... < /dev/null`', 'no new output for 2 minutes', 'never end a turn waiting on your own command',
                  'Referrer-Policy', 'comment-id', 'img-dims', 'examples.json', "_tw's `eslint.config.js`",
                  'nothing is sent'):
            self.assertIn(x, g)

    def test_scripts_md(self):
        s = read('references/scripts.md')
        for x in ('img-dims', 'comment-id', '_wpcf7', 'Referrer-Policy', '"<missing>"', 'qa_fast_skip',
                  'examples.json', '"quote": true', 'gate.py --fast', 'qa-fast.py', 'masks.mjs'):
            self.assertIn(x, s)

    def test_no_task_ids_outside_the_block(self):
        for rel in ('SKILL.md', 'README.md', 'references/setup.md', 'assets/theme/includes/config.php'):
            text = BLOCK.sub('', read(rel))
            self.assertNotRegex(text, r'SKILLS-OVERHAUL|\bABC-\d', rel)

    def test_changelog(self):
        log = read('CHANGELOG.md')
        self.assertRegex(log, r'## \[0\.24\.0\] - 2026-12-\d\d')
        self.assertLess(log.index('## [0.24.0]'), log.index('## [0.23.1]'))


if __name__ == '__main__':
    unittest.main()
