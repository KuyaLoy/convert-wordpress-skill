#!/usr/bin/env python3
"""The lead-email standard as pass/fail lines (references/forms-email.md > The lead-email standard: pass/fail lines),
on saved emails from any platform, local or live. Standard library only; forms-check.py imports its checks.

    python3 lead_email_check.py <file> [<file> ...] [--expect paid|direct] [--no-js]

Files: .html (the kit's local copy in _setup/mail/, a leading <!-- --> comment with the headers), .eml or a raw
dry-run file (headers, a blank line, the body: the HTML part is read, decoded), .json (a dry-run with an "html" field,
or a list of them). An email with the intent line or the two sections is a lead email:
1. Branded: HTML, the logo on top and the agency badge at the bottom, both linked images.
2. Intent line: the first line is "HOT|WARM|NEW LEAD · Intent NN/100".
3. Where this lead came from: Source and Landing page (the full address).
4. What they did: the visits line, Path, Device and Sent from (--no-js, a post without JavaScript: the visits line and
   Sent from).
5. Old block: no "Lead Attribution" table of eleven rows and no UTM or click-id rows (the HTML part only).
7. --expect paid (the page opened with ?utm_source=google&utm_medium=cpc&utm_campaign=Test&gclid=TEST): Source
   "Paid Search (Google Ads)", Campaign "Test", the landing page with its query; --expect direct: Source "Direct".
Any other email is an auto-reply: 6. Branded. Every email: Leftovers, no mail-tag or {{placeholder}} left.
One PASS or FAIL line per check, then RESULT: ALL PASS or N FAIL. Exit 0 all pass, 1 any FAIL, 2 a usage error.
"""
import argparse
import email
import email.policy
import html
import json
import os
import re
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

PAID = {'Source': 'Paid Search (Google Ads)', 'Campaign': 'Test'}
DIRECT = {'Source': 'Direct'}
TAGS = 'gclid=TEST'
INTENT = re.compile(r'(?:(?:HOT|WARM|NEW) LEAD\s*·\s*)?Intent \d{1,3}/100')
LEFTOVER = re.compile(r'\[_?[a-z0-9]+_[a-z0-9_-]+\]|\{\{[A-Z_]+\}\}')
LINKED_IMG = re.compile(r'<a\b[^>]*\bhref="https?://[^"]+"[^>]*>\s*<img\b', re.I)
HIDDEN = re.compile(r'(?is)<head\b.*?</head>|<(script|style)\b.*?</\1>|<(div|span)\b[^>]*display\s*:\s*none[^>]*>.*?</\2>')
BREAK = re.compile(r'(?i)<br\s*/?>|</(?:td|th|tr|p|div|li|h[1-6]|table)>')
LABEL = re.compile(r'^([A-Za-z][\w ]{0,40}):(?:\s+(.*))?$')
WHERE, DID = 'Where this lead came from', 'What they did'
OLD_LABELS = {'lead source', 'google ads campaign id', 'google click id', 'lead source date', 'form submitted from',
              'first touch source', 'first visit date', 'first touch landing page', 'first touch referrer'}
CLICK_ROW = re.compile(r'(?i)^(?:utm[ _-]?(?:source|medium|campaign|term|content|id)|gclid|gbraid|wbraid|fbclid|msclkid|'
                       r'ttclid|click id)$')


def body(text):
    """The HTML without the leading <!-- --> comment the kit's local copy puts the headers in."""
    return text.split('-->', 1)[1] if text.lstrip().startswith('<!--') else text


def segments(text):
    """The visible text, one item per cell, paragraph or line (the head and hidden preheader left out)."""
    out = []
    for part in BREAK.split(HIDDEN.sub(' ', body(text))):
        words = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', part)).split())
        if words:
            out.append(words)
    return out


def plain(text):
    return ' '.join(segments(text))


def sections(segs):
    """{'Where this lead came from': {label: value}, 'What they did': {...}}; an unlabelled line is under ''."""
    got, cur, i = {}, None, 0
    while i < len(segs):
        s = segs[i]
        m = LABEL.match(s)
        if s in (WHERE, DID):
            cur = got.setdefault(s, {})
        elif cur is not None and m:
            value = m.group(2)
            if value is None and i + 1 < len(segs):
                i += 1
                value = segs[i]
            cur[m.group(1)] = value or ''
        elif cur is not None:
            cur.setdefault('', s)
        i += 1
    return got


def is_lead(text):
    words = plain(text)
    return bool(INTENT.search(words) or WHERE in words or DID in words)


def branding_problem(text):
    """'' when the email is HTML with the logo on top and the agency badge at the bottom (linked images)."""
    b = body(text)
    if not re.search(r'<(html|table|body)\b', b, re.I):
        return 'is not HTML (Mail tab: "Use HTML content type")'
    imgs = list(LINKED_IMG.finditer(b))
    if len(imgs) < 2:
        return 'no logo and agency badge (two linked images)'
    if segments(b[:imgs[0].start()]):
        return 'the logo is not on top (text before the first linked image)'
    if not segments(b[imgs[0].end():imgs[-1].start()]):
        return 'the agency badge is not at the bottom (no text between the logo and the last linked image)'
    return ''


def leftovers(text):
    return sorted(set(LEFTOVER.findall(body(text))))


def branded_problem(text):
    """'' when the email is the branded template with nothing left unreplaced (forms-check's one line)."""
    probs = [p for p in (branding_problem(text),) if p]
    if probs and probs[0].startswith('is not HTML'):
        return probs[0]
    left = leftovers(text)
    if left:
        probs.append('unreplaced ' + ', '.join(left[:3]))
    return 'is not the branded template: ' + '; '.join(probs) if probs else ''


def intent_problem(segs):
    if not INTENT.search(' '.join(segs)):
        return 'no intent line'
    first = segs[0]
    return '' if INTENT.match(first) else f'the intent line is not the first line ("{first[:60]}" is)'


def where_problem(got):
    where = got.get(WHERE)
    if where is None:
        return f'no "{WHERE}" section'
    probs = [] if where.get('Source') else ['no Source']
    if not re.match(r'https?://', where.get('Landing page', '')):
        probs.append('no Landing page with the full address')
    return '; '.join(probs)


def did_problem(got, js=True):
    did = got.get(DID)
    if did is None:
        return f'no "{DID}" section'
    line = did.get('', '')
    want = {'the visits line': re.search(r'\d+ visits?\b', line), 'Sent from': did.get('Sent from')}
    if js:
        want.update({'engaged time': 'engaged' in line, 'pages': re.search(r'\d+ pages?\b', line),
                     'Path': did.get('Path'), 'Device': did.get('Device')})
    missing = [k for k, v in want.items() if not v]
    return 'no ' + ', '.join(missing) if missing else ''


def old_block_problem(segs):
    labels = {m.group(1).strip() for m in map(LABEL.match, segs) if m}
    old = 'Lead Attribution' in segs or len({x.lower() for x in labels} & OLD_LABELS) >= 3
    clicks = sorted(x for x in labels if CLICK_ROW.match(x))
    probs = (['the old "Lead Attribution" table of eleven rows'] if old else []) + (
        ['UTM or click-id rows: ' + ', '.join(clicks)] if clicks else [])
    return '; '.join(probs)


def expect_problem(got, expect):
    where = got.get(WHERE, {})
    want = PAID if expect == 'paid' else DIRECT
    probs = [f'{k} "{where.get(k, "")}", expected "{v}"' for k, v in want.items() if where.get(k, '') != v]
    if expect == 'paid' and TAGS not in where.get('Landing page', ''):
        probs.append('the landing page lost its query')
    return '; '.join(probs)


def attribution_problems(text, expect='paid', js=True):
    """forms-check's Attribution line: every lead-email problem except branding, as a list."""
    segs = segments(text)
    got = sections(segs)
    out = [intent_problem(segs), where_problem(got), did_problem(got, js), old_block_problem(segs)]
    out.append(expect_problem(got, expect) if expect else '')
    return [p for p in out if p]


def checks(text, expect='', js=True):
    """[(ok, group, text)]: the standard's lines for one email (a lead email or an auto-reply)."""
    segs, brand, left = segments(text), branding_problem(text), leftovers(text)
    out = [(not brand, 'Branded', brand or 'the logo on top and the agency badge at the bottom, linked'),
           (not left, 'Leftovers', ', '.join(left[:5]) + ' left' if left else 'no mail-tag or {{placeholder}} left')]
    if not is_lead(text):
        return out
    got = sections(segs)
    where = got.get(WHERE, {})
    rows = [('Intent line', intent_problem(segs), f'"{segs[0] if segs else ""}" first'),
            (WHERE, where_problem(got), f'Source "{where.get("Source", "")}", Landing page {where.get("Landing page", "")}'),
            (DID, did_problem(got, js), '; '.join(f'{k}: {v}' if k else v for k, v in got.get(DID, {}).items())[:160]),
            ('Old block', old_block_problem(segs), 'no "Lead Attribution" table, no UTM or click-id rows')]
    if expect:
        shown = ', '.join(f'{k} "{where.get(k, "")}"' for k in (PAID if expect == 'paid' else DIRECT))
        rows.append((f'Expect {expect}', expect_problem(got, expect), shown))
    return out + [(not why, group, why or fine) for group, why, fine in rows]


def read_emails(file):
    """The HTML of each email in a file: .json ("html"), .html, else an email file (its HTML part)."""
    with open(file, 'rb') as fh:
        data = fh.read()
    text = data.decode('utf-8', 'replace')
    if file.lower().endswith('.json'):
        obj = json.loads(text)
        return [str(x.get('html') or '') for x in (obj if isinstance(obj, list) else [obj]) if isinstance(x, dict)]
    if file.lower().endswith(('.html', '.htm')) or text.lstrip().startswith('<'):
        return [text]
    msg = email.message_from_bytes(data, policy=email.policy.default)
    part = msg.get_body(preferencelist=('html',))
    return [part.get_content() if part else '']


def main(argv=None):
    p = argparse.ArgumentParser(description='The lead-email standard on saved emails: one PASS or FAIL line per check.')
    p.add_argument('files', nargs='+', help='.html, .eml, a raw dry-run file or a .json dry-run')
    p.add_argument('--expect', choices=['paid', 'direct'], help='paid: the page had the Test ad tags; direct: none')
    p.add_argument('--no-js', action='store_true', help='sent without JavaScript (forms-check): no Path or Device')
    a = p.parse_args(argv)
    results = []
    for file in a.files:
        try:
            mails = read_emails(file)
        except (OSError, ValueError) as e:
            print(f'lead_email_check: cannot read {file} ({e})')
            return 2
        if not mails:
            print(f'lead_email_check: no email in {file} (a .json needs an object or a list of objects with "html")')
            return 2
        for n, text in enumerate(mails, 1):
            name = file + (f' #{n}' if len(mails) > 1 else '')
            print(f'lead_email_check: {name} ({"lead email" if is_lead(text) else "auto-reply"})')
            for ok, group, line in checks(text, a.expect, not a.no_js):
                results.append(ok)
                print(f'{"PASS" if ok else "FAIL"} {group}: {line}')
    fails = results.count(False)
    print(f'\nRESULT: {"ALL PASS" if not fails else f"{fails} FAIL"} ({len(results)} checks)')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
