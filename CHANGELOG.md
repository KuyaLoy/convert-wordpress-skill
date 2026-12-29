# Changelog

Every change to the skill, newest first. Versions follow [Semantic Versioning](https://semver.org); the format
follows [Keep a Changelog](https://keepachangelog.com).

## [Unreleased]

## [0.28.0] - 2026-12-29

### Added
- Lean rules (the shared block), rule 10 "Solid from the start": before the first edit, search every place and wording
  the change touches; finish one part at 390, 768, 1024 and 1440; click and Tab through it like a visitor; an apply
  script runs twice and its undo works, then live files match the local ones. The final QA only confirms.
- `references/phase-steps.md` > P2 Pages: the section check also runs `responsive.mjs` at 1024 while building; QA keeps its
  three widths.

### Changed
- `SKILL.md`: a shorter description and intro; repeats out.

## [0.27.2] - 2026-12-29

SEO is right from the first template: the `seo-ready` skill.

### Changed
- `SKILL.md`, P4: `seo-ready` (github.com/KuyaLoy/seo-ready-skill) runs on the first page of each template and once
  before go-live, in place of the SEO checks it covers. Not installed: this phase's own checks, as before.

## [0.27.1] - 2026-12-28

SKILLS-RELEASE-64 (item 64): the task comment says done.

### Changed
- `references/qa-report.md` > The task tracker: no question or "let me know" in the task comment; Search Console,
  indexing, sitemaps and rankings are never asked for, offered or claimed; small source images are stated, not asked for
  (`references/build.md` > Media, `scripts/seed/originals.py`, the report template and its "let us know" too).
- `assets/launch/RUNBOOK.template.md`: the live checklist checks that the sitemap answers; its Search Console steps are out.

## [0.27.0] - 2026-12-28

SKILLS-RELEASE-59 (items 59 and 60): big uploads by size, chosen in the plan.

### Added
- `references/launch.md` > The move: one table for the upload by size (upload tool, a tool that takes a local path, SFTP
  or SSH, server to server), with disk space before and sizes compared after. A 150 MB file was tested with
  chrome-devtools `upload_file` and Playwright on a local page.

### Changed
- `SKILL.md` > Lean rules (the shared block): rule 8 offers the clear from 240k with the lead's next answer, 320k stays
  firm; doubled words cut, so the block is shorter.

### Removed
- `references/gotchas.md`: the 10 MB line (serving the archive on 127.0.0.1 for the cPanel page), replaced by the table.

## [0.26.2] - 2026-12-22

SKILLS-FIX-57 (item 57): the agency badge stands alone.

### Changed
- `assets/theme/includes/login.php`: no "Website by" beside the agency badge (the image already says "Empowered by");
  `assets/theme/assets/login.css`: the strip centres the badge, no gap or text size left over.
- `references/build.md`: hard rule > The badge stands alone: no "Website by", "Site by", "Powered by" or "Built by"
  text beside the badge in the site footer, login page or emails; a design that has it loses it, named in the plan. The
  alt text stays. > The login page: a white badge needs a dark background there.

An existing site: remove the `<span>` with "Website by" from its theme's `includes/login.php`, the `gap` and `font-size` from
`.kitwp-login-footer` in `assets/login.css`, and any such text beside the badge in its footer.

## [0.26.1] - 2026-12-20

SKILLS-RELEASE-53 (finding 10, later part): one shared source for the QA texts copied across convert-to-wordpress,
figma-to-wordpress and landing-page.

### Changed
- **Three shared QA blocks**, word for word in all three skills between `<!-- qa-<name>:start ... -->` and
  `<!-- qa-<name>:end -->` markers, each pinned by its sha256 in the tests (like the lean rules block): `qa-scope`
  (the QA scope bullets), `qa-loop` (one reader pass, then scripts; QA in the background) and `qa-widths` (three
  widths, the DOM run's candidates, the tap-target rule, one screenshot per page per width, re-checks). A change to
  one copy fails its tests until all three change. Each skill's own lines (commands, paths, cross-references) stay
  outside the blocks.
- `references/qa-run.md`: the three blocks; the DOM run's command and rows follow the qa-widths block; step 4's
  `accepted by the lead <date>: <IDs>` cell is unchanged.

## [0.26.0] - 2026-12-20

SKILLS-RELEASE-50 (item 50): location / suburb pages at scale, a kit feature (off unless site.json says so).

### Added
- `includes/location-pages.php` (and its parts `location-pages-{words,fields,make,admin,seo}.php`, each under 300
  lines, inert when off) behind site.json `"location_pages"` (config.php `KITWP_LOCATION_PAGES`,
  `KITWP_LOCATION_BASE`, `KITWP_LOCATION_TYPES`): one page per page type x suburb, real posts. The client sees one
  menu in plain words, Location Pages (All location pages with a Web address column, Suburbs, Default text, Add
  suburbs); a one-type site opens its one Default text and never sees "page type".
- Default text vs this page: a page's empty box shows the Default text (grey on the edit screen, real on the site);
  typed = this page only, cleared = the default again; editing the Default text changes every page that kept the
  box empty. No switches, copies or reset button (Robin 2026-12-18 17:53).
- `{location}` (taught), `[location]` and `{suburb}` `{state}` `{postcode}` `{service}` join the kit's one token list on
  a location page: content, ACF, Yoast title, description, OG, X and the JSON-LD; `%%location%%` in Yoast's picker;
  the Default text's search description for pages without their own; a typo notice (`{locaton}`: did you mean
  `{location}`?).
- Add suburbs (paste lines, batches of 100), WP-CLI `locations import|generate|delete` with time and query counts;
  addresses from the type's pattern (`dental-{location}` at the root, a normal Page or blog post wins; an earlier
  pattern keeps its pages' addresses; richmond-vic for twins); bin = 301 (Redirection item plus a built-in lookup;
  removed on restore; a suburb takes its pages along); Service schema with areaServed; nearby-suburb links; Yoast
  sitemap. No autoloaded options; one read per request.
- `kitwp_loc_local()`: the suburb's local address, photo and review, printed by the example template.
- build_field_groups.py: the location page sections (`G('lp')`, an example to replace), Page settings and Suburb
  details groups, only with the feature; new-site.py fills the constants and ships `template-parts/location-page.php`
  only with the feature.
- references/build.md > Location pages (when, client screens, tokens, addresses, SEO and the doorway-pages policy,
  scale, WP-CLI, conversion); CONTENT-MODEL and phase-steps lines.

### Changed
- helpers-tokens.php: `kitwp_token_aliases()` ("kitwp_token_aliases" filter: names that also work in square
  brackets) and `kitwp_token_has()`; `kitwp_tokens()` and `kitwp_tokens_html()` use it. Without the feature nothing
  changes.

### Tests
- test_release_0260.py: wiring, off = no hooks, alias only for the location names, typo word, address rules, the
  builder's groups match the PHP's names, plain screen words, new-site's literal, docs. Measured on a local site:
  1,000 pages in 14.5 s (37,513 queries), 65 queries per page view at 6 or 1,127 pages.

## [0.25.0] - 2026-12-19

SKILLS-RELEASE-52 (item 52): room for complex tasks.

### Changed
- Lean rule 8 (the same block in zoho-command-center 3.11.0, convert-to-wordpress, figma-to-wordpress and
  landing-page; sha256 75462f20...): the window is 400k, the max and the default; heads-up at 60% (240k); past
  80% (320k), checkpoint and clear at the next safe point (60% and 80% of a smaller window). Subagents keep the
  250k cap.
- The context lines follow (240k heads-up, 320k checkpoint and continue line): SKILL.md, references/agents.md,
  references/phases-and-qa.md, the PLAN and ai-handoff-summary templates.

### Tests
- The lean block's pinned hash and the shared context text now pin 240k/320k (they fail on the
  old block).

## [0.24.0] - 2026-12-19

Two paths by size (fast for small sites, full as before), the lean rules every build skill shares, tighter QA
scripts and a cleaner starter kit. No file renamed, no command or option removed.

- **The fast path (new):** `start.py` sets site.json `"path"` (`fast` or `full`) and `"path_counts"`, with one
  `- path:` line saying why. Fast = 15 templates or hand-built pages or fewer (a dynamic route, or 5 or more pages
  in one folder, is one template plus data), no shop, no member login, one language; the developer's
  `--path fast|full` wins and is kept. New `scripts/report/qa-fast.py` runs the kit's own checks in one call (code,
  seeder, parity, page-states, placeholders, forms, seo, private-files, self-check), one `PASS|FAIL` line each
  (`--only`, `--list`, `--dry-run`); `gate.py --fast [checks.md]` closes P1 to P4 on those lines with no phase
  reader, and P5 also needs every check PASS. site.json `"qa_fast_skip"` (a build with no source site) lists the
  checks it cannot run, each with its reason: they print `SKIP` and gate.py takes that line only for them. New
  `scripts/parity/masks.mjs`: site.json `"parity_masks"` hides selectors and paints rectangles per route in
  `parity.mjs`. Docs: SKILL.md > Size: fast or full; `references/phase-steps.md` > The two paths (up to 4 builders,
  one owner per file, one reader at the end, one fix pass, the staging package and quick QA; the Go-live stays its
  own gate).
- **QA script gaps:** `seodiff.py` compares every head meta tag (name, property, http-equiv, charset), a missing tag
  reads `"<missing>"`, an empty one on WordPress is a finding. `self-check.py` adds `img-dims` (an `<img>` without
  width and height) and `comment-id` (a ticket, task, phase or step label in a code comment). `forms-check.py` finds
  forms by CF7's `_wpcf7` field or the site's `form_class` too (the kit's own forms were missed), and each
  no-JavaScript post carries the Referer a real browser would send (redirects followed, Referrer-Policy applied),
  with a NOTE when the ad tags are lost.
- **Starter kit clean-up:** the Quote Form (seed example, pop-up, lead-form part, Theme Settings tab) only with the
  new site.json `"quote": true`; the chat's seed example only with `"chat"`. Tools > Seeder > Run all skips a step
  while its seed file is still the kit's example (`_setup/seed/examples.json`); the step's own button still runs it.
  Local mail is file only by default (`_setup/mail/`, nothing sent; `kitwp_mail_to_file` false lets it go to the
  admin). Email images never WebP (falls back to the original PNG or JPG) and the email logo is width-bound.
  WordPress-Docs PHPCS clean, ESLint browser globals for the kit's JS on _tw, Duplicator and package.py leave out
  `board.md`.
- **Docs, the lean rules:** the shared lean rules block at the top of SKILL.md (QA scope = the task's change,
  checks while building, a fresh reader only for risk, ask once at the start, context in tokens, never end a turn on
  your own shell job). Rule 6 is path-aware; handoff files at milestones and the session end (rule 8); context: a
  heads-up at 150k, checkpoint past 200k at the next safe point, no subagent past 250k (rule 14,
  phases-and-qa.md, agents.md). One reader pass: one fix pass, each fix proven by its check line, a second reader
  only for a blocker or major (no pass 3, no "Seen after pass 1" list). Unrelated minor findings are not reported
  (no "Findings (not touched)" list). The shared QA texts (scope of findings, connected work, the readers' scope
  lock, the context watch) word for word in qa-run.md and phases-and-qa.md. Intake asks once where the build ends
  (staging archive or live), the staging host, access and the design reference (setup.md). New gotchas: WP-CLI
  with `< /dev/null`, background shell jobs, Referrer-Policy and redirects, email images, Run all and examples,
  _tw's ESLint globals, `img-dims`, `comment-id`, seodiff's extra Yoast tags. SKILL.md stays about its size
  (15,646 bytes): what each phase must prove moved to `references/phase-steps.md`. New
  `tests/test_release_0240.py`.
- **Fast path fixes:**
  - `qa-fast.py` forms finds form pages as `forms-check.py` does (CF7's `_wpcf7` field or site.json `form_class`),
    so the kit's own bare forms are posted, never passed unseen.
  - `qa-fast.py` finds WP-CLI on the PATH (`wp.bat` on Windows and Laragon) and hands that one to `self-check.py`.
  - `forms-check.py` sends no test lead when the local page redirects to a host that is not local (exit 2).
  - `gate.py --fast` reads `_plan/checks.md` by default (private), not a `checks.md` in the web root.
  - `gate.py --fast` lets P3 and P4 steps be IN PROGRESS or DONE while P2 is open; the phases still close in order.
  - `start.py` counts an unprefixed default language beside `/fr/...` as a second language (full path).
  - `new-site.py` records the starter's PHP files (`_setup/starter-files.json`); the qa-fast WordPress-Docs run
    leaves them out while unchanged.
  - `phase-steps.md`: `checks.py run ... --timeout 1800` for qa-fast, and a single check re-run under its own name.

## [0.23.1] - 2026-12-18

The mega menu's options page is its own top-level wp-admin menu (review item 48). No file renamed, no command or
option removed.

- **Mega menu (item 48):** the Mega Menu options page (`<key>-mega-menu`, only with site.json `"mega_menu": true`)
  is now a top-level menu with its own icon (`dashicons-menu-alt3`), right after Theme Settings, never a sub-page of
  Theme Settings: `build_field_groups.py` writes it without a parent, the `mega-menu.php` fallback registers it with
  `acf_add_options_page`, and `kitwp_mega_menu_order()` (`menu_order`) puts it right after Theme Settings (ACF rounds
  a menu position to a whole number, so the position alone could not). The client role keeps it
  (`client-admin.php`). Fields, slug, seeder and front end unchanged. A site built on 0.23.0: run
  `build_field_groups.py` again (or set the page's parent to none in its acf-json) and copy `mega-menu.php` and
  `client-admin.php` from the kit (prefix swap only). `references/build.md` > Mega menu; new
  `tests/test_release_0231.py`.

## [0.23.0] - 2026-12-18

A mega menu gets its own options page, the Media Library gets the best original of every image, and the login is
hidden on live with Wordfence as the very last go-live step, the login page in the site's design (review items 45,
46 and 47). No file renamed, no command or option removed.

- **Mega menu (item 45):** only when the design has one (site.json `"mega_menu": true`, default false): its own
  ACF options page, Theme Settings > Mega Menu (`<key>-mega-menu`, written by `build_field_groups.py`), every
  panel, column, link, description, image, card and bottom link a field, nothing in the theme files. New
  `includes/mega-menu.php`: `kitwp_mega_menu()` (one read) and `kitwp_mega_menu_panel( $title )` for the header and
  the mobile menu; `KITWP_MEGA_MENU` in config.php (new-site.py); the seeder fills it from settings.json
  `"mega_panels"`. `references/build.md` > Mega menu.
- **Sharp images (item 46):** new `scripts/seed/originals.py`, run after export.mjs: the widest JPG or PNG of each
  image (the served file, a same-name JPG/PNG beside it, or the designer's or client's file with `--originals`),
  never the source's WebP when an original exists; a better original than the static widths came from: WordPress
  makes the sizes from it (else the static widths stay, 1:1). The sharpness list `sharpness.md` (original narrower
  than the shown width, twice for priority images): no upscaling, the list goes to the report and the client
  draft. Converter for Media skips WebP uploads (AVIF only, paid), so a WebP original is never improved on live.
- **Hidden login and Wordfence (item 47):** WPS Hide Login on live only (`whl_page` from the profile's new
  `login_slug`, set through `kitprofile.py --login-slug` so the slug is never printed; Do Not Cache URIs);
  `kitprofile.login_slug_problem()` refuses words bots try. Wordfence (free) is the very last go-live step, after
  Duplicator and the filled report: "Disable WordPress application passwords" off (on by default; Nova needs
  them), 2FA for administrators, brute-force lockout after 5 failures, then nova-ready.py, live-qa.py and
  `plugin-check.py --done` again. plugin-check: WPS Hide Login and Wordfence are live only (a FAIL on local and
  staging), Wordfence required on live with `--done`. live-qa.py: a new `login` check (`--profile`): /wp-admin/ and
  /wp-login.php 404, /<login slug>/ the login form, admin-ajax.php answers; the slug is printed as `<login slug>`.
  nova-ready.py names Wordfence's option exactly. The client pack's login line is `[[LOGIN_URL]]`.
- **The login page (item 47):** new `includes/login.php` and `assets/login.css` (every environment, no plugin):
  the site's fonts and favicon, the client's logo linked home, the brand colour, the form card in the site's look,
  and a "Website by" footer with the agency badge (same hide rule). `references/build.md` > The login page.
- Tests: `tests/test_release_0230.py`; the plugin lists in older tests carry the two live-only plugins.

## [0.22.0] - 2026-12-18

Go-live finishes the plugins, comments off by default, the lead-email standard as pass/fail lines, the live
WordPress traps, DRY, KISS and SOLID (S), and a shorter SKILL.md (review items 31, 33, 37, 38 and 44, the cwp parts).
No file renamed, no command or option removed.

- **Go-live finish (item 33):** `references/launch.md` > Go-live finish is the one list, in order: updates first on
  local or staging after `wp db export` (core, plugins, themes; the checks again; then the package), Converter for
  Media installed and run (`wp converter-for-media regenerate`), LiteSpeed Cache on its Essentials preset
  (`wp litespeed-presets apply essentials`, `wp litespeed-purge all` after changes; anything else only on request),
  comments off, and Duplicator deleted as the last go-live step once live QA is at 0, with no extra ask, before the
  report. RUNBOOK sections 0, 1, 4 and 5, `qa-report.md`, `wordpress-essentials.md`, `phase-steps.md` P6 and
  SKILL.md P6 follow that order.
- **plugin-check.py:** `--list` rows may carry `version` and `update`; an update available is a FAIL ("update left:
  <title> <version>") on every environment. New `--themes` (`wp theme list` JSON) and `--core`
  (`wp core check-update --format=json`). `-v` lists the versions for the report. Lists without the fields as before.
- **live-qa.py:** WebP samples up to 6 JPG/PNG images (never SVG or GIF) under `/wp-content/uploads/` on the checked
  pages (plus `--image`), each must answer WebP or AVIF; a new `cache` check (LiteSpeed: a second GET of `/` is
  `x-litespeed-cache: hit`) and a new `comments` check: one POST with an empty body to `wp-comments-post.php` must
  answer 403 with the kit's marker (200: open endpoint; 403 without it: a host firewall); `--comments-open`; with
  `--wp` no held comments.
- **Comments off (item 44):** `assets/mu-plugin/kitwp-comments-off.php` (any site): comments and pings closed, the
  Discussion options read closed, support removed, the comment endpoint answered 403, no X-Pingback, pingbacks or
  comments feed link; defines `KITWP_COMMENTS_OFF`. new-site.py copies it unless site.json `"comments"` is true
  (site.example.json: false; P0 decides; PLAN.template.md row; the runbook's `comments` switch). Connected work:
  client-admin.php hides Comments (menu and toolbar) while it is defined. self-check.py counts it as a kit must-use file. `references/build.md` > Comments off: the
  default and the clean-up of an existing site (count, backup, delete, the file, proof).
- **The lead-email standard (item 37):** `references/forms-email.md` > The lead-email standard: pass/fail lines,
  eight checks.md lines per lead form, each with its proof. New `scripts/report/lead_email_check.py` (module and
  CLI): the standard on saved .html, .eml, raw dry-run or JSON emails, `--expect paid|direct`, `--no-js`; a file
  with no email in it is exit 2, never ALL PASS.
  forms-check.py imports its checks (DRY), checks Campaign "Test" and the old block too, and posts each form a
  second time from a plain visit (Source "Direct"). qa-run.md's Forms row, RUNBOOK 5 and qa-report.md point to it.
- **Live WordPress traps (item 38):** `launch.md` > Changes on live after launch: backups only as exact copies (never
  a copy saved from File Manager's editor), the zoho-command-center skill's `cpanel_backup.js` when installed; no
  Preview Changes or Update on a big-ACF live page before `max_input_vars` is above the form's input count. RUNBOOK
  section 1 and `gotchas.md` carry both.
- **DRY, KISS, SOLID (S) (item 31):** `build.md` > Code quality keeps its five rules: rule 1 gains DRY, rule 2 KISS,
  rule 4 SOLID's S; the long form is the zoho-command-center skill's `code-quality.md` and `dup_check.py` (optional).
  SKILL.md rule 11 and qa-run.md's Code quality row name them.
- **SKILL.md trimmed** from 16,731 to 15,569 bytes, the same rules (`tests/helpers.py` SKILL_CAP 15,720).
  `phases-and-qa.md` stays under its cap (8,987).
- Tests: `tests/test_release_0220.py`; fixtures in test_live_qa.py, test_forms_check.py and test_branding_0120.py
  answer the new checks; test_plugin_stack.py follows the clean-up's new wording; test_docs.py knows the zoho and
  landing scripts the docs name.

## [0.21.0] - 2026-12-14

Connected work inside the task, the context watch inside long steps, and scripts for checks that were done by hand
(review findings 20 and 21, the cwp parts, plus release 6 leftovers). No file renamed, no command or option
removed.

- **Connected work (item 26):** the shared rule in `references/qa-run.md` > QA scope: work connected to the task
  that we can do ourselves is done inside it; seen at the plan it goes under PLAN.md's new "Connected work" heading
  (`assets/plan/PLAN.template.md`), so the go covers it; after the go, small and reversible: done and logged under
  "Connected fixes"; big or live-risky: re-plan first; not connected: "Findings (not touched)" as before. QA readers
  keep their scope lock; the task tab may take a small, reversible connected item from a reader's list into its fix
  pass. Pointers in SKILL.md rule 3, `phase-steps.md` > P0, the board's QA scope line.
- **Context watch inside long steps (item 25):** read the context % also after each helper or subagent returns and
  about every 10 tool calls inside one long step; at 80% stop at the next safe point, even mid-step
  (`phases-and-qa.md` > Context and new chats, SKILL.md rule 14, `agents.md`). `phases-and-qa.md` stays under its
  9,000-byte cap (8,996).
- **forms-check.py (new, `scripts/report/`):** P3 in one run on the local site: each CF7 form posted without
  JavaScript (303 to /thank-you/, campaign tags and gclid on the Referer), then the new files in `_setup/mail/`:
  the lead email and auto-reply branded (logo and badge, no mail-tag left), the intent line, Source "Paid Search
  (Google Ads)", "What they did", "Sent from". Refuses a host that is not local (it posts a test lead). The hand
  steps stay as the fallback (SKILL.md P3, `qa-run.md` > The QA checklist).
- **speed.py (new, `scripts/report/`):** PageSpeed Insights through its API: score, LCP, CLS, INP per URL and
  strategy; an own key in `PSI_API_KEY`, never printed; exit 2 with the browser check line (pagespeed.web.dev) when
  the API fails (SKILL.md P6, `qa-report.md` > Speed).
- **analyze-source.py --sections:** each page's sections in order from the rendered HTML (the children of
  `<main>`, else of `<body>`), for the board's Pages at P0-03 (`phase-steps.md`).
- **live-qa.py, five new rows (same output format):** assets (own images, CSS, JS answer 200), mixed content on
  https, og:image present and loading, form pages load the attribution scripts, `--source <url>`: title,
  description, canonical path and robots as the source. Pages, assets, social images, the source and the private
  files are fetched in parallel (`--workers`, default 4; `--delay` spaces the starts).
- **One developer-word list (F21):** `scripts/acf/dev_words.py`, read by build_field_groups.py and self-check.py
  (self-check now also flags plurals and "key"; build_field_groups.py also "php" and "json").
- **Skill description:** a short "Not for:" (a Figma design, a single landing page); the
  description's phase detail moved out (it is in the body).
- **Playwright (release 6 leftover):** `parity.mjs` and `region-check.mjs` load Playwright through `pw.mjs` like
  design-check.mjs (the project, NODE_PATH, `npm root -g`); not found, or no pngjs/pixelmatch: exit 2 with a FIX
  line instead of a stack trace.
- **Tap targets, one rule:** under 24x24 px a hard fail (WCAG 2.2 AA); under 44 px a look note only, never a fail
  (`qa-run.md` > Responsive QA).
- **Tests:** `test_forms_check.py`, `test_speed.py`, `test_source_sections.py`, `test_dev_words.py`; new rows in
  `test_live_qa.py` (assets, mixed content, og:image, form attribution, SEO vs source, parallel requests),
  `test_playwright_loader.py` (parity.mjs and region-check.mjs exit 2, no direct Playwright import) and
  `test_docs.py` (the shared rules carried whole, the new scripts named).

## [0.20.0] - 2026-12-12

The weekly release from the skills review (findings 1 to 15, the cwp parts): smaller per-phase reads, scripts that
never fail falsely on Windows, one responsive script, the profile outside the skill folder. No file renamed, no
command or option removed; a moved heading keeps a "Moved to <file> > <heading>" line.

- **Per-phase read split (F6):** `references/phases-and-qa.md` keeps the core (phases, plan rules, gates, stops,
  context): 29,359 -> 8,981 bytes. The QA run, fix loop, checklist, scope, three widths and the reader's brief moved
  to `references/qa-run.md`; the progress page to `references/progress-page.md`; the leads-portal text to
  `references/leads-portal.md`, read only if the settings name a portal.
- **QA scope line (F2)** in the reader's brief and **rule lists at plan time (F9)** in `phases-and-qa.md` > All rules
  at the plan: the same words as the other build skills.
- **One responsive script (F4):** `scripts/report/responsive.mjs` (figma-to-wordpress owns it; the same file):
  overflow, clipped text, text over an image under 4.5:1, tap targets under 24x24 px, one call per site. It replaces
  the pasted DOM snippet in `qa-run.md` > Responsive QA.
- **Script fixes (F3):** every Python script writes UTF-8 (a cp1252 Windows pipe no longer crashes it after its work
  is saved). gate.py closes P5 on the last QA entry: "<date>: 0 found" or "accepted by the lead <date>: <IDs>" (each
  of those findings `decided`); an older "0 found" no longer counts. Playwright: the project's, NODE_PATH, then
  `npm root -g`; not found = exit 2 with a FIX line (`pw.mjs`, now also used by `design-check.mjs`).
  `tests/test_doctor.py` passes on Windows (its fake tools are .cmd files there).
- **Faster section checks (F11):** `check-section.py` lints only the theme's PHP files changed since the last
  commit (plus new ones); `--full` lints all. One full PHPCS (with docblocks) and `npm run lint` before each QA run,
  one checks.md line (`qa-run.md` > Before each QA run).
- **Profile outside the skill folder (F14):** `scripts/kitprofile.py` finds the profile for every script: the
  `--profile` path, else `KITWP_PROFILE`, else `~/.config/convert-to-wordpress/profile.local.json`, else the old
  `<kit>/profile.local.json` (still read; says "moved" once). A plan's old `--profile <kit>/profile.local.json` keeps
  working after the move. doctor.py says where the profile is. Docs name the new place.
- **One value per rule (F7):** context 60% heads-up, 80% checkpoint and continue in the same chat; a running task
  keeps its rules when the skill updates; a cheaper model for the read-only reader, never in an L task; QA budget
  about 15 / 40 / 80 tool calls; a section split at 300 lines (as self-check.py); the task comment posted by the task
  tab only on the lead's OK on the draft.
- **Tests by behaviour (F8):** `tests/test_docs.py`: size caps, every "file > Section" pointer resolves, every named
  script exists, the shared blocks carried whole, old values gone, the old headings stay or point, the hard rules'
  key words, every Python script under a cp1252 stdout. Nine per-version sentence-lock files and the doc-sentence
  tests in five others are gone (history stays in git). New: `test_phases.GateP5`, `test_check_section_changed.py`,
  `test_profile_place.py`, `test_playwright_loader.py`, `test_responsive.py`.

## [0.19.0] - 2026-12-12

The lean release: slim text, stay inside the task, right the first time. Documentation and tests only; no script
changed, no file renamed, no command or option removed.

- **Slimmer skill text (item 18):** the dated history tags and origin stories left SKILL.md and the references; each
  is kept word for word under "Rule history (moved from the skill text in 0.19.0)" at the end of this file. Pointers
  SKILL.md said twice are said once (gate.py at a session start, phases-and-qa.md at each phase, agents.md > Per
  tool, the P0 plan items). SKILL.md 16,803 -> 16,632 bytes; one byte cap for every size test
  (`tests/helpers.py` `SKILL_CAP = 16800`, was 16,825 to 16,969).
- **Stay inside the task (item 21):** "Findings (not touched)" holds only what was seen while doing the task, never
  searched for. The read-only reader reports nothing outside its locked scope except at most 3 one-line items it
  happened to see, never into a fix pass (`references/phases-and-qa.md` > QA scope, the reader's brief, Seen after
  pass 1). Recommended additions at the plan: one line from what the task already knows, never a review of the five
  areas (`references/phase-steps.md` > P0, `assets/plan/PLAN.template.md`); form attribution stays built in on every
  lead form.
- **Right the first time (item 22):** P2 builds to the checklist: the phase's `Pass|Fail` lines run after each
  section or page, a failing line fixed on the spot; every deliberate difference from the source is written as a
  decision when it is made, so QA does not flag it (`references/phase-steps.md` > P2). A content task after launch
  may prove its text with the zoho-command-center skill's shared `scripts/doc_check.py`, in any AI tool; a site
  conversion keeps this kit's parity checks and `text-check.py` (`references/launch.md` > Changes on live).
- Tests: `tests/test_lean_release.py` (every edited rule's operative words, no dated tag left, every moved tag in
  Rule history, the items 21 and 22 lines); older tests point at the new lines and the one cap.

## [0.18.0] - 2026-12-12

Faster QA without lowering quality (the lead, 11 and 12 Dec 2026). On real tasks the read-only reader re-ran every
check the build had already proved, a page on an existing template got the full three-width sweep, decisions already
logged came back as findings, and one task ran about nine QA passes because each pass searched wider. Documentation
and tests only; no script changed.

### Item 17: faster QA

- **Proves, not repeats** (`references/phases-and-qa.md` > The read-only QA check): the reader first proves the
  evidence it is given is real (script summaries and JSON, the phase's `Pass|Fail` lines: the output exists and says
  what is claimed). Weak evidence: no output, a check that cannot fail, output that does not match. It re-runs only
  the risky items (forms, payments, tracking, SEO tags, live status), weak lines, the visual check and speed, plus
  one or two strong lines as a sample; a sample that does not reproduce is a finding, and then it re-runs everything.
- **QA sized to the task** (> Responsive QA, and the reader's brief): P5's full run stays the one full sweep at 1440,
  768 and 390. A change after launch that is a page or content on an existing template: 1440 and 390 only, about 15
  tool calls. A layout, template, CSS, header or footer change: 768 too.
- **Decisions for the lead:** `decided` findings and board or plan decisions logged before the pass started, and
  wording, tone or judgment items that break no rule, check or source line, are one line each for the lead, never
  findings. Still a finding: a decision that breaks a hard rule, security, a form or the page; one logged after the
  pass started; source text not copied 1:1 with no logged decision. The stop report carries them under Decisions.
- **QA in the background:** while the reader runs, the build chat drafts its stop report; nothing is shown as done
  before the loop ends.
- **Pass 2 re-checks only pass 1's findings** and what their fixes touched; anything new goes on one "Seen after
  pass 1" list for the lead (something serious named first), never a new finding or pass.
- **Pass 1, then only what needs it (at most 3)** (> The fix loop, the phases table, `references/phase-steps.md` > P5,
  SKILL.md, README): pass 1, the full run, always; 0 is QA 0, with no pass 2. Otherwise one fix pass and one re-check.
  Re-check 0: QA 0. Real errors that would reach the client left (wrong text, a broken link, a form, the layout):
  fixed, and pass 3 re-checks only those; never for wording or judgment items. Then what is left goes to the lead in
  one list, each with the proposed fix; the lead's word decides (fix and the chat's own check, no further reader; or
  accept as `decided`). Every pass after pass 1 reads only what it re-checks.
- **Every tool** (`references/agents.md`): an agent with no column of its own (e.g. Muse Code) runs the read-only
  check as a read-only subagent if it has one, else a new chat with the same QA brief; the rules stay in
  phases-and-qa.md, tool-neutral.
- **Not checked:** the reader's reply and the stop report's State line name any assumption the result rests on; no
  list of the files read.
- SKILL.md stays under its size cap: the progress-page line points at phases-and-qa.md for how the live page's rows
  are sent.
- Tests: `test_faster_qa_0180.py`.

## [0.17.0] - 2026-12-11

Global values and Nova readiness (the dev meeting, 11 Dec 2026). A value shown in more than one place (phone, email,
a price, the hours) is written once in Theme Settings and shown everywhere through a token, `{phone}`, so SEO and
editors never type it page by page. Nova, the company's AI, connects to a live site through application passwords
and the REST API, which security plugins and hosts often block: the go-live now checks both, and only the lead says
whether the connection works.

### Added

- `assets/theme/includes/helpers-tokens.php`: `kitwp_token_map()`, the one place for every token name (built-ins in
  `kitwp_token_builtins()`: phone, tel, email, year, legal_name, company_number, registration; custom values from
  Theme Settings). A built-in wins over a custom value of the same name; an unknown token stays as typed.
  `kitwp_tokens( $text, $extra )` keeps its signature and its `kitwp_tokens` filter.
- `assets/theme/includes/global-values.php`: tokens render on the front end in post content, widgets, Yoast titles,
  descriptions and social text, and ACF text, textarea and WYSIWYG values (HTML values escaped). Theme Settings >
  Global values: a repeater (name + value) any editor can add to; names save as lowercase a-z, 0-9 and _. A "Site
  help" page under Theme Settings lists the live tokens with five short how-tos; the dashboard widget links to it.
- Tokens also render in the kit's JSON-LD (`kitwp_schema_org`, `kitwp_schema_blocks`) and Yoast's schema graph.
- `scripts/acf/build_field_groups.py`: the Global values tab (repeater and the built-in list, filled from PHP).
- `scripts/report/self-check.py`: class `tokens` (with `--wp`): a `{name}` in published content (public post types,
  reusable blocks) that is not a global value.
- `assets/theme/AGENTS.md` > Global values: AIs use the token, never the typed value; every built-in listed (a test
  keeps it in step with the map).
- `scripts/report/nova-ready.py <url> [--wp] [--user] [--profile] [--recovery-path]`: read-only, no credentials:
  the REST API answers; the REST index offers application passwords (missing: names the likely cause: no HTTPS,
  Wordfence or another security plugin, a `wp_is_application_passwords_available` filter); the Nova Bridge recovery
  endpoint is reachable (only when the profile or `--recovery-path` names it: the path stays in the lead's own
  profile); with `--wp` and `--user`, the user is an Administrator. Last line: "Nova: <lead> connects and confirms." It never
  claims the connection.
- `references/launch.md`, `references/qa-report.md`, the report template and the runbook: the Nova readiness step and
  line; a refused connection is looked for in WordPress first, then hosting, with a client notice drafted for the
  lead's OK when hosting must change.
- Tests: `test_global_values.py` (a PHP harness), `test_nova_ready.py` (a local server), new self-check cases.

### Fixed

- `self-check.py --wp` crashed on any site with flexible content (ACF JSON keeps layouts as a dict); it reads both.

## [0.16.0] - 2026-12-11

The lead email follows the company's new attribution standard: it says how ready the lead is and what the visitor
did, not only the eleven-row table. Clients read the first lines; the old table of field names did not tell them
which lead to call first.

### Changed

- **Lead email:** the first line is "HOT LEAD · Intent 45/100" (`[_<key>_intent]`; HOT 40+, WARM 20 to 39, NEW
  under 20). Under the form's rows (no "Page" or "Received" row any more), `[_<key>_source]` prints "Where this lead
  came from" (Source as "Paid Search (Google Ads)", Campaign, Keyword, Ad, Landing page, Referral URL, First visit)
  and "What they did" (visits, engaged time, pages, Path, Device, Clicked, Sent from, Previous enquiry), each row
  only when it has a value. The landing page is a link only on the site's own host. The UTM and click-id rows are
  gone: the full landing address carries them (`references/forms-email.md` > Where the lead came from).
- **Channel and intent:** the standard's nine channel rules in order, the platform from the click id, and the intent
  score from engaged time, pages, visits and the message (default weights; per site in config.php
  `KITWP_ATTRIBUTION` or the `kitwp_attribution_config` filter). The browser gets the same rules and weights.
- **The journey script:** `assets/attribution.js` keeps one record: the first and the latest touch (each kept
  `KITWP_ATTRIBUTION_DAYS` from its own time, so a recent paid click survives an old first visit), visits (new after
  30 minutes idle), engaged time (visible and active only, each gap at most 30 seconds), the last 20 page names (a
  reload is not a new page), device, the AIIMS Click Tracking plugin's clicks and earlier enquiries. The site's own
  host with or without www and config `referral_exclusions` are never a referrer. Stored touches from 0.9.9 to
  0.15.x carry over once (a 0.9.9 touch's source, medium and campaign as `utm_*`). Consent works as before.
- **One hidden field:** `assets/attribution-lead.js` posts it all as one `attribution` JSON field on every CF7 form
  (and the chat's post), so old forms need no new tags. The server checks it (allow-list, caps) and drops any plain
  attribution field posted on its own. `generate_lead` adds `lead_channel` and `intent_score`.
- **The lead record:** CFDB7, the leads portal and a CRM keep the eleven posted names, then Lead Channel, Lead
  Platform, Intent Score, Visits, Engaged Seconds, Pages Viewed, Page Path, Device and Previous Enquiries. Every
  value of a lead's CFDB7 row and portal payload is spreadsheet-safe (a leading `=`, `+`, `-`, `@` gets an
  apostrophe), the form's own fields (name, phone, message) and the portal's gclid, fbp and fbc included.
- **Auto-reply:** the name in "Hi <name>," is capped and never in the subject; three blocks, each left out when
  empty: the rating and a reviews link, up to four service links, the two newest posts (Theme Settings > Auto-reply,
  new). Mail (2) is seeded with "Exclude lines with blank mail-tags" on.
- The must-use plugin for sites the kit did not build (`lead-source-plugin.py`) is made from the new files.
- New includes: `forms-lead-record.php`, `forms-lead-email.php`, `forms-autoreply.php` (one job each, under 300
  lines).

### Added

- `self-check.py` class `attribution`: a kit theme without the journey script, or a seeded lead email without the
  intent and source mail-tags.

### Upgrading

- A site on the eleven-row table: `references/forms-email.md` > Upgrading a site on the 11-field block (copy the
  scripts, includes and two templates, paste the templates into each form, fill Theme Settings > Auto-reply, one
  TEST lead per form).
- A site with the chat widget also copies `assets/chat-save.js`: the old one posts plain fields the server now drops.

## [0.15.0] - 2026-12-11

Faster QA, same quality. Responsive checks took screenshots per section, per breakpoint and per pass (image tokens
multiplied), and QA passes could wander outside the task; both made QA run long.

### Changed

- Responsive QA uses three widths: 1440 (desktop), 768 (tablet), 390 (phone); no other breakpoint sweep. Per page
  and width: one DOM script run to `_plan/logs/` (horizontal scroll, cut off, text about 14 px on the phone, tap
  targets about 44 px, stretched images, the menu, console errors), then one scaled-down screenshot read once for
  layout, spacing and order. Re-check passes look again only at the pages that changed
  (`references/phases-and-qa.md` > Responsive QA, with the script).
- The parity numbers (golden master against WordPress) stay the 1:1 evidence, at the same three widths. The
  breakpoint sweep (`breakpoints.mjs`) and reading diff images are a pixel-perfect pass, run only when the brief or
  the developer says pixel-perfect.
- `scripts/parity/parity.config.json`: quick and full widths are 390, 768, 1440 (were six widths each);
  `design-check.config.json` long-content and state (menu) widths 390, 768, 1440 (were 320 to 1920, and 390 and
  1440). Docs in `build.md`,
  `phase-steps.md`, `qa-report.md`, `agents.md`, the parity README and `parity.mjs` match; clones are checked at 390
  (was 360).
- SKILL.md rule 14: screenshots are cropped failures and QA's one per page and width. "What each phase must prove"
  points at the QA scope and the three widths. Shorter wording in the intake, P1 and P6 Live QA lines, the proof
  intro and Done means, so SKILL.md does not grow.
- `tests/test_slim_0100.py`: the changed 0.9.16 lines are listed as changed on purpose.

### Added

- QA scope, fixed before pass 1 (`references/phases-and-qa.md` > QA scope, the `QA scope:` line in BUILD-MAP.md):
  the pages, sections or files the task changed or named, plus the shared parts they touch (a full build: its
  pages). Anything outside it goes under "Findings (not touched)", never into a fix pass or an option that grows the
  task; no "A or B" option that adds scope; a fix pass adds no pages. The read-only reader's brief names the scope.
- PLAN.md template: "Design skill: none (1:1 guard: the design is the spec)" and the QA scope line.
- `references/gotchas.md`: the screenshot cost lesson.
- `tests/test_qa_scope_0150.py`: three widths, no breakpoint sweep, no pixel-perfect pass by default, the width
  defaults, the scope lock, the design skill line, SKILL.md no larger than 0.14.2, the CHANGELOG entry.

## [0.14.2] - 2026-12-03

hallmark under the 1:1 guard. hallmark (a design skill for new pages) triggers on "build or design something new",
so in a conversion it could restyle the design the build must copy, like impeccable and unslop-anything.

### Changed

- SKILL.md rule 19: a 1:1 build never loads or follows impeccable, unslop-anything or hallmark.
- SKILL.md stays under the last release's size: "(the time from the clock)" is now "(clock time)".
- `tests/test_guard_0141.py`: rule 19 word for word with hallmark.
- `tests/test_slim_0100.py`: the "(clock time)" line is listed as changed on purpose.

### Added

- `tests/test_guard_0142.py`: hallmark in rule 19, SKILL.md no larger than 0.14.1, the CHANGELOG entry.

## [0.14.1] - 2026-12-03

The 1:1 guard. The design and anti-slop helper skills (impeccable, unslop-anything) trigger on "landing page",
"audit" and "polish", so in a conversion they could restyle the site the build must copy.

### Added

- SKILL.md rule 19: a 1:1 build never loads or follows impeccable or unslop-anything; the source design is the spec.
  security-and-hardening is welcome for forms and uploads.
- `tests/test_guard_0141.py`: rule 19 word for word, last in the rules, and SKILL.md no larger than 0.14.0.

### Changed

- SKILL.md stays under 0.14.0's size: shorter wording in the phase-steps.md row, Start: intake, the "What each
  phase must prove" intro and the P5 and both P6 lines (no check or step removed).

## [0.14.0] - 2026-11-30

Matches the Lean Command Center flow (zoho-command-center 3.0.0): a build inside a task tab warns and hands over the
same way the task tab does. No rule, phase or check removed.

### Changed

- **Context (rule 14, `references/phases-and-qa.md` > Context and new chats, `references/agents.md`):** 60% and 80%
  for every project (was 50% and 75%). At 60% one heads-up line; at 80% stop at the next safe point (a page, site or
  phase end when possible), checkpoint and give the exact line: in a Command Center project "Continue task <ID>: read
  tasks/<ID>/checkpoint.md and notes.md, then carry on", otherwise "Continue the WordPress conversion: read
  ai-handoff-summary.md and run gate.py, then carry on". Fast growth stops from 70%; never past 85%. No meter:
  unchanged (checkpoint at every page and phase end).
- **Stop reports (rule 15, `references/phases-and-qa.md` > The stop report, `references/agents.md` > Picking up
  another agent's work):** in a Lean Command Center project (handoff.md `Mode: Command Center`) they go to the
  developer in the task tab, under "## Stops" in notes.md and on the task's board.md row; never to a parent session.
  Classic (`Mode: Command Center (classic)`) or another parent session: upward as before. No parent: the developer.

## [0.13.0] - 2026-11-27

Lean tool output: long command output stops filling the chat. No rule, phase or check removed.

### Added

- **Rule 18, long output to a log:** output over about 50 lines (WP-CLI lists, PHPCS, Playwright and QA runs,
  Lighthouse, composer, npm, logs) goes to `_plan/logs/<step>.log`; the chat gets the result line and the failures
  only, and a check or QA report keeps the command, the result line and the log path. `_plan/` stays private
  (blocked on the web, left out of the package). How, with the PowerShell form: `references/agents.md` > Spend
  fewer tokens.
- **Compact flags** in the same section and where the kit writes its commands: `wp ... --format=count` or
  `--format=json --fields=...`, `wp search-replace ... --report-changed-only` (RUNBOOK section 2, launch.md > Other
  hosts), `git status --porcelain` (resume), `vendor/bin/phpcs -q --report=summary` and `composer install
  --no-interaction --no-progress` (setup.md, the theme's AGENTS.md), `npm install --no-audit --no-fund
  --loglevel=error`. Local Lighthouse writes its JSON to `_plan/logs/lighthouse.json` and the agent reads only the
  scores (tools README).

### Changed

- SKILL.md stays at 16,848 bytes: the "Its lessons come from real builds" lines moved word for word to the top of
  `references/gotchas.md`, and "## Scripts" points to `references/scripts.md`, which already says how to run them.

## [0.12.0] - 2026-11-27

The company attribution standard: every lead form on every page and landing page carries the same eleven labelled
fields, looks right, and reaches the CRM.

### Added

- **The eleven attribution fields**, in this order, in the lead email, the CFDB7 columns, the leads portal and the
  posted names a CRM maps: Lead Source, Google Ads Campaign ID, Google Click ID, Landing Page, Referrer, Lead
  Source Date, Form Submitted From, First Touch Source, First Visit Date, First Touch Landing Page, First Touch
  Referrer. The server works them out once as CF7 reads the post (a posted value under those names is replaced);
  an empty one says "none". The other captured values (utm_*, utm_id, gbraid, wbraid, fbclid, msclkid) follow as
  extra rows only when present.
- **Google Ads Campaign ID:** `gad_campaignid`, else `utm_id`, else a numeric `utm_campaign`; the browser now keeps
  `gad_campaignid` and `utm_id` with each visit.
- **CFDB7 columns:** the eleven labels as columns in their order, then the extra rows (`cfdb7_before_save_data`);
  the raw browser fields stay out of CFDB7 (the email and the portal keep them).
- **The CRM box on the live checklist:** a profile `extra_plugins` entry with `"lead_forms": true` (the plugin that
  connects the forms to a CRM or app) adds "every lead form mapped there with the eleven attribution fields; the
  TEST lead shows them there" to RUNBOOK section 4.
- **The kit's default form layout** for a design without a form (`site.json` `"form_class": "kitwp-form"`):
  `assets/form-default.css`, printed inline once before the first form on a page. Labels above, two short fields
  per row from 640px, the message full width, inputs 16px or more, focus and error states, the theme's `.btn`.
  `scripts/report/form-layout.mjs` checks any form against it at 1280 and 390 wide.
- **Upgrading a kit site** (forms-email.md): copy four files, re-test a lead.
- **The agency badge is a hard rule:** in every site's footer, even when the design has none (a bottom bar in the
  footer's style), and at the end of both emails. The seeder pre-fills Theme Settings > Branding with the
  profile's badge (Media Library) and link. "Hide agency badge" works only when site.json `agency_badge_hide`
  records that the client asked (config.php `KITWP_BADGE_HIDE_NOTE`).
- **Branding checks:** `self-check.py` class `branding` (no footer badge call, no default badge or link, a seeded
  form whose email or auto-reply is not the branded HTML template; with `--url` the home page's badge, with `--wp`
  the forms in the database) and `live-qa.py` check 11 (the badge, linked, on every checked page; with `--wp` every
  CF7 email and auto-reply branded; without `--wp` that part is a FAIL). Shared code: `scripts/report/branding_check.py`.

### Fixed

- **Attribution never reached CFDB7.** CFDB7 (1.4.2) saves only the form's own tags by default
  (`cfdb7_strict_keys`), so the hidden attribution fields were dropped. The kit now adds the eleven (and the extras)
  from the CF7 submission in `cfdb7_before_save_data`, HTML-escaped as CFDB7 escapes its own values.

### Changed

- The lead email's "Lead source" table (First visit, Latest campaign visit, Form sent from) is now the "Lead
  Attribution" table: the eleven rows, then the extras. Lead Source in words: Google Ads, Microsoft Ads, "source /
  medium", Facebook / Instagram, a search engine, "<site> (link)", else "Direct" (was "Direct (typed in, bookmark
  or no source)"); no page-script data: "Not recorded".
- Landing pages keep their query string (the campaign tags), without any parameter whose value holds an "@";
  referrers keep host and path only. Dates are YYYY-MM-DD in the site's time zone. Landing pages are capped at
  1000 characters (was 500).

## [0.11.0] - 2026-11-27

Fewer tokens per build, with every rule, phase, test and QA step kept. Rules 1 to 17 and "The phases" are word for
word as before.

### Changed

- **What each phase must prove** (SKILL.md) is a list of objective items, each with its evidence in brackets (the
  tool's output); at a phase close each one is reported as `Pass|Fail | item | evidence`, and an item without
  evidence is Fail. Lines that could not be checked ("raised", "built in", "reported honestly") name what shows
  them now. The stop report's Done line carries those lines at a phase close.
- **The read-only QA check** is always a reader that never saw the build: a subagent run in the background, else a
  new chat with the same brief. The chat that built it never stands in.
- **Script checks are named, not restated:** the self-check's class list lives in the script's header (and
  `references/scripts.md`); build.md's four grep lines are now one line for their twin, `text-check.py oneoff`.
- Start: intake in SKILL.md is two lines (the steps stay in `references/phase-steps.md`). SKILL.md 16,969 -> 16,851
  bytes.

### Removed

- Lines that only told the agent to check its own work (they make it over-check, at more tokens and no better
  result): "re-read the changed files with the checklist as if someone else wrote them" (phases-and-qa.md), "or
  re-read the changed files with the QA checklist" and "checked by you afterwards" (agents.md). The real checks
  stay: QA, self-check.py, gate.py and the tests.

## [0.10.2] - 2026-11-27

### Changed

- **The leads portal is optional, none by default.** A profile names one only with `leads_portal.constant_prefix`;
  without it, leads go by email (with the Lead source table) and Contact Form CFDB7 on live, and new-site.py writes
  no blocker, no runbook or live-checklist item and no leads-check step, and the field builder writes no Theme
  Settings "Leads portal" group. A profile with a prefix keeps everything as before (one site can still opt out
  with site.json `"leads_portal": "none: <reason>"`). SKILL.md, phase-steps.md, forms-email.md, launch.md,
  phases-and-qa.md, wordpress-essentials.md, build.md, gotchas.md, scripts.md and profile.example.json say so.

### Fixed

- `self-check.py --theme` takes a folder name under `wp-content/themes`, a path from the WordPress root or the
  current folder, or a full path; a _tw theme's outer folder gives its `theme/` folder. A wrong name says so.

## [0.10.1] - 2026-11-25

From a real build where the agent made its own database storage for enquiries.

### Added

- **Rule 17, leads: CFDB7 only.** Leads are stored only by Contact Form CFDB7, installed on live; never a table,
  custom post type, option rows, files or an admin page of the build's own for enquiries or submissions; local mail
  capture stays local. `references/forms-email.md` > Where leads are stored says the same; a gotcha records why.
- **`self-check.py` class `lead-storage`:** in the theme or a must-use plugin, `CREATE TABLE` or `dbDelta`, and a
  `$wpdb` write, `register_post_type`, `add_menu_page` or `add_submenu_page` whose call names enquiries, leads,
  submissions, contacts, messages or form entries; one finding per line with file:line. The kit's own files are
  allow-listed by path (the kit theme is clean without the list too).

## [0.10.0] - 2026-11-25

A slimmer SKILL.md, so every chat loads less: about 4,100 tokens (was about 7,800), every rule kept.

### Changed

- The steps of each phase (Start: intake, P0 to P6 Live QA) moved unchanged from SKILL.md to the new
  `references/phase-steps.md`, one section per phase, opened at that phase's start. SKILL.md keeps the kit and
  read table, the rules word for word, the phase list and a new "What each phase must prove" list with one
  "open when" pointer per phase; Start: intake is a short list with its pointer.

### Added

- `tests/test_slim_0100.py`: every heading and line of the 0.9.16 SKILL.md is still in SKILL.md or a reference,
  the rules and the phase list are unchanged, each phase points to its section, SKILL.md stays under 20,000
  characters.

## [0.9.16] - 2026-11-25

### Changed

- `references/agents.md` > Per tool, Antigravity's browser steps: the lead's Chrome through the chrome-devtools MCP
  (zoho-command-center 2.10.2 sets it up); list the pages first; act only on the task's own site tabs; the
  built-in browser pane only as a fallback.

## [0.9.15] - 2026-11-24

### Changed

- The website (`site/`) names the author by the GitHub link only: the personal social links (LinkedIn, Facebook,
  Instagram, Threads, X) and the "Need a developer?" section with personal contact details are removed, with the
  icons only they used. `AGENTS.md` and `site/README.md` say so. Older releases and the git history still hold them.

### Fixed

- `text-check.py oneoff` also searches `.jsx` and `.tsx` files and skips `.next/` like `node_modules/`; the grep
  lines in `references/build.md` match.
- `render.py` closes the board file it reads; `tests/test_phases.py` has no invalid escape warning.

## [0.9.14] - 2026-11-24

The skill outside Claude Code: a cross-tool audit (Codex, Antigravity, T3 Code). Claude's steps are unchanged.

### Added

- **references/agents.md > Per tool:** for every Claude-only step, what to do in Codex, Antigravity, T3 Code and any
  other agent: loading the skill, asking the developer (`request_user_input`, numbered options), the read-only QA
  check (`spawn_agent`, `invoke_subagent`), browser steps, the progress page, the context meter (none in
  Antigravity and T3: checkpoint at every page and phase end), the chat title. T3 Code's skill folder in the table.
- **`render.py --refresh N --open`:** the progress page as a local file for tools without Artifacts: it opens once
  in the default browser and reloads itself, same content. Without the flags the page is unchanged.
- **`scripts/report/text-check.py`:** the docs' grep checks in Python, for PowerShell and any other shell: `fill`
  (report), `plain` (the client pack's plain-English check), `dupes` (duplicate functions), `oneoff` (the
  self-check searches), `placeholders` (the seed's client to-dos). Each doc line with a grep check names its twin;
  every `curl` line says `curl.exe` for Windows PowerShell.

### Changed

- The description carries the words people type ("convert this site to WordPress", "migrate my website to
  WordPress", "HTML (or Next.js...) to WordPress", "WordPress conversion"...).
- SKILL.md opens with what to read first (an existing project, a new one, each phase, another tool), the read table
  names the section to open, and the scripts table moved to `references/scripts.md` (SKILL.md 371 lines).

## [0.9.13] - 2026-11-24

### Fixed

- `duplicator-filters.py` leaves out a Figma build's private root folder `_figma/`, and `package.py` (and
  `--check-zip`) refuses an archive that contains it.

## [0.9.12] - 2026-11-24

From a real build's retro: the leads portal lives in Theme Settings, packages leave agent files out, staging stays
staging after a Duplicator import, ACF tabs sit across the top.

### Added

- **Theme Settings > Leads portal** (always): an ACF group the field builder always writes, with the portal's
  address (URL) and password (write key, a masked password field), seeded empty. Administrators only: the group's
  location shows it to them alone, and `kitwp_leads_settings_guard()` keeps the stored values on anyone else's save.
  `kitwp_leads_settings()` reads it; wp-config `<PREFIX>_ENDPOINT` and `<PREFIX>_KEY` still win when defined. The
  key is stored in the database, so it travels in Duplicator packages and backups (the docs say so).
- **`leads-check.py --site [<root>]`** (`--wp "wp @live"` for an alias): checks the values the site itself uses,
  with the GET sent from inside WordPress through WP-CLI, so the key never leaves PHP; says where they came from.
- **The must-use environment file** `wp-content/mu-plugins/<prefix>-environment.php` (new-site.py writes it; it
  travels in the package): `WP_ENVIRONMENT_TYPE` by host when wp-config does not set it (the live host production,
  a local address local, any other host staging); staging is forced noindex (Reading setting, robots, header).
- **`acf-json/.htaccess`** in the theme: the field files have no web access, and the block travels with the theme.
- **`package.py --check-zip <archive> <theme>`**: the check alone, for a backup built in wp-admin. Every check
  prints the archive's top level (entries per folder or file).
- **Profile `plugin_zips.duplicator_pro`** (a path only): P1 setup (`install-wp.py`) installs Duplicator Pro from it
  when set.
- **SKILL.md rule 16:** kit files are copied with the prefix swap only (new-site.py); a site change to a kit file is
  listed with its reason; a check is reported only with its output.

### Changed

- `duplicator-filters.py` leaves out root `eod/`, `tasks/`, `.agents/`, `.claude/`, `AGENTS.md` and
  `handoff-archive.md`; `package.py` refuses them in the archive too (and any `handoff*.md`, root or theme
  `AGENTS.md`).
- ACF tabs: placement "top" by default (`G.tab(label, placement='left')` only when the developer asks).
- The RUNBOOK's leads portal item: the address and password go into Theme Settings on live, then
  `leads-check.py --site`; a profile with a portal but no constant prefix is no longer a blocker. Staging: the
  environment check after the import.
- Docs: SKILL.md, forms-email.md, launch.md, build.md (tabs, the Leads portal group, preview-only content by
  environment), gotchas.md (3 lessons), phases-and-qa.md, profile.example.json.

## [0.9.11] - 2026-11-23

The default plugin stack per environment: live gets exactly the kit's list, staging and local none of the
live-only plugins, and Duplicator goes once live QA is at 0.

### Added

- **`scripts/report/plugin-check.py`**: the site's plugins (from `wp plugin list --format=json`, CSV, or the
  Plugins screen one per line) against the list for `--env local|staging|live`. FAIL lines: missing, inactive, not
  on the list, a live-only plugin on staging or local, ACF PRO and Secure Custom Fields together. `--done` (after
  live QA is at 0 and the report is done): Duplicator (Pro) must be deleted, not only deactivated; `--files` flags
  installer and archive leftovers, and with `--done` the Duplicator backups folder. `--expected` prints the plan.
- The list: ACF PRO, Contact Form 7, Yoast SEO everywhere; Redirection when the site has any redirect (required on
  live, allowed on local and staging); Contact Form CFDB7, Converter for Media, the cache plugin (LiteSpeed Cache
  by default) and the profile's live-only plugins on live only; site.json `"task_plugins"` adds what the task asks
  for, `"cache_plugin": "none"` when the host caches by itself.
- **`extra_plugins` "where"** in the profile: `"live"` = installed at launch, on the live checklist, never local
  or staging; `"all"` (the default for a `required` one) = P1 setup and live. `"slug"` = the plugin's folder name.
- **self-check.py `--profile`**, class `tracking`: when the profile names a tracking plugin, the theme loading GTM
  or an ACF tracking field (GTM, head or body scripts) is a finding: tracking goes through that plugin only.

### Changed

- RUNBOOK section 4: live has exactly the list and nothing else unless the task asks; every live redirect in the
  Redirection plugin (never `.htaccess` or theme code); reCAPTCHA active on every form; the plugin check after the
  checklist; tracking through the profile's tracking plugin only, when it names one. Staging: the three core
  plugins (Redirection if needed). Section 5: the Duplicator clean-up (backups, plugin, folder, then `--done`).
- Docs: wordpress-essentials.md (the plugin table per environment), launch.md, seo-security.md, setup.md,
  qa-report.md, phases-and-qa.md, SKILL.md, profile.example.json, gotchas.md.

## [0.9.10] - 2026-11-23

The lead email's attribution is the "Lead source" table an existing company build already sends.

### Changed

- **Lead source table** (`includes/forms-lead-source.php`, `[_kitk_source]`) replaces the "Where this lead came
  from" row: under the details, a title row in the email's brand colour, then "First visit", "Latest campaign
  visit" (only when it differs) and "Form sent from". Each visit's source in words first (utm_source / utm_medium;
  else the ad click; else the search engine or "<site> (link)"; else "Direct (typed in, bookmark or no source)"),
  then Campaign, Keyword, Ad, the click ids, From, Landing page and "When: ... UTC". No page-script data: "Not
  recorded". The plain-text form has the same rows.
- The last touch is now the **latest campaign visit** (the last visit with campaign tags, an ad click id or from
  another website), kept like the first visit (consent rules unchanged), not every visit.
- The first visit keeps its keyword, ad content and click ids too: `first_term`, `first_content`, `first_gclid`,
  `first_gbraid`, `first_wbraid`, `first_fbclid`, `first_msclkid`; new `last_seen`; `first_seen` and `last_seen`
  are "YYYY-MM-DD HH:MM" UTC (16 characters; a 0.9.9 date alone still passes). Field names and caps otherwise as
  0.9.9; the portal gets the new fields too.
- The title row takes the email's brand colour (`KITWP_BRAND_COLOUR`) with black or white text, whichever has the
  higher contrast (a second company sample uses its yellow brand with dark text); #28292D with white otherwise.

### Added

- **Lead source must-use plugin** for a WordPress site the kit did not build:
  `scripts/launch/lead-source-plugin.py <out_dir> --brand '#rrggbb'` makes it from the theme kit's own files
  (`assets/mu-plugin/kitwp-lead-source.php` and a folder with forms-attribution.php, forms-lead-source.php and
  attribution.js); the table goes in the main email (a marker, else before `</body>`, else at the end; plain text
  as rows); an error leaves the email as it was.

## [0.9.9] - 2026-11-23

Every lead form says where the lead came from, and the plan raises the five areas early.

### Added

- **Form attribution by default** on every lead form, no plugin (`includes/forms-attribution.php`,
  `assets/attribution.js`): the visit's campaign tags (utm_source, utm_medium, utm_campaign, utm_term, utm_content)
  and ad click ids (gclid, gbraid, wbraid, fbclid, msclkid), its landing page and referrer (last touch, per visit),
  and the first visit's source, medium, campaign, page, referrer and date (first touch, `KITWP_ATTRIBUTION_DAYS`,
  90; 0 = this visit only), first party only. Hidden fields on every CF7 form and the chat's post; checked on the
  server as CF7 reads the post (allow-list, cleaned, capped, addresses without their query; without JavaScript the
  form page's address still counts). Sent everywhere the lead goes: the lead email's "Where this lead came from"
  row (`[_kitk_source]`, "Direct" when nothing sent the visitor), Contact Form CFDB7, the leads portal (the same
  field names), and `generate_lead` on /thank-you/ once per sent form (`form_name`, `lead_source`, `lead_medium`).
  With a consent banner the first visit is stored only after the visitor accepts (`KITWP_ATTRIBUTION_CONSENT`:
  "auto" reads Google Consent Mode, "banner" takes `window.kitwpConsent()`, "none"); until then, and after a
  decline, only this visit is kept (sessionStorage), and a decline removes a stored first visit.
- **Recommended additions at the plan:** PLAN.md lists form attribution, SEO, site speed, testing and tracking, one
  line each with what the site lacks, what we recommend and its size; the developer decides at the Plan OK.
  Anything that changes the work is said as soon as it is known.

## [0.9.8] - 2026-11-20

The chat's state shows in its title, so the sidebar shows what is working.

### Added

- **State in the title** (Claude desktop app; other tools skip it): `▶ RUNNING | <title>`, `⏸ WAITING on <who> |
  <title>`, `✋ BLOCKED | <title>`, `✓ DONE | <title>`, set with `set_session_title` "self", one call per state
  change, next to the RUNNING line (SKILL.md, references/phases-and-qa.md > The progress page).

## [0.9.7] - 2026-11-20

A chat that ends its turn while its own work runs says so, so it never looks stopped.

### Added

- **Running, not stopped:** while a background command, a subagent or a check runs past the end of a turn, the
  last message's first line, the recap and the progress page's Now line read `RUNNING, not stopped: <what>, started
  HH:MM; I continue by myself when it finishes.`; a real stop says what it waits on instead (SKILL.md,
  references/phases-and-qa.md > The progress page).

## [0.9.6] - 2026-11-20

A real build's retro: faster, with the same checks. The kit now writes right the first time what QA kept finding,
QA converges (one full run, then re-checks of what changed), every rule is decided at the plan, and the progress
page is live.

### Added

- **Pre-QA self-check** (`scripts/report/self-check.py`), before every QA run: ACF instructions missing or in
  developer words, `(array)` on a field read, the ABSPATH guard, `phpcs:ignore` without a reason, functions never
  called, missing file paths, files over 300 lines, starter leftovers, unfilled or wrong launch files, acf-json and
  the oEmbed author public. QA finds fewer; it does not check less.
- **`seodiff.py`** (theme `tests/parity/`): head tags (title, description, robots, canonical, og, twitter,
  theme-color, viewport, icons, their order) and every JSON-LD value per route, with the HTTP status, read with
  html.parser; no browser. parity.mjs compared JSON-LD types only.
- **`changed-routes.py`**: `save` after the full QA run, `diff` after a fix pass: the routes whose rendering
  changed, the only ones pixel re-runs.
- **The live progress page** (`scripts/build-map/live.py`): render.py also writes `progress-live.html` (published
  once with the artifact database; it shows its embedded snapshot when the database cannot be reached) and
  `progress-rows.json` (ArtifactData batch writes since the last push; `--pushed` records them). The open page
  updates itself. Collections: `meta/now`, `phases`, `items`, `findings`, `log`.
- site.json: `www`, `forms`, `chat`, `blog`, `redirects`, `palette`, `content_size`; `new-site.py --launch-files`
  writes the launch files again; `<!-- if:NAME -->` / `<!-- unless:NAME -->` blocks in the launch templates.
- Theme: `KITWP_KEEP_BLOG`, `KITWP_SITE_SEARCH` (archives, paged lists, feeds, attachment pages and search answer
  404 unless the site has them), `KITWP_NOJS_LEADS` (off: reCAPTCHA stays strict), `kitwp_list()` for relationship
  and gallery fields, `assets/recaptcha.js`.

### Changed

- **QA that converges** (references/phases-and-qa.md): one full run per site (and per template site before its
  clones); then fix passes that re-check each fixed item, review the changed files and their callers in full and
  re-run pixel only on changed routes; blockers and majors fixed at once; a new minor outside the changed code goes
  to the next pass with no new full run; a new full run only when a change touched most of the theme. Clones of a
  proven template: every route's markup and content, the forms, pixel at 360, 768 and 1440.
- **All rules at the plan:** P0 decides the forms and where leads go, placeholders, the live plugin checklist and
  the leads portal; a skill update during a task applies at the next site or phase boundary.
- **Shorter resumes:** checkpoint at a page, site or phase end with the exact next step; a resume re-checks only
  what can have changed.
- The launch files per site: htaccess-live.txt's host rule built from the bare domain (www or not), readme.html,
  license.txt, wp-config-sample.php, xmlrpc.php, acf-json and the theme's dev files denied, three security
  headers; the RUNBOOK names only the site's forms, where live leads go, the client to-dos, local addresses
  replaced, the tracking ID, Redirection only with old URLs.
- Setup moves unused starter and kit files to `_setup/starter-removed/` (chat files without a chat, the blog
  templates without a blog, readme stubs, the starter palette, the widget area, starter supports); style.css
  Requires PHP 8.1.
- build_field_groups.py refuses a field without instructions or with developer words; the kit's own texts fixed.
- install-wp.py (fresh install): CF7's sample form and WordPress's draft privacy page removed; the seeder points
  the privacy setting at the site's page.
- The theme kit split by job: forms.php into forms, forms-controls, forms-spam, forms-mail, forms-local-mail,
  forms-portal; seed.php into seed, seed-media, seed-settings, seed-menus, seed-forms, seed-seo; helpers-maps.php
  and media-svg.php out of helpers.php and media.php. No behaviour change.
- gate.py: an escaped pipe (`\|`) stays in its cell; a findings row split by a `|` is named plainly; a NOTE when
  the board's Now line is not the current phase.

### Fixed

- A failed form post showed nothing (CF7's response box was dropped): it shows CF7's message as `role="alert"` with
  the site's phone.
- The leads portal trusted forwarded IP headers and forwarded every posted key: a valid public IP only, the form's
  own fields only, capped.
- The honeypot read `company[]` as a string (a notice); the email logo fallback pointed at a file the kit lacks;
  the SVG cleaner let `onload`, `<set to="javascript:">` and iframes through; the map host check accepted
  `google.evil.example`; oEmbed showed the author; no ABSPATH guard (a direct request printed the server path);
  the reCAPTCHA token code was an inline script; theme assets kept a fixed `?ver`; `/favicon.ico` fell to
  WordPress's logo; a blank line in `<head>`; long-content.php left an empty option behind.
- Every `phpcs:ignore` in the kit names its reason.

## [0.9.5] - 2026-11-20

The progress page says what the chat is doing now and stays current.

### Added

- **Now and Next at the top** of the progress page, in large type: the board's "## Now" Doing line with the time it
  started (`(started 14:05)`), Next, anything waiting on the developer or blocked, and the time the page was
  rendered ("n min ago" while the page is open; one tiny inline script). The board template gets a Next line.
- **Every QA finding with its status:** counts per status (open, fixed, decided) and per QA run (the finding's Phase
  column: `P2`, `P5 run 2`), open first, fixed and decided folded under them.
- progress.json, additions only: `now` (`step`, `started`), `next`, `waiting`, `blocked`; `updated` is the render
  time (date and time). Boards made before 0.9.5 still render (Next comes from the header line).

### Changed

- **Republish at every unit end, not only at phase ends:** each page built, each QA run collected, each fix batch,
  each site done, and every stop (checkpoint, waiting, paused); before a long step (a QA run, a full pixel run) the
  Now line is written and the page republished first. P5 alone ran for hours with a page hours old.

## [0.9.4] - 2026-11-20

The leads portal is mandatory on live and catches every lead, even when the email fails.

### Fixed

- `kitwp_leads_send()` ran on `wpcf7_mail_sent` only, so when the host's mail failed the lead never reached the
  portal either: it now runs on `wpcf7_mail_failed` too (CF7 fires one of them; spam neither), once per submission.
  A PHP test proves a failed mail still posts the lead and staging never does.

### Added

- **Mandatory portal:** every live site with a lead form sends to the profile's leads portal. No
  `leads_portal.constant_prefix` in the profile is a go-live blocker (new-site.py says so and the RUNBOOK shows it);
  a site without a lead form says so in site.json: `"leads_portal": "none: <reason>"`. The code is in from P3; the
  endpoint and key go only into the live wp-config, pasted by the developer.
- **The live plugin checklist** gets the leads portal item (the project for the live domain, the keys in the live
  wp-config, the GET check, one TEST lead per form in the portal's counts); the go/no-go list checks the project and
  the key.
- **`scripts/report/leads-check.py`:** proves the endpoint and key with a GET, which stores nothing; the key comes from
  `KITWP_LEADS_KEY` or a hidden prompt and is never printed; 401 and 404 named plainly. It never POSTs.
- A WordPress site the kit did not build: the same sender as a small must-use plugin made from the kit's functions.

## [0.9.3] - 2026-11-20

### Added

- **One live plugin checklist** (RUNBOOK section 4; launch.md, SKILL.md P6 and Done means point to it): the profile's
  own live plugins (an `extra_plugins` entry with `"live": true`, its zip named in `"zip"`, a one-line `"live_note"`;
  new-site.py writes them into the project's RUNBOOK), Contact Form CFDB7, Converter for Media (then the images
  regenerated), the reCAPTCHA v3 keys and the cache plugin. Profile plugins come only from the developer's plugin
  folder (`plugin_zips`).
- **LiteSpeed Cache is the default live cache plugin** (the profile's or site.json's `cache_plugin` names another):
  page and browser cache on, CSS/JS options one at a time with a parity check; not on staging or locally. Replaces
  "no speed plugin by default".
- **`scripts/launch/plugin-versions.py`:** each zip in `plugin_zips` with its plugin name, Version header and file
  date, in the go/no-go list; the developer confirms each is the newest or replaces it (never the agent).
- **live-qa.py reCAPTCHA check:** every checked page with a Contact Form 7 form loads the reCAPTCHA script; with
  `--hidden` (staging) none does.

### Changed

- **Staging** (a public copy before live) gets none of the live plugin checklist and no reCAPTCHA keys, and stays
  noindex (`--hidden`): one line in launch.md, the RUNBOOK and qa-report.md.
- Local stays as before: `required` extra plugins in P1 setup; the others only when the plan lists them.

## [0.9.2] - 2026-11-20

### Added

- **ACF PRO pre-activated from the profile:** an optional `acf_pro_license` in `profile.local.json` (typed by the
  developer). With it, make-wp-config.py (`--profile`; setup.py passes it) writes `define( 'ACF_PRO_LICENSE', ... );`
  active in LOCAL wp-config files only (`--env local`), so ACF PRO activates itself on that URL; the value is never
  printed. Empty: today's commented line. setup.py adds the key to a kit block that only has the commented line.
  Clones: `make-wp-config.py <copy> --existing --profile ...` on each copy. Live: not written by default; the launch
  steps remove the line from the copied wp-config unless the developer chooses to keep it.

- **Missing content is a seeded placeholder** (the default): an image or field the source leaves empty, or a missing
  file, gets a clearly marked placeholder in its ACF field (an image of the same size and ratio titled
  `PLACEHOLDER: <page> <field>`, or `[PLACEHOLDER: ...]` text), never hard-coded in a template, so every page
  renders 1:1 and stays editable. Each one is a `decided` finding on the board and a client to-do in the report's
  next steps (SKILL.md P2, `references/build.md` > The seeder, the QA checklist, `report.html`).

### Fixed

- `make-wp-config.py --existing` run again dropped a key the developer had pasted into the kit block: it is kept now
  (a key written from the profile is refreshed from the profile instead).

## [0.9.1] - 2026-11-19

The starter rule's middle case, and the code-quality lessons from a read-only audit of a large Figma build (no
bugs, but thousands of one-off values, copied maps, oversized sections, ticket tags in comments, unused kit files,
PHPCS passing through ignore comments, code review only early).

### Changed

- **Starter theme:** the source is Tailwind: _tw; not Tailwind but clearly easier in Tailwind (repeating tokens, many
  reusable sections): _tw, with the static CSS still loaded verbatim and Tailwind only for what the build writes; a
  normal site: Barebones with CSS-variable tokens (`assets/css/tokens.css`). PLAN.md names the choice and one reason.
- **Code quality** (`references/build.md` > Code quality, SKILL.md rule 11, the QA checklist, the theme's AGENTS.md):
  what the build writes itself uses tokens, never one-off values (a grep before each gate); only used kit files and
  helpers ship (P5 clean-up); comments say why, never a task, ticket or design-tool ID; a section past about 15
  fields or 250 lines is split; one job per file; JS enqueued, never inline. Copied markup and CSS stay 1:1.
  The five rules (Tokens not one-offs, Ship only what is used, Comments say why, Size limits, Gates) and the
  self-check greps carry the same names and order as in figma-to-wordpress.
- **Gates at every phase:** PHPCS with the kit's helpers registered in `phpcs.xml.dist` (`customEscapingFunctions`:
  `kitwp_inline`, `kitwp_svg_clean`; `customAutoEscapedFunctions`: `kitwp_img`, `kitwp_html`, `kitwp_icon`,
  `kitwp_inline_svg`, `kitwp_map_iframe`...), so their output needs no ignore comment; `npm run lint` (ESLint and
  Prettier); the read-only code review at every phase gate.
- **Barebones lint:** new-site.py adds `lint` and `lint-fix` scripts, ESLint 10 and Prettier 3, and three small
  configs (`assets/lint/`); `.prettierignore` leaves every `.css` out except the token file, so copied static CSS
  keeps its bytes.

### Fixed

- Barebones' sample `assets/scripts/scripts.js` used jQuery, which the kit removes from the front end, so it threw on
  every page: new-site.py moves it aside and leaves an empty entry for the static site's vanilla JS.
- Barebones' `vite.config.js` scans `blocks/`, which new-site.py moves aside, so `npm run build` failed: the folder
  stays (with `.gitkeep`).

## [0.9.0] - 2026-11-18

Fewer commands and files, the same checks; design checks beyond the still page; any agent that reads skills.

### Added

- **`scripts/start.py`:** the intake in one call after doctor.py: `new-site.py --start`, `get-source.py` (the
  working copy) and `analyze-source.py` (the study, full output in `_plan/analyze.txt`), one line per step; doctor.json
  copied to `_plan/`. Intake = doctor.py > start.py > new-site.py --plan-only (three commands, was five).
- **`scripts/setup/setup.py`:** P1-01 in one call after the Plan OK, from site.json and doctor.json: the local
  database (`CREATE DATABASE IF NOT EXISTS`, local host only, never drops), get-wordpress.py (or `--verify`),
  make-wp-config.py (`--db` or `--existing`, `--no-cron` for serve-wp), serve-wp.py when needed, install-wp.py.
  Stops at the first failure; install-wp's open items pass through (exit 1). `--dry-run` lists the steps.
- **`check-section.py`** (the theme's `tests/parity/`): one check per section in one call: pixel and text
  (region-check.mjs on the section, or parity.mjs on the route), DOM (domdiff.py), php -l, PHPCS and the duplicate
  function check; one line back, failures only, the rest in `report/check-section.log`.
- **Design checks** (`design-check.mjs`, `design-check.config.json`): `--states` (hover, focus-visible and the
  configured clicks: open menu, tabs, sliders, against the source in the same state), `--motion` (transition and
  animation duration, delay, easing per element) and `--long` (page overflow and clipped text from 320 to 1920 on a
  long-content test page). Numbers first, images only for failing rows; rows in `report/design-check.json`, the
  same shape as figma-to-wordpress's Figma checks. Default pass marks: colours exact, sizes 1 px, times 10 ms, easing
  exact, overflow 1 px, 0 clipped text (the first real build sets the final ones).
- **`long-content.php`** (CLI, local only): `make <route>` copies a page with every text field about three times as
  long, WYSIWYG repeated and repeater rows doubled (marker `_kitwp_long_test`, noindex); `remove` deletes exactly
  the IDs it made.

### Changed

- **One plan document:** `_plan/PLAN.md` (goal, the source, how it is built, phases, per-section workflow, Done)
  replaces BUILD-PLAN.md, ARCHITECTURE.md and SOURCE-NOTES.md; new-site.py fills its source table. CONTENT-MODEL.md
  and OLD-SITE-URLS.md stay. Projects started on 0.8 keep their files.
- `region-check.mjs` also compares the region's text, prints failures only (`--all` for every row), keeps images
  only for failures and ends with `OK|FAIL region-check: n of m pass`. `domdiff.py` takes a simple selector as a
  region (tag, .class, #id, tag.class).
- Install table: Antigravity CLI (it replaced Gemini CLI on 18 Jun 2026), Devin Desktop (was Windsurf), OpenCode and
  Cline added (README, `references/agents.md`, the website).
- Steps in plain words for any agent: the read-only QA check is a subagent where the tool has one, else a new chat;
  it reads the numbers first and opens images only for failures.

### Fixed

- Git Bash on Windows rewrites `/about/` into `C:/Program Files/Git/about/`: check-section.py stops with the fix
  (`MSYS_NO_PATHCONV=1`, or the route without its first slash); a gotcha says so for every parity tool.

### Checked

- Run once on a local test site (Laragon, serve-wp on a port, Secure Custom Fields): start.py, new-site.py
  `--plan-only` (PLAN.md filled), setup.py (database, WordPress 7.1.4 with 3,782 files checked, wp-config, serve-wp,
  admin, Contact Form 7, Yoast SEO, SCF; a second run keeps everything), check-section.py (pass, and a text, DOM and
  PHPCS fault caught), design-check.mjs (a hover colour, a 0.15 s vs 0.3 s transition and a clipped long heading
  caught), long-content.php make and remove. Test site, database and pages removed afterwards.

## [0.8.0] - 2026-11-18

Phase by phase, straight through: setup in one go, QA that only logs, one fix loop until QA finds 0, two gates.

### Changed

- **Phases replace sprints:** P0 Plan (the developer's Plan OK) > P1 Setup > P2 Pages (section by section) > P3
  Forms and email > P4 SEO, security, speed > P5 Fix and QA loop > the developer's Go-live > P6 Launch and live QA.
  After each phase QA only logs findings in one list on the board; nothing is fixed before P5 except a blocker (the
  site breaks, or the next phase cannot start). P5 fixes the whole list and runs the full QA again until it finds 0.
  Two developer gates (Plan OK, Go-live); no go per phase (SKILL.md rules 4 and 6, `references/phases-and-qa.md`).
- **No role-play team:** the roles (owner, lead, UI, UX, security, tester, QA) are now the QA checklist. QA per
  phase = gate.py + the parity scripts + one read-only check by a fresh subagent on a faster model (Sonnet).
  `references/team-and-sdlc.md` is now `references/phases-and-qa.md`; `_plan/SPRINT-PLAN.md` is now
  `_plan/BUILD-PLAN.md` (shorter: goal, phases, per-section workflow, Done, every session).
- **Board = progress page:** BUILD-MAP.md has Phases (with the QA run), Developer gates, steps per phase, Pages (page,
  route, section, status: todo, building, built, checked, fixed), QA findings (F-001...; blocker, major, minor;
  open, fixed after a re-check, or decided) and the Log, in the figma-to-wordpress skill's words. `gate.py` (exit
  0/1/2) rewritten for it; `render.py` writes `progress.json` in the shared shape (figma-to-wordpress's keys and
  phase ids) and the same progress page (its layout, MIT); the old board template is gone. Boards made with 0.7 or
  older keep their kit version.
- **Passwords:** rule 5 allows one exception: the developer's default local admin password, read by install-wp.py
  from `profile.local.json` for local sites only and never printed. Live admins keep their own password, typed by
  the developer.
- **ACF PRO by default:** the intake no longer asks ACF PRO or Secure Custom Fields (SCF only when asked).
- **Optimized by default:** SEO standard; PageSpeed Insights aimed at a pass, not a must. A heavy design that misses
  it on live gets one speed plugin that fits the host, checked for parity after each option; the design is never
  changed for a score (`references/seo-security.md` > Performance).
- **Converter for Media and Contact Form CFDB7** are installed on live at launch, not locally (setup, launch,
  essentials).
- **Context rule:** from 50% finish the section or page, checkpoint and continue in a new chat; cap 75% (replaces
  "a new chat after each gate").
- **Handoff templates** aligned with the handoff skill 1.2: summary header with `Updated: YYYY-MM-DD HH:MM +zz:zz`
  (new `{{NOW}}` value in new-site.py), tagged facts, "Waiting on"; the generated summary passes its checker.

### Added

- `scripts/setup/install-wp.py`: local WordPress in one go: install with the default local admin from the profile's
  new `local_admin` (e.g. `agency-dev`), permalinks, search engines discouraged, timezone, the WordPress block in
  .htaccess, the fresh-install samples removed, Contact Form 7 and Yoast SEO from wordpress.org (every file checked
  against the official checksums), ACF PRO from the profile's zip (or SCF with `--fields scf`), all activated,
  debug.log read. Refuses unless the URL is local and wp-config says `local`. Plugins unzip into a temp folder with
  Windows long-path support and move into place only when complete.
- `references/wordpress-essentials.md`: the WordPress rules in one page (plugins local and live, local setup,
  theme, fields, forms and email, SEO, security, speed, launch, live QA, passwords), a stable path other skills
  read.
- `tests/test_phases.py`: gate rules (work ahead, bad values, QA run, blockers, the fix loop and the go-live),
  render.py, install-wp.py's local-only guard.

## [0.7.1] - 2026-11-17

No agent ends a turn silently: every stop sends a short report upward with its next step.

### Changed

- Never stop silently (SKILL.md rule 15): every turn that ends without the work going on (a sprint gate, a part
  done, a checkpoint or new chat, a pause, a block, waiting for a go or a manual step) ends with a stop report:
  done, state, decisions taken on the agent's own with the default chosen, and last
  `Next: <step> — waiting on <who>`. It goes upward to the parent session (for example a Command Center) as well as
  the agent's own chat, else to the developer with "Proceed: <step>" first. Every role and subagent; the shape is in
  `references/team-and-sdlc.md` > The stop report, and the sprint plan template's session rules.
- Beginner mode: the `Next:` line in plain words replaces "Your turn:" at the end of a message (SKILL.md rule 13,
  `references/agents.md`, `profile.example.json`).

## [0.7.0] - 2026-11-17

Rules from a design-sourced build: theme CSS on _tw, media and maps, performance and SEO. The golden master still
wins on what the page looks like; these rules cover what the build writes itself and what the source never decides.

### Added

- Writing CSS on _tw (`references/source-types.md`): sections are Tailwind utilities on the `@theme` tokens,
  custom CSS only for CF7 and what utilities cannot express, no `text-wrap: balance` on headings, an end padding
  of |letter-spacing| on text tokens so wraps match the design. Lessons in `gotchas.md`.
- Media and maps (`references/build.md`): logos (the agency badge and its link too), the Site Icon, email images
  and content images are seeded into the Media Library and set in ACF or Theme Settings, never hard-coded.
  - Theme Settings example: Branding gets Logo, Email logo and Email badge; Business gets Map.
  - The lead email and the auto-reply read their logo and badge from Theme Settings (theme files as the fallback);
    "Hide agency badge" hides the email badge too.
  - The seeder sets the Site Icon (`"site_icon"` in settings.json) and imports SVG logos (SVG stays closed for
    wp-admin uploads).
  - `kitwp_img()` prints a Media Library SVG; `kitwp_inline_svg()` prints it inline (sanitised), so an inline
    `<svg>` logo stays 1:1.
  - `kitwp_map_src()` / `kitwp_map_iframe()`: a live Google Maps iframe from one field that takes a Maps link, the
    embed code or an address; the default city (`map_default` in site.json) until the address is confirmed.
- Performance and SEO (`references/seo-security.md`): Core Web Vitals from the first section (LCP preload and
  fetchpriority, sized srcset, nothing lazy above the fold, reserved media space, metric-matched fallback font,
  minimal deferred JS), no speed plugin unless the theme cannot do it; one H1, heading order, aria-labels, alt and
  schema in every section's test step. `kitwp_img()` and `kitwp_preload_image()` take an opt-in `fetchpriority`.
- `tests/test_theme_php.py`: the map, SVG, CF7 markup and seeded email helpers.

### Changed

- CF7's autop is off on every form, not only the kit's lead forms, and empty paragraphs are removed.
- The seeder refuses a form whose lead email or auto-reply file is not a full HTML document (the branded
  template), and reports a form with no auto-reply.
- Speed is checked with PageSpeed Insights on staging and live; local Lighthouse is a regression guard only (QA,
  runbook, report, board, architecture template).
- The update command explains how to update a skill saved in a chat app that shows no update card (zip,
  Upload skill, "Upload and replace", version history kept).

### Fixed

- The ACF builder's example spec stopped with an error (`ui=1` on a true/false field, which always has it).

## [0.6.0] - 2026-11-11

Faster launches and a client pack for clients who are not technical. The yardstick: clean quality, fast without
losing quality, seen from the client's side.

### Added

- `scripts/launch/package.py`: builds the launch package with Duplicator Pro through WP-CLI, no wp-admin login.
  It sets a "launch" template (file filters, installer password, hashed installer name), writes the password to
  a file outside the project, checks the archive for private files, the database dump and the wp-config copy,
  and copies the archive and installer to `_setup/launch/upload/`. Has `--dry-run`. Tests: `test_package.py`.
- Client wp-admin (`includes/client-admin.php`): the client's Editor login sees only Dashboard, Pages, Media,
  Theme Settings, Contact, the enquiries and Profile; no update nags or plugin notices; one "Your website"
  dashboard box with plain links and a "Need help?" line (`KITWP_CLIENT_HELP` from `client_help`); the fields
  menu hidden from non-admins. Menus only, nothing removed; enquiries access added at run time for Editors.
  launch.md: the client's own login (`wp user create ... --role=editor --send-email`).
- Client pack: `assets/handover/` (copied to `_setup/handover/`): `website-sheet.html` ("Your new website", one
  A4 page), `editing-guide.html` ("How to edit your website", screenshots taken as the client's Editor) and
  `client-message.md` (tracker and chat versions, logins "sent separately"). `references/handover.md`.
- Thank-you and 404 pages always exist: when the source has none, they are designed from the site's own parts
  (build.md > Thank-you and 404).
- Gotcha: Duplicator Pro's `*_installer.php.bak` and its `installerPassowrd` property.

### Changed

- `live-qa.py` is the one live QA command: routes and a 404 checked twice, every redirect one 301 with the query
  kept, host rules to the canonical host (www or not), private and leftover files 403 or 404, the certificate on
  apex and www (more than 14 days), robots index and canonical, the robots.txt Sitemap line, no `.test` or
  localhost URLs, WebP with `--image`. PASS or FAIL lines, ALL PASS or N FAIL, `--json`, `--hidden` before
  launch. Tests: `test_live_qa.py`.
- qa-report.md: the report appends the pack's `How-to-Edit-Your-Website.pdf`; Done means includes the pack.
- SKILL.md: the yardstick (quality, speed, the client's view) at the top.

## [0.5.0] - 2026-11-11

Lessons from the first live launch with the 0.4 kit (a Next.js site to WordPress on cPanel, DNS first).

### Added

- Leads portal: profile `leads_portal.constant_prefix` fills `KITWP_LEADS_PREFIX`; `kitwp_leads_send()` posts
  every sent lead form to `<PREFIX>_ENDPOINT` with `<PREFIX>_KEY` from wp-config (fields, tracking, idempotency
  key), never from local, development or staging, sensitive fields left out with `kitwp_leads_skip_fields`.
- Site footer agency badge: profile `branding.site_badge` (copied to `assets/brand/`), `kitwp_agency_badge()`,
  Theme Settings > Branding (image, link, hide).
- `/favicon.ico` redirects to the brand icon when no Site Icon is set (no WordPress "W").
- robots.txt blocks everything while "Discourage search engines" is on; the thank-you page stays out of
  Yoast's sitemap.
- DNS-first launches: `_setup/launch/maintenance/` (503 page and its .htaccess, with Retry-After).
- Launch guide: the Duplicator Pro command-line build (no wp-admin login), what the installer does to
  `.htaccess`, `php.ini` and `.user.ini` and why the clean-up is immediate, the Advanced-mode URL fields, cache
  purge after indexing, AutoSSL after DNS and stale `_acme-challenge` records.
- Gotchas: browser DNS cache after the switch, local test leads reaching a live portal, preview parity
  (noindex), cPanel UAPI from a logged-in tab, big uploads through a localhost helper.
- Branded auto-reply: forms.json `autoreply_file` (new `assets/seed/autoreply-email.html`, the lead email's
  template) seeds CF7 Mail (2) as HTML, with `[_<key>_name]` for the greeting. Plain-text auto-replies are gone.
- Agency badge in the footer of the lead email and the auto-reply: profile `branding` (`email_badge_png`, `link`,
  `alt`, `width`) fills `<PREFIX>_EMAIL_BADGE*` in config.php, the builder copies the PNG into
  `theme/assets/email/`, and `[_<key>_badge]` prints it. Both templates end with a brand-colour footer strip.
- Profile `extra_plugins` entries can be marked `required`: installed in S1-02 with the starter plugins and kept
  active on live (SKILL.md S1-02, setup.md, launch.md, the runbook template, `profile.example.json`).
- Gotchas: Contact Form 7 6.2 needs PHP 8.3 (check the host's PHP before the upload; dry-run on the host's version
  locally with `php -S` and the kit's router); plugins that register themselves on activation go on after DNS moves.
- `scripts/acf/sync.php` (`wp eval-file`): syncs the theme's ACF JSON (field groups, options pages, post types,
  taxonomies) into the database with ACF's own sync code, every pending item at once; `dry-run` lists them. A
  second run says "Nothing to sync". S1-06 is done only when ACF shows nothing under "Sync available".
- The builder writes Theme Settings as an ACF options page (`ui_options_page_<key>_theme_settings.json`), so it
  shows in ACF > Options Pages; capability `edit_pages`, so a client with the Editor role can use it.
- `KITWP_ADMIN_BAR_CSS` (config.php): CSS printed only while the logged-in toolbar shows, to move a sticky static
  header (and anything placed below it) down by `--wp-admin--admin-bar--height`.

### Changed

- A failed lead email is logged with the form title only (no field values: personal or health details
  never go into a log).
- The WordPress toolbar shows for logged-in users again (Dashboard, Edit Page). Visitors never get it, so the
  public page stays 1:1.
- `acf.php` registers Theme Settings in PHP only as a fallback, when ACF has not registered it from the JSON.
- Field rules for a non-technical client (build.md, ACF): the source's content model, repeaters for lists, a
  paragraph as one text box with Bold and Link, tabs, plain labels; never one field per rendered text node.

## [0.4.0] - 2026-10-03

Any local setup, plain words for newcomers, fewer tokens, updates in one step. Tried on WordPress 7.1.2 with the
free plugins.

### Added

- Updates in one step: `/update-convert-wordpress-skill` (added once with `scripts/update.py --add-command`), or
  `python3 scripts/update.py`. `--check` shows the installed and the newest version and what is new. A git clone
  updates with `git pull` (local edits stop it); any other install gets the release zip from GitHub after a
  backup in `_backups/`. `profile.local.json` is kept, and doctor.py shows the installed version.
- `scripts/doctor.py` checks the computer before a conversion (Python, Node.js, git, PHP, MySQL, Playwright and
  Chromium) and finds the local WordPress app: Laragon, XAMPP, MAMP, WampServer, Local, Laravel Herd, DDEV,
  wp-env, WordPress Studio or a plain PHP and MySQL. It suggests the folder, the address, the database and how
  WordPress is made, gives the install line for anything missing, warns about synced folders, spaces, long paths,
  busy ports and low disk, and writes `--json` for the other tools. Exit 3: nothing can run WordPress here yet.
- `scripts/setup/serve-wp.py` and `wp-router.php` run WordPress at the root of `http://localhost:8081` with PHP's
  built-in server, for apps that give no site its own address (XAMPP, MAMP, WampServer, plain PHP): pretty
  permalinks, the private files answer 403, no admin rights or hosts edits, four PHP workers on macOS and Linux.
- Bring your own WordPress: `make-wp-config.py --existing` adds the kit's settings to a wp-config.php a local app
  made (a backup first, one marked block, duplicate constants turned into comments); `--no-cron` for serve-wp;
  `get-wordpress.py --verify` checks an existing core against the official checksums.
- A live web address as the source: `scripts/capture-site.mjs` saves every page as the browser renders it, with
  its files (CSS, JS, fonts, every srcset size, CSS `url()` and `@import`), as a servable golden master. Only for
  a site the developer owns or may rebuild.
- get-source.py knows GitHub links (also `/tree/<branch>/<folder>`), other git hosts, zip links, live addresses,
  zips and folders. GitHub works without git (its zip download). `--into <web folder>`, `--branch`, `--dry-run`
  (the size first). It stops safely on unsafe or password zips and on a source that is already WordPress (exit
  4), never prints a token from a link, and finds more secret files.
- Intake for newcomers: five plain questions; `new-site.py --start` writes the handoff files as soon as the folder
  is chosen (`--plan-only` replaces them later and keeps the notes); profile `level` (`new`: plain words, each term
  explained once, exact clicks, "Your turn:"; `developer`: short); `references/glossary.md`.
- One OK for a listed group of downloads and installs (profile `oks: group`, the default; `each` asks one by one).
  Deletes and live steps are still asked one at a time.
- Spend fewer tokens: reading rules (the summary first, never node_modules, minified or lock files), scripts that
  print a one-line verdict and only the failures (`-v` or `--all` for the rest, detail in a log file), cropped
  failure screenshots only, a new chat after each gate, and which model fits which step.
- Free plugins, tried on a real WordPress: Secure Custom Fields runs the kit's field groups, options page, seeder
  and `get_field()` as ACF PRO does; free Duplicator 5 builds the package with the kit's filters.
- The kit's own tests in `tests/` (left out of release archives): `python3 -m unittest discover -s tests`.
- The website in `site/`: a landing page in a retro pixel style (Next.js static export, Tailwind 4, 8bitcn/ui,
  Pixelarticons). Auto, Light and Dark themes, a sticky menu on the right that follows the page, a "Why WordPress"
  comparison for sites built with AI or by hand, the author's contact and social links, patch notes read from this
  file. It builds for a subdomain or a subfolder too (`SITE_URL`, `SITE_BASE_PATH`). Release archives leave
  `site/` and `.github/` out.
- CONTRIBUTING.md and two issue templates: Report a problem, Share your setup.

### Changed

- analyze-source.py `--env doctor.json` fills the site draft's folder, address and how WordPress runs.
- new-site.py refuses the example values (Example Co, example.com) left in site.json.
- On a computer with no mail program (XAMPP, MAMP, WampServer, serve-wp), local mail is kept in `_setup/mail/` and
  reported as sent, so local forms answer as they will on live (`kitwp_mail_to_file` forces either way).
- The Duplicator steps follow Duplicator 5 (Backups > Add New > Backup Filters); the filters leave git folders out.
- `htaccess-live.txt` blocks Duplicator's leftovers (installer, its backup, the boot log, the archive,
  `dup-installer/`); live QA also checks `wp-content/duplicator-backups/`.
- The example profile and site file no longer assume one local app: the folder and the address come from
  doctor.py.
- README: requirements through doctor.py, a live address as a source, no paid plugin required.

### Fixed

- `new-site.py --force` replaced `build_field_groups.py` (by then the site's content model) and the parity routes
  and settings: they are kept now, like the plan.
- `serve-wp.py --background` wrote its PID file into the web root when `_setup/` did not exist yet.

## [0.3.0] - 2026-10-03

### Added

- One-command start: `/convert-to-wordpress <git URL, zip or folder>`. New `scripts/get-source.py` makes the
  working copy `<name>-source` (shallow git clone, safe unzip with a single top folder unwrapped, or a copy without
  node_modules and .git), writes `.source.json` (origin, commit or SHA-256, date) and lists secret files. The
  original is never touched.
- analyze-source.py creates the folders for `--json` and `--site-draft`.
- README: how to start, with sample commands and plain-word prompts.

### Fixed

- analyze-source.py reads the `<html>` attributes (lang, dir) from the home page (`index.html` nearest the top),
  not the first HTML file found.

## [0.2.0] - 2026-10-03

Tested on a real PHP and Tailwind landing page, Sprint 0 and all of Sprint 1.

### Changed

- Starter plugins: ACF PRO, Contact Form 7 and Yoast SEO (Yoast was a later install).
- Redirection is optional: only when the site has old URLs to redirect.
- On live, Converter for Media and Contact Form CFDB7 must be installed and active (SKILL.md, launch guide, runbook,
  Done means). Duplicator Pro stays the move to live.
- The profile's `extra_plugins` now holds only optional plugins of your own or your agency's.

### Added (from a trial run on a real PHP and Tailwind landing page)

- analyze-source.py reads server-rendered PHP sites (index.php plus partials): routes from the PHP files and
  `.htaccess`, the golden master by snapshots, the `<html lang>` from the header partial.
- It reads `package.json` even without a framework (build scripts, Tailwind version), skips placeholder tracking ids
  (GTM-XXXXXXX), lists self-hosted fonts, front-end libraries (Swiper, AOS, GSAP...), the code that sends mail, and
  files holding secrets or personal data (never copied).
- `--site-draft` writes a first site.json from the source; new-site.py fills SOURCE-NOTES.md section 1 from
  `_plan/analyze.json`.
- new-site.py writes the parity `routes.json` from the source's routes and sets the reveal rule for AOS.
- Kit: `KITWP_STYLESHEETS` and `KITWP_INLINE_CSS` ship the static site's own compiled CSS (several files and
  critical CSS in the head), in its order; `KITWP_PRELOAD_FONTS`; Google Fonts preconnects only when the site has
  Google font links.
- `tests/parity/swaptest.py`: the S1-05 swap test as a tool (the golden master with the theme CSS, one origin).
  `tests/parity/region-check.mjs`: the S1-07 pixel check of header, footer and pop-up before pages exist.
- `seed/php-content.php`: a PHP source's content variables as content.mjs for export.mjs (secrets and lead
  recipients left out).
- Setup guide: the direct underscoretw.com download for when `wp package install` fails. Gotchas: PHP source URLs,
  env stubs for the golden master, cache-busting queries, AOS in screenshots.

## [0.1.0] - 2026-10-02

First public version.

### Added

- `SKILL.md`: the whole conversion, from the intake questions to go-live and the report, with 13 rules and a
  "Done means" list.
- The team: owner, manager, lead developer guiding a front-end and a WordPress developer, UI, UX, security, tester
  and QA. Builders build, reviewers sign the gates, nobody approves their own work.
- The sprint life cycle (plan, build, review, test, demo, retro, gate), one sprint at a time:
  `scripts/build-map/gate.py` opens the next sprint only when the gate passes and the developer says go.
- Any source: plain HTML, Next.js, React, Astro, Vue, Gatsby, Nuxt, SvelteKit and others.
  `scripts/analyze-source.py` studies the stack, routes, Tailwind, forms, tracking, fonts and languages (including
  right-to-left) before anything is built.
- Starter themes: _tw when the source uses Tailwind, Barebones otherwise. `scripts/new-site.py` prepares either one
  and copies the kit; `--plan-only` writes the Sprint 0 plan before WordPress exists.
- Starter plugins: ACF PRO and Contact Form 7. The ACF menu always shows; field groups live in ACF JSON with stable
  keys, then sync, seed and clean.
- Static first, then dynamic: every page is diffed against the golden master (pixel, DOM, text and SEO).
- Forms and email: Contact Form 7 holds the form, the theme prints the static markup; one-part HTML email, honeypot,
  chat leads through the CF7 REST endpoint.
- SEO, tracking, accessibility, security and performance guides, old URLs kept with 301 redirects, JSON-LD rebuilt
  from the page.
- Launch: a Duplicator Pro runbook with rollback, live QA (pages, tracking, redirects, private files, host rules),
  test leads and a client-ready PDF report.
- `handoff.md` and `ai-handoff-summary.md` in every project, so any agent or developer can carry on.
- Install and run guides for Claude, Codex, Cursor, Gemini CLI, Antigravity, Grok Build and other agents.
- Any business, any country, any language.

## Rule history (moved from the skill text in 0.19.0)

The dated tags and origin stories that were in the skill text, word for word, by file and rule. The rules
themselves stay in the skill with their operative words.

- references/phases-and-qa.md > The fix loop, step 4: 0.18.0:
- references/phases-and-qa.md > Pass 1, then only what needs it (at most 3): (0.18.0, the lead, 12 Dec 2026: a real task ran about nine QA passes in three chats, because each pass searched wider; then "maybe 3 passes for those ... need ng client fix ... token din usage less" and "1 pass diba? if kailangan then 2 and if reallyneede 3 dun palang diba?")
- references/phases-and-qa.md > QA in the background: (0.18.0)
- references/phases-and-qa.md > QA sized to the task: (0.18.0, the lead, 11 Dec 2026: a real task's QA took 20 minutes on one page built on an existing template)
- references/phases-and-qa.md > The read-only QA check > Proves, not repeats: (0.18.0, the lead, 11 Dec 2026: a real task's reader re-ran all 19 checks the build had already proved)
- references/phases-and-qa.md > The read-only QA check > Pass 2 checks only pass 1's findings: (0.18.0)
- references/phases-and-qa.md > The read-only QA check > Decisions for the lead, not findings: (0.18.0, the lead, 11 and 12 Dec 2026: on a real task 3 of 4 findings were decisions already logged; another counted wording as findings)
- references/phases-and-qa.md > The read-only QA check > Not checked: (0.18.0)
- references/phases-and-qa.md > The stop report > Where it goes: (0.14.0, matching zoho-command-center 3.0.0)
- references/phases-and-qa.md > The stop report > Decisions after a QA pass: (0.18.0)
- references/phases-and-qa.md > Context and new chats: (0.14.0, matching zoho-command-center 3.0.0's task tab; was 50% and 75%)
- references/phases-and-qa.md > The progress page: 0.9.5 added
- references/phase-steps.md > The phase steps in full (intro): moved unchanged in 0.10.0
- references/phase-steps.md > P5 Fix and QA loop: 0.18.0:
