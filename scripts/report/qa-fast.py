#!/usr/bin/env python3
"""The fast path's integration gate (site.json "path": "fast"): one call runs the kit's own checks on the whole local
site, in place of a fresh reader after each phase. One reader at the end (P5) still reads it all.

    python3 qa-fast.py [<wp_root>] [--only <check>[,<check>...]] [--wp "<WP-CLI command>"] [--list] [--dry-run]

<wp_root> defaults to the current folder. It reads <wp_root>/_plan/site.json (local_host, theme, prefix, forms,
parity_masks) and the theme's tests/parity/ (parity.config.json, routes.json). The checks, with the phase each one
closes on the fast path (gate.py --fast):
  code           P1  vendor/bin/phpcs, phpcs --standard=WordPress-Docs and npm run lint in the theme folder (the
                     Docs run leaves out the starter's files still as new-site.py left them, _setup/starter-files.json)
  seeder         P1  the seeder's Run all through WP-CLI (--wp, default `wp` on the PATH, wp.bat on Windows) changes
                     nothing: the second run is a no-op
  parity         P2  parity.mjs: every route at 1440, 768 and 390, pixel and text (site.json parity_masks applied)
  page-states    P2  design-check.mjs --states: hover, focus and the configured clicks against the source
  placeholders   P2  text-check.py placeholders: none in the theme; the seed's count is the client's to-do list
  forms          P3  forms-check.py on every route with a lead form, found as forms-check.py finds it (CF7's
                     _wpcf7 field or wpcf7-form class, or site.json form_class; local only)
  seo            P4  seodiff.py: the head tags and JSON-LD of every route against the source
  private-files  P4  live-qa.py's private-files group on the local site: 403 (or 404), never 200
  self-check     P4  self-check.py with --url and --wp (the WP-CLI found above; none found: self-check's own)
A build with no source site (figma-to-wordpress) lists the checks that need one in site.json, each with its reason:
    "qa_fast_skip": {"parity": "Figma build: no source site; 1:1 proof is check.mjs --responsive"}
Output: one line per check, "PASS|FAIL <check>: <count or summary> [log: _plan/logs/qa-fast-<check>.log]" (the
full output is in that log) or "SKIP <check>: <reason>", then "OK|FAIL qa-fast: <n> of <m> checks pass" (plus
", <k> skipped by site.json qa_fast_skip"); a skip is not a failure. Into checks.md (zoho-command-center; a full run can take longer than its 600 s default):
    python3 checks.py run <task-dir> "qa-fast" --timeout 1800 -- python3 qa-fast.py <wp_root> [--only ...]
Outside a task the lines go into <wp_root>/_plan/checks.md (private, never in the web root).
--list prints the checks; --dry-run prints each check's commands and runs nothing. Exit 0 only when every check
passes, 1 when one fails, 2 wrong usage (no site.json, an unknown check, a bad qa_fast_skip).
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = [  # (name, phase it closes on the fast path, what it checks)
    ('code', 'P1', 'PHPCS, PHPCS WordPress-Docs and npm run lint in the theme'),
    ('seeder', 'P1', 'a seeder run changes nothing (the second run is a no-op)'),
    ('parity', 'P2', 'every route at 1440, 768 and 390: pixel and text (parity.mjs)'),
    ('page-states', 'P2', 'hover, focus and clicks against the source (design-check.mjs --states)'),
    ('placeholders', 'P2', 'no PLACEHOLDER in the theme; the seed count is the client to-do list'),
    ('forms', 'P3', 'forms-check.py on every page with a Contact Form 7 form'),
    ('seo', 'P4', 'head tags and JSON-LD of every route against the source (seodiff.py)'),
    ('private-files', 'P4', 'private files answer 403 (live-qa.py private group)'),
    ('self-check', 'P4', 'self-check.py --url --wp'),
]
WIDTHS = '390,768,1440'
QUIET = ('same', 'kept', 'skipped')  # seeder counts that mean nothing changed
SEED_STEPS = ('media', 'settings', 'forms', 'template_pages', 'flex_pages', 'menus', 'seo', 'redirects')
# The seeder's "Run all" through WP-CLI: the steps its run plan keeps (a seed file still the kit's example is left
# out, as the button does), each step's counts as one JSON line.
SEED_PHP = """<?php
$steps = STEPS;
if ( function_exists( 'PREFIX_seed_run_plan' ) ) {
\t$plan  = PREFIX_seed_run_plan( $steps, 'all' );
\t$steps = $plan['run'];
}
$out = array();
foreach ( $steps as $step ) {
\tif ( function_exists( 'PREFIX_seed_' . $step ) ) {
\t\t$out[ $step ] = call_user_func( 'PREFIX_seed_' . $step );
\t}
}
echo wp_json_encode( $out ), "\\n";
"""


def skips(site):
    """({check: reason} from site.json qa_fast_skip, error or ''). gate.py --fast reads it the same way."""
    raw = site.get('qa_fast_skip') or {}
    names = [n for n, _, _ in CHECKS]
    if not isinstance(raw, dict):
        return {}, 'site.json qa_fast_skip must map each check to its reason: {"parity": "<reason>"}'
    bad = [k for k in raw if k not in names]
    if bad:
        return {}, f'site.json qa_fast_skip names unknown check {", ".join(bad)} (the checks: {", ".join(names)})'
    empty = [k for k, v in raw.items() if not isinstance(v, str) or not v.strip()]
    if empty:
        return {}, f'site.json qa_fast_skip gives no reason for {", ".join(empty)}'
    return {k: v.strip() for k, v in raw.items()}, ''


def run(cmd, cwd):
    """(exit code, stdout + stderr) of one command; stdin closed. Tests replace this function."""
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace',
                           stdin=subprocess.DEVNULL, timeout=1800)
    except (OSError, subprocess.SubprocessError) as e:
        return 127, f'{cmd[0]}: {e}'
    return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()


def fetch(url):
    """The page's HTML, '' when it does not answer. Tests replace this function."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'qa-fast/1.0'}), timeout=60) as r:
            return r.read().decode('utf-8', 'replace')
    except (urllib.error.URLError, OSError, ValueError):
        return ''


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def tool(name):
    return shutil.which(name) or name


def wp_command(given):
    """WP-CLI as a command list: --wp as given, else `wp`; the first word found on the PATH (wp.bat on Laragon)."""
    nt = os.name == 'nt'
    parts = [p.strip('"') if nt else p for p in shlex.split(given or 'wp', posix=not nt)]
    return [tool(parts[0])] + parts[1:] if parts else [tool('wp')]


def wp_for_self_check(given, cmd):
    """The --wp value for self-check.py (it splits it with shlex): None when there is no WP-CLI to hand on."""
    if not given and not shutil.which('wp'):
        return None
    return ' '.join(shlex.quote(p.replace('\\', '/') if os.name == 'nt' else p) for p in cmd)


class Site:
    """The project's paths and hosts, and the command runner (records instead of running on --dry-run)."""

    def __init__(self, root, site, wp_cli, dry):
        self.root, self.site, self.dry, self.commands = root, site, dry, []
        self.wp_cli = wp_command(wp_cli)
        self.wp_cli_text = wp_for_self_check(wp_cli, self.wp_cli)
        self.theme = os.path.join(root, 'wp-content', 'themes', site.get('theme', ''))
        self.parity = os.path.join(self.theme, 'tests', 'parity')
        host = str(site.get('local_host', '')).rstrip('/')
        self.wp = host if host.startswith('http') else 'http://' + host

    def run(self, cmd, cwd):
        self.commands.append(' '.join(f'"{c}"' if re.search(r'\s', str(c)) else str(c) for c in cmd))
        return (0, '') if self.dry else run([str(c) for c in cmd], cwd)

    def routes(self):
        try:
            with open(os.path.join(self.parity, 'routes.json'), encoding='utf-8') as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return []

    def ref(self):
        """The reference host as check-section.py finds it (REF=..., parity.config.json, the first that answers)."""
        if self.dry:
            return '<ref>'
        return load(os.path.join(self.parity, 'check-section.py'), 'check_section').hosts()[1]


def count(pattern, out):
    m = re.search(pattern, out)
    return (int(m.group(1)), int(m.group(2))) if m else None


def starter_untouched(s):
    """The starter's PHP files still as new-site.py left them (_setup/starter-files.json, theme-relative paths with
    their SHA-256): not the kit's or the build's, so the WordPress-Docs run leaves them out."""
    try:
        with open(os.path.join(s.root, '_setup', 'starter-files.json'), encoding='utf-8') as fh:
            files = json.load(fh).get('files') or {}
    except (OSError, ValueError, AttributeError):
        return []
    out = []
    for rel, digest in sorted(files.items()):
        try:
            with open(os.path.join(s.theme, *rel.split('/')), 'rb') as fh:
                if hashlib.sha256(fh.read()).hexdigest() == digest:
                    out.append(rel)
        except OSError:
            pass
    return out


def check_code(s):
    exe = os.path.join(s.theme, 'vendor', 'bin', 'phpcs' + ('.bat' if os.name == 'nt' else ''))
    if not s.dry and not os.path.exists(exe):
        return False, 'phpcs not installed: run composer install in the theme folder', ''
    parts, ok, log = [], True, []
    starter = starter_untouched(s)
    name = os.path.basename(s.theme)
    ignore = ','.join(['*/vendor/*', '*/node_modules/*', '*/tests/*'] + [f'*/{name}/{rel}' for rel in starter])
    for label, cmd in (('phpcs', [exe, '-q', '--report=summary']),
                       ('docblocks', [exe, '-q', '--report=summary', '--standard=WordPress-Docs', '--extensions=php',
                                      '--ignore=' + ignore, '.'])):
        code, out = s.run(cmd, s.theme)
        log.append(f'## {label} (exit {code})\n{out}')
        m = re.search(r'A TOTAL OF (\d+) ERRORS? AND (\d+) WARNINGS?', out)
        errors = int(m.group(1)) if m else (0 if code == 0 else None)
        ok = ok and errors == 0
        parts.append(f'{label} {"?" if errors is None else errors} errors' + (f' {m.group(2)} warnings' if m else '')
                     + (f' ({len(starter)} starter files as they came left out)' if label == 'docblocks' and starter
                        else ''))
    code, out = s.run([tool('npm'), 'run', 'lint'], s.theme)
    log.append(f'## npm run lint (exit {code})\n{out}')
    ok = ok and code == 0
    parts.append('lint ' + ('ok' if code == 0 else f'exit {code}'))
    return ok, ', '.join(parts), '\n\n'.join(log)


def check_seeder(s):
    php = SEED_PHP.replace('PREFIX', s.site.get('prefix', 'kitwp')).replace(
        'STEPS', 'array( ' + ', '.join(f"'{x}'" for x in SEED_STEPS) + ' )')
    if s.dry:
        code, out = s.run(s.wp_cli + ['eval-file', '<every seeder step, counts as JSON>'], s.root)
    else:
        fd, path = tempfile.mkstemp(suffix='.php', prefix='qa-fast-seed-')
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(php)
        try:
            code, out = s.run(s.wp_cli + ['eval-file', path], s.root)
        finally:
            os.remove(path)
    try:
        steps = json.loads(out.strip().splitlines()[-1]) if out.strip() else {}
    except ValueError:
        steps = {}
    if code or not isinstance(steps, dict) or not steps:
        return False, f'no seeder result (exit {code}): the theme active, WP_ENVIRONMENT_TYPE local, WP-CLI (--wp)', out
    changes = [f'{step} {k} {n}' for step, counts in steps.items() if isinstance(counts, dict)
               for k, n in counts.items() if k not in QUIET and isinstance(n, (int, float)) and n]
    if changes:
        return False, f'{len(changes)} changes: {", ".join(changes)[:160]} (a second run must change nothing)', out
    return True, f'{len(steps)} steps, nothing changed', out


def node_tool(s, script, args, pattern, label):
    if not s.dry and not os.path.isdir(os.path.join(s.parity, 'node_modules')):
        return False, f'npm install in {os.path.relpath(s.parity, s.root)} first (Node.js and Playwright)', ''
    code, out = s.run([tool('node'), script] + args, s.parity)
    n = count(pattern, out)
    if not n:
        return False, f'no summary line (exit {code})', out
    return code == 0 and n[0] == n[1], f'{n[0]}/{n[1]} {label}', out


def check_parity(s):
    ok, summary, out = node_tool(s, 'parity.mjs', [f'--widths={WIDTHS}'], r'(\d+) of (\d+) pass',
                                 'pass at 1440, 768, 390 (pixel and text)')
    masks = len(s.site.get('parity_masks') or {})
    return ok, summary + (f', site.json masks on {masks} route keys' if masks else ''), out


def check_states(s):
    return node_tool(s, 'design-check.mjs', ['--states'], r'(\d+) of (\d+) pass', 'state rows pass')


def check_placeholders(s):
    script = os.path.join(HERE, 'text-check.py')
    found, log = {}, []
    for where, folder in (('theme', s.theme), ('seed', os.path.join(s.root, '_setup', 'seed'))):
        code, out = s.run([sys.executable, script, 'placeholders', folder], s.root)
        log.append(f'## {where} (exit {code})\n{out}')
        m = re.search(r'OK placeholders: (\d+)', out)
        found[where] = int(m.group(1)) if m else None
    ok = found['theme'] == 0 and found['seed'] is not None
    return ok, (f"{found['theme'] if found['theme'] is not None else '?'} in the theme, "
                f"{found['seed'] if found['seed'] is not None else '?'} in the seed (client to-dos)"), '\n\n'.join(log)


def form_page(html, fc, classes):
    """True when the page has a lead form the way forms-check.py finds one: CF7's wpcf7-form class or _wpcf7 field
    (the kit prints CF7's form bare, with the site's class), or the site's own form class."""
    parser = fc.Forms(classes)
    parser.feed(html)
    parser.close()
    return bool(parser.forms)


def check_forms(s):
    expected = len(s.site.get('forms') or [])
    pages = ['/<each-route-with-a-form>/']
    if not s.dry:
        fc = load(os.path.join(HERE, 'forms-check.py'), 'forms_check')
        classes = fc.site_form_classes(os.path.join(s.root, '_setup', 'mail'))
        pages = [r for r in s.routes() if form_page(fetch(s.wp + r), fc, classes)]
    if not pages:
        return expected == 0, ('no page with a Contact Form 7 form' +
                               (f' (site.json lists {expected} forms)' if expected else ', none listed')), ''
    passed, log = [], []
    for r in pages:
        code, out = s.run([sys.executable, os.path.join(HERE, 'forms-check.py'), s.wp + r, '--mail-dir',
                           os.path.join(s.root, '_setup', 'mail')], s.root)
        log.append(f'## {r} (exit {code})\n{out}')
        if code == 0:
            passed.append(r)
    failed = [r for r in pages if r not in passed]
    return not failed, f'{len(passed)}/{len(pages)} form pages pass' + (
        f' (failing: {", ".join(failed)})' if failed else ''), '\n\n'.join(log)


def check_seo(s):
    code, out = s.run([sys.executable, 'seodiff.py', s.ref(), s.wp], s.parity)
    n = count(r'(\d+) of (\d+) routes SAME', out)
    if not n:
        return False, f'no summary line (exit {code})', out
    return code == 0 and n[0] == n[1], f'{n[0]}/{n[1]} routes the same as the source', out


def check_private(s):
    groups = load(os.path.join(HERE, 'live-qa.py'), 'live_qa').GROUPS
    code, out = s.run([sys.executable, os.path.join(HERE, 'live-qa.py'), s.wp, '-', '--routes', '/', '--delay', '0',
                       '--skip', ','.join(g for g in groups if g != 'private')], s.root)
    line = next((ln for ln in out.splitlines() if 'Private files' in ln), '')
    return code == 0 and 'ALL PASS' in out, (line.split(':', 1)[1].strip() if ':' in line
                                             else f'no private-files line (exit {code})'), out


def check_self(s):
    code, out = s.run([sys.executable, os.path.join(HERE, 'self-check.py'), s.root, '--url', s.wp]
                      + (['--wp', s.wp_cli_text] if s.wp_cli_text else []), s.root)
    first = (out.splitlines() or [''])[0]
    return code == 0, (first.split('self-check:', 1)[1].strip() if 'self-check:' in first
                       else f'no summary line (exit {code})'), out


RUNNERS = {'code': check_code, 'seeder': check_seeder, 'parity': check_parity, 'page-states': check_states,
           'placeholders': check_placeholders, 'forms': check_forms, 'seo': check_seo,
           'private-files': check_private, 'self-check': check_self}


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('wp_root', nargs='?', default='.')
    ap.add_argument('--only', default='', help='checks to run, comma list (see --list)')
    ap.add_argument('--wp', default='', help='WP-CLI command for this site (default: wp on the PATH, wp.bat on '
                                             'Windows; run in <wp_root>)')
    ap.add_argument('--list', action='store_true', help='print the checks and the phase each one closes')
    ap.add_argument('--dry-run', action='store_true', help="print each check's commands, run nothing")
    a = ap.parse_args(argv)
    if a.list:
        for name, phase, what in CHECKS:
            print(f'{name:<14} {phase}  {what}')
        return 0
    names = [n for n, _, _ in CHECKS]
    only = [x.strip() for x in a.only.split(',') if x.strip()] or names
    unknown = [x for x in only if x not in names]
    if unknown:
        print(f'FAIL qa-fast: unknown check {", ".join(unknown)} (the checks: {", ".join(names)})')
        return 2
    root = os.path.abspath(a.wp_root)
    try:
        with open(os.path.join(root, '_plan', 'site.json'), encoding='utf-8') as fh:
            site = json.load(fh)
    except (OSError, ValueError) as e:
        print(f'FAIL qa-fast: no readable _plan/site.json in {root} ({e})')
        return 2
    skip, err = skips(site)
    if err:
        print(f'FAIL qa-fast: {err}')
        return 2
    s = Site(root, site, a.wp, a.dry_run)
    logs = os.path.join(root, '_plan', 'logs')
    failed, skipped = [], []
    for name in [n for n in names if n in only]:
        if name in skip:
            print(f'SKIP {name}: {skip[name]}')
            skipped.append(name)
            continue
        s.commands = []
        try:
            ok, summary, log = RUNNERS[name](s)
        except Exception as e:  # noqa: BLE001 - one broken check is a FAIL line, the rest still run
            ok, summary, log = False, f'could not run: {type(e).__name__}: {e}'[:200], ''
        if a.dry_run:
            print(f'DRY {name}: ' + (' ; '.join(s.commands) or 'reads the routes on the local site'))
            continue
        rel = f'_plan/logs/qa-fast-{name}.log'
        os.makedirs(logs, exist_ok=True)
        with open(os.path.join(root, *rel.split('/')), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(''.join(f'$ {c}\n' for c in s.commands) + '\n' + log + '\n')
        print(f'{"PASS" if ok else "FAIL"} {name}: {summary} [log: {rel}]')
        if not ok:
            failed.append(name)
    total = len([n for n in names if n in only]) - len(skipped)
    if a.dry_run:
        print(f'OK qa-fast: dry run, {total} checks, nothing run')
        return 0
    note = f', {len(skipped)} skipped by site.json qa_fast_skip' if skipped else ''
    print(f'OK qa-fast: {total} of {total} checks pass{note}' if not failed else
          f'FAIL qa-fast: {total - len(failed)} of {total} checks pass{note} (failing: {", ".join(failed)})')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
