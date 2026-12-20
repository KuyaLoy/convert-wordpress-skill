# QA: the run, the fix loop, the checklist, the reader

Open this at a QA run (phase QA on the full path, the P5 full run, a re-check) and give it to the read-only reader. What every phase
needs (the phases, the gates, the stop report, context) is in `references/phases-and-qa.md`; the progress page in
`references/progress-page.md`.

## Contents

- Before each QA run: one full PHPCS and lint run
- The fix loop: one full run, then re-check what changed
- Clones of a proven template
- The QA checklist
- QA scope: fixed before pass 1
- Responsive QA: three widths
- The read-only QA check

## Before each QA run: one full PHPCS and lint run

`check-section.py` lints only the theme's PHP files changed since the last commit (plus new ones). Before each QA
run, after the self-check (`phases-and-qa.md` > The self-check before every QA run), run PHPCS once on the whole
theme, docblocks included, and the lint (ESLint and Prettier), in the theme folder:

```
vendor/bin/phpcs -q --report=summary
vendor/bin/phpcs -q --report=summary --standard=WordPress-Docs --extensions=php --ignore=*/vendor/*,*/node_modules/*,*/tests/* .
npm run lint
```

All 0 errors, or each hit fixed first (it is the build's own work, not a QA finding). One line with the
summary lines: `Pass|Fail | full PHPCS + docblocks + lint | <output>` in the task's `checks.md` (a Command Center task
folder), else with the phase's `Pass|Fail` lines. `check-section.py --full` lints every file when you need it.

## The fix loop: one full run, then re-check what changed

P5, after the last build phase. Every line of code gets one full review, and a review again whenever it changes:
that is what keeps the quality, not repeating full runs over code nobody touched (a real build ran four full runs;
runs 3 and 4 found new minor items in code already reviewed, and a second full pixel run of 600 shots found nothing).

1. **One full run** on the whole site (every page and section, every check below, a fresh read-only review of all
   the theme code): its findings are the fix list. Right after it, save the rendering baseline:
   `python3 tests/parity/changed-routes.py save <local url>`. One full run per site, and per template site
   before its clones.
2. **One fix pass:** fix every `open` finding, blockers and majors first. A finding that is right as it is (the
   source does it on purpose, or the task says so) becomes `decided`, with the reason in the finding.
3. **Re-check by script, scoped to the change:** each fix is proven by its check line (the script that covers it,
   run again: `check-section.py`, `forms-check.py`, `seodiff.py`, a qa-fast check; its PASS line in checks.md or
   the phase's `Pass|Fail` lines), and each confirmed one becomes `fixed`, its section `fixed`; then
   `changed-routes.py diff <local url>`: pixel and text (`parity.mjs --routes=<the changed ones>`) only on the routes
   whose rendering changed, at the three widths (> Responsive QA). A CSS or JS change changes every route that loads
   it, so it re-runs them all. Save the baseline again once they pass.
4. Record the re-check like a run: `<date>: re-check <n> found`. **A second reader only for a blocker or major**,
   on those items only (pass 2, > The read-only QA check); never for minors, wording or judgment items, and never a
   pass 3. What is still open after it goes to the lead in one list, each with the fix you propose, and the lead's
   word decides: fix them and prove each with its check line (each becomes `fixed`), or accept them (each becomes
   `decided`, the lead's word its reason; the P5 QA run cell then ends with `accepted by the lead <date>: <IDs>`,
   which gate.py takes like `<date>: 0 found`: only the cell's last entry counts).
5. A new full run only when a change touched most of the theme (a refactor, a new starter, a CSS rebuild that moved
   most rules): say why on the board.
6. Then launch prep (runbook, htaccess-live.txt, editing guide) and the stop report asking for the go-live.

<!-- qa-loop:start (SKILLS-RELEASE-53, the same block in cwp, figma, landing; tests keep the copies equal) -->
**One reader pass, then scripts.** Pass 1 is the full run and the only reader sweep; it finds 0: QA 0. Otherwise one
fix pass, its fixes re-checked by the scripts. A pass 2 (a new read-only reader) only when pass 1 found a blocker or
major: it reads only those items (by ID) and what their fixes touched, nothing else; minors get no reader. A finding
marked `decided` in the fix pass was logged after pass 1 started: it stays on the list, with its reason. Then stop:
what pass 2 still finds goes to the lead in one list, each with the fix you propose, and the lead's word decides: fix
them and prove each with its check (no further reader), or accept them (each becomes `decided`, the lead's word its
reason).

**QA in the background**: while the reader runs, draft the stop report (after go-live, the report too); show nothing
as done before the loop ends (QA 0, or the lead's word on the last list). A finding updates the drafts.
<!-- qa-loop:end -->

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
| Code | `php -l`, PHPCS clean (escaping helpers registered, no blanket ignores; the full run and docblocks above), the duplicate function check, every output escaped, globals prefixed, no notices in debug.log, no console errors | `check-section.py`, the theme's composer scripts; debug.log |
| Code quality | Tokens, not one-off values (the search finds 0 in what the build wrote); no copied block over about 10 lines (zoho-command-center's `dup_check.py` when installed); no option or wrapper nobody asked for; one job per function and file, JS enqueued; only used kit files and helpers ship; sections under about 15 fields and 300 lines (self-check.py `size`); no task or ticket IDs in comments; `npm run lint` passes | `references/build.md` > Code quality; the read-only check reads the changed files |
| Data | Seeder second run says "same" everywhere | Tools > Seeder |
| Forms (P3 on) | Every form posts with JavaScript off, 303 to /thank-you/, branded HTML email and auto-reply, honeypot and reCAPTCHA; a leads portal only if the settings name one (`references/leads-portal.md`); each lead email meets `references/forms-email.md` > The lead-email standard: pass/fail lines (a paid "Test" lead and a "Direct" one; the eleven columns and the new ones in CFDB7); a kit-default form passes form-layout.mjs | `forms-check.py <form page> --mail-dir _setup/mail` (the 303 without JavaScript, the branded email and auto-reply, both leads, one run per form page); `lead_email_check.py` on any saved email; by hand if it cannot run: curl with JavaScript off and the local mail in `_setup/mail/` |
| SEO (P4 on) | Titles, descriptions, canonicals, robots, theme-color, viewport, icons, og and twitter tags and every JSON-LD value equal to the source, with the same HTTP status; /thank-you/ noindex; old URLs 301 | `tests/parity/seodiff.py <source> <local url>`, `curl -I` (`curl.exe -I` in Windows PowerShell) |
| Security (P4 on) | No secrets in files, private files 403, REST users hidden, file editing off, nonces and capability checks | `live-qa.py --hidden` style checks locally, a code read |
| Speed (P4 on) | LCP preload and fetchpriority, sized srcset, nothing lazy above the fold, reserved media space, deferred JS; local Lighthouse not below the source | `references/seo-security.md` > Performance |

## QA scope: fixed before pass 1

Before the first QA pass, write the QA scope on the board (BUILD-MAP.md > QA findings, the `QA scope:` line): the
pages, sections or files the task changed or named, plus the shared parts those changes touch (header, footer, a
template, a shared include or stylesheet). A full build's scope is the build's pages: the whole task. A change after
launch: only what it changed and what that shares.

<!-- qa-scope:start (SKILLS-RELEASE-53, the same block in cwp, figma, landing; tests keep the copies equal) -->
- Every QA pass, re-check and read-only reader checks only that list.
- Connected work: work connected to the task that we can do ourselves (no client, SEO team or CXM needed) is done
  inside the task, even when it is not badly needed (fewer edit rounds). Seen at the plan: list it under its own plan
  heading "Connected work", so the go covers it. Seen after the go, small and reversible: do it, log it in notes.md and
  in the report under "Connected fixes". Big, live-risky or needing a new decision: RE-PLAN first. Not connected:
  not reported (lean rule 1), unless serious or major (one line). Needs the client, SEO team or CXM: the comment or
  reply draft. A hacked site or malware: unchanged.
- Anything else found outside it is not reported (lean rule 1): never into a fix pass, never into an option that
  grows the task; a serious or major one (a hacked site, a broken page, a security hole) is one line to the lead.
  Paperwork (task-file wording, file layout, log style) is never a finding.
- QA readers keep their scope lock (they report; they never fix). The task tab may take a connected item a reader
  named into its fix pass when it is small and reversible; its script re-checks it like any fix.
- No "A or B" option that adds scope: take the in-scope path yourself and list the rest as a follow-up.
- A fix pass never adds pages to the scope (a connected item above is logged as a connected fix): one reader pass;
  a second only for a blocker or major, on those items only.
<!-- qa-scope:end -->

## Responsive QA: three widths

<!-- qa-widths:start (SKILLS-RELEASE-53, the same block in cwp, figma, landing; tests keep the copies equal) -->
Three widths, no other breakpoint sweep: **1440** (desktop), **768** (tablet), **390** (phone; a Figma source: its
mobile frame's width, often 375), for the pages in the QA scope, in this order:

1. **One DOM run** for every page and width at once (its command below). Each FAIL line is a candidate: the
   screenshot confirms it. Tap targets, one rule: under 24x24 px is a hard fail (WCAG 2.2 AA, what responsive.mjs
   and check.mjs test); under 44 px is a look note only, never a fail.
2. **One screenshot per page per width**, scaled down (about half size), read once for "does it look right":
   layout, spacing, order, anything overlapping, text too small on the phone, stretched images. Never a screenshot
   per section or per breakpoint.
3. **Re-check passes** look again only at the pages that changed.
<!-- qa-widths:end -->

The DOM run: `node _plan/tools/report/responsive.mjs --base <local url> --route / --route /about/ --out
_plan/logs` (`--widths 390,768,1440` is the default; `--section <slug>` keeps one section). Rows: horizontal
overflow (the selectors past the edge), clipped text, text over an image under 4.5:1, tap targets under 24x24 px;
one line per FAIL, the JSON in `_plan/logs/responsive.json`; exit 0 none, 1 rows, 2 could not run (run its FIX
line). The menu opens and closes (`design-check.mjs --states`); no console errors. Re-check passes find the
changed pages with `changed-routes.py diff`.

**QA sized to the task**. The build's full run (P5) stays the one full sweep at 1440, 768 and 390. A change after launch
that is a page or content on an existing template (no layout, template, CSS, header or footer change): 1440 and 390
only, about 15 tool calls for the reader. A layout, template, CSS, header or footer change: 768 too, about 40. A
whole build or another L task: about 80. The reader's brief names the size (> The read-only QA check).

The 1:1 evidence stays in numbers, at the same three widths: the parity diffs of the golden master against
WordPress (`check-section.py`, `parity.mjs`, `region-check.mjs`: pixel share, text, DOM; the same site before and
after, no image opened unless a row fails). **No pixel-perfect pass by default:** the breakpoint sweep
(`breakpoints.mjs`: every CSS breakpoint and 1 px past it, `breakpointsFromCss` in parity.config.json) and reading
diff images run only when the brief or the developer says pixel-perfect.

**The DOM snippet (0.19.0)** is now `responsive.mjs` (figma-to-wordpress owns it; this kit carries the same file).
Without Node, the browser tool's JavaScript can still read the same rows from the page by hand.

## The read-only QA check

Full path: each phase QA run (P1 to P4) and the P5 full run end with one fresh, read-only check; fast path: one
reader only, at P5, after the full qa-fast run (`references/phase-steps.md` > The two paths). Scope of findings:
the task's change only; report only what breaks a check, the plan, the source or a hard rule. Unrelated minor
findings are not reported; paperwork (task-file wording, code comments, style, Info-level items) is never a
finding. A pass 2 (a blocker or major only) re-checks only those items plus `scripts/checks.py`
(zoho-command-center) where the task has a task folder; a one-off script that already ran gets no QA pass.

The reader never saw the build, so the author never approves their own work: a subagent run in the background where the tool has them (a cheaper model is allowed for this read-only
reader, never in an L task: a whole conversion is L), else a new chat with the same brief. The chat that built it never stands in.
It reads the numbers first (the scripts' summaries, `report/design-check.json`) and opens images only for failing
rows. It reads, runs read-only commands and reports; it changes nothing.

- **Proves, not repeats**. First it proves the evidence it is given is real: each script summary or JSON
  (`report/design-check.json`, the parity output, the self-check) and each `Pass|Fail` line of the phase: the output
  exists and says what is claimed. Weak evidence: no output, a check that cannot fail (a hard-coded pass, a compare
  that strips what it compares), output that does not match the line. Then it re-runs only the risky items (forms,
  payments, tracking, SEO tags, the live status), every weak line, the visual check and speed, and one or two strong
  lines of its own choosing as a sample. A sample that does not reproduce is a finding, and then it re-runs
  everything. Never a claim taken on trust.
- **Pass 2 only for a blocker or major**: it checks only those findings (by ID) and what their fixes touched.
  Anything else it notices is not reported, unless serious or major (a broken page, a security hole): one line.
- **Decisions for the lead, not findings**. A `decided` finding or a decision on the board
  or in PLAN.md logged before the QA pass started, and a wording, tone or other judgment item that breaks no rule,
  check or source line, go under "Decisions for the lead", one line each (what, where it is logged, what the source
  says): never a finding, no fix loop. Still a finding: a decision that breaks a hard rule, security, a form or the
  page; one logged after the pass started; source text not copied 1:1 with no logged decision.
- **Not checked**: the reply's "Not checked" line names what was not run and any assumption the result
  rests on (e.g. "live files judged from the page output"); no list of the files read.

Brief it in a few lines:

```
Read-only QA for <site>, phase <P>, path <fast | full>, pass <1: full run | 2: re-check of pass 1's blockers and majors: IDs>. Do not change any file, setting or database.
QA size: <full run: 1440, 768 and 390, about 80 tool calls | a page or content on an existing template: 1440 and 390, about 15 tool calls | a layout, template, CSS, header or footer change: 1440, 768 and 390, about 40>.
Read: BUILD-MAP.md (Pages, QA findings), _plan/PLAN.md, report/design-check.json (if run), checks.md (fast path: the qa-fast lines), and the files this phase changed: <list>.
Check them against the QA checklist in <kit>/references/qa-run.md (the rows for this phase).
QA scope (check only this; nothing outside it, never searched for; a serious or major one you happened to see in one line): <the QA scope line>.
Script results are in: <parity output folder>. Local site: <url>.
Prove each script summary and Pass|Fail line first; re-run only the risky, weak, visual and speed items and a sample (<kit>/references/qa-run.md > The read-only QA check).
Scope of findings: the task's change only; report only what breaks a check, the plan, the source or a hard rule. Unrelated minor findings are not reported; paperwork (task-file wording, code comments, style, Info-level items) is never a finding. A pass 2 (a blocker or major only) re-checks only those items plus `scripts/checks.py` (zoho-command-center) where the task has a task folder; a one-off script that already ran gets no QA pass.
Reply with findings first, one line each: where | what | blocker, major or minor. Nothing found: "0 found".
Then, one line each: Decisions for the lead; Not checked (with any assumption the result rests on). No list of the files read.
```

Add its findings to the list (no duplicates of the scripts' findings). Without subagents: a new chat with the same
brief.
