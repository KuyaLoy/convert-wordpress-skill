"""0.14.2: hallmark under the 1:1 guard. hallmark designs new pages ("build or design something new"), so on a 1:1
build it could restyle the design the build must copy, like impeccable and unslop-anything. SKILL.md does not grow."""
import re
import unittest

from helpers import SKILL_CAP, path


def read(*p):
    with open(path(*p), encoding='utf-8') as fh:
        return fh.read()


class HallmarkGuard(unittest.TestCase):
    skill = read('SKILL.md')

    def test_rule_19_names_hallmark(self):
        flat = ' '.join(self.skill.split())
        self.assertIn('19. **1:1 build:** never load or follow impeccable, unslop-anything or hallmark; the source '
                      'design is the spec.', flat)

    def test_skill_not_larger_than_0141(self):
        self.assertLessEqual(len(self.skill.encode('utf-8')), SKILL_CAP)

    def test_changelog(self):
        self.assertIn('## [0.14.2] - 2026-12-03', read('CHANGELOG.md'))


if __name__ == '__main__':
    unittest.main()
