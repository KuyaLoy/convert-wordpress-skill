"""Words a client does not know, for ACF field instructions: the one list build_field_groups.py (refuses the field)
and self-check.py (flags it in acf-json) both read. Say what the editor sees instead: "the last part of the page
address (team for /team/)", not "slug". Not run on its own.
"""
import re
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

# A real build's QA found these in field instructions. "key" also covers meta key, field key and developer key.
DEV_WORDS = ('slug', 'slugs', 'token', 'tokens', 'key', 'keys', 'array', 'arrays', 'repeater', 'repeaters',
             'post type', 'post types', 'taxonomy', 'taxonomies', 'hook', 'hooks', 'constant', 'constants',
             'php', 'json')
# The same words as one pattern (longest first, so "post types" wins over "post type").
DEV_WORDS_RE = re.compile(r'\b(' + '|'.join(re.escape(w) for w in sorted(DEV_WORDS, key=len, reverse=True)) + r')\b',
                          re.I)
