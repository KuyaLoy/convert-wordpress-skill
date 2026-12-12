"""0.18.0: faster QA without lowering quality (the lead, 11 and 12 Dec 2026). The read-only reader proves the
evidence it is given and re-runs only what can be wrong; QA is sized to the task; decisions logged before the pass
and judgment items are "Decisions for the lead", never findings; the build chat drafts while the reader runs; pass 1
is the only full sweep and pass 2 re-checks only its findings; pass 1, a pass 2 only for its fixes, a pass 3 only for client-facing errors, then the lead decides; the "Not checked"
line names its assumptions."""
import re
import unittest

from helpers import SKILL_CAP, path


def read(*p):
    with open(path(*p), encoding='utf-8') as fh:
        return fh.read()


def flat(text):
    return ' '.join(text.split())


def section(text, heading):
    m = re.search(rf'(?ms)^## {re.escape(heading)}\n(.*?)(?=^## |\Z)', text)
    return m.group(1) if m else ''


class FasterQA(unittest.TestCase):
    pq = read('references', 'phases-and-qa.md')

    def test_proves_not_repeats(self):
        s = flat(section(self.pq, 'The read-only QA check'))
        for p in ('**Proves, not repeats**', 'proves the evidence it is given is real',
                  'a check that cannot fail (a hard-coded pass, a compare that strips what it compares)',
                  're-runs only the risky items (forms, payments, tracking, SEO tags, the live status)',
                  'one or two strong lines of its own choosing as a sample',
                  'A sample that does not reproduce is a finding, and then it re-runs everything',
                  'Never a claim taken on trust'):
            self.assertIn(p, s)

    def test_sized_to_the_task(self):
        s = flat(section(self.pq, 'Responsive QA: three widths'))
        for p in ('**QA sized to the task**', 'The build\'s full run (P5) stays the one full sweep at 1440, 768 and 390',
                  'no layout, template, CSS, header or footer change): 1440 and 390 only, about 15 tool calls',
                  'A layout, template, CSS, header or footer change: 768 too'):
            self.assertIn(p, s)
        self.assertIn('QA size: <full run: 1440, 768 and 390 | a page or content on an existing template: 1440 and 390',
                      section(self.pq, 'The read-only QA check'))

    def test_decisions_for_the_lead(self):
        s = flat(section(self.pq, 'The read-only QA check'))
        for p in ('**Decisions for the lead, not findings**', 'logged before the QA pass started',
                  'breaks no rule, check or source line', 'never a finding, no fix loop',
                  'Still a finding: a decision that breaks a hard rule, security, a form or the page; one logged after '
                  'the pass started; source text not copied 1:1 with no logged decision'):
            self.assertIn(p, s)
        self.assertIn('"Decisions for the lead" and "Seen after pass 1" lines go under Decisions',
                      flat(section(self.pq, 'The stop report: never stop silently')))

    def test_two_passes_then_stop(self):
        loop = flat(section(self.pq, 'The fix loop: one full run, then re-check what changed'))
        for p in ('Repeat 2 and 3 until a re-check finds 0 and no finding is `open`: pass 1, a pass 2 only for its fixes, a pass 3 only for client-facing errors',
                  '**Pass 1, then only what needs it (at most 3)**', 'it always runs, and it is the only full sweep',
                  'Pass 1 finds 0: QA 0, no pass 2.', 'Pass 3 only when pass 2 still finds real errors',
                  'pass 2 is the re-check (step 3) of pass 1\'s findings and what their fixes touched, nothing else',
                  '"Seen after pass 1"', 'Pass 2 finds 0: QA 0.', 'pass 3 re-checks only those items', 'never a third pass for wording or judgment items', 'each with the fix you propose', 'Every pass after pass 1 reads only what it re-checks',
                  'no further reader', 'or accept them (each becomes `decided`'):
            self.assertIn(p, loop)
        self.assertIn('**QA in the background**', loop)
        self.assertIn('show nothing as done before the loop ends', loop)
        self.assertIn('repeat until it finds 0: pass 1, a pass 2 only for its fixes, a pass 3 only for client-facing errors', self.pq)
        self.assertIn('until a re-check finds 0, inside the scope: pass 1, a pass 2 only for its fixes, a pass 3 only for client-facing errors',
                      flat(section(self.pq, 'QA scope: fixed before pass 1')))
        self.assertIn('a pass 3 only for client-facing errors (pass 1 is the full run', flat(read('references', 'phase-steps.md')))
        skill = read('SKILL.md')
        self.assertIn('until a re-check finds 0, 1 to 3 passes; launch prep', skill)
        self.assertIn('one fix loop until QA finds 0 (1 to 3 passes)', skill)
        self.assertIn('until QA finds 0: pass 1, a pass 2 only for its fixes, a pass 3 only for client-facing errors', flat(read('README.md')))
        self.assertLessEqual(len(skill.encode('utf-8')), SKILL_CAP)

    def test_pass_2_and_not_checked(self):
        s = flat(section(self.pq, 'The read-only QA check'))
        self.assertIn('**Pass 2 checks only pass 1\'s findings**', s)
        self.assertIn('never a finding or a new pass; something serious (a broken page, a security hole) is named first',
                      s)
        self.assertIn('names what was not run and any assumption the result rests on', s)
        self.assertIn('no list of the files read', s)
        self.assertIn('anything not verified and any assumption the result rests on', self.pq)

    def test_no_task_ids(self):
        text = flat(self.pq + read('CHANGELOG.md').split('## [0.17.0]')[0])
        self.assertIsNone(re.search(r'\b[A-Z]{2,5}-{1,2}T\d+\b', text))  # "a real task", never its ID


if __name__ == '__main__':
    unittest.main()
