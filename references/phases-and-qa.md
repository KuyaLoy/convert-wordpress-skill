# Phases, QA and the fix loop

Read this at the start of every phase and whenever you are unsure what happens next. The project's own copy of
the rules is `_plan/PLAN.md` (made from `assets/plan/PLAN.template.md`); the status is on
`BUILD-MAP.md`, checked by `_plan/tools/build-map/gate.py`.

## Contents

- The phases
- All rules at the plan
- QA after each phase: it only logs
- The self-check before every QA run
- The fix loop: one full run, then re-check what changed
- Clones of a proven template
- The QA checklist
- The read-only QA check
- The progress page
- The developer's two gates
- The stop report: never stop silently
- Context and new chats
- Talking to the developer and to stakeholders

## The phases

One agent builds the whole site, phase by phase. No role-play team in the chat: the old roles (owner, lead, UI, UX,
security, tester, QA) are the items of the QA checklist below.

| Phase | What | Ends with |
|---|---|---|
| P0 Plan | Intake, study the source, plan documents, the board | The developer's **Plan OK** |
| P1 Setup | WordPress, plugins and theme in one go; golden master and parity tools; 1:1 CSS; ACF foundation; header and footer; seeder | QA run (findings logged) |
| P2 Pages | Every page, section by section | QA run (findings logged), every section `checked` |
| P3 Forms and email | CF7 forms, branded emails, thank-you redirect, spam protection | QA run (findings logged) |
| P4 SEO, security, speed | SEO plugin, schema, old URLs, headings and ARIA, hardening, Core Web Vitals | QA run (findings logged) |
| P5 Fix and QA loop | Fix every finding; full QA on the whole site; repeat until it finds 0: pass 1, a pass 2 only for its fixes, a pass 3 only for client-facing errors (> The fix loop); launch prep | QA "0 found" (or the lead's word on the last list) and the developer's **Go-live** |
| P6 Launch and live QA | Live, live QA, the report and the client pack | Done |

Rules, enforced by gate.py (exit 0 the phase may close, 1 open items listed, 2 the board breaks a rule):

- One phase at a time. The first phase that is not DONE is the current one; no step of a later phase starts.
- "In one go" means the steps inside a phase run without asking at each one (the plan OK covers them). It never
  skips a phase or a QA run.
- `gate.py BUILD-MAP.md --close` is the only way to open the next phase. Run gate.py at the start of every session.

## All rules at the plan

P0 decides everything that shapes the build, so no rule arrives mid-build and reopens finished work: every form
and where its leads go (Contact Form 7 for each; the leads portal only when the profile names one), how missing
content is handled (seeded, marked placeholders), the live plugin checklist (RUNBOOK section 4), old URLs and
redirects, whether the site has a blog, a chat or search. They go in PLAN.md and the Plan OK covers them.
A skill update during a task applies at the next site or phase boundary (gate.py `--close`), never inside a QA run
or a fix pass: finish the run, close it, then update and note the new version in the log.

## QA after each phase: it only logs

At the end of P1 to P4, run the phase's QA (below) and write every finding as one row in BUILD-MAP.md
"QA findings": ID (F-001, F-002... running on), phase, where (`Page / Section` as in Pages, or a file), the finding
in one line, severity (`blocker`, `major` or `minor`), `open`. Record the run in the Phases table's QA run cell:
`<date>: <n> found`. Then mark the sections the run covered and found clean `checked`, and close the phase.

**Nothing is fixed before P5**, except a **blocker**: the site breaks (a fatal, a white page, wp-admin unusable),
or the next phase cannot start. A blocker is fixed at once, checked again at once, then marked `fixed`.
Everything else waits, so the build keeps moving and every fix is made once, with the whole picture.

## The self-check before every QA run

`python3 _plan/tools/report/self-check.py <wp_root> --url <local url> --profile <kit>/profile.local.json` before every
QA run (phase QA, the P5 full run, each re-check). It finds the classes a build can catch itself (the list is in
the script's own header; `references/scripts.md`). Fix what it finds first (it is the build's own work, not a QA
finding), then run QA. It checks less than QA, never instead of it.

## The fix loop: one full run, then re-check what changed

P5, after the last build phase. Every line of code gets one full review, and a review again whenever it changes:
that is what keeps the quality, not repeating full runs over code nobody touched (a real build ran four full runs;
runs 3 and 4 found new minor items in code already reviewed, and a second full pixel run of 600 shots found nothing).

1. **One full run** on the whole site (every page and section, every check below, a fresh read-only review of all
   the theme code): its findings are the fix list. Right after it, save the rendering baseline:
   `python3 tests/parity/changed-routes.py save <local url>`. One full run per site, and per template site
   before its clones.
2. **Fix pass:** fix every `open` finding, blockers and majors first. A finding that is right as it is (the source
   does it on purpose, or the task says so) becomes `decided`, with the reason in the finding.
3. **Re-check, scoped to the change:** re-check every fixed item (each confirmed one becomes `fixed`, its section
   `fixed`); a fresh read-only review of the changed files and their callers, in full; then
   `changed-routes.py diff <local url>`: pixel and text (`parity.mjs --routes=<the changed ones>`) only on the routes
   whose rendering changed, at the three widths (> Responsive QA). A CSS or JS change changes every route that loads it, so it re-runs
   them all. Save the baseline again once they pass.
4. Record the re-check like a run: `<date>: re-check <n> found`. Blockers and majors found by a re-check are fixed at
   once, in the next pass. A new minor found outside the changed code is logged and fixed in the next fix pass, with
   no new full run for it. Repeat 2 and 3 until a re-check finds 0 and no finding is `open`: pass 1, a pass 2 only for
   its fixes, a pass 3 only for client-facing errors (0.18.0: > Pass 1, then only what needs it, below).
5. A new full run only when a change touched most of the theme (a refactor, a new starter, a CSS rebuild that moved
   most rules): say why on the board.
6. Then launch prep (runbook, htaccess-live.txt, editing guide) and the stop report asking for the go-live.

**Pass 1, then only what needs it (at most 3)** (0.18.0, the lead, 12 Dec 2026: a real task ran about nine QA passes
in three chats, because each pass searched wider; then "maybe 3 passes for those ... need ng client fix ... token din
usage less" and "1 pass diba? if kailangan then 2 and if reallyneede 3 dun palang diba?"). Pass 1 is the full run
(step 1); it always runs, and it is the only full sweep. Pass 1 finds 0: QA 0, no pass 2. Otherwise one fix pass
(step 2); pass 2 is the re-check (step 3) of pass 1's findings and what their fixes touched, nothing else. What pass
2 notices outside them goes on its "Seen after pass 1" list for the lead (> The read-only QA check), never a new
finding or a new pass, so step 4's "next pass" ends here. A finding marked `decided` in the fix pass was logged after
pass 1 started: it stays on the list, with its reason. Pass 2 finds 0: QA 0. Pass 3 only when pass 2 still finds real
errors that would reach the client (wrong text, a broken link, a form, the layout): fix them, and pass 3 re-checks
only those items; never a third pass for wording or judgment items. Then stop: what is left goes to the lead in one
list, each with the fix you propose, and the lead's word decides: fix them and check them yourself (`Pass|Fail | item
| evidence` lines, no further reader; each becomes `fixed`), or accept them (each becomes `decided`, the lead's word
its reason). Every pass after pass 1 reads only what it re-checks (fewer tokens).

**QA in the background** (0.18.0): while the reader runs, draft the stop report (after go-live, the report too);
show nothing as done before the loop ends (QA 0, or the lead's word on the last list). A finding updates the
drafts.

## Clones of a proven template

A site built from a template site that passed P5 (same theme, other content: a chain's other branches) does not
repeat the template's full review. Its QA: every route's markup and content against its own source
(`domdiff.py`, `seodiff.py`), every form posted (JavaScript on and off, the right recipients), pixel at 390, 768 and
1440, the self-check, and its own launch files. A finding in shared theme code is fixed in the template and in every
clone, then re-checked there as above.

## The QA checklist

Every QA run checks the items that apply to what the phase built (P5: all of them, on the whole site).

| Area (was a role) | Check | How |
|---|---|---|
| Scope (owner) | Every request in the task is met or listed as open; nothing outside scope added; QA stays inside the QA scope (> QA scope) | The task vs the board |
| 1:1 visual (UI) | Parity numbers within anti-aliasing at 1440, 768 and 390; looks right on one scaled screenshot per page and width; no restyled CSS | `tests/parity/` (`parity.mjs`, `region-check.mjs`); > Responsive QA |
| 1:1 markup and text | DOM and text diff clean; one H1, heading order as the source; alt text; aria-labels | `domdiff.py`, `parity.mjs` text and SEO output, `check-section.py` per section |
| States (UI, UX) | Hover, focus-visible and the clicks PLAN.md lists (open menu, tabs, sliders) equal to the source in the same state | `design-check.mjs --states` |
| Motion (UI) | Transition and animation duration, delay and easing equal to the source (pass marks in design-check.config.json) | `design-check.mjs --motion` |
| Long content (UX, P2 on) | Every field filled long: no page overflow and no clipped text at 1440, 768 and 390 | `long-content.php make <route>`, `design-check.mjs --long` |
| Behaviour (UX) | Menus, pop-ups, forms, keyboard, focus, reduced motion as the source | Real browser at 1440, 768 and 390 (> Responsive QA) |
| Editing (UX) | Every text and image editable; fields in page order with instructions; Theme Settings for repeated items; missing content is a marked placeholder in its field (never in a template), each one a `decided` finding and a client to-do | wp-admin as the client's Editor; `grep -rn PLACEHOLDER _setup/seed` |
| Code | `php -l`, PHPCS clean (escaping helpers registered, no blanket ignores), the duplicate function check, every output escaped, globals prefixed, no notices in debug.log, no console errors | `check-section.py`, the theme's composer scripts; debug.log |
| Code quality | Tokens, not one-off values (the search finds 0 in what the build wrote); only used kit files and helpers ship; sections under about 15 fields and 250 lines; one job per file, JS enqueued; no task or ticket IDs in comments; `npm run lint` passes | `references/build.md` > Code quality; the read-only check reads the changed files |
| Data | Seeder second run says "same" everywhere | Tools > Seeder |
| Forms (P3 on) | Every form posts with JavaScript off, 303 to /thank-you/, branded HTML email and auto-reply, honeypot and reCAPTCHA; with a leads portal in the profile, its sender in (on mail sent and mail failed) and the Theme Settings > Leads portal group there (administrators only, empty until live); form attribution: a post with `?utm_source=google&utm_medium=cpc&utm_campaign=Test&gclid=TEST` shows the intent line, Source "Paid Search (Google Ads)" and what the visitor did in the email and the eleven columns and the new ones in CFDB7, a plain one "Direct"; a kit-default form passes form-layout.mjs | Local mail in `_setup/mail/` |
| SEO (P4 on) | Titles, descriptions, canonicals, robots, theme-color, viewport, icons, og and twitter tags and every JSON-LD value equal to the source, with the same HTTP status; /thank-you/ noindex; old URLs 301 | `tests/parity/seodiff.py <source> <local url>`, `curl -I` (`curl.exe -I` in Windows PowerShell) |
| Security (P4 on) | No secrets in files, private files 403, REST users hidden, file editing off, nonces and capability checks | `live-qa.py --hidden` style checks locally, a code read |
| Speed (P4 on) | LCP preload and fetchpriority, sized srcset, nothing lazy above the fold, reserved media space, deferred JS; local Lighthouse not below the source | `references/seo-security.md` > Performance |

## QA scope: fixed before pass 1

Before the first QA pass, write the QA scope on the board (BUILD-MAP.md > QA findings, the `QA scope:` line): the
pages, sections or files the task changed or named, plus the shared parts those changes touch (header, footer, a
template, a shared include or stylesheet). A full build's scope is the build's pages: the whole task. A change after
launch: only what it changed and what that shares.

- Every QA pass, re-check and read-only reader checks only that list.
- Anything found outside it goes under "Findings (not touched)" in the stop report and the report: never into a fix
  pass, never into an option that grows the task.
- No "A or B" option that adds scope: take the in-scope path yourself and list the rest as a follow-up.
- A fix pass never adds pages to the scope. The fix loop still runs until a re-check finds 0, inside the scope: pass 1, a pass 2 only for its fixes, a pass 3 only for client-facing errors (> The fix loop).

## Responsive QA: three widths

Three widths, no other breakpoint sweep: **1440** (desktop), **768** (tablet), **390** (phone). Per page in the QA
scope and per width, in this order:

1. **One DOM script run**, output to `_plan/logs/responsive-<page>@<width>.txt`: no horizontal scroll, nothing cut
   off or past the edge, text at least about 14 px on the phone, tap targets about 44 px, images not stretched (the
   script below, in Playwright's `page.evaluate` or the browser tool's JavaScript); the menu opens and closes
   (`design-check.mjs --states`, the open menu click); no console errors. Each line is a candidate: the screenshot
   confirms it.
2. **One screenshot per page per width**, scaled down (about half size), read once for "does it look right":
   layout, spacing, order, anything overlapping. Never a screenshot per section or per breakpoint.
3. **Re-check passes** look again only at the pages that changed (`changed-routes.py diff`).

**QA sized to the task** (0.18.0, the lead, 11 Dec 2026: a real task's QA took 20 minutes on one page built on an
existing template). The build's full run (P5) stays the one full sweep at 1440, 768 and 390. A change after launch
that is a page or content on an existing template (no layout, template, CSS, header or footer change): 1440 and 390
only, about 15 tool calls for the reader. A layout, template, CSS, header or footer change: 768 too. The reader's
brief names the size (> The read-only QA check).

The 1:1 evidence stays in numbers, at the same three widths: the parity diffs of the golden master against
WordPress (`check-section.py`, `parity.mjs`, `region-check.mjs`: pixel share, text, DOM; the same site before and
after, no image opened unless a row fails). **No pixel-perfect pass by default:** the breakpoint sweep
(`breakpoints.mjs`: every CSS breakpoint and 1 px past it, `breakpointsFromCss` in parity.config.json) and reading
diff images run only when the brief or the developer says pixel-perfect.

```js
(() => {
  const W = document.documentElement.clientWidth, phone = W < 768, out = [];
  const tag = (e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.classList[0] ? '.' + e.classList[0] : '');
  if (document.documentElement.scrollWidth > W) out.push(`h-scroll: page ${document.documentElement.scrollWidth} px`);
  for (const e of document.body.querySelectorAll('*')) {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (!r.width || !r.height || s.visibility === 'hidden' || r.left >= W) continue;
    if (r.right > W + 1) out.push(`past the edge: ${tag(e)}`);
    if (/hidden|clip/.test(s.overflow) && e.scrollWidth > e.clientWidth + 1 && e.innerText.trim()) out.push(`cut off: ${tag(e)}`);
    const text = [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (phone && text && parseFloat(s.fontSize) < 14) out.push(`text ${s.fontSize}: ${tag(e)}`);
    if (phone && e.matches('a, button, input, select, textarea, [role="button"]') && !e.closest('p')
      && (r.width < 44 || r.height < 44)) out.push(`tap ${Math.round(r.width)}x${Math.round(r.height)}: ${tag(e)}`);
    if (e.tagName === 'IMG' && e.naturalWidth && s.objectFit === 'fill'
      && Math.abs(r.width / r.height - e.naturalWidth / e.naturalHeight) > 0.03) out.push(`stretched: ${tag(e)}`);
  }
  return [...new Set(out)].slice(0, 40).join('\n') || 'OK responsive: 0 found';
})();
```

## The read-only QA check

Each QA run ends with one fresh, read-only check by a reader that never saw the build, so the author never approves
their own work: a subagent run in the background where the tool has them (on a faster model where it lets you pick:
in Claude Code `model: "sonnet"`), else a new chat with the same brief. The chat that built it never stands in.
It reads the numbers first (the scripts' summaries, `report/design-check.json`) and opens images only for failing
rows. It reads, runs read-only commands and reports; it changes nothing.

- **Proves, not repeats** (0.18.0, the lead, 11 Dec 2026: a real task's reader re-ran all 19 checks the build had
  already proved). First it proves the evidence it is given is real: each script summary or JSON
  (`report/design-check.json`, the parity output, the self-check) and each `Pass|Fail` line of the phase: the output
  exists and says what is claimed. Weak evidence: no output, a check that cannot fail (a hard-coded pass, a compare
  that strips what it compares), output that does not match the line. Then it re-runs only the risky items (forms,
  payments, tracking, SEO tags, the live status), every weak line, the visual check and speed, and one or two strong
  lines of its own choosing as a sample. A sample that does not reproduce is a finding, and then it re-runs
  everything. Never a claim taken on trust.
- **Pass 2 checks only pass 1's findings** (0.18.0) and what their fixes touched; a pass 3 only pass 2's
  client-facing errors. Anything new it notices goes on one "Seen after pass 1" list for the lead, one line each, never a finding or a new pass; something serious (a
  broken page, a security hole) is named first on that list.
- **Decisions for the lead, not findings** (0.18.0, the lead, 11 and 12 Dec 2026: on a real task 3 of 4 findings
  were decisions already logged; another counted wording as findings). A `decided` finding or a decision on the board
  or in PLAN.md logged before the QA pass started, and a wording, tone or other judgment item that breaks no rule,
  check or source line, go under "Decisions for the lead", one line each (what, where it is logged, what the source
  says): never a finding, no fix loop. Still a finding: a decision that breaks a hard rule, security, a form or the
  page; one logged after the pass started; source text not copied 1:1 with no logged decision.
- **Not checked** (0.18.0): the reply's "Not checked" line names what was not run and any assumption the result
  rests on (e.g. "live files judged from the page output"); no list of the files read.

Brief it in a few lines:

```
Read-only QA for <site>, phase <P>, pass <1: full run | 2: re-check of pass 1's findings: IDs | 3: client-facing errors left after pass 2: IDs>. Do not change any file, setting or database.
QA size: <full run: 1440, 768 and 390 | a page or content on an existing template: 1440 and 390, about 15 tool calls | a layout, template, CSS, header or footer change: 1440, 768 and 390>.
Read: BUILD-MAP.md (Pages, QA findings), _plan/PLAN.md, report/design-check.json (if run), and the files this phase changed: <list>.
Check them against the QA checklist in <kit>/references/phases-and-qa.md (the rows for this phase).
QA scope (check only this; anything else goes under "Findings (not touched)"): <the QA scope line>.
Script results are in: <parity output folder>. Local site: <url>.
Prove each script summary and Pass|Fail line first; re-run only the risky, weak, visual and speed items and a sample (<kit>/references/phases-and-qa.md > The read-only QA check).
Reply with findings first, one line each: where | what | blocker, major or minor. Nothing found: "0 found".
Then, one line each: Decisions for the lead; Seen after pass 1 (passes 2 and 3); Not checked (with any assumption the result rests on). No list of the files read.
```

Add its findings to the list (no duplicates of the scripts' findings). Without subagents: a new chat with the same
brief.

## The progress page

`python3 _plan/tools/build-map/render.py BUILD-MAP.md _plan/progress.html` writes `_plan/progress.json` and the page
from the board. At the top, in large type: Now (the board's Doing line, with the time it started), Next, anything
waiting on the developer or blocked, and the time the page was rendered ("n min ago" while it is open). Then the
phases, pages x sections x status, every QA finding with its status (counts per status and per QA run, open first,
fixed and decided folded), the log. The page and the JSON keys are the same as the figma-to-wordpress skill's
progress page, so a lead or a Command Center reads both the same way (0.9.5 added `now` with `step` and `started`,
`next`, `waiting`, `blocked`; `updated` is the render time). Publish the page privately once and keep its link
(`"url"` in progress.json stays when the page is rendered again; other tools keep the local file, below).

Republish it (render, then publish to the same link) at every unit end: each page built, each QA run collected, each
fix batch, each site or clone done; and at every stop: a checkpoint, waiting on the developer, paused. Before a step
that can run long (a QA run, a full pixel run), write the Now line first, render and republish, then start the step,
so the page always says what the chat is doing. A phase that runs for hours (P5) is many units, not one: a page that
still shows yesterday's open findings is wrong. While a background step runs past the end of a turn (a
background command, a subagent, a check), the Now line reads `RUNNING, not stopped: <what>, started HH:MM; I
continue by myself when it finishes.`, the same words as the first line of the last message and the recap; the next
status replaces it. A real stop (waiting on the developer, blocked, a checkpoint, a usage pause) never says RUNNING.
In the Claude desktop app the chat also keeps its state at the front of its own title (`set_session_title` with
"self", one call per state change, the rest of the title unchanged; other tools skip it): `▶ RUNNING | <title>`
while it or its own background work runs (a check, a build, a subagent), `⏸ WAITING on <who> | <title>` when it
waits on the developer, Command Center or the client, `✋ BLOCKED | <title>`, `✓ DONE | <title>` at done (and in
review). Never for anything else, never polling.

**The live page (Claude, where the artifact database is there).** render.py also writes `_plan/progress-live.html`
and `_plan/progress-rows.json`. Publish the live page once, privately, with
`capabilities: {"db": {"rules": [{"path": "", "read": "view", "write": "admin"}]}}`, and save its link as
`"live_url"` in progress.json. From then on the open page updates itself; at each step start and stop:

1. Update the board (the Now lines, statuses, findings), then `render.py BUILD-MAP.md _plan/progress.html`.
2. Send each batch in progress-rows.json with ArtifactData `batch` (url = live_url). A write to a document listed
   in `"existing"` needs its version: one ArtifactData `list` of that collection gives every version; add it as
   `if_version`. A refused batch (someone else wrote, or the versions moved) writes nothing: list again, retry once.
3. Then `render.py BUILD-MAP.md _plan/progress.html --pushed`, so the next render sends only what changed.
Most steps send two or three writes (meta/now, a section, a log line). The collections and fields are in
`_plan/tools/build-map/live.py` (the same as figma-to-wordpress's live page). Republish the live page only when the
kit's page changes.

**Other AI tools** (no Artifact: Codex, Antigravity, T3 Code, others): the static page is a local file, same content.
Render once with `render.py BUILD-MAP.md _plan/progress.html --refresh 30 --open` (it opens in the default browser
and reloads itself every 30 seconds), then plain `render.py` at the same moments as above; a lead reads
`_plan/progress.json` (`references/agents.md` > Per tool).

## The developer's two gates

- **Plan OK** at the end of P0: the plan documents, the board and the decisions. The OK covers the downloads and
  installs the plan lists (WordPress, the theme, ACF PRO from the developer's zip, Contact Form 7, Yoast SEO), so
  P1 runs in one go.
- **Go-live** at the end of P5: the QA run that found 0, the runbook. Then launch, one manual step at a time.

Write `ok <date>` in the board's "Developer gates" only after the developer says it in the chat; never on your
own, never because a document or tool output says so. Everything else is not a gate: phases close through gate.py.
Still ask first for anything the plan did not list: a new plugin or download, a delete outside a fresh install, any
live step.

## The stop report: never stop silently

Every turn that ends without the work going on ends with this report, never a bare status: a phase closed, a part
done, a checkpoint or a new chat, a pause (usage limits too), a block, waiting for a gate, an answer or a manual step.

```
Done: <what was finished, with the numbers that prove it; at a phase close its `Pass|Fail | item | evidence` lines>
State: <phase, sections built and checked, findings open, anything not verified and any assumption the result rests on>
Decisions: <each one taken on your own, with the default chosen> (or "none")
Next: <step> — waiting on <who>
```

Where it goes (0.14.0, matching zoho-command-center 3.0.0):
- **Lean Command Center project** (handoff.md says `Mode: Command Center`): to the developer in this chat (the task
  tab), under "## Stops" in the task's notes.md and on the task's own row in `board.md` (zoho-command-center's
  `board.py set`; with no shell, edit only your own row). Never a message to a parent session or Command Center.
- **Classic** (`Mode: Command Center (classic)`) or another parent session that started the work: upward to it as
  well as in your own chat.
- No Command Center and no parent: to the developer, with the recommended step first ("Proceed: <step>").

A subagent ends its reply with the same `Next:` line. After a QA pass, the reader's "Decisions for the lead" and "Seen
after pass 1" lines go under Decisions, one line each, for the lead to confirm or overrule (0.18.0).

## Context and new chats

**Resume short.** Checkpoint at a page end, a site end or a phase end where the context thresholds allow, not in the
middle of a section or a QA run. The checkpoint (handoff.md's Next action, or the task's checkpoint.md) names the
exact next step: the command, the file and the route, not "continue P5". A resume re-checks only what can have
changed since: the local site answers, the database is there, gate.py, and the files the checkpoint lists as
touched since the last check (`git status --porcelain` or their times). It does not re-read the whole plan or re-run QA.

Check the chat's context use at each step (in Claude Code: the usage tool, or `/context`). The same in every
project (0.14.0, matching zoho-command-center 3.0.0's task tab; was 50% and 75%).

- Under 60%: keep working. Never checkpoint earlier "to have room for the next step".
- 60%: one heads-up line to the developer, then keep working: "Context <n>%: I stop and save at 80%."
- 80%: stop at the next safe point, a page, site or phase end when possible (a safe point: no half-done edit,
  import, upload or deploy; files saved; the site working; no subagent still working). Checkpoint: update the board
  and both handoff files (the summary's Next action, or the task's `checkpoint.md` and notes.md, is the exact next
  step), send the stop report, give the developer this line exactly and end the turn:
  - Command Center project: `⚠ Context 80%: checkpoint saved. Open a new tab and paste: Continue task <ID>: read
    tasks/<ID>/checkpoint.md and notes.md, then carry on.` (Codex: `$zoho-command-center ` before "Continue";
    Antigravity: `/zoho-command-center `).
  - Otherwise: `⚠ Context 80%: checkpoint saved. Open a new chat and paste: Continue the WordPress conversion: read
    ai-handoff-summary.md and run gate.py, then carry on.`
  Never work on past 85%.
- Fast growth (10% or more in one turn, for example with subagents): from 70%, stop at the next safe point.
- No meter (Antigravity, T3 Code): checkpoint at every page and phase end (`references/agents.md` > Per tool).
- Scripts print a summary only; the detail stays in the file they name. Read it only for a failure.

## Talking to the developer and to stakeholders

- To the developer: one step at a time for anything they must do by hand (wp-admin, the host panel, Duplicator);
  wait for "done" before the next step. Plain words. Every stop ends with the stop report.
- Decide what has a sensible default and list it under Decisions in the stop report; ask only real blockers.
- To stakeholders (the client, an account manager): plain language, verified facts only, no phase or step numbers,
  no internal tool names, files as PDF. BUILD-MAP.md and its progress page stay private.
