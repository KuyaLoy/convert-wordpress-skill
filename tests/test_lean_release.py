"""0.19.0, the lean release: the skill text is slimmer (dated history tags moved word for word to CHANGELOG.md >
Rule history; a pointer said twice in SKILL.md said once), every task stays inside the task (item 21) and is built
right the first time (item 22). Every rule this release edited keeps its operative words (KEEP)."""
import os
import re
import unittest

from helpers import KIT, SKILL_CAP

ROOT = KIT
BASE = KIT

VERSION = '0.19.0'
# (file, the rule's operative words): every rule this release edited, merged or added.
KEEP = [
    ('references/phases-and-qa.md', 'a pass 3 only for client-facing errors (> Pass 1, then only what needs it, below)'),
    ('references/phases-and-qa.md', 'Pass 1 is the full run (step 1); it always runs, and it is the only full sweep.'),
    ('references/phases-and-qa.md', 'while the reader runs, draft the stop report'),
    ('references/phases-and-qa.md', "The build's full run (P5) stays the one full sweep at 1440, 768 and 390."),
    ('references/phases-and-qa.md', 'First it proves the evidence it is given is real'),
    ('references/phases-and-qa.md', "**Pass 2 checks only pass 1's findings** and what their fixes touched"),
    ('references/phases-and-qa.md', 'go under "Decisions for the lead", one line each'),
    ('references/phases-and-qa.md', 'the reply\'s "Not checked" line names what was not run'),
    ('references/phases-and-qa.md', 'Lean Command Center project'),
    ('references/phases-and-qa.md', 'go under Decisions, one line each, for the lead to confirm or overrule.'),
    ('references/phases-and-qa.md', 'Under 60%: keep working.'),
    ('references/phases-and-qa.md', '`now` with `step` and `started`, `next`, `waiting`, `blocked`; `updated` is the render time'),
    ('references/phase-steps.md', "the steps of each phase are here. Open the phase's section at its start"),
    ('references/phase-steps.md', 'a pass 3 only for client-facing errors (pass 1 is the full run; then the lead decides the rest)'),
    ('references/gotchas.md', 'hook `wpcf7_mail_failed` too (the kit does;'),
    ('SKILL.md', 'an existing project: `ai-handoff-summary.md`, then gate.py'),
    ('SKILL.md', 'Existing: the summary, gate.py, the Next action.'),
    ('SKILL.md', '| `references/phases-and-qa.md` | At the start of every phase'),
    ('SKILL.md', 'Not in Claude Code (Codex, Antigravity, T3 Code, others): `references/agents.md` > Per tool'),
    ('references/phases-and-qa.md', 'only what was seen while doing the task, never searched for'),
    ('references/phases-and-qa.md', 'reports nothing outside its locked scope except at most 3 one-line items it happened to see'),
    ('references/phases-and-qa.md', 'nothing outside it except at most 3 one-line items you happened to see'),
    ('references/phases-and-qa.md', '"Seen after pass 1" list for the lead, one line each (at most 3)'),
    ('references/phase-steps.md', 'one line from what the task already knows, never a review of the five areas'),
    ('references/phase-steps.md', 'Form attribution is built in by default'),
    ('assets/plan/PLAN.template.md', 'one line from what the task already knows, never a review of the five areas'),
    ('assets/plan/PLAN.template.md', 'Form attribution is built in by the kit on every lead form'),
    ('references/phase-steps.md', 'run after each section or page, not first at the phase end; a failing line is fixed on the spot'),
    ('references/phase-steps.md', 'Every deliberate difference from the source is written as a decision when it is made'),
    ('references/launch.md', 'scripts/doc_check.py'),
    ('references/launch.md', "A site conversion keeps this kit's parity checks"),
    ('SKILL.md', '**All rules at the plan:** P0 decides the forms and where leads go, placeholders, the live plugin checklist and the leads portal'),
    ('SKILL.md', 'all rules at the plan (above) and the recommended additions line (PLAN.md)'),
]
# (file, rule, tag): every dated tag or origin story moved to CHANGELOG.md > Rule history.
MOVED = [
    ('references/phases-and-qa.md', 'The fix loop, step 4', '0.18.0:'),
    ('references/phases-and-qa.md', 'Pass 1, then only what needs it (at most 3)', '(0.18.0, the lead, 12 Dec 2026: a real task ran about nine QA passes in three chats, because each pass searched wider; then "maybe 3 passes for those ... need ng client fix ... token din usage less" and "1 pass diba? if kailangan then 2 and if reallyneede 3 dun palang diba?")'),
    ('references/phases-and-qa.md', 'QA in the background', '(0.18.0)'),
    ('references/phases-and-qa.md', 'QA sized to the task', "(0.18.0, the lead, 11 Dec 2026: a real task's QA took 20 minutes on one page built on an existing template)"),
    ('references/phases-and-qa.md', 'The read-only QA check > Proves, not repeats', "(0.18.0, the lead, 11 Dec 2026: a real task's reader re-ran all 19 checks the build had already proved)"),
    ('references/phases-and-qa.md', "The read-only QA check > Pass 2 checks only pass 1's findings", '(0.18.0)'),
    ('references/phases-and-qa.md', 'The read-only QA check > Decisions for the lead, not findings', '(0.18.0, the lead, 11 and 12 Dec 2026: on a real task 3 of 4 findings were decisions already logged; another counted wording as findings)'),
    ('references/phases-and-qa.md', 'The read-only QA check > Not checked', '(0.18.0)'),
    ('references/phases-and-qa.md', 'The stop report > Where it goes', '(0.14.0, matching zoho-command-center 3.0.0)'),
    ('references/phases-and-qa.md', 'The stop report > Decisions after a QA pass', '(0.18.0)'),
    ('references/phases-and-qa.md', 'Context and new chats', "(0.14.0, matching zoho-command-center 3.0.0's task tab; was 50% and 75%)"),
    ('references/phases-and-qa.md', 'The progress page', '0.9.5 added'),
    ('references/phase-steps.md', 'The phase steps in full (intro)', 'moved unchanged in 0.10.0'),
    ('references/phase-steps.md', 'P5 Fix and QA loop', '0.18.0:'),
    ('references/gotchas.md', 'Leads sender on wpcf7_mail_failed', 'since 0.9.4'),
]
# Items 21 (stay inside the task) and 22 (right the first time).
ITEMS = [
    ('references/phases-and-qa.md', 'only what was seen while doing the task, never searched for'),
    ('references/phases-and-qa.md', 'reports nothing outside its locked scope except at most 3 one-line items it happened to see'),
    ('references/phases-and-qa.md', 'nothing outside it except at most 3 one-line items you happened to see'),
    ('references/phases-and-qa.md', '"Seen after pass 1" list for the lead, one line each (at most 3)'),
    ('references/phase-steps.md', 'one line from what the task already knows, never a review of the five areas'),
    ('references/phase-steps.md', 'Form attribution is built in by default'),
    ('assets/plan/PLAN.template.md', 'one line from what the task already knows, never a review of the five areas'),
    ('assets/plan/PLAN.template.md', 'Form attribution is built in by the kit on every lead form'),
    ('references/phase-steps.md', 'run after each section or page, not first at the phase end; a failing line is fixed on the spot'),
    ('references/phase-steps.md', 'Every deliberate difference from the source is written as a decision when it is made'),
    ('references/launch.md', 'scripts/doc_check.py'),
    ('references/launch.md', "A site conversion keeps this kit's parity checks"),
]
DATED = re.compile(r'learned \d|\b\d{1,2} (Nov|Dec) 2026|2026-1\d-\d\d(?!T)', re.I)  # an ISO time is sample data


def flat(text):
    return ' '.join(text.split())


def lean_files():
    refs = sorted(x for x in os.listdir(os.path.join(BASE, 'references')) if x.endswith('.md'))
    return ['SKILL.md'] + ['references/' + x for x in refs]


def read(rel, base=None):
    with open(os.path.join(base or BASE, *rel.split('/')), encoding='utf-8') as fh:
        return fh.read()


def history():
    text = read('CHANGELOG.md', ROOT)
    head = f'## Rule history (moved from the skill text in {VERSION})'
    return flat(text.split(head, 1)[1]) if head in text else ''


class LeanRelease(unittest.TestCase):
    def test_every_edited_rule_keeps_its_words(self):
        for f, phrase in KEEP:
            self.assertIn(phrase, flat(read(f)), f'{f}: {phrase}')

    def test_no_dated_tag_left(self):
        for f in lean_files():
            for n, line in enumerate(read(f).splitlines(), 1):
                self.assertIsNone(DATED.search(line), f'{f}:{n}: {line}')

    def test_every_moved_tag_is_in_rule_history(self):
        hist = history()
        self.assertTrue(hist, 'no Rule history section in CHANGELOG.md')
        self.assertGreater(len(MOVED), 0)
        for f, rule, tag in MOVED:
            self.assertIn(flat(f'- {f} > {rule}: {tag}'), hist)
            if len(tag) > 20:
                self.assertNotIn(tag, flat(read(f)), f'{f} still has: {tag}')

    def test_items_21_and_22(self):
        for f, phrase in ITEMS:
            self.assertIn(phrase, flat(read(f)), f'{f}: {phrase}')

    def test_version_and_cap(self):
        top = read('CHANGELOG.md', ROOT).split('## [Unreleased]', 1)[1]
        self.assertTrue(top.lstrip().startswith(f'## [{VERSION}] - '), 'the newest CHANGELOG entry')
        self.assertLessEqual(len(read('SKILL.md').encode('utf-8')), SKILL_CAP)


if __name__ == '__main__':
    unittest.main()
