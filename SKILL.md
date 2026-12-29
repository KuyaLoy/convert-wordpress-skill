---
name: convert-to-wordpress
description: Converts any existing website (plain HTML, Next.js, React, Astro, Vue and other stacks) into a 1:1 WordPress site with the same design, URLs, SEO and tracking, every page editable in ACF PRO and every form in Contact Form 7. Phase by phase with QA after each, one fix loop until QA finds 0, then go-live, live QA and the report. Use whenever a site built outside WordPress has to be rebuilt in WordPress, for requests like "convert this site to WordPress", "move or migrate my website to WordPress", "rebuild it in WordPress", "HTML (or Next.js, React, Astro, Vue) to WordPress", "make the site editable in WordPress" or "WordPress conversion". Not for: a Figma design (figma-to-wordpress) or a single landing page (landing-page).
license: GPL-2.0-or-later
---

# Convert a website to WordPress, 1:1

The site exists (code, a build, or live). Rebuild it in WordPress so it looks and behaves the same at every screen
size, keeps every URL and SEO signal, and editors change everything in wp-admin (content in ACF PRO, forms and
emails in Contact Form 7). SEO standard and PageSpeed Insights aimed at a pass (a target, not a must), for any stack,
business, country and language.

**Open first:** Start: intake below. Not in Claude Code (Codex, Antigravity, T3 Code, others):
`references/agents.md` > Per tool.

**The yardstick for every choice:** fast, quality, best practice, low usage, straightforward: seen from the
client's side. The client is usually not technical: what they see, read, edit and receive must be simple and plain.

## The kit

Paths are relative to this file's folder: `references/` (the guides: read only the one you need), `scripts/` (the
tools; `new-site.py` copies them into `_plan/tools/`), `assets/` (templates). The developer's defaults:
`~/.config/convert-to-wordpress/profile.local.json` (outside the skill), from `profile.example.json`.
No `scripts/` next to this file (a copy saved in a chat app)? Ask the developer where their clone of
https://github.com/KuyaLoy/convert-wordpress-skill is (none: clone it).

| Read (in `references/`) | When |
|---|---|
| `phases-and-qa.md` | At the start of every phase (the core: phase rules, gates, stops, context) |
| `phase-steps.md` | The two paths, what each phase must prove, each phase's steps (one section) |
| `qa-run.md` | At a QA run: the fix loop, the checklist, scope, three widths, the reader's brief |
| `progress-page.md` | Before the first render of the progress page; RUNNING and the chat title |
| `wordpress-essentials.md` | The WordPress rules in one page |
| `setup.md` | Intake, the database, WordPress in one go, the starter theme, the plugins |
| `source-types.md` | Studying the source, the golden master for each stack, Tailwind, languages |
| `build.md` | P1 and P2: CSS, head, ACF, media, templates, the seeder, parity checks |
| `forms-email.md` | P3: Contact Form 7, the email, spam protection, the chat (`leads-portal.md` only if the settings name one) |
| `seo-security.md` | P4, and the security basics from P1 |
| `launch.md` | Go-live with Duplicator, the go-live finish, changes after launch |
| `qa-report.md` | Live QA, test leads, the report, the task comment |
| `handover.md` | After live QA: the client pack |
| `gotchas.md` | Before anything risky (search it for the step's word). Add every new lesson there |
| `agents.md` | Each agent and tool; beginner mode; fewer tokens; subagents and builders |
| `scripts.md` | Every script, when this file does not name the one you need |
| `glossary.md` | Plain-word meanings for newcomers |

<!-- lean-rules:start (same block in every skill; tests keep the copies equal) -->
## Lean rules (every task type; they win over this skill's longer steps)
1. **QA scope = the task's change.** Fix only findings connected to the task. Never report unrelated minor
   findings to the lead (no "Findings (not touched)" list); a serious or major one (hacked site, broken page,
   security hole) still goes to the lead in one line. Paperwork (wording, file layout, log style) is never a finding.
2. **Check while building.** The task's script checks run after each section or page and are fixed on the spot;
   checks.md holds the scripts' pass/fail lines (`checks.py run`), 30 lines or fewer for S and M.
3. **A fresh reader only for risk**: a layout, CSS or design change, more than one template, forms, tracking or
   payments, a go-live, a conversion (once, at the end). None for text, image, embed or verbatim copy on an existing
   template, a follow-on page from a proven kit, or an S task. One pass; its fixes are re-checked by scripts; a
   second reader only for a blocker or major. A batch of pages gets one reader.
4. **Show the look before QA**: when the look changes, the lead gets the 1440/390 screenshot pair (and the brief's
   reference page) before QA, not with the Zoho draft.
5. **Ask once, at the start**: access (cPanel, WP admin), the end target (staging or live), the design reference.
6. **One go** covers building and publishing an S or M change once its checks pass; the Zoho draft OK stays.
7. **Backups scoped to the change**: a post export and revision ID, a file copy; a database dump only for global
   or bulk work.
8. **Context**: the window is 400k, the max and the default; heads-up at 60% (240k), then the clear is
   offered with the lead's next answer; past 80% (320k), checkpoint and clear at the next safe point (60% and 80% of a
   smaller window). Long output goes to a log; no subagent works past 250k.
9. **Never end a turn on your own shell job.** Long commands run in the foreground with a time limit and stdin
   closed (`< /dev/null`); a backgrounded command is read in the same turn and stopped when it shows no new output
   for 2 minutes. "Waiting on" always names a person; RUNNING is only for your own subagents.
<!-- lean-rules:end -->

## Rules (always)

1. **1:1 above all.** The golden master (the site exactly as visitors get it) is the design. Copy its markup and
   CSS; fields replace content, never structure, classes or order. The diffs decide, not the eye.
2. **Static first, then dynamic.** Every section is copied as static HTML and diffed to zero before it gets fields.
3. **The task decides.** The task tracker's requests are the scope; where they differ from this skill's defaults,
   the task wins. Connected work we can do ourselves is done inside it (qa-run.md > QA scope). Campaign and landing
   page URLs never change.
4. **Two gates, then straight through.** The developer's **Plan OK** covers every download and install the plan
   lists, so setup runs in one go. Ask first only for what the plan did not list, a delete outside a fresh install,
   and every live step (one at a time); the **Go-live** is the second gate. Decide what has a sensible default and
   list it in the stop report.
5. **Never type a password, licence key or API key**; the scripts handle the two exceptions and never print them:
   the local admin password (profile `local_admin`, local sites only) and ACF PRO's key (profile `acf_pro_license`
   into each local wp-config, or the developer pastes it; live only if they choose). Live admins get their own
   strong password, typed by the developer; reports say `[PASTE PASSWORD HERE]`.
6. **One phase at a time; QA only logs.** Each phase ends with its QA for the path (> Size: fast or full): full,
   the findings in one list on the board; fast, the phase's qa-fast lines. Nothing is fixed before the fix loop
   except a blocker (the site breaks, or the next phase cannot start). `gate.py` opens the next phase (fast: P3,
   P4 run beside P2).
7. **Manual steps** for the developer (wp-admin, the host panel, Duplicator): one at a time, then wait for "done".
8. **Handoff files** (`handoff.md`, `ai-handoff-summary.md` at the project root): update both at milestones (Plan
   OK, a phase closed, go-live, done, blocked) and at the session end. A new session reads the summary first.
9. **Private:** BUILD-MAP.md and its board page, `_plan/`, `_setup/`, the handoff files. Anything for the client or
   a stakeholder: plain language, verified facts only, no phase or step numbers, files as PDF.
10. **Read only:** the source folder and the golden master. Build or `npm install` only in a copy.
11. **Code:** every global prefixed (`<prefix>_`); PHP 8.1 to 8.4; escape at output, sanitise input, nonces and
    capability checks; after every PHP save `php -l`, PHPCS and the duplicate function check. What the build writes:
    tokens, never one-off values; DRY (no copied block over about 10 lines); KISS (no option or wrapper nobody asked
    for); SOLID's S (one job per function); only what the site uses; JS enqueued; comments say why, never a ticket
    ID. Every phase gate: PHPCS (escaping helpers registered, no blanket ignores) and `npm run lint`
    (`references/build.md` > Code quality).
12. **Live:** surgical changes only, a rollback copy of every replaced file, PHP files complete before upload,
    theme zips with 0644 files and 0755 folders.
13. **Replies** follow the profile's `level`: `new` = plain words, each term explained once
    (`references/glossary.md`), exact clicks, the `Next:` line (rule 15) in plain words at the end; `developer` =
    short (asked at intake).
14. **Spend less:** read the summary, not whole files; never node_modules, minified, vendor or lock files; scripts
    copy markup and print summaries; screenshots: cropped failures, QA's one per page and width. Context (lean rule
    8; read inside long steps too): 240k a heads-up line; past 320k checkpoint at the next safe point and give the
    continue line (phases-and-qa.md > Context and new chats). No meter: checkpoint at every page and phase end.
15. **Never stop silently.** Every turn that ends without the work going on (a phase closed, a part done, a
    checkpoint, a pause, a block, waiting for a go or a manual step) ends with a short stop report, never a bare
    status: what was done, the state, every decision taken on your own (with the default chosen), and last
    `Next: <step> — waiting on <who>`; where it goes: phases-and-qa.md > The stop report. Subagents report upward;
    nobody waits unreported.
16. **Kit files as shipped; checks with their output.** Kit files are copied with the prefix swap only
    (`new-site.py`); any site change to one is listed with the file, the change and why in the task's notes.md
    (else handoff.md > Changes Made). A check is reported only with its output (the tool's OK or FAIL line and
    counts, pasted), never "passes", "seeded" or "0 private" from memory.
17. **Leads: CFDB7 only.** Leads are stored only by Contact Form CFDB7, on live. Never create a database table,
    custom post type, option rows, files or an admin page of your own for enquiries or submissions; local mail
    capture (_setup/mail) is local only. `self-check.py` flags it (`lead-storage`).
18. **Long output to a log.** Output over about 50 lines goes to `_plan/logs/`; the chat and reports get the
    command, result line, failures and log path. Compact flags: `references/agents.md` > Spend fewer tokens.
19. **1:1 build:** never load or follow impeccable, unslop-anything or hallmark; the source design is the spec.
    security-and-hardening is welcome for forms and uploads.

## The phases

One agent leads the whole site (the fast path adds up to 4 builders). No role-play team: the old roles are the QA
checklist (`references/qa-run.md`).

| Phase | What | Ends with |
|---|---|---|
| P0 Plan | Intake, study the source, the path, plan documents, the board | The developer's **Plan OK** |
| P1 Setup | WordPress, plugins and theme in one go; golden master; 1:1 CSS; ACF; header and footer; seeder | QA logs |
| P2 Pages | Every page, section by section | QA logs |
| P3 Forms and email | CF7 forms, branded emails, thank-you, spam protection | QA logs |
| P4 SEO, security, speed | SEO plugin, schema, old URLs, ARIA, hardening; `seo-ready` per template and before go-live | QA logs |
| P5 Fix and QA loop | One full QA run (fast: full qa-fast, then one reader); one fix pass, each fix re-checked by its script; a second reader only for a blocker or major; launch prep | The developer's **Go-live** |
| P6 Launch and live QA | Live, live QA, the report and the client pack | Done |

**QA per phase, full path** = the self-check first (`self-check.py`: the build fixes what it finds before QA
starts) + gate.py + the parity, SEO and design checks + one fresh read-only check against the QA checklist (a
subagent, else a new chat; a cheaper model allowed, never in an L task). Fast path: the phase's qa-fast lines and
`gate.py --fast`, no reader. Findings go in BUILD-MAP.md "QA findings" (`open` > `fixed`
after a re-check, or `decided`).
**All rules at the plan** (forms and where leads go, placeholders, the live plugin checklist, a leads portal only
when the profile names one): phases-and-qa.md > All rules at the plan.

```
python3 _plan/tools/build-map/gate.py BUILD-MAP.md           # 0 may close, 1 open items listed, 2 a rule broken
python3 _plan/tools/build-map/gate.py BUILD-MAP.md --close   # opens the next phase (fast path: --fast --close)
python3 _plan/tools/build-map/render.py BUILD-MAP.md _plan/progress.html   # progress page + progress.json
```

Write `ok <date>` in "Developer gates" only after the developer says it in the chat; after `--close`, rule 8. The
progress page, RUNNING (only while its own subagent works, never a shell job) and the chat's state in its title:
`references/progress-page.md`.

## Size: fast or full

start.py writes site.json `path`. **Fast** = 15 templates or hand-built pages or
fewer (generated pages = one template plus data), no shop, no member login, one language; anything else **full**.
The developer's "full path" wins (`start.py --path full`, kept on later runs).

- **Fast:** intake asks everything once; setup in one go; up to 4 builders in parallel, one owner per file (layout,
  pages, forms, SEO), each running check-section.py, self-check and lint on its own files while building;
  `qa-fast.py --only <the phase's checks>` and `gate.py --fast --close` close P1 to P4, no phase reader; one full
  qa-fast before P5, then one fresh reader while the tab drafts the report and staging package; one fix pass, each
  fix proven by its check line; a second reader only for a blocker or major, on those items only; then the staging
  package, staging quick QA, the task comment draft. The Go-live stays its own gate.
- **Full:** the phases above, a fresh reader after each (a site this size is lean rule 3's risk).

Steps: `references/phase-steps.md` > The two paths.

## Start: intake

Open `references/phase-steps.md` > Start: intake. Existing: the summary, gate.py, the Next action. New:
`doctor.py`, `start.py` (it sets the path), `new-site.py --plan-only`; ask once, in one batch, what is open
(setup.md > Intake: where the build ends, the staging host, access, the design reference).

## What each phase must prove

At each phase start: `references/phase-steps.md` > What each phase must prove, then the phase's heading. Each
item is `Pass|Fail | item | evidence` (pasted output, rule 16), none Fail; the evidence comes from the scripts
(check-section.py, forms-check.py, seodiff.py, live-qa.py, speed.py).

## Done means

Every route 1:1 and editable; forms, emails, tracking and the conversion proven on live; old URLs redirect;
installer and private files not public; any ACF PRO licence active, the fields menu visible; the live plugin
checklist ticked (RUNBOOK section 4); QA found 0 before go-live; every phase closed through gate.py; the board,
handoff files and gotchas current; the report PDF, client pack, task comment and stakeholder message handed over.
