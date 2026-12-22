"""0.26.2 (SKILLS-FIX-57): the agency badge stands alone: no "Website by" text beside it anywhere in the kit."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CREDIT = re.compile(r'\b(website|site|powered|built) by\b(?! CF7)', re.I)


class BadgeAlone(unittest.TestCase):
    def test_no_credit_text_in_the_kit(self):
        hits = []
        for p in (ROOT / 'assets').rglob('*'):
            if p.suffix not in ('.php', '.html', '.css', '.js', '.json'):
                continue
            for n, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
                code = re.sub(r'//.*$', '', line)
                if not code.lstrip().startswith('*') and CREDIT.search(code):
                    hits.append('%s:%d' % (p.relative_to(ROOT), n))
        self.assertEqual(hits, [])

    def test_login_strip_is_centred_with_no_gap(self):
        css = (ROOT / 'assets/theme/assets/login.css').read_text(encoding='utf-8')
        rule = re.search(r'\.kitwp-login-footer \{(.*?)\}', css, re.S).group(1)
        self.assertIn('justify-content: center', rule)
        self.assertNotIn('gap', rule)

    def test_the_hard_rule_stands_in_build_md(self):
        flat = ' '.join((ROOT / 'references/build.md').read_text(encoding='utf-8').split())
        self.assertIn('**The badge stands alone (hard rule):** no "Website by", "Site by", "Powered by" or "Built by"', flat)
        self.assertIn('site footer, the login page or the emails', flat)
        self.assertNotIn('strip "Website by"', flat)


if __name__ == '__main__':
    unittest.main()
