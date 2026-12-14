"""0.21.0: one developer-word list for field instructions. build_field_groups.py (refuses a field) and self-check.py
(flags acf-json) read the same list from scripts/acf/dev_words.py, so a word one of them knows the other knows."""
import unittest

from helpers import load


class OneList(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = load('scripts/acf/build_field_groups.py', 'build_field_groups_words')
        cls.check = load('scripts/report/self-check.py', 'self_check_words')
        cls.words = load('scripts/acf/dev_words.py', 'dev_words_test')

    def build_flags(self, text):
        g = self.build.G('demo')
        groups = {'group_kitk_demo': self.build.field_group(
            'group_kitk_demo', 'Demo', [g.text('x', 'X', '', instructions=text)], [])}
        return bool(self.build.instruction_problems(groups))

    def test_both_read_the_shared_list(self):
        self.assertIs(self.build.DEV_WORDS, self.build.dev_words.DEV_WORDS)
        self.assertIs(self.check.DEV_WORDS, self.check.dev_words.DEV_WORDS_RE)
        self.assertEqual(self.build.dev_words.DEV_WORDS, self.words.DEV_WORDS)

    def test_every_word_flagged_by_both(self):
        for w in self.words.DEV_WORDS:
            text = f'Write the {w} here.'
            self.assertTrue(self.build_flags(text), f'build_field_groups.py misses "{w}"')
            self.assertTrue(self.check.dev_word(text), f'self-check.py misses "{w}"')

    def test_the_words_each_had_before_stay(self):
        # build_field_groups.py's old list and self-check.py's old pattern, merged.
        for w in ('slug', 'slugs', 'token', 'tokens', 'key', 'keys', 'array', 'arrays', 'repeater', 'repeaters',
                  'post type', 'post types', 'taxonomy', 'taxonomies', 'hook', 'hooks', 'constant', 'constants',
                  'meta key', 'field key', 'developer key', 'php', 'json'):
            text = f'The {w} of it.'
            self.assertTrue(self.build_flags(text), w)
            self.assertTrue(self.check.dev_word(text), w)

    def test_plain_words_pass_both(self):
        text = 'The big line at the top of the page, for example Our services.'
        self.assertFalse(self.build_flags(text))
        self.assertEqual(self.check.dev_word(text), '')


if __name__ == '__main__':
    unittest.main()
