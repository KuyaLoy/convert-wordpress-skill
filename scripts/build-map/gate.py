#!/usr/bin/env python3
"""Phase gate: the build moves one phase at a time; QA after each phase only logs findings; one fix loop at the end.

    python3 gate.py BUILD-MAP.md           check the board (exit 0: the current phase may close, 1: not yet,
                                           2: the board breaks a rule and must be fixed first)
    python3 gate.py BUILD-MAP.md --close   close the current phase and open the next one (only when the check passes)
    python3 gate.py BUILD-MAP.md --fast [checks.md] [--close]
                                           the fast path (site.json "path": "fast"): P1 to P4 close on the qa-fast
                                           lines in checks.md (default: _plan/checks.md next to BUILD-MAP.md, private)
                                           instead of a phase reader: each check of the phase (qa-fast.py --list) has
                                           a PASS line, the last line per check counts; P5 also needs every qa-fast
                                           check PASS; a SKIP line counts only for a check in site.json qa_fast_skip;
                                           P3 and P4 steps may be IN PROGRESS or DONE while P2 or P3 is open (the
                                           forms and SEO builders work beside the pages); the phases close in order

Rules (references/phases-and-qa.md):
  - one phase at a time: the first phase that is not DONE is the current one (IN PROGRESS or BLOCKED); every later
    phase is TODO with no step IN PROGRESS or DONE (no work ahead); every earlier phase has all its steps DONE;
  - the "Phases" table matches each phase heading; section, finding and gate values use the board's words;
  - to close the current phase: every step DONE, and
      P0 Plan: the developer's "Plan OK" gate (ok <date>);
      P1 to P4: the phase's QA run recorded ("<date>: <n> found"), no open blocker;
      P2 Pages: also every section row checked or fixed;
      P5 Fix and QA loop: no finding open (each fixed and checked again, or decided), every section checked or
         fixed, the LAST entry in its QA run cell either "<date>: 0 found" (the full run or a re-check) or
         "accepted by the lead <date>: <IDs>" (the lead's word on what was left, each of those findings decided),
         and the developer's "Go-live" gate (ok <date>);
  - the agent writes "ok <date>" in a Developer gates cell only after the developer said it in the chat.
"""
import datetime
import importlib.util
import json
import os
import re
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

if len(sys.argv) < 2:
    print(__doc__)
    sys.exit(2)
SRC = sys.argv[1]
CLOSE = '--close' in sys.argv[2:]
FAST = '--fast' in sys.argv[2:]
_after = sys.argv[sys.argv.index('--fast') + 1:sys.argv.index('--fast') + 2] if FAST else []
CHECKS_MD = _after[0] if _after and not _after[0].startswith('--') else os.path.join(
    os.path.dirname(os.path.abspath(SRC)), '_plan', 'checks.md')  # _plan/ is private (htaccess, Duplicator, package)


def fast_checks():
    """({phase number: [check names]}, {check: reason} from site.json qa_fast_skip, its error or '') from qa-fast.py
    (one list, next to this folder in the kit and in _plan/tools). site.json: SITE_JSON=..., else
    _plan/site.json next to BUILD-MAP.md; none: no check may be skipped."""
    qa = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'report', 'qa-fast.py')
    spec = importlib.util.spec_from_file_location('qa_fast', qa)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = {}
    for name, phase, _ in mod.CHECKS:
        out.setdefault(int(phase[1:]), []).append(name)
    site_json = os.environ.get('SITE_JSON') or os.path.join(os.path.dirname(os.path.abspath(SRC)), '_plan',
                                                            'site.json')
    try:
        with open(site_json, encoding='utf-8') as fh:
            site = json.load(fh)
    except (OSError, ValueError):
        site = {}
    return (out,) + mod.skips(site if isinstance(site, dict) else {})


def fast_results(path, names):
    """{check: (PASS, FAIL or SKIP, summary)}: the last qa-fast line per check in checks.md."""
    res = {}
    with open(path, encoding='utf-8') as fh:
        text = fh.read()
    for m in re.finditer(r'(?m)^\s*(PASS|FAIL|SKIP) ([\w-]+): (.*)$', text):
        if m.group(2) in names:
            res[m.group(2)] = (m.group(1), m.group(3).strip())
    return res
try:
    md = open(SRC, encoding='utf-8').read()
except OSError as e:
    print(f'FAIL gate: cannot read {SRC}: {e.strerror}')
    sys.exit(2)

SECTION_STATES = ('todo', 'building', 'built', 'checked', 'fixed')
FINDING_STATES = ('open', 'fixed', 'decided')
SEVERITIES = ('blocker', 'major', 'minor')


def cells(line):
    """A table row's cells; an escaped pipe (backslash, pipe) stays inside its cell as |."""
    parts = re.split(r'(?<!\\)\|', line.strip().strip('|'))
    return [p.replace('\\|', '|').strip() for p in parts]


def first_table(lines):
    for i, line in enumerate(lines):
        if line.startswith('|') and i + 1 < len(lines) and re.match(r'^\|[-:| ]+\|$', lines[i + 1].strip()):
            hdr, rows = cells(line), []
            for row in lines[i + 2:]:
                if not row.startswith('|'):
                    break
                rows.append(cells(row))
            return hdr, rows
    return [], []


def word(s):
    return s.strip().strip('`').strip()


sections, order, cur = {}, [], None
for line in md.splitlines():
    m = re.match(r'^## (.+)$', line)
    if m:
        cur = m.group(1).strip()
        sections[cur] = []
        order.append(cur)
    elif cur:
        sections[cur].append(line)


def section(name):
    return next((sections[n] for n in order if n == name or n.startswith(name + ' ')), None)


broken, open_items = [], []

phases = []
for name in order:
    m = re.match(r'^Phase (\d+): (.+?) \((DONE|IN PROGRESS|TODO|BLOCKED)\)$', name)
    if m:
        _, rows = first_table(sections[name])
        phases.append({'num': int(m.group(1)), 'code': 'P' + m.group(1), 'name': m.group(2), 'status': m.group(3),
                       'heading': name, 'steps': [(r[0], r[1], word(r[2]).upper()) for r in rows if len(r) >= 3]})
if not phases:
    print('FAIL gate: no "## Phase N: Name (STATUS)" sections: is this a 0.8 BUILD-MAP.md? '
          '(A board from 0.7 or older has sprints: keep using the kit version it was made with.)')
    sys.exit(2)

table = {}
t_lines = section('Phases')
if t_lines is None:
    broken.append('the "Phases" section is missing')
else:
    for r in first_table(t_lines)[1]:
        if len(r) >= 3:
            table[r[0].split(' ')[0]] = {'status': word(r[2]).upper(), 'qa': r[3].strip() if len(r) > 3 else ''}

gates = {}
g_lines = section('Developer gates')
if g_lines is None:
    broken.append('the "Developer gates" section is missing (copy it from the BUILD-MAP template)')
else:
    for r in first_table(g_lines)[1]:
        if len(r) >= 2:
            gates[r[0].strip().lower()] = r[1].strip()


def gate_ok(name):
    return gates.get(name, '').lower().startswith('ok')


pages = []
p_lines = section('Pages')
if p_lines is None:
    broken.append('the "Pages" section is missing (copy it from the BUILD-MAP template)')
else:
    for r in first_table(p_lines)[1]:
        if len(r) >= 4:
            st = word(r[3]).lower()
            pages.append({'where': r[0] + ' / ' + r[2], 'status': st})
            if st not in SECTION_STATES:
                broken.append(f"Pages: '{r[0]} / {r[2]}' has status '{r[3]}' (use: {', '.join(SECTION_STATES)})")

findings = []
f_lines = section('QA findings')
if f_lines is None:
    broken.append('the "QA findings" section is missing')
else:
    for r in first_table(f_lines)[1]:
        if any(r) and len(r) != 6:  # a | inside a cell splits the row: say so, not "severity ..."
            broken.append(f"finding row {r[0] or '?'} has {len(r)} cells, not 6: a | inside a cell? write it as \\| "
                          f"or reword it")
            continue
        if any(r):
            f = {'id': r[0], 'phase': r[1], 'where': r[2], 'text': r[3], 'sev': word(r[4]).lower(),
                 'status': word(r[5]).lower()}
            findings.append(f)
            if f['sev'] not in SEVERITIES:
                broken.append(f"finding {f['id']}: severity '{r[4]}' (use: blocker, major or minor)")
            if f['status'] not in FINDING_STATES:
                broken.append(f"finding {f['id']}: status '{r[5]}' (use: open, fixed or decided)")

for p in phases:
    t = table.get(p['code'])
    if t is None:
        broken.append(f"{p['code']}: no row in the Phases table")
    elif t['status'] != p['status']:
        broken.append(f"{p['code']}: the Phases table says {t['status']}, the phase heading says {p['status']}")

current = next((p for p in phases if p['status'] != 'DONE'), None)
for p in phases:
    if current and p['num'] < current['num']:
        for sid, step, st in p['steps']:
            if st != 'DONE':
                broken.append(f"{p['code']} is DONE but {sid} is {st}")
    if current and p['num'] > current['num']:
        if p['status'] != 'TODO':
            broken.append(f"{p['code']} is {p['status']} while {current['code']} is not done: one phase at a time")
        beside = FAST and current['num'] >= 2 and p['num'] in (3, 4)  # fast path: forms and SEO beside the pages
        for sid, step, st in p['steps']:
            if st in ('IN PROGRESS', 'DONE') and not beside:
                broken.append(f"{sid} ({p['code']}) is {st} while {current['code']} is open: no work ahead")
if current and current['status'] not in ('IN PROGRESS', 'BLOCKED'):
    broken.append(f"{current['code']} is the current phase: set it IN PROGRESS")

doing = next((re.sub(r'[`*]', '', ln.split(':**', 1)[1]).strip() for ln in (section('Now') or [])
              if ln.strip().startswith('- **Doing:**')), '')
if current and doing and not re.search(rf"\b{current['code']}\b|\b{re.escape(current['name'])}\b", doing, re.I):
    # Not a rule break: the progress page reads this line, so a stale one misleads whoever watches it.
    print(f"NOTE gate: the board's Now line says \"{doing[:60]}\" but the current phase is {current['code']}: "
          'update it, then render and push the progress page.')

if broken:
    print('BOARD BREAKS THE PHASE RULES (fix these first):')
    for b in broken:
        print('  - ' + b)
    sys.exit(2)


def last_qa_entry(cell):
    """The QA run cell's last entry: ('found', n) for "<date>: [re-check ]<n> found", ('accepted', [IDs]) for
    "accepted by the lead <date>: <IDs>", or None. Only the last one counts: an older "0 found" never closes P5."""
    last = None
    entry = r'accepted by the lead\b[^:|]*\d[^:|]*:((?:[\s,]*(?:and\s+)?F-\d+\b)*)|(?<!\d)(\d+) found'
    for m in re.finditer(entry, cell, re.I):
        last = ('found', int(m.group(2))) if m.group(2) else ('accepted', re.findall(r'\bF-\d+\b', m.group(1)))
    return last


def fast_open(num):
    """What the fast path still needs to close phase num: its qa-fast checks (P5: all of them) PASS in checks.md."""
    try:
        by_phase, skip, skip_err = fast_checks()
    except (OSError, AttributeError, ValueError, SyntaxError) as e:
        return [f'the fast path needs qa-fast.py in the report tools next to build-map ({e})']
    need = [n for p, names in sorted(by_phase.items()) if p == num or num == 5 for n in names]
    if not os.path.exists(CHECKS_MD):
        return [f'no checks.md at {CHECKS_MD}: run qa-fast.py --only {",".join(need)} through checks.py run']
    res = fast_results(CHECKS_MD, set(need))
    items = []
    for n in need:
        if n not in res:
            items.append(f'qa-fast {n}: no line in checks.md (run qa-fast.py --only {n} through checks.py run)')
        elif res[n][0] == 'FAIL':
            items.append(f'qa-fast {n}: FAIL {res[n][1][:90]} (fix it, then run it again)')
        elif res[n][0] == 'SKIP' and n not in skip:
            items.append(f'qa-fast {n}: SKIP in checks.md but site.json qa_fast_skip does not list it'
                         + (f' ({skip_err})' if skip_err else ' (run the check, or list it there with its reason)'))
    return items


open_f = [f for f in findings if f['status'] == 'open']
blockers = [f for f in open_f if f['sev'] == 'blocker']
if current is None:
    print(f'All phases are DONE. Findings: {len(findings)} logged, {len(open_f)} open.')
    sys.exit(0)

for sid, step, st in current['steps']:
    if st != 'DONE':
        open_items.append(f'step {sid} is {st}: {step}')
for f in blockers:
    open_items.append(f"blocker {f['id']} ({f['where']}): fix it now; mark it fixed once checked again")
num, qa = current['num'], table[current['code']]['qa']
if num == 0 and not gate_ok('plan ok'):
    open_items.append('the developer\'s "Plan OK" (write "ok <date>" only when they say it in the chat)')
if 1 <= num <= 4 and not FAST and not re.search(r'\d+ found', qa):
    open_items.append(f'the phase QA run: record it in the Phases table as "<date>: <n> found"')
if FAST and 1 <= num <= 5:
    open_items += fast_open(num)
if num == 2 or num == 5:
    if not pages:
        open_items.append('no sections on the Pages table: list every page and its sections first')
    for p in pages:
        if p['status'] not in ('checked', 'fixed'):
            open_items.append(f"section {p['where']} is {p['status']}")
if num == 5:
    for f in open_f:
        open_items.append(f"finding {f['id']} is open: {f['text'][:70]}")
    last = last_qa_entry(qa)
    if last is None or (last[0] == 'found' and last[1] != 0):
        open_items.append('the last QA run (the full run, then each re-check) must find 0: record it as '
                          '"<date>: 0 found", or the lead\'s word on what is left as '
                          '"accepted by the lead <date>: <IDs>" (each of them decided)'
                          + (f' (the last entry says {last[1]} found)' if last else ''))
    elif last[0] == 'accepted':
        by_id = {f['id']: f for f in findings}
        if not last[1]:
            open_items.append('"accepted by the lead <date>: <IDs>" names no finding ID (F-001, ...)')
        for fid in last[1]:
            if fid not in by_id:
                open_items.append(f'accepted by the lead: no finding {fid} on the board')
            elif by_id[fid]['status'] != 'decided':
                open_items.append(f"accepted by the lead: finding {fid} is {by_id[fid]['status']}, not decided "
                                  '(the lead\'s word is its reason)')
    if not gate_ok('go-live'):
        open_items.append('the developer\'s "Go-live" (write "ok <date>" only when they say it in the chat)')

summary = f"findings {len(findings)} logged, {len(open_f)} open, {len(blockers)} blocker" + (
    '; fast path: qa-fast lines' if FAST and 1 <= num <= 5 else '')
if open_items:
    print(f"WARN gate: {current['code']} {current['name']} cannot close yet ({len(open_items)} open; {summary}):")
    for o in open_items[:15]:
        print('  - ' + o)
    if len(open_items) > 15:
        print(f'  - and {len(open_items) - 15} more (the board lists them)')
    print(f"Keep working on {current['code']} only. QA logs findings; only a blocker is fixed before P5.")
    sys.exit(1)

nxt = next((p for p in phases if p['num'] > current['num']), None)
if not CLOSE:
    print(f"OK gate: {current['code']} {current['name']} may close ({summary}). Close it with --close"
          + (f", which opens {nxt['code']} {nxt['name']}." if nxt else '.'))
    sys.exit(0)

today = datetime.date.today()
date = f'{today.day} {today:%b %Y}'
text = md.replace(f"## {current['heading']}", f"## Phase {current['num']}: {current['name']} (DONE)", 1)
if nxt:
    text = text.replace(f"## {nxt['heading']}", f"## Phase {nxt['num']}: {nxt['name']} (IN PROGRESS)", 1)


def set_row(t, code, status):
    return re.sub(rf'^(\| {re.escape(code)} [^|]*\|[^|]*\| )`?([A-Z ]+?)`?( \|)',
                  lambda m: m.group(1) + status + m.group(3), t, count=1, flags=re.M)


text = set_row(text, current['code'], 'DONE')
if nxt:
    text = set_row(text, nxt['code'], 'IN PROGRESS')
after = next((p for p in phases if nxt and p['num'] > nxt['num']), None)
cur_label = f"{nxt['code']} {nxt['name']}" if nxt else 'Done'
next_label = f"{after['code']} {after['name']}" if after else ('Done' if nxt else '-')
text = re.sub(r'Updated: \*\*.+?\*\* \| Phase: \*\*.+?\*\* \| Next: \*\*.+?\*\*',
              f'Updated: **{date}** | Phase: **{cur_label}** | Next: **{next_label}**', text, count=1)
log = (f"- {date}: {current['code']} {current['name']} closed ({summary})."
       f"{' ' + nxt['code'] + ' ' + nxt['name'] + ' started.' if nxt else ''}")
text = re.sub(r'(^## Log\s*\n\n?)', lambda m: m.group(1) + log + '\n', text, count=1, flags=re.M)
open(SRC, 'w', encoding='utf-8', newline='\n').write(text)
print(f"Closed {current['code']} {current['name']}." + (f" {nxt['code']} {nxt['name']} is IN PROGRESS." if nxt else ''))
print('Now: re-render the board page and update handoff.md and ai-handoff-summary.md.')
