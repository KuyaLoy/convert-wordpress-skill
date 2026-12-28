# Scripts at a glance

Paths are relative to the skill folder; in a project the same tools are in `_plan/tools/` (the parity tools in
the theme's `tests/parity/`). Every Python script is standard library only (Python 3.9 or later) and runs from any
shell: PowerShell, cmd, Git Bash, a Mac or Linux terminal. Use the `python3` command doctor.py printed (often
`py -3` on Windows). The Node scripts need Node.js 18 or later and Playwright with Chromium.

| Script (in the project: `_plan/tools/...`) | Does |
|---|---|
| `scripts/doctor.py` | This computer: tools, the local WordPress app, where to build (`--json`) |
| `scripts/start.py` | The intake in one call: new-site.py --start, get-source.py (the copy) and analyze-source.py (the study) |
| `scripts/start.py` (size switch) | site.json `path` `fast` or `full` and `path_counts`: fast = 15 or fewer templates and hand-built pages (5+ pages in one folder or a dynamic route = one template), no shop, no member login, one language; `--path fast\|full` is the developer's word |
| `scripts/get-source.py`, `analyze-source.py` | The working copy (clone, zip, folder or a capture); the study of it (`--sections`: each page's sections in order) |
| `scripts/new-site.py` | `--plan-only` for P0; then prepares the starter theme and copies the kit in: the Quote Form (seed example, pop-up, lead-form part, Theme Settings tab) only with site.json `"quote": true`, the chat's seed example only with `"chat"`; the seed examples' hashes in `_setup/seed/examples.json` (Run all skips a step while its file is still the example); on _tw a lint block with browser globals for `theme/assets` and `theme/js` |
| `scripts/snapshot-routes.mjs` | Rendered HTML of every route, for client-rendered or server sources |
| `scripts/setup/setup.py` | P1-01 in one call: database, get-wordpress, make-wp-config, serve-wp (if needed), install-wp |
| `scripts/setup/install-wp.py` and the others | Install, admin, settings, plugins; the steps one by one when one needs repeating |
| `scripts/report/text-check.py` | The docs' grep checks in Python, for any shell: `fill` (report), `plain` (client pack), `dupes`, `oneoff` (self-check), `placeholders` |
| `scripts/report/leads-check.py` | With a leads portal in the profile: its endpoint and key with a GET (stores nothing; the key never printed) |
| `scripts/launch/lead-source-plugin.py` | Form attribution (the lead email's intent line and two sections, the CFDB7 columns) as a must-use plugin for a WordPress site the kit did not build |
| `scripts/report/branding_check.py` | Shared by self-check.py and live-qa.py: the footer's agency badge and the branded CF7 email and auto-reply (not run on its own) |
| `scripts/report/forms-check.py` | P3, local only: each CF7 form on a page posted without JavaScript (the 303 to /thank-you/) with the Test tags and again with none, then the branded email and auto-reply and the lead-email standard in `_setup/mail/`. Finds forms by wpcf7-form, CF7's _wpcf7 field or the site's form_class; each no-JS post carries the Referer a browser sends (redirects followed, Referrer-Policy applied) and a NOTE says when the ad tags are lost |
| `scripts/report/lead_email_check.py` | The lead-email standard on saved emails from any platform (.html, .eml, a dry-run file or JSON; `--expect paid` or `direct`); forms-check.py imports its checks |
| `scripts/report/speed.py` | PageSpeed Insights through its API: score, LCP, CLS, INP per URL, mobile and desktop (key optional in `PSI_API_KEY`); exit 2: use pagespeed.web.dev |
| `scripts/report/live-qa.py` | Live QA in one run: pages, old links, host rules, private files, certificate, search engines, WebP, the page cache, comments off (one empty POST), assets, mixed content, og:image, form attribution, SEO vs the source (`--source`) |
| `scripts/report/form-layout.mjs` | A lead form against the form layout standard at 1280 and 390 wide: labels above, fields per row, full-width message, 16px inputs, focus and error states |
| `scripts/report/responsive.mjs` | QA's responsive rows in one call per site: overflow, clipped text, contrast over images, tap targets (`qa-run.md` > Responsive QA) |
| `scripts/launch/plugin-versions.py` | Go/no-go: each plugin zip in the profile's folder with its version and file date |
| `scripts/report/plugin-check.py` | The plugins per environment (local, staging, live) against the kit's list, no update left (`--themes`, `--core` too); `--done`: Duplicator gone and Wordfence active, the last go-live check |
| `scripts/acf/build_field_groups.py`, `sync.php` | ACF JSON, stable keys (`--check`); database sync |
| `scripts/seed/export.mjs`, `export-pages.py` | Static content into `_setup/seed/` for Tools > Seeder |
| `scripts/seed/originals.py` | The best original of each image for the Media Library (never the source's WebP when a JPG or PNG exists), and the sharpness list `sharpness.md` (no upscaling: stated in the report and the comment draft) |
| `scripts/build-map/gate.py`, `render.py`, `live.py` | The phase gate; the private progress page, static and live (the database rows) |
| `scripts/build-map/gate.py --fast [checks.md]` | The fast path: P1 to P4 close on the phase's qa-fast PASS lines in checks.md, no phase reader; P5 also needs every qa-fast check PASS |
| `scripts/report/qa-fast.py` | The fast path's integration gate in one call: code, seeder, parity, page-states, placeholders, forms, seo, private-files, self-check; one `PASS\|FAIL <check>: <summary> [log: _plan/logs/...]` line each (`--only`, `--list`, `--dry-run`); a check listed in site.json `qa_fast_skip` (a build with no source site, with its reason) prints `SKIP <check>: <reason>` and is not run |
| `scripts/report/nova-ready.py` | After the move: what Nova's bridge needs on live (REST API, application passwords, the recovery endpoint when the profile or `--recovery-path` names it, `--wp`/`--user`: the Administrator role); GET only, no login; the lead confirms the connection |
| `scripts/report/self-check.py` | Before every QA run: the classes a build catches itself (instructions, with the developer-word list it shares with build_field_groups.py in `scripts/acf/dev_words.py`, casts, guards, dead code, launch files, lead storage of its own; `img-dims`: an `<img>` without width and height in a theme template, with `--url` the home page too; `comment-id`: a ticket or task ID or a phase or step label in a code comment; with `--wp`, unknown global-value tokens) |
| `scripts/parity/` (the theme's `tests/parity/`) | `check-section.py` (one call per section), pixel, text, SEO and DOM diffs, `seodiff.py` (every head meta tag by name=, property= (og:*, article:*), http-equiv and charset, plus canonical and the JSON-LD values; a missing tag reads `"<missing>"`, an empty one on WordPress is `<key> (empty)` even when the source's is empty too), `masks.mjs` (site.json `parity_masks`: selectors hidden, rectangles painted, per route), `changed-routes.py` (what a fix pass changed), `design-check.mjs` (states, motion, long content), `long-content.php`; mirror and server for cloud runs |
| `scripts/update.py` | Updates this skill from GitHub (`--check` only looks); `/update-convert-wordpress-skill` runs it |
