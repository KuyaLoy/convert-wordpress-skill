"""0.15.0: responsive QA at three widths and a fixed QA scope. QA ran long because screenshots (image tokens) were
taken per section, per breakpoint and per pass, and because passes checked pages outside the task. Now: 1440, 768
and 390, one DOM script run and one scaled screenshot per page and width, no breakpoint sweep, no pixel-perfect pass
unless the brief says so; the QA scope is fixed before pass 1; the plan names its design skill (none, 1:1 guard)."""
import json
import unittest

from helpers import SKILL_CAP, path


def read(*p):
    with open(path(*p), encoding='utf-8') as fh:
        return fh.read()


def flat(text):
    return ' '.join(text.split())


class ResponsiveQA(unittest.TestCase):
    qa = flat(read('references', 'phases-and-qa.md'))

    def test_three_widths_no_sweep(self):
        self.assertIn('## Responsive QA: three widths', read('references', 'phases-and-qa.md'))
        self.assertIn('Three widths, no other breakpoint sweep: **1440** (desktop), **768** (tablet), **390** (phone).',
                      self.qa)
        self.assertIn('**One DOM script run**, output to `_plan/logs/responsive-<page>@<width>.txt`', self.qa)
        self.assertIn('**One screenshot per page per width**, scaled down', self.qa)
        self.assertIn('**Re-check passes** look again only at the pages that changed', self.qa)
        self.assertNotIn('the full set (every breakpoint', flat(read('references', 'build.md')))
        self.assertNotIn('every CSS breakpoint and 1 px past it, the design checks', flat(read('references',
                                                                                             'phase-steps.md')))

    def test_no_pixel_perfect_by_default(self):
        self.assertIn('**No pixel-perfect pass by default:** the breakpoint sweep', self.qa)
        self.assertIn('run only when the brief or the developer says pixel-perfect.', self.qa)

    def test_width_defaults(self):
        cfg = json.loads(read('scripts', 'parity', 'parity.config.json'))
        self.assertEqual(cfg['widths'], {'quick': [390, 768, 1440], 'full': [390, 768, 1440]})
        self.assertEqual(cfg['breakpointsFromCss'], '')
        self.assertEqual(json.loads(read('scripts', 'parity', 'design-check.config.json'))['longWidths'],
                         [390, 768, 1440])


class ScopeAndDesignSkill(unittest.TestCase):
    def test_scope_lock(self):
        qa = flat(read('references', 'phases-and-qa.md'))
        self.assertIn('## QA scope: fixed before pass 1', read('references', 'phases-and-qa.md'))
        self.assertIn('goes under "Findings (not touched)" in the stop report and the report: never into a fix pass, '
                      'never into an option that grows the task.', qa)
        self.assertIn('No "A or B" option that adds scope', qa)
        self.assertIn('A fix pass never adds pages to the scope.', qa)
        self.assertIn('QA scope:', read('assets', 'build-map', 'BUILD-MAP.template.md'))

    def test_design_skill_line(self):
        self.assertIn('- **Design skill:** none (1:1 guard: the design is the spec).',
                      read('assets', 'plan', 'PLAN.template.md'))

    def test_skill_md_points_and_stays_small(self):
        skill = read('SKILL.md')
        self.assertIn('QA: fixed scope, three widths (phases-and-qa.md > QA scope, Responsive QA).', flat(skill))
        self.assertLessEqual(len(skill.encode('utf-8')), SKILL_CAP)

    def test_changelog(self):
        self.assertIn('## [0.15.0] - 2026-12-11', read('CHANGELOG.md'))


if __name__ == '__main__':
    unittest.main()
