#!/usr/bin/env python3
"""P3's form check in one run, on the local site: each Contact Form 7 form on a page, posted the way a browser
without JavaScript posts it, then the emails it wrote to the local mail folder. Standard library only.

    python3 forms-check.py http://example.test/contact/ [--mail-dir <wp_root>/_setup/mail] [--form 1]
        [--thank-you /thank-you/] [--set name=value ...] [--wait 15]

It posts a test lead, so it runs only on a local address (localhost, 127.0.0.1, *.test, *.localhost, *.local), where
the kit sends every email to the admin and saves a copy in _setup/mail/. On live: the three test leads by hand
(references/qa-report.md). Per form, one line each, PASS or FAIL:
1. Post without JavaScript: the form page is opened with ?utm_source=google&utm_medium=cpc&utm_campaign=Test&gclid=TEST
   (the Referer the post carries), every field gets a test value (hidden fields as they are, the honeypot left
   empty, the first real option of a select, --set to choose one), and the post answers 303 to the thank-you page.
2. Branded email: the new files in the mail folder: the lead email and the auto-reply are HTML, have the logo and
   the agency badge (two linked images) and no mail-tag or {{placeholder}} left unreplaced.
3. Attribution: the lead email has the intent line ("WARM LEAD · Intent 25/100"), "Where this lead came from" with
   Source "Paid Search (Google Ads)" (from the gclid), "What they did" and "Sent from".
A honeypot catch also answers 303, so the emails are the proof the lead was sent. A form with the signed time
stamp (reCAPTCHA keys and no-JavaScript leads on) is posted 4 seconds after the page was opened.
Ends with RESULT: ALL PASS or N FAIL. Exit 0 all pass, 1 any FAIL, 2 a usage error or a host that is not local.
"""
import argparse
import html
import ipaddress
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

TAGS = 'utm_source=google&utm_medium=cpc&utm_campaign=Test&gclid=TEST'
UA = 'Mozilla/5.0 (forms-check; no JavaScript)'
SOURCE = 'Paid Search (Google Ads)'
INTENT = re.compile(r'(?:(?:HOT|WARM|NEW) LEAD\s*·\s*)?Intent \d{1,3}/100')
LEFTOVER = re.compile(r'\[_?[a-z0-9]+_[a-z0-9_-]+\]|\{\{[A-Z_]+\}\}')
LINKED_IMG = re.compile(r'<a\b[^>]*\bhref="https?://[^"]+"[^>]*>\s*<img\b', re.I)
LOCAL_SUFFIX = ('.test', '.localhost', '.local')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Forms(HTMLParser):
    """Each CF7 form: its action, aria-label and fields [(kind, name, value, options, required, honeypot)]."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.forms, self.cur, self.select, self.textarea, self.hidden_label = [], None, None, None, 0

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        if tag == 'form' and 'wpcf7-form' in a.get('class', '').split():
            self.cur = {'action': a.get('action', ''), 'label': a.get('aria-label', ''), 'fields': []}
            self.forms.append(self.cur)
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

    def handle_endtag(self, tag):
        if tag == 'form':
            self.cur = None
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


def plain(text):
    text = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', text)
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', text)).split())


def branded_problem(text):
    body = text.split('-->', 1)[1] if text.lstrip().startswith('<!--') else text
    if not re.search(r'<(html|table|body)\b', body, re.I):
        return 'is not HTML (Mail tab: "Use HTML content type")'
    probs = []
    if len(LINKED_IMG.findall(body)) < 2:
        probs.append('no logo and agency badge (two linked images)')
    left = sorted(set(LEFTOVER.findall(body)))
    if left:
        probs.append('unreplaced ' + ', '.join(left[:3]))
    return 'is not the branded template: ' + '; '.join(probs) if probs else ''


def attribution_problems(text):
    words = plain(text)
    probs = []
    if not INTENT.search(words):
        probs.append('no intent line')
    for label in ('Where this lead came from', 'What they did', 'Sent from'):
        if label not in words:
            probs.append(f'no "{label}"')
    if not re.search(r'Source:?\s+' + re.escape(SOURCE), words):
        probs.append(f'no Source "{SOURCE}"')
    return probs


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
            page = r.read().decode('utf-8', 'replace')
    except (urllib.error.URLError, OSError) as e:
        print(f'FAIL Form page: {a.url} does not answer ({getattr(e, "reason", e)})')
        print('\nRESULT: 1 FAIL')
        return 1
    parser = Forms()
    parser.feed(page)
    forms = list(enumerate(parser.forms, 1))
    if a.form:
        forms = [x for x in forms if x[0] == a.form]
    results = []

    def say(ok, group, text):
        results.append(ok)
        print(f'{"PASS" if ok else "FAIL"} {group}: {text}')

    print(f'forms-check: {a.url} ({len(parser.forms)} Contact Form 7 forms on the page)')
    if not forms:
        say(False, 'Form page', 'no Contact Form 7 form found' + (f' number {a.form}' if a.form else ''))
    mail_dir = find_mail_dir(a.mail_dir)
    opener = urllib.request.build_opener(NoRedirect)
    want = a.thank_you if a.thank_you.startswith('/') else '/' + a.thank_you
    for n, form in forms:  # every post target is checked before any test lead goes out
        target = urllib.parse.urljoin(a.url, form['action'] or a.url)
        if not is_local(urllib.parse.urlsplit(target).hostname or ''):
            host = urllib.parse.urlsplit(target).hostname or target
            print(f'forms-check: Form {n} posts to {host}, not a local site: no test lead sent.')
            return 2
    for n, form in forms:
        tag = f'form {n}'
        name = tag + (f' ({form["label"]})' if form['label'] else '')
        data, notes = fill(form, chosen)
        for line in notes:
            print(f'NOTE Form {n}: {line}')
        if any(re.match(r'_wpcf7_\w*_ts$', k) for k, _ in data):
            time.sleep(4)
        before = set(os.listdir(mail_dir)) if os.path.isdir(mail_dir) else set()
        action = urllib.parse.urljoin(a.url, form['action'] or a.url)
        req = urllib.request.Request(action.split('#')[0], data=urllib.parse.urlencode(data).encode(), method='POST',
                                     headers={'User-Agent': UA, 'Referer': page_url,
                                              'Content-Type': 'application/x-www-form-urlencoded'})
        try:
            with opener.open(req, timeout=a.timeout) as r:
                status, loc, body = r.status, r.headers.get('Location', ''), r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            status, loc, body = e.code, e.headers.get('Location', ''), (e.read() or b'').decode('utf-8', 'replace')
        except (urllib.error.URLError, OSError) as e:
            status, loc, body = 0, '', str(getattr(e, 'reason', e))
        where = urllib.parse.urlsplit(urllib.parse.urljoin(action, loc)).path if loc else ''
        if status == 303 and where.rstrip('/') == want.rstrip('/'):
            say(True, 'Post without JavaScript', f'{name} answers 303 to {want}')
        else:
            said = re.search(r'wpcf7-response-output[^>]*>([^<]{1,120})', body)
            extra = f' to {where}' if where else ''
            extra += f': "{said.group(1).strip()}"' if said and said.group(1).strip() else ''
            say(False, 'Post without JavaScript', f'{name} answers {status}{extra} (expected 303 to {want})')
        # The emails: the lead email (the one with the intent line) and the auto-reply.
        if not os.path.isdir(mail_dir):
            say(False, 'Branded email', f'no mail folder {mail_dir}: pass --mail-dir <wp_root>/_setup/mail (the site '
                                        'must be on WP_ENVIRONMENT_TYPE local)')
            continue
        mails, end = [], time.time() + a.wait
        while time.time() < end:
            mails = mails_since(mail_dir, before)
            if len(mails) >= 2:
                break
            time.sleep(0.5)
        lead = next((m for m in mails if INTENT.search(plain(m[1]))), mails[0] if mails else None)
        reply = next((m for m in mails if m is not lead), None)
        if lead is None:
            say(False, 'Branded email', f'{tag} wrote no email to {mail_dir} in {a.wait:g} s')
            continue
        for label, m in (('lead email', lead), ('auto-reply', reply)):
            if m is None:
                say(False, 'Branded email', f'{tag} no auto-reply (Mail (2) is off, or it failed)')
                continue
            why = branded_problem(m[1])
            say(not why, 'Branded email', f'{tag} {label} ' + (why or 'is the branded HTML template') + f' ({m[0]})')
        probs = attribution_problems(lead[1])
        say(not probs, 'Attribution', f'{tag} lead email ' + ('has ' + '; '.join(probs) if probs else
            f'has the intent line, Source "{SOURCE}", "Where this lead came from", "What they did" and "Sent from"'))
    fails = results.count(False)
    print(f'\nRESULT: {"ALL PASS" if not fails else f"{fails} FAIL"} ({len(results)} checks)')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
