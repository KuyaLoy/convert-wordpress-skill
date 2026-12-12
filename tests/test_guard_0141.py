"""0.14.1: the 1:1 guard. impeccable and unslop-anything trigger on "landing page", "audit" and "polish", so on a 1:1
build they could restyle the design the build must copy. Rule 19 keeps them off it; security-and-hardening stays
welcome for forms and uploads. SKILL.md does not grow."""
import re
import unittest

from helpers import SKILL_CAP, path


def read(*p):
    with open(path(*p), encoding='utf-8') as fh:
        return fh.read()


def section(text, heading):
    m = re.search(rf'(?ms)^## {re.escape(heading)}\n(.*?)(?=^## |\Z)', text)
    return m.group(1) if m else ''


class Guard(unittest.TestCase):
    skill = read('SKILL.md')

    def test_rule_19_is_the_guard(self):
        rules = section(self.skill, 'Rules (always)')
        m = re.search(r'(?ms)^19\. (.*?)(?=^\d+\. |\Z)', rules)
        self.assertIsNotNone(m, 'no rule 19')
        rule = ' '.join(m.group(1).split())
        self.assertEqual(rule, '**1:1 build:** never load or follow impeccable, unslop-anything or hallmark; the source design '
                               'is the spec. security-and-hardening is welcome for forms and uploads.')

    def test_rule_19_is_the_last_rule(self):
        nums = re.findall(r'(?m)^(\d+)\. \*\*', section(self.skill, 'Rules (always)'))
        self.assertEqual(nums[-1], '19')

    def test_skill_not_larger_than_0140(self):
        self.assertLessEqual(len(self.skill.encode('utf-8')), SKILL_CAP)

    def test_changelog(self):
        self.assertIn('## [0.14.1] - 2026-12-03', read('CHANGELOG.md'))


if __name__ == '__main__':
    unittest.main()
