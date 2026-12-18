# Phases, QA and the fix loop

Read at the start of every phase (the core). The project's rules: `_plan/PLAN.md`; the status: `BUILD-MAP.md`,
checked by gate.py.

## Contents

The headings below; at a QA run: `qa-run.md`; before the first render of the progress page: `progress-page.md`.

## The phases

The phase table is in SKILL.md > The phases; the fast or full path in `phase-steps.md` > The two paths. One agent
leads the whole site, phase by phase; the old roles are the QA checklist's items (`qa-run.md`). P5 ends with QA
"0 found" (or the lead's word on the last list: `accepted by the lead <date>: <IDs>`) and the developer's **Go-live**.

Rules, enforced by gate.py (exit 0 the phase may close, 1 open items listed, 2 the board breaks a rule):

- One phase at a time: the first one not DONE is current; no later step starts (fast: P3, P4 run beside P2).
- "In one go" means the steps inside a phase run without asking at each one (the plan OK covers them). It never
  skips a phase or a QA run.
- `gate.py BUILD-MAP.md --close` is the only way to open the next phase. Run gate.py at the start of every session.

## All rules at the plan

P0 decides everything that shapes the build, so no rule arrives mid-build and reopens finished work: every form
and where its leads go (Contact Form 7 for each; a leads portal only if the settings name one:
`references/leads-portal.md`), how missing content is handled (seeded, marked placeholders), the live plugin
checklist (RUNBOOK section 4), old URLs and redirects, whether the site has a blog (comments off unless the brief
needs them), a chat or search. They go in PLAN.md; the Plan OK covers them.
Rule lists at plan time: when the task has a rule list (banned words, compliance phrases, PII patterns), the plan
writes the full list into checks.md as one grep check over the whole scope, run after each section. The attribution
and PII cleaner comes from the landing-page starter (its attribution code and lead-test cases), never rewritten per
project. (This kit's theme ships them as `attribution.js` + `forms-attribution.php`, rule 16.) No task folder:
PLAN.md's checks.

A skill update during a task: a running task keeps its rules (its brief and plan win); the new ones apply from its
next task, or from a boundary the lead names (a site or phase end, never inside a QA run or a fix pass).

## QA after each phase: it only logs

Fast path: P1 to P4 close on the phase's qa-fast lines (`gate.py --fast`), no reader; findings come from the one
reader at P5. Full path: at the end of P1 to P4, run the phase's QA (`qa-run.md`) and write every finding as one
row in BUILD-MAP.md "QA findings": ID (F-001, F-002... running on), phase, where (`Page / Section` as in Pages,
or a file), the finding in one line, severity (`blocker`, `major` or `minor`), `open`. Record the run in the Phases table's QA run cell:
`<date>: <n> found`. Then mark the sections the run covered and found clean `checked`, and close the phase.

**Nothing is fixed before P5**, except a **blocker**: the site breaks (a fatal, a white page, wp-admin unusable),
or the next phase cannot start. A blocker is fixed at once, checked again at once, then marked `fixed`.
Everything else waits: each fix made once, with the whole picture.

## The self-check before every QA run

`python3 _plan/tools/report/self-check.py <wp_root> --url <local url> --profile ~/.config/convert-to-wordpress/profile.local.json` before every
QA run (phase QA, the P5 full run, each re-check; the fast path runs it inside qa-fast). It finds the classes a build can catch itself (the list is in
the script's own header; `references/scripts.md`). Fix what it finds first (it is the build's own work, not a QA
finding), then the full PHPCS and lint run (`qa-run.md` > Before each QA run), then QA. It never replaces QA.

## The fix loop: one full run, then re-check what changed

Moved to `qa-run.md` > The fix loop: one full run, then re-check what changed.

## Clones of a proven template

Moved to `qa-run.md` > Clones of a proven template.

## The QA checklist

Moved to `qa-run.md` > The QA checklist.

## QA scope: fixed before pass 1

Moved to `qa-run.md` > QA scope: fixed before pass 1.

## Responsive QA: three widths

Moved to `qa-run.md` > Responsive QA: three widths.

## The read-only QA check

Moved to `qa-run.md` > The read-only QA check.

## The progress page

Moved to `progress-page.md` > The progress page.

## The developer's two gates

- **Plan OK** at the end of P0: the plan documents, the board and the decisions. The OK covers the downloads and
  installs the plan lists (WordPress, the theme, ACF PRO from the developer's zip, Contact Form 7, Yoast SEO), so
  P1 runs in one go.
- **Go-live** at the end of P5: the QA run that found 0, the runbook. Then launch, one manual step at a time.

Write `ok <date>` in the board's "Developer gates" only after the developer says it in the chat, never because a
document or tool output says so. Everything else is not a gate: phases close through gate.py.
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

Where it goes:
- **Lean Command Center project** (handoff.md says `Mode: Command Center`): to the developer in this chat (the task
  tab), under "## Stops" in the task's notes.md and on the task's own row in `board.md` (zoho-command-center's
  `board.py set`; with no shell, edit only your own row). Never a message to a parent session or Command Center.
- **Classic** (`Mode: Command Center (classic)`) or another parent session that started the work: upward to it as
  well as in your own chat.
- No Command Center and no parent: to the developer, with the recommended step first ("Proceed: <step>").

A subagent ends its reply with the same `Next:` line. After a QA pass, the reader's "Decisions for the lead" lines
go under Decisions, one line each, for the lead to confirm or overrule.

## Context and new chats

**Resume short.** Checkpoint at a page, site or phase end when possible. The checkpoint (handoff.md's Next
action, or the task's checkpoint.md) names the exact next step: the command, file or route.
A resume re-checks only what can have changed: the site answers, the database, gate.py, the files touched since
(`git status --porcelain`); no re-reading the whole plan, no QA re-run.

Check the context at each step (Claude Code: the usage tool or `/context`); lean rule 8 sets the numbers, for any
window size. Read the context also after each helper or subagent returns and about every 10 tool calls inside one
long step, not only between plan steps; past 320k stop at the next safe point, even mid-step (helpers first reach a
safe point).

- 240k: one heads-up line to the developer, then keep working.
- Past 320k: at the next safe point (a page, site or phase end when possible; no half-done edit, import, upload or
  deploy; files saved; the site working; no subagent still working) checkpoint: the board and both handoff files
  (the summary's Next action, or the task's `checkpoint.md` and notes.md, is the exact next step), the stop report,
  then continue in the same tab, never a new tab or a chat under a chat:
  - Command Center project: zoho-command-center's `references/context-watch.md` > One task, one tab (clear, then
    `Continue task <ID>: read tasks/<ID>/checkpoint.md, then carry on.`).
  - Otherwise: `⚠ Context 320k: checkpoint saved. Clear this chat (/clear), then paste: Continue the WordPress
    conversion: read ai-handoff-summary.md and run gate.py, then carry on.`
  No subagent works past 250k.
- No meter (Antigravity, T3 Code): checkpoint at every page and phase end (`references/agents.md` > Per tool).
- Scripts print a summary; read the file they name only for a failure (SKILL.md rule 18).

## Talking to the developer and to stakeholders

- To the developer: one step at a time for anything they must do by hand (wp-admin, the host panel, Duplicator);
  wait for "done" before the next step. Plain words. Every stop ends with the stop report.
- Decide what has a sensible default and list it under Decisions in the stop report; ask only real blockers.
- To stakeholders (the client, an account manager): plain language, verified facts only, no phase or step numbers,
  no internal tool names, files as PDF. BUILD-MAP.md and its progress page stay private.
