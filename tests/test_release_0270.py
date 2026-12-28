"""0.27.0 (SKILLS-RELEASE-59, item 59): one upload table by size, in launch.md only."""
import unittest
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / 'references'


class UploadBySize(unittest.TestCase):
    def test_the_table_stands_in_the_move(self):
        text = (REF / 'launch.md').read_text(encoding='utf-8')
        move = text.split('\n## The move\n')[1].split('\n## ')[0]
        for words in ('chosen in the plan', '| Under 10 MB |', '| 10 to 150 MB |', '| Bigger | SFTP or SSH',
                      'server to server', 'free disk space', 'compare the sizes'):
            self.assertIn(words, move)

    def test_nowhere_else(self):
        for p in REF.rglob('*.md'):
            if p.name != 'launch.md':
                text = p.read_text(encoding='utf-8')
                self.assertNotIn('Browser upload tools cap', text, p.name)
                self.assertNotIn('| Under 10 MB |', text, p.name)


if __name__ == '__main__':
    unittest.main()
