"""0.14.0: context 60%/80% with the exact continue line; stop reports go to the developer and the board in a Lean
Command Center project, upward in Classic. SKILL.md does not grow."""
import re
import unittest

from helpers import SKILL_CAP, path


def read(*p):
    with open(path(*p), encoding='utf-8') as fh:
        return fh.read()


def section(text, heading):
    m = re.search(rf'(?ms)^## {re.escape(heading)}\n(.*?)(?=^## |\Z)', text)
    return re.sub(r'\s+', ' ', m.group(1)) if m else ''


class LeanCC(unittest.TestCase):
    skill = read('SKILL.md')
    pq = read('references', 'phases-and-qa.md')
    agents = read('references', 'agents.md')

    def test_skill_not_larger_than_0130(self):
        self.assertLessEqual(len(self.skill.encode('utf-8')), SKILL_CAP)

    def test_old_thresholds_gone(self):
        for text in (self.skill, self.pq, self.agents):
            self.assertNotIn('from 50%', text)
            self.assertNotIn('cap 75%', text)

    def test_rule_14(self):
        rules = re.sub(r'\s+', ' ', self.skill)
        for p in ('60% a heads-up line', '80% checkpoint at a safe point', 'continue line',
                  'phases-and-qa.md > Context and new chats', 'checkpoint at every page and phase end'):
            self.assertIn(p, rules)

    def test_context_section(self):
        s = section(self.pq, 'Context and new chats')
        for p in ('Under 60%', 'Context <n>%: I stop and save at 80%.', 'safe point', 'Never work on past 85%',
                  'from 70%', 'Continue task <ID>: read tasks/<ID>/checkpoint.md and notes.md, then carry on.',
                  'Continue the WordPress conversion: read ai-handoff-summary.md and run gate.py, then carry on.',
                  'No meter', 'Resume short'):
            self.assertIn(p, s)

    def test_stop_report_routing(self):
        s = section(self.pq, 'The stop report: never stop silently')
        for p in ('`Mode: Command Center`', '"## Stops"', '`board.md`', 'Never a message to a parent session',
                  '`Mode: Command Center (classic)`', 'upward', 'Proceed: <step>', '`Next:` line'):
            self.assertIn(p, s)
        rule = re.sub(r'\s+', ' ', self.skill[self.skill.index('15. **'):self.skill.index('16. **')])
        for p in ('Lean Command Center', 'board.md row', 'no parent message', 'Classic', 'upward',
                  'nobody waits unreported'):
            self.assertIn(p, rule)

    def test_agents(self):
        s = re.sub(r'\s+', ' ', self.agents)
        self.assertIn('at 60% one heads-up line; at 80% stop at the next safe point', s)
        self.assertIn('Lean Command Center: the developer and the board row', s)


if __name__ == '__main__':
    unittest.main()
