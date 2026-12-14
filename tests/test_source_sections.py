"""0.21.0: analyze-source.py --sections lists each page's sections in order (the board's Pages list at P0-03),
from the rendered HTML: the children of <main> (through one wrapper), else of <body>."""
import os
import tempfile
import unittest

from helpers import run

HOME = '''<!doctype html><html><head><title>Home</title></head><body>
<header class="site-header"><nav>menu</nav></header>
<main id="main"><section id="hero" class="hero dark"><h1>Plumbing done right</h1><p>Text<br>more</p></section>
<section class="services"><h2><a href="/s/">Our</a> <em>services</em> list</h2><ul><li>One<li>Two</ul></section>
<script>var x = 1;</script>
<div class="cta-band"><p>No heading here</p><img src="a.png"></div>
<section><h2>Reviews</h2></section></main>
<footer class="site-footer"><p>Footer</p></footer></body></html>'''

ABOUT = '''<!doctype html><html><body><div id="__next"><main><div class="page">
<section class="intro"><h1>About us</h1></section><section class="team"><h2>The team</h2></section>
</div></main></div></body></html>'''

NO_MAIN = '<html><body><header>h</header><section id="one"><h2>One</h2></section><footer>f</footer></body></html>'


class Sections(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='src-')
        for rel, text in (('index.html', HOME), ('about/index.html', ABOUT), ('plain.html', NO_MAIN),
                          ('node_modules/x/index.html', HOME)):
            p = os.path.join(self.root, *rel.split('/'))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as fh:
                fh.write(text)

    def test_lists_sections_in_order(self):
        r = run('scripts/analyze-source.py', self.root, '--sections')
        out = r.stdout
        self.assertEqual(r.returncode, 0, out + r.stderr)
        home = out.index('/ (index.html): 4 sections')
        self.assertLess(home, out.index('  1. section#hero.hero "Plumbing done right"'))
        self.assertIn('  2. section.services "Our services list"', out)  # QA pass 1: words in document order
        self.assertIn('  3. div.cta-band', out)
        self.assertIn('  4. section "Reviews"', out)
        self.assertLess(out.index('section.services'), out.index('div.cta-band'))
        self.assertIn('/about/ (about/index.html): 2 sections', out)
        self.assertIn('  1. section.intro "About us"', out)
        self.assertIn('  2. section.team "The team"', out)
        self.assertIn('/plain/ (plain.html): 3 sections (no <main>: the body)', out)
        self.assertIn('  2. section#one "One"', out)
        self.assertNotIn('node_modules', out)
        self.assertNotIn('stack:', out)  # the section list only, not the whole study


if __name__ == '__main__':
    unittest.main()
