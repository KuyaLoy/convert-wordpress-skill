#!/usr/bin/env python3
"""P3's form check in one run, on the local site: each Contact Form 7 form on a page, posted the way a browser
without JavaScript posts it, then the emails it wrote to the local mail folder. Standard library only.

    python3 forms-check.py http://example.test/contact/ [--mail-dir <wp_root>/_setup/mail] [--form 1]
        [--thank-you /thank-you/] [--set name=value ...] [--wait 15]

It posts a test lead, so it runs only on a local address (localhost, 127.0.0.1, *.test, *.localhost, *.local; the
page's address after redirects and every post target too), where
the kit sends every email to the admin and saves a copy in _setup/mail/. On live: the three test leads by hand
(references/qa-report.md). Per form, one line each, PASS or FAIL:
1. Post without JavaScript: the form page is opened with ?utm_source=google&utm_medium=cpc&utm_campaign=Test&gclid=TEST
   (the Referer the post carries), every field gets a test value (hidden fields as they are, the honeypot left
   empty, the first real option of a select, --set to choose one), and the post answers 303 to the thank-you page.
2. Branded email: the new files in the mail folder: the lead email and the auto-reply are HTML, have the logo on
   top and the agency badge at the bottom (linked images) and no mail-tag or {{placeholder}} left unreplaced.
3. Attribution: the lead email meets the lead-email standard (lead_email_check.py, next to this script): the intent
   line first ("WARM LEAD · Intent 25/100"), "Where this lead came from" with Source "Paid Search (Google Ads)" (from
   the gclid), Campaign "Test" and the landing page with its query, "What they did" with Sent from, no old "Lead
   Attribution" block.
4. A second post from the page with no tags (a plain visit): it answers 303 and its lead email shows Source "Direct".
Forms: a form with the wpcf7-form class or CF7's hidden _wpcf7 field, or with the site's own form class (site.json
"form_class" in <wp_root>/_plan/, the theme's <PREFIX>_FORM_CLASS; <wp_root> is the mail folder's grandparent); one
with the site's class and no _wpcf7 field is a FAIL (not Contact Form 7: it sends no lead).
Without JavaScript the lead source comes from the Referer only, so each post carries the Referer a browser would
send: the address after the page's redirects, cut as its Referrer-Policy (header or <meta name="referrer">) or a
form's rel="noreferrer" says, and a form with an empty action posts to that address too. A NOTE says when the ad
tags never reach the site that way (that lead says "Direct"). Not seen: a visit that lands with the tags on another
page and then opens the form page; without JavaScript that lead says "Direct" by design.
A honeypot catch also answers 303, so the emails are the proof the lead was sent. A form with the signed time
stamp (reCAPTCHA keys and no-JavaScript leads on) is posted 4 seconds after the page was opened.
Ends with RESULT: ALL PASS or N FAIL. Exit 0 all pass, 1 any FAIL, 2 a usage error or a host that is not local.
"""
import argparse
import glob
import ipaddress
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lead_email_check  # noqa: E402 (the lead-email standard's checks, next to this script)

TAGS = 'utm_source=google&utm_medium=cpc&utm_campaign=Test&gclid=TEST'
UA = 'Mozilla/5.0 (forms-check; no JavaScript)'
SOURCE = 'Paid Search (Google Ads)'
LOCAL_SUFFIX = ('.test', '.localhost', '.local')
POLICIES = ('no-referrer', 'no-referrer-when-downgrade', 'origin', 'origin-when-cross-origin', 'same-origin',
            'strict-origin', 'strict-origin-when-cross-origin', 'unsafe-url')
DEFAULT_POLICY = 'strict-origin-when-cross-origin'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Forms(HTMLParser):
    """Each lead form: its action, aria-label, rel, the site class it matched, whether it is CF7 (the wpcf7-form class
    or the _wpcf7 field) and fields [(kind, name, value, options, required, honeypot)]; the page's <meta> referrer."""

    def __init__(self, classes=()):
        super().__init__(convert_charrefs=True)
        self.forms, self.cur, self.select, self.textarea, self.hidden_label = [], None, None, None, 0
        self.classes, self.policy = [c.split() for c in classes if c.split()], ''

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        if tag == 'meta' and a.get('name', '').lower() == 'referrer':
            self.policy = a.get('content', '').strip().lower()
        if tag == 'form':
            self.end_form()
            cls = a.get('class', '').split()
            self.cur = {'action': a.get('action', ''), 'label': a.get('aria-label', ''), 'fields': [],
                        'rel': a.get('rel', '').lower().split(), 'wpcf7': 'wpcf7-form' in cls,
                        'site_class': next((' '.join(c) for c in self.classes if set(c) <= set(cls)), '')}
            return
        if self.cur is None:
            return
        if tag == 'label' and (a.get('aria-hidden') == 'true' or 'hp' in a.get('class', '').split()):
            self.hidden_label += 1
        required = a.get('aria-required') == 'true' or 'wpcf7-validates-as-required' in a.get('class', '')
        trap = self.hidden_label > 0 or a.get('tabindex') == '-1'
        if tag == 'input' and a.get('name'):
            kind = a.get('type', 'text').lower()
            if kind in ('submit', 'button', 'image', 'reset'):
                return
            self.cur['fields'].append({'kind': kind, 'name': a['name'], 'value': a.get('value', ''), 'options': [],
                                       'required': required, 'trap': trap, 'checked': 'checked' in a,
                                       'acceptance': 'wpcf7-acceptance' in a.get('class', '')})
        elif tag == 'select' and a.get('name'):
            self.select = {'kind': 'select', 'name': a['name'], 'value': '', 'options': [], 'required': required,
                           'trap': trap}
            self.cur['fields'].append(self.select)
        elif tag == 'option' and self.select is not None:
            self.select['options'].append(a.get('value'))
        elif tag == 'textarea' and a.get('name'):
            self.textarea = {'kind': 'textarea', 'name': a['name'], 'value': '', 'options': [], 'required': required,
                             'trap': trap}
            self.cur['fields'].append(self.textarea)

    def handle_data(self, data):
        if self.select is not None and self.select['options'] and self.select['options'][-1] is None:
            self.select['options'][-1] = data.strip()

    def end_form(self):
        """Keep the open form when it is a lead form: CF7's (class or _wpcf7 field) or the site's class."""
        f, self.cur = self.cur, None
        if f is not None:
            f['cf7'] = f['wpcf7'] or any(x['name'] == '_wpcf7' for x in f['fields'])
            if f['cf7'] or f['site_class']:
                self.forms.append(f)

    def close(self):
        super().close()
        self.end_form()

    def handle_endtag(self, tag):
        if tag == 'form':
            self.end_form()
        elif tag == 'label' and self.hidden_label:
            self.hidden_label -= 1
        elif tag == 'select':
            self.select = None
        elif tag == 'textarea':
            self.textarea = None


def is_local(host):
    host = (host or '').lower()
    if host == 'localhost' or host.endswith(LOCAL_SUFFIX):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def site_form_classes(mail_dir):
    """The site's own form classes: site.json "form_class" (<wp_root>/_plan/) and the theme's <PREFIX>_FORM_CLASS."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(mail_dir)))
    out = []
    try:
        with open(os.path.join(root, '_plan', 'site.json'), encoding='utf-8') as fh:
            out.append(str(json.load(fh).get('form_class') or ''))
    except (OSError, ValueError, AttributeError):
        pass
    for cfg in glob.glob(os.path.join(root, 'wp-content', 'themes', '*', 'includes', 'config.php')) + \
            glob.glob(os.path.join(root, 'wp-content', 'themes', '*', 'theme', 'includes', 'config.php')):
        with open(cfg, encoding='utf-8', errors='replace') as fh:
            out += re.findall(r"_FORM_CLASS\s*=\s*'([^'{]+)'", fh.read())
    return sorted({c.strip() for c in out if c.strip()})


def referrer_policy(header, meta):
    """The page's policy: the <meta name="referrer"> wins over the header; the last known token of each counts."""
    for value in (meta, header):
        known = [t.strip() for t in (value or '').lower().split(',') if t.strip() in POLICIES]
        if known:
            return known[-1]
    return DEFAULT_POLICY


def browser_referer(page, target, policy):
    """The Referer a browser sends when a form on page posts to target, under the policy ('' for none)."""
    a, b = urllib.parse.urlsplit(page), urllib.parse.urlsplit(target)
    full, origin = page.split('#')[0], f'{a.scheme}://{a.netloc}/'
    same = (a.scheme, a.netloc) == (b.scheme, b.netloc)
    down = a.scheme == 'https' and b.scheme == 'http'
    return {'no-referrer': '', 'origin': origin, 'unsafe-url': full,
            'strict-origin': '' if down else origin,
            'same-origin': full if same else '',
            'origin-when-cross-origin': full if same else origin,
            'no-referrer-when-downgrade': '' if down else full,
            }.get(policy, full if same else '' if down else origin)


def tags_lost(page, referer, policy, form):
    """Why the paid post's Referer has no ad tags ('' when it has them)."""
    if 'gclid=TEST' in referer:
        return ''
    if 'gclid=TEST' not in page:
        return f'the page redirected to {urllib.parse.urlsplit(page).path} without the ad tags'
    if 'noreferrer' in form['rel']:
        return 'no Referer: the form has rel="noreferrer"'
    return f'the Referer is "{referer or "(none)"}" under Referrer-Policy "{policy}"'


def test_value(f):
    """A test value a validator accepts, by the field's type and name."""
    kind, name = f['kind'], f['name'].lower()
    if kind == 'email' or 'email' in name:
        return 'forms-check@example.com'
    if kind == 'tel' or 'phone' in name:
        return '0400 000 000'
    if kind == 'number':
        return '1'
    if kind == 'date':
        return time.strftime('%Y-%m-%d', time.localtime(time.time() + 7 * 86400))
    if kind == 'url':
        return 'https://example.com/'
    if kind == 'textarea':
        return 'TEST forms-check: please ignore. Sent without JavaScript.'
    if 'name' in name:
        return 'TEST forms-check - please ignore'
    if 'postcode' in name or 'zip' in name:
        return '2000'
    return 'TEST'


def fill(form, chosen):
    """(data, notes): the posted fields."""
    data, notes, seen_choice = [], [], set()
    for f in form['fields']:
        name = f['name']
        if name in chosen:
            data.append((name, chosen[name]))
        elif f['kind'] == 'hidden':
            data.append((name, f['value']))
        elif f['trap']:
            data.append((name, ''))
        elif f['kind'] == 'file':
            notes.append(f'{name}: a file field, left empty')
        elif f['kind'] in ('checkbox', 'radio'):
            if (f['required'] or f.get('acceptance') or f['checked']) and name not in seen_choice:
                data.append((name, f['value'] or '1'))
                seen_choice.add(name)
        elif f['kind'] == 'select':
            real = [o for o in f['options'] if o]
            data.append((name, real[0] if real else ''))
        else:
            data.append((name, test_value(f)))
    return data, notes


def mails_since(folder, before):
    """The .html files the post added: [(name, text)]."""
    out = []
    for n in sorted(os.listdir(folder)):
        if n.endswith('.html') and n not in before:
            with open(os.path.join(folder, n), encoding='utf-8', errors='replace') as fh:
                out.append((n, fh.read()))
    return out


def post(opener, action, data, referer, timeout):
    """(status, the path it redirects to, body) of one form post without JavaScript."""
    req = urllib.request.Request(action.split('#')[0], data=urllib.parse.urlencode(data).encode(), method='POST',
                                 headers={'User-Agent': UA, 'Referer': referer,
                                          'Content-Type': 'application/x-www-form-urlencoded'})
    try:
        with opener.open(req, timeout=timeout) as r:
            status, loc, body = r.status, r.headers.get('Location', ''), r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        status, loc, body = e.code, e.headers.get('Location', ''), (e.read() or b'').decode('utf-8', 'replace')
    except (urllib.error.URLError, OSError) as e:
        status, loc, body = 0, '', str(getattr(e, 'reason', e))
    return status, urllib.parse.urlsplit(urllib.parse.urljoin(action, loc)).path if loc else '', body


def wait_mails(folder, before, wait):
    """The emails one post wrote: (the lead email or None, the other one or None)."""
    mails, end = [], time.time() + wait
    while time.time() < end:
        mails = mails_since(folder, before)
        if len(mails) >= 2:
            break
        time.sleep(0.5)
    lead = next((m for m in mails if lead_email_check.is_lead(m[1])), mails[0] if mails else None)
    return lead, next((m for m in mails if m is not lead), None)


def find_mail_dir(given):
    if given:
        return given
    here = os.path.dirname(os.path.abspath(__file__))
    for root in (os.getcwd(), os.path.join(here, '..', '..', '..')):
        d = os.path.abspath(os.path.join(root, '_setup', 'mail'))
        if os.path.isdir(d):
            return d
    return os.path.abspath(os.path.join(os.getcwd(), '_setup', 'mail'))


def main(argv=None):
    p = argparse.ArgumentParser(description='Post each CF7 form on a local page without JavaScript and check the '
                                            'redirect, the branded emails and the attribution lines.')
    p.add_argument('url', help='the form page on the local site, for example http://example.test/contact/')
    p.add_argument('--mail-dir', default='', help='the local mail copies (default: <wp_root>/_setup/mail)')
    p.add_argument('--form', type=int, default=0, help='only the nth form on the page (1 = the first)')
    p.add_argument('--thank-you', default='/thank-you/', help='where a sent form goes (default /thank-you/)')
    p.add_argument('--set', action='append', default=[], metavar='NAME=VALUE', help='a field value to post')
    p.add_argument('--wait', type=float, default=15, help='seconds to wait for the emails (default 15)')
    p.add_argument('--timeout', type=float, default=60, help='seconds to wait for each answer (default 60)')
    a = p.parse_args(argv)
    parts = urllib.parse.urlsplit(a.url)
    if parts.scheme not in ('http', 'https') or not parts.hostname:
        print(f'forms-check: {a.url} is not a page address (http://example.test/contact/)')
        return 2
    if not is_local(parts.hostname):
        print(f'forms-check posts a test lead: local sites only (localhost, *.test, *.localhost), not {parts.hostname}.'
              ' On live: the three test leads by hand (references/qa-report.md).')
        return 2
    chosen = dict(x.split('=', 1) for x in a.set if '=' in x)
    page_url = a.url + ('&' if parts.query else '?') + TAGS
    try:
        with urllib.request.urlopen(urllib.request.Request(page_url, headers={'User-Agent': UA}),
                                    timeout=a.timeout) as r:
            page, opened, header = r.read().decode('utf-8', 'replace'), r.geturl(), r.headers.get('Referrer-Policy')
    except (urllib.error.URLError, OSError) as e:
        print(f'FAIL Form page: {a.url} does not answer ({getattr(e, "reason", e)})')
        print('\nRESULT: 1 FAIL')
        return 1
    landed = urllib.parse.urlsplit(opened).hostname or ''
    if not is_local(landed):  # a local copy whose home is still the live domain: no test lead goes there
        print(f'forms-check: {a.url} redirected to {landed or opened}, not a local site: no test lead sent (check the '
              'local siteurl and home).')
        return 2
    mail_dir = find_mail_dir(a.mail_dir)
    parser = Forms(site_form_classes(mail_dir))
    parser.feed(page)
    parser.close()
    policy = referrer_policy(header, parser.policy)
    forms = list(enumerate(parser.forms, 1))
    if a.form:
        forms = [x for x in forms if x[0] == a.form]
    results = []

    def say(ok, group, text):
        results.append(ok)
        print(f'{"PASS" if ok else "FAIL"} {group}: {text}')

    print(f'forms-check: {a.url} ({sum(f["cf7"] for f in parser.forms)} Contact Form 7 forms on the page)')
    print('NOTE Attribution without JavaScript: the lead source comes from the Referer only; each post carries the '
          f'one a browser sends here (Referrer-Policy "{policy}", redirects followed). Not seen: a visit that lands '
          'with ad tags on another page, then opens this one (without JavaScript that lead says "Direct").')
    if not forms:
        say(False, 'Form page', 'no Contact Form 7 form found' + (f' number {a.form}' if a.form else ''))
    opener = urllib.request.build_opener(NoRedirect)
    want = a.thank_you if a.thank_you.startswith('/') else '/' + a.thank_you
    for n, form in [x for x in forms if x[1]['cf7']]:  # every post target is checked before any test lead goes out
        for base in (opened, a.url):  # the paid post and the plain visit's post
            target = urllib.parse.urljoin(base, form['action'])
            if not is_local(urllib.parse.urlsplit(target).hostname or ''):
                host = urllib.parse.urlsplit(target).hostname or target
                print(f'forms-check: Form {n} posts to {host}, not a local site: no test lead sent.')
                return 2
    for n, form in forms:
        tag = f'form {n}'
        name = tag + (f' ({form["label"]})' if form['label'] else '')
        if not form['cf7']:
            say(False, 'Form page', f'{tag} (class "{form["site_class"]}") has no _wpcf7 field: not a Contact Form 7 '
                                    'form, so no lead reaches CF7 (no email, no CFDB7 row)')
            continue
        data, notes = fill(form, chosen)
        for line in notes:
            print(f'NOTE Form {n}: {line}')
        if any(re.match(r'_wpcf7_\w*_ts$', k) for k, _ in data):
            time.sleep(4)
        paid = urllib.parse.urljoin(opened, form['action'])  # an empty action posts to the page's own address
        plain = urllib.parse.urljoin(a.url, form['action'])
        policy_n = 'no-referrer' if 'noreferrer' in form['rel'] else policy
        referers = [browser_referer(opened, paid, policy_n), browser_referer(a.url, plain, policy_n)]
        lost = tags_lost(opened, referers[0], policy_n, form)
        if lost:
            print(f'NOTE Form {n}: no ad tags reach the site without JavaScript ({lost}), so this lead says '
                  '"Direct"')
        if not os.path.isdir(mail_dir):
            say(False, 'Branded email', f'no mail folder {mail_dir}: pass --mail-dir <wp_root>/_setup/mail (the site '
                                        'must be on WP_ENVIRONMENT_TYPE local)')
            continue
        # The paid post (the page opened with the Test ad tags), then a plain visit's post (no tags).
        for visit, action, referer in (('', paid, referers[0]), (' from a plain visit', plain, referers[1])):
            before = set(os.listdir(mail_dir))
            status, where, body = post(opener, action, data, referer, a.timeout)
            if status == 303 and where.rstrip('/') == want.rstrip('/'):
                say(True, 'Post without JavaScript', f'{name}{visit} answers 303 to {want}')
            else:
                said = re.search(r'wpcf7-response-output[^>]*>([^<]{1,120})', body)
                extra = f' to {where}' if where else ''
                extra += f': "{said.group(1).strip()}"' if said and said.group(1).strip() else ''
                say(False, 'Post without JavaScript', f'{name}{visit} answers {status}{extra} (expected 303 to {want})')
            lead, reply = wait_mails(mail_dir, before, a.wait)
            if lead is None:
                say(False, 'Branded email', f'{tag} wrote no email to {mail_dir} in {a.wait:g} s')
                continue
            if visit:
                probs = lead_email_check.attribution_problems(lead[1], 'direct', js=False)
                say(not probs, 'Attribution', f'{tag} plain-visit lead email ' + (
                    'has ' + '; '.join(probs) if probs else 'has Source "Direct"'))
                continue
            for label, m in (('lead email', lead), ('auto-reply', reply)):
                if m is None:
                    say(False, 'Branded email', f'{tag} no auto-reply (Mail (2) is off, or it failed)')
                    continue
                why = lead_email_check.branded_problem(m[1])
                say(not why, 'Branded email', f'{tag} {label} ' + (why or 'is the branded HTML template') + f' ({m[0]})')
            probs = lead_email_check.attribution_problems(lead[1], 'paid', js=False)
            say(not probs, 'Attribution', f'{tag} lead email ' + ('has ' + '; '.join(probs) if probs else
                f'has the intent line, Source "{SOURCE}", "Where this lead came from", "What they did" and "Sent from"'))
    fails = results.count(False)
    print(f'\nRESULT: {"ALL PASS" if not fails else f"{fails} FAIL"} ({len(results)} checks)')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
