#!/usr/bin/env python3
"""Nova readiness: what the live site must allow before Nova (the company's AI) can connect through its bridge plugin.

    python3 nova-ready.py <url> [--wp "<WP-CLI command>"] [--user <login>] [--profile <kit>/profile.local.json]
                          [--recovery-path <path>] [-v]

Read-only: GET requests only, no credentials sent, no login attempted. It never installs or connects Nova, and it
cannot tell whether Nova's connection works: only the lead can, so the last line always hands that to the lead.
Line 1: "OK nova-ready: 0 found" or "FAIL nova-ready: <n> found (<classes>)"; then one line per finding:
"<class>: <what>: <likely cause / where to look>". Exit 1 when anything is found. Classes:
  rest           /wp-json/ (then /?rest_route=/) does not answer the REST index (200, JSON with "namespaces")
  app-passwords  the REST index's "authentication" has no "application-passwords" (WordPress lists it only when
                 wp_is_application_passwords_available() is true)
  recovery       the bridge's recovery endpoint answers 404, 403 or 5xx. Only when a path is given: --recovery-path,
                 else the profile's extra_plugins entry that names a wp-content/...recover....php path; no path:
                 "recovery: not checked" (not a finding). The path stays in the lead's own profile.
  role           with --wp and --user: the user lacks the Administrator role
  tls, timeout, connect   the site could not be reached at all (the other HTTP checks are skipped)
-v also prints the checks that passed. The lead's name comes from the profile's "developer" (else "the lead").
"""
import json
import os
import re
import shlex
import socket
import ssl
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/ (a project: _plan/tools/)
from kitprofile import find  # noqa: E402  the one profile resolver

RECOVERY_IN_TEXT = re.compile(r'wp-content/[\w./-]*recover[\w-]*\.php')
UA = 'nova-ready-check'
TIMEOUT = 15
REST_CAUSE = ('REST API blocked by a security plugin (Wordfence, a "disable REST API" plugin) or the host\'s '
              'firewall/WAF; look in WordPress first, then hosting')


class Unreachable(Exception):
    def __init__(self, cls, what):
        super().__init__(what)
        self.cls, self.what = cls, what


def fetch(url):
    """GET url: (status, body text, final url). Raises Unreachable on TLS errors, timeouts and refused connections."""
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json, */*'})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read(2_000_000).decode('utf-8', 'replace'), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, e.read(200_000).decode('utf-8', 'replace'), e.geturl() or url
    except urllib.error.URLError as e:
        reason = e.reason
        if isinstance(reason, ssl.SSLError):
            raise Unreachable('tls', f'TLS error ({reason}): the certificate is invalid, expired or does not cover '
                                     'this host; fix it in hosting (cPanel > SSL/TLS Status, AutoSSL)')
        if isinstance(reason, (socket.timeout, TimeoutError)):
            raise Unreachable('timeout', f'no answer in {TIMEOUT} s: the host\'s firewall may drop scripted '
                                         'requests, or the server is down; look in hosting')
        raise Unreachable('connect', f'cannot connect ({reason}): DNS or the server; look in hosting')
    except ssl.SSLError as e:
        raise Unreachable('tls', f'TLS error ({e}): the certificate is invalid, expired or does not cover this host;'
                                 ' fix it in hosting (cPanel > SSL/TLS Status, AutoSSL)')
    except (socket.timeout, TimeoutError):
        raise Unreachable('timeout', f'no answer in {TIMEOUT} s: the host\'s firewall may drop scripted requests, '
                                     'or the server is down; look in hosting')


def rest_index(base, out, ok):
    """The REST index as a dict, or None (a finding added)."""
    first = None
    for path in ('/wp-json/', '/?rest_route=/'):
        status, body, final = fetch(base + path)
        data = None
        if status == 200:
            try:
                data = json.loads(body)
            except ValueError:
                pass
        if isinstance(data, dict) and 'namespaces' in data:
            ok.append(('rest', f'{path} answers the REST index ({len(data["namespaces"])} namespaces)'))
            data['_final'] = final
            return data
        first = first or (path, status, data is not None)
    path, status, was_json = first
    what = (f'{path} answers {status}' if status != 200 else
            f'{path} answers 200 but not the REST index ({"JSON without namespaces" if was_json else "not JSON"})')
    out.append(('rest', what, REST_CAUSE))
    return None


def check_app_passwords(index, out, ok):
    auth = index.get('authentication')
    if isinstance(auth, dict) and 'application-passwords' in auth:
        ok.append(('app-passwords', 'the REST index lists application-passwords'))
        return
    causes = ['Wordfence (All Options > Brute Force Protection: "Disable WordPress application passwords", on by '
              'default: turn it off) or another security plugin', 'a wp_is_application_passwords_available filter in the theme or mu-plugins']
    if urllib.parse.urlsplit(index['_final']).scheme == 'http':
        causes.insert(0, 'the site is not on HTTPS (WordPress allows application passwords only over SSL outside '
                         'a local environment)')
    out.append(('app-passwords', 'the REST index has no application-passwords',
                'application passwords are off; look for: ' + '; '.join(causes)))


def check_recovery(base, path, out, ok):
    status, _, _ = fetch(f'{base}/{path}')
    if status in (403, 404) or status >= 500:
        cause = {404: 'not there: the bridge plugin\'s must-use files are missing (activate the plugin again)',
                 403: 'blocked: a security plugin, an .htaccess rule (mu-plugins denied) or the host\'s WAF'}.get(
            status, 'server error: read the PHP error log in hosting')
        out.append(('recovery', f'/{path} answers {status}', cause))
    else:
        ok.append(('recovery', f'/{path} answers {status}'))


def check_role(wp, user, out, ok):
    try:
        r = subprocess.run(shlex.split(wp) + ['user', 'get', user, '--field=roles'], capture_output=True, text=True,
                           timeout=120)
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        out.append(('role', f'WP-CLI did not run ({e})', 'check the --wp command'))
        return
    if r.returncode != 0:
        msg = (r.stderr or r.stdout).strip().splitlines()
        out.append(('role', f'wp user get {user} failed ({msg[0] if msg else r.returncode})',
                    'check the login and the --wp command'))
        return
    roles = [x for x in re.split(r'[,\s]+', r.stdout.strip()) if x]
    if 'administrator' in roles:
        ok.append(('role', f'{user} is an administrator'))
    else:
        out.append(('role', ', '.join(roles) or 'no role', "Nova's user needs the Administrator role"))


def read_profile(p):
    """(lead name, recovery path or None) from the profile; defaults when missing."""
    try:
        with open(p, encoding='utf-8') as fh:
            prof = json.load(fh)
    except (OSError, ValueError):
        return 'the lead', None
    lead = str(prof.get('developer') or '').strip()
    if not lead or lead.lower().startswith('your name'):
        lead = 'the lead'
    path = None
    for entry in prof.get('extra_plugins') or []:
        m = RECOVERY_IN_TEXT.search(json.dumps(entry)) if isinstance(entry, dict) else None
        if m:
            path = m.group(0)
            break
    return lead, path


def main(argv):
    args = [a for a in argv if a != '-v']
    opt = {}
    for k in ('--wp', '--user', '--profile', '--recovery-path'):
        if k in args:
            i = args.index(k)
            opt[k] = args[i + 1] if i + 1 < len(args) else ''
            del args[i:i + 2]
    if len(args) != 1:
        print(__doc__)
        return 2
    base = args[0].rstrip('/')
    if '://' not in base:
        base = 'https://' + base
    lead, recovery = read_profile(find(opt['--profile'])) if opt.get('--profile') else ('the lead', None)
    recovery = (opt.get('--recovery-path') or recovery or '').strip('/') or None
    out, ok, notes = [], [], []
    try:
        index = rest_index(base, out, ok)
        if index is not None:
            check_app_passwords(index, out, ok)
        if recovery:
            check_recovery(base, recovery, out, ok)
        else:
            notes.append('recovery: not checked (no path: --recovery-path or --profile)')
    except Unreachable as e:
        out.append((e.cls, base, e.what))
    if opt.get('--wp') and opt.get('--user'):
        check_role(opt['--wp'], opt['--user'], out, ok)
    elif opt.get('--wp') or opt.get('--user'):
        notes.append('role: not checked (no --user)' if opt.get('--wp') else 'role: not checked (no --wp)')
    classes = sorted({c for c, _, _ in out})
    print('OK nova-ready: 0 found' if not out else f'FAIL nova-ready: {len(out)} found ({", ".join(classes)})')
    for c, what, cause in out:
        print(f'{c}: {what}: {cause}')
    if '-v' in argv:
        for c, what in ok:
            print(f'{c}: ok: {what}')
    for n in notes:
        print(n)
    print(f'Nova: {lead} connects and confirms.')
    return 1 if out else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
