"""0.10.0: a slimmer SKILL.md. The phase steps moved unchanged to references/phase-steps.md; SKILL.md keeps the
rules, the phase list and what each phase must prove. Nothing is lost: every heading and every line of the 0.9.16
SKILL.md is still in SKILL.md or a reference."""
import os
import re
import shutil
import subprocess
import unittest

from helpers import KIT, path

# Lines later releases changed on purpose: the old wording -> (its new wording, or None when rewritten, and why).
CHANGED = {
    'from 50% finish the section or page, checkpoint (board, handoff files) and continue in a new chat; cap 75%.':
        ('60% a heads-up line; 80% checkpoint at a safe point and give the continue line (phases-and-qa.md > Context',
         '0.14.0: context 60% and 80%, as the Lean Command Center task tab'),
    'No context meter (Antigravity, T3 Code): checkpoint at every page and phase end (`references/agents.md` >':
        ('and new chats). No meter (Antigravity, T3 Code): checkpoint at every page and phase end (agents.md > Per tool).',
         '0.14.0: the line above'),
    'Per tool).': (None, '0.14.0: joined to the line above'),
    '`Next: <step> — waiting on <who>`. Send it to whoever started the work: a parent session (for example a Command':
        ('`Next: <step> — waiting on <who>`. To the developer, recommended step first ("Proceed: <step>"); Lean Command',
         '0.14.0: stops go to the developer and the board in a Lean Command Center project'),
    'Center) as well as your own chat; with no parent, the developer, with the recommended step first ("Proceed:':
        ('Center: also its board.md row and notes.md, no parent message; Classic or a parent session: also upward',
         '0.14.0: the line above'),
    '<step>"). Every role and subagent reports upward this way; nobody waits unreported.':
        ('(phases-and-qa.md > The stop report). Subagents report upward; nobody waits unreported.',
         '0.14.0: the line above'),
    '**Open first:** an existing project: `ai-handoff-summary.md`, then gate.py (Start: intake, step 1). A new one: Start:':
        (None, '0.10.0: Start: intake is now a short list with a pointer'),
    'leads portal; a skill update during a task applies at the next site or phase boundary, never inside a QA run.':
        ('leads portal (only when the profile names one); a skill update during a task applies at the next site or '
         'phase boundary, never inside a QA run.', '0.10.2: the leads portal is optional'),
    'built; every form and where its leads go (CF7 for each, the leads portal or "none: <reason>"), missing content as':
        ('built; every form and where its leads go (CF7 for each; the leads portal only when the profile names one), '
         'missing content as', '0.10.2: the leads portal is optional'),
    "Every lead also goes to the profile's leads portal (`leads_portal`), server to server, whether the email went out":
        ('Only when the profile names a leads portal (`leads_portal.constant_prefix`; optional, none by default) does '
         'every lead', '0.10.2: the leads portal is optional'),
    'or failed: mandatory on live for a site with a lead form (no portal in the profile is a go-live blocker; a site':
        (None, '0.10.2: no portal is no longer a blocker (the paragraph above, rewritten)'),
    'without forms says so in site.json). Its address and password always live in Theme Settings > Leads portal':
        (None, '0.10.2: the paragraph above, rewritten'),
    'Every lead form also says where the lead came from (form attribution, built in: UTM tags, ad click ids, landing':
        ('Every lead form also says where the lead came from and what the visitor did (form attribution, built in: '
         'the', '0.16.0: the intent line and two sections in the lead email'),
    'page, referrer, first visit), in the lead email, CFDB7, the portal and `generate_lead`.':
        ("company standard's intent line and two sections in the lead email; the eleven fields, Lead Source to "
         'First Touch', '0.16.0: the intent line and two sections in the lead email'),
    'Every script, with what it does: `references/scripts.md`. Run them with the `python3` (or `node`)':
        ('Every script and how to run it: `references/scripts.md`.', '0.13.0: how to run them is in scripts.md'),
    'command doctor.py printed, from any shell.':
        (None, '0.13.0: the line above; scripts.md says which python3 command and that any shell works'),
    '<what>, started HH:MM; I continue by myself when it finishes.` (the time from the clock); a real stop never says':
        ('<what>, started HH:MM; I continue by myself when it finishes.` (clock time); a real stop never says',
         '0.14.2: shorter, so SKILL.md does not grow with hallmark in rule 19'),
    'scripts copy markup and print summaries (detail stays in files); screenshots only as cropped failures. Context:':
        ("scripts copy markup and print summaries; screenshots: cropped failures, QA's one per page and width. Context:",
         '0.15.0: QA takes one scaled screenshot per page and width (phases-and-qa.md > Responsive QA)'),
    'report PDF, the client pack, the task comment and the stakeholder message handed to the developer.':
        ('report PDF, client pack, task comment and stakeholder message handed to the developer.',
         '0.15.0: shorter, so SKILL.md does not grow with the QA scope and widths pointer'),
    '`python3 tests/parity/check-section.py <route> --section <selector>` (pixel and text at the quick widths, DOM, php':
        ('`python3 tests/parity/check-section.py <route> --section <selector>` (pixel and text at the three widths, DOM, php',
         '0.15.0: three widths (1440, 768, 390), no breakpoint sweep'),
    'One **full** QA run on the whole site (every route, every CSS breakpoint and 1 px past it, the design checks, old':
        ('One **full** QA run on the QA scope (every route of the build, 1440, 768 and 390, the design checks, old',
         '0.15.0: the QA scope and three widths, no breakpoint sweep'),
    '360, 768 and 1440 (references/phases-and-qa.md > The fix loop, Clones). Then launch prep: the clean-up (unused kit':
        ('390, 768 and 1440 (references/phases-and-qa.md > The fix loop, Clones). Then launch prep: the clean-up (unused kit',
         '0.15.0: the phone width is 390'),
    '(the page from `long-content.php make <route>` with every field long: no overflow, no clipped text from 320 to':
        ('(the page from `long-content.php make <route>` with every field long: no overflow, no clipped text at 390, 768',
         '0.15.0: long content at the three widths, like longWidths in design-check.config.json'),
    'description: Converts any existing website (plain HTML, Next.js, React, Astro, Vue and other stacks) into a 1:1 WordPress site with the same design, URLs, SEO and tracking, every page editable in ACF PRO and every form in Contact Form 7. Phase by phase (plan, setup in one go, pages section by section, forms and email, SEO/security/speed), QA after each phase, one fix loop until QA finds 0, then go-live, live QA and the report. Use whenever a site built outside WordPress has to be rebuilt in WordPress, for requests like "convert this site to WordPress", "move or migrate my website to WordPress", "rebuild it in WordPress", "HTML (or Next.js, React, Astro, Vue) to WordPress", "make the site editable in WordPress" or "WordPress conversion".':
        ('description: Converts any existing website (plain HTML, Next.js, React, Astro, Vue and other stacks) into a 1:1 WordPress site with the same design, URLs, SEO and tracking, every page editable in ACF PRO and every form in Contact Form 7. Phase by phase (plan, setup in one go, pages section by section, forms and email, SEO/security/speed), QA after each phase, one fix loop until QA finds 0 (1 to 3 passes), then go-live, live QA and the report. Use whenever a site built outside WordPress has to be rebuilt in WordPress, for requests like "convert this site to WordPress", "move or migrate my website to WordPress", "rebuild it in WordPress", "HTML (or Next.js, React, Astro, Vue) to WordPress", "make the site editable in WordPress" or "WordPress conversion".',
         '0.18.0: 1 to 3 QA passes (phases-and-qa.md > The fix loop)'),
    "| P5 Fix and QA loop | One full QA run; fix passes, each re-checking what changed, until a re-check finds 0; launch prep | The developer's **Go-live** |":
        ("| P5 Fix and QA loop | One full QA run; fix passes, each re-checking what changed, until a re-check finds 0, 1 to 3 passes; launch prep | The developer's **Go-live** |",
         '0.18.0: 1 to 3 QA passes'),
    '`changed-routes.py diff` names; repeat until a re-check finds 0 and no finding is `open`. A new full run only when a':
        ('`changed-routes.py diff` names; repeat until a re-check finds 0 and no finding is `open`: pass 1, a pass 2 only for',
         '0.18.0: 1 to 3 QA passes (phase-steps.md > P5)'),
    'render.py writes the rows, ArtifactData sends them, the open page updates itself); elsewhere the static page is a':
        ('the open page updates itself); elsewhere the static page is a',
         '0.18.0: shorter, so SKILL.md does not grow with the two-pass rule; phases-and-qa.md > The progress page has the rows'),
    '1920). States and motion at the end of each page; all three in each QA run from P2 on. The pass marks are in':
        ('and 1440). States and motion at the end of each page; all three in each QA run from P2 on. The pass marks are in',
         '0.15.0: the second half of the long-content line above'),
    # 0.19.0, the lean release: a rule said twice in SKILL.md is said once (the full text stays where it is named).
    'intake below. Each phase: `references/phases-and-qa.md` at its start. Not in Claude Code (Codex, Antigravity, T3':
        ('intake below. Not in Claude Code (Codex, Antigravity, T3', '0.19.0: said once, in the Read table'),
    '| `references/agents.md` | Each agent; beginner mode; fewer tokens; which model for which step; > Per tool when not in Claude Code |':
        ('| `references/agents.md` | Each agent; beginner mode; fewer tokens; which model for which step |',
         '0.19.0: said once, in Open first'),
    'Run gate.py at the start of every session. Write `ok <date>` in "Developer gates" only after the developer says it in':
        ('Write `ok <date>` in "Developer gates" only after the developer says it in',
         '0.19.0: said once, in Open first and Start: intake'),
    # 0.19.0: Recommended additions are one line from what the task already knows, never a five-area review.
    "- **Recommended additions, raised at the plan** (PLAN.md's list, and first in the Plan OK message): form":
        ("- **Recommended additions, raised at the plan** (PLAN.md's list, and first in the Plan OK message): one line",
         '0.19.0: one line from what the task already knows'),
    'attribution, SEO, site speed, testing, tracking; for each, what the site lacks and what we recommend, one line with':
        (None, '0.19.0: the line above (never a review of the five areas)'),
    'its size ("nothing to add" is a valid line). Form attribution is built in by default; the rest are':
        (None, '0.19.0: the line above; form attribution is still built in by default'),
}


def read(p):
    with open(p, encoding='utf-8') as fh:
        return fh.read()


def section(text, heading):
    m = re.search(rf'(?ms)^## {re.escape(heading)}\n(.*?)(?=^## |\Z)', text)
    return m.group(1) if m else None


def old_skill():
    if not shutil.which('git'):
        return None
    r = subprocess.run(['git', 'show', 'v0.9.16:SKILL.md'], cwd=KIT, capture_output=True, text=True, encoding='utf-8')
    return r.stdout if r.returncode == 0 else None


class Slim(unittest.TestCase):
    skill = read(path('SKILL.md'))
    steps = read(path('references', 'phase-steps.md'))

    def test_size(self):
        self.assertLessEqual(len(self.skill), 20000, 'SKILL.md over about 5,000 tokens (4 characters a token)')
        self.assertLess(len(self.skill.splitlines()), 500)

    @unittest.skipIf(old_skill() is None, 'no git or no v0.9.16 tag here')
    def test_nothing_lost(self):
        have = {line.strip() for f in [path('SKILL.md')] + [path('references', x) for x in os.listdir(path('references'))
                                                             if x.endswith('.md')]
                for line in read(f).splitlines()}
        old = old_skill()
        for line in old.splitlines():
            t = line.strip()
            if t in CHANGED:
                new = CHANGED[t][0]
                self.assertTrue(new is None or new in have, f'changed line missing: {new}')
            elif t:
                self.assertIn(t, have, f'lost from 0.9.16 SKILL.md: {t}')
        for h in re.findall(r'(?m)^##? .+$', old):
            self.assertTrue(h in self.skill or h in self.steps, f'heading lost: {h}')

    def test_rules_and_phase_list_stay(self):
        rules = section(self.skill, 'Rules (always)')
        nums = re.findall(r'(?m)^(\d+)\. \*\*', rules)
        self.assertEqual(nums, [str(n) for n in range(1, len(nums) + 1)])
        self.assertGreaterEqual(len(nums), 17)  # 0.10.1 added 17, leads stored by CFDB7 only
        phases = section(self.skill, 'The phases')
        for p in ('P0 Plan', 'P1 Setup', 'P2 Pages', 'P3 Forms and email', 'P4 SEO, security, speed',
                  'P5 Fix and QA loop', 'P6 Launch and live QA'):
            self.assertIn(f'| {p} |', phases)
        old = old_skill()
        if old:
            # The 0.9.16 hard rules word for word, apart from the listed changes; later releases add rules after them.
            was_rules = []
            for line in section(old, 'Rules (always)').rstrip('\n').split('\n'):
                t = line.strip()
                if t in CHANGED:
                    if CHANGED[t][0] is None:
                        continue
                    line = line.replace(t, CHANGED[t][0])
                was_rules.append(line)
            self.assertTrue(rules.startswith('\n'.join(was_rules) + '\n'))
            was = section(old, 'The phases')
            for a, (b, _) in CHANGED.items():
                if b:
                    was = was.replace(a, b)
            self.assertEqual(phases, was)  # word for word, apart from the listed changes

    def test_every_phase_proves_and_points(self):
        prove = section(self.skill, 'What each phase must prove')
        self.assertIn('`references/phase-steps.md` > the phase\'s heading', prove)
        names = re.findall(r'(?m)^- \*\*(.+?):\*\*', prove)
        self.assertEqual(names, ['P0 Plan (no code)', 'P1 Setup', 'P2 Pages', 'P3 Forms and email',
                                 'P4 SEO, security, speed', 'P5 Fix and QA loop', 'P6 Launch',
                                 'P6 Live QA and the report'])
        heads = re.findall(r'(?m)^## (.+)$', self.steps)
        for n in names:
            self.assertTrue(any(h.startswith(n) for h in heads), f'no section for {n} in phase-steps.md')
        self.assertIn('`references/phase-steps.md` > Start: intake', section(self.skill, 'Start: intake'))
        self.assertIn('Start: intake', heads)

    def test_phase_steps_contents_and_read_table(self):
        heads = re.findall(r'(?m)^## (.+)$', self.steps)
        listed = re.findall(r'(?m)^- (.+)$', section(self.steps, 'Contents'))
        self.assertEqual(listed, [h for h in heads if h != 'Contents'])
        self.assertIn('| `references/phase-steps.md` |', self.skill)


if __name__ == '__main__':
    unittest.main()
