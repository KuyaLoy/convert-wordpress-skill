#!/usr/bin/env python3
"""Where the developer's profile lives: one resolver for every script that takes --profile.

    python3 kitprofile.py            prints where the profile is found (the path only, never a value)
    python3 kitprofile.py --login-slug [--profile <path>]
                                     the profile's login_slug, only for a command substitution (launch.md >
                                     Go-live finish); a bad or missing slug: FAIL on stderr, exit 1

The profile is found, in this order:
  1. the --profile path, when that file exists;
  2. the file named by the environment variable KITWP_PROFILE;
  3. ~/.config/convert-to-wordpress/profile.local.json (Windows: %USERPROFILE%\\.config\\convert-to-wordpress\\),
     outside every skill folder, so no agent that loads the skill reads the developer's keys;
  4. the old place next to SKILL.md (<kit>/profile.local.json): still read, with one line on stderr saying where it
     goes now.
A --profile that names the old place after the file moved falls back to 2 and 3, so plans written before the move
keep working. The profile.local.assets folder (badges, plugin zips named by relative paths) sits next to the profile
the same way: a relative path is looked up next to the profile, then in the new folder, then next to SKILL.md.
"""
import json
import os
import re
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

NAME = 'profile.local.json'
ASSETS = 'profile.local.assets'
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # scripts/.. (in a project: _plan/tools/..)
MOVED = 'profile.local.json moved: put it in ~/.config/convert-to-wordpress/ (outside the skill folder)'
_said = []


def config_dir(home=None):
    """The profile's folder: ~/.config/convert-to-wordpress (home: a test's fake home)."""
    return os.path.join(home or os.path.expanduser('~'), '.config', 'convert-to-wordpress')


def in_skill_folder(p):
    return os.path.basename(p) == NAME and os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(p)), 'SKILL.md'))


def _moved(p):
    if in_skill_folder(p) and not _said:
        _said.append(p)
        print(MOVED, file=sys.stderr)
    return p


def find(given=None, home=None):
    """The profile's path, or None when there is none. A given path that is not there and nothing else found:
    the given path comes back, so the script's own "cannot read" message names what was asked for."""
    given = os.path.expanduser(given) if given else given  # "~/.config/..." from a shell that leaves ~ as it is
    if given and os.path.isfile(given):
        return _moved(given)
    env = os.path.expanduser(os.environ.get('KITWP_PROFILE', '').strip())
    if env and os.path.isfile(env):
        return env
    new = os.path.join(config_dir(home), NAME)
    if os.path.isfile(new):
        return new
    old = os.path.join(KIT, NAME)
    if os.path.isfile(old):
        return _moved(old)
    return given or None


def where(home=None):
    """('given'|'env'|'new'|'old'|'none', path) without a --profile: what doctor.py reports."""
    env = os.path.expanduser(os.environ.get('KITWP_PROFILE', '').strip())  # as find() reads it
    if env and os.path.isfile(env):
        return 'env', env
    new = os.path.join(config_dir(home), NAME)
    if os.path.isfile(new):
        return 'new', new
    old = os.path.join(KIT, NAME)
    if os.path.isfile(old):
        return 'old', old
    return 'none', new


def asset(rel, profile=None, home=None):
    """A path the profile names (a badge, a plugin zip): absolute as it is; relative next to the profile, then in
    ~/.config/convert-to-wordpress, then next to SKILL.md; the first that exists (else the one next to the profile)."""
    if not rel or os.path.isabs(rel):
        return rel
    bases = [os.path.dirname(os.path.abspath(profile))] if profile else []
    bases += [config_dir(home), KIT]
    for b in bases:
        p = os.path.join(b, rel)
        if os.path.exists(p):
            return p
    return os.path.join(bases[0], rel)


# The hidden login's address (WPS Hide Login on live, launch.md > Go-live finish): one team slug in the profile,
# never in the skill, a .md file, a log or a report. A word bots try, or the example's placeholder, is refused.
BOT_WORDS = ('login', 'admin', 'dashboard', 'wp', 'backend', 'signin', 'sign-in', 'logon', 'panel', 'cpanel')
LOGIN_SLUG_RE = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')


def login_slug_problem(slug):
    """None when slug is a usable login address, else why not (the slug itself is never in the message)."""
    slug = str(slug or '').strip()
    if not slug:
        return 'empty'
    if not LOGIN_SLUG_RE.match(slug):
        return 'not a plain slug (lower-case letters, digits and single hyphens only)'
    words = slug.split('-')
    if any(w in BOT_WORDS for w in words) or slug.replace('-', '') in BOT_WORDS:
        return 'a word bots try (' + ', '.join(BOT_WORDS[:6]) + '...)'
    if slug.startswith('your-') or 'example' in words:
        return "the example's placeholder: set your team's own slug"
    return None


def login_slug(profile=None):
    """(slug, problem) from the profile's "login_slug"; ('', why) when there is none."""
    p = find(profile)
    try:
        with open(p, encoding='utf-8') as fh:
            slug = str(json.load(fh).get('login_slug') or '').strip()
    except (OSError, ValueError, TypeError, AttributeError):
        return '', 'no profile'
    if not slug:
        return '', 'no login_slug in the profile'
    return slug, login_slug_problem(slug)


if __name__ == '__main__':
    if '--login-slug' in sys.argv:
        # For a command substitution only (wp option update whl_page "$(...)"): the slug on stdout, nothing else.
        _i = sys.argv.index('--profile') + 1 if '--profile' in sys.argv else 0
        _slug, _problem = login_slug(sys.argv[_i] if 0 < _i < len(sys.argv) else None)
        if _problem or not _slug:
            print(f'FAIL kitprofile: login_slug {_problem or "missing"}', file=sys.stderr)
            sys.exit(1)
        sys.stdout.write(_slug)
        sys.exit(0)
    kind, p = where()
    print({'env': f'OK profile: {p} (KITWP_PROFILE)', 'new': f'OK profile: {p}',
           'old': f'WARN profile: {p} works; {MOVED}',
           'none': f'WARN profile: none yet: copy profile.example.json to {p} and fill it in'}[kind])
    sys.exit(0 if kind in ('env', 'new') else 1)
