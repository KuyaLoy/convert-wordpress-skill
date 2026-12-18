# {{SITE_NAME}}: WordPress launch runbook

Private (the developer). Live address https://{{LIVE_HOST}}, same host as the site it replaces, no DNS change.
Plan about 2 hours on a quiet day (not Friday). The developer does the hosting steps, one at a time, and says
"done" after each; the agent checks and gives the next step. The agent never types a password or key.

## 0. Go / no-go (the day before)

- [ ] P5 closed: `python3 _plan/tools/build-map/gate.py BUILD-MAP.md` shows QA found 0 and the Go-live; final
      local parity run clean; seeder second run "same" everywhere.
- [ ] New copy the static site did not have (a blog page, say) approved by the client; new URLs told to whoever
      runs SEO.
- [ ] reCAPTCHA v3 keys made for {{LIVE_HOST}}; badge position decided.
- [ ] Updates first, on local (or staging): `wp db export` (the backup), then `wp core update`,
      `wp plugin update --all`, `wp theme update --all` (ACF PRO through its licence); a parity spot check and
      `forms-check.py` again; then the package (references/launch.md > Go-live finish).
- [ ] Plugin zips are the newest: `python3 _plan/tools/launch/plugin-versions.py --profile ~/.config/convert-to-wordpress/profile.local.json`
      lists each zip's plugin, version and file date; the developer confirms each or replaces it in their folder
      (the agent never updates a zip).
- [ ] Mail: SPF includes the server (and the host's outgoing filter, if any); DMARC exists (cPanel > Email
      Deliverability shows both green).
<!-- if:redirects -->
- [ ] Old URL list complete: `_setup/seed/redirects.json` covers every old page and archive URL
      (`_plan/OLD-SITE-URLS.md`); the Redirection plugin is on the live plugin checklist (section 4).
<!-- /if:redirects -->
<!-- unless:redirects -->
- [ ] Old URLs: none to redirect (site.json "redirects" is false and `_plan/OLD-SITE-URLS.md` lists no 301), so no
      Redirection plugin. If old URLs turn up before launch: plan them, set "redirects": true in site.json and run
      `python3 <kit>/scripts/new-site.py _plan/site.json --launch-files` (this runbook again, with those steps).
<!-- /unless:redirects -->
- [ ] Where live leads go: {{LEADS_TO_ITEM}}
- [ ] Client to-dos told to the client: every seeded placeholder (`grep -rn "PLACEHOLDER" _setup/seed` or
      `python3 _plan/tools/report/text-check.py placeholders`, and
      "PLACEHOLDER" in the Media Library search) and every empty fact, each a `decided` finding on the board with
      what the client sends. Launching with any left is the client's choice; they go in the report's next steps.
<!-- if:portal -->
- [ ] Leads portal ready: the project exists in the portal admin (domain {{LIVE_HOST}}) and
      `python3 _plan/tools/report/leads-check.py` with the live key answers OK (the developer runs it; a GET stores
      nothing). On live the address and password go into Theme Settings > Leads portal (section 4).
<!-- /if:portal -->
- [ ] Rollback understood (section 6).

## 1. Back up the live site

Exact copies only (Compress and download, the raw download, `wp db export`, `cp -a` or tar), the size read back
equal; never a copy saved from File Manager's editor (it rewrites charsets and line endings).

1. cPanel > File Manager > `public_html`: select all > Compress > `<old>-backup-YYYYMMDD.zip`. Download it.
2. Download the current `.htaccess` separately (keep any "cPanel-generated handler" block).
3. If the live site is an old WordPress: also a full cPanel backup (home directory + database). Keep it 90 days.
4. Note the PHP version (cPanel > PHP Selector or MultiPHP Manager; WordPress needs 8.1+, aim for 8.3) and
   `max_input_vars` (5000 or more, or big ACF pages save emptied: references/launch.md > Changes on live after
   launch).

## 2. Build the package (local)

1. Stop `npm run dev` (or watch); <!-- starter:barebones -->`npm run build`<!-- /starter:barebones --><!-- starter:tw -->`npm run prod`<!-- /starter:tw --> in `wp-content/themes/{{THEME}}`.
2. Local checks: no PHP notices in `wp-content/debug.log` from today; ACF (or SCF) > Field Groups: nothing to sync.
3. Duplicator > Backups > Add New (older versions and Pro: Packages > New), default name. Backup Filters > File
   Filters (older: Archive > Files > Filters): tick Enable, then paste the output of
   `python3 _plan/tools/launch/duplicator-filters.py <root as Duplicator shows it> {{THEME}}<!-- starter:tw --> --starter tw<!-- /starter:tw -->`
   (full paths, each ending with `;`, one per line, never `;;`).
4. Build. Scan warnings about size usually point at a folder that should be filtered (tests, node_modules). On
   Windows with serve-wp, keep the Backups page open until it is done (reload it if it stays on "Initializing").
5. Download the installer and the archive.

## 3. Move it to the server

1. cPanel > MySQL Databases: new database, new user, all privileges. The developer keeps the password.
2. cPanel > PHP Selector: PHP 8.3 with zip, mysqli (nd_mysqli), pdo_mysql (nd_pdo_mysql), intl, imagick, opcache.
   "Class ZipArchive not found" in the installer = zip is off; an nd_mysqli "conflicting" warning is harmless.
3. Move the old site out of `public_html` into a sibling folder `<old>-old` (rollback = move it back). Leave
   `.ftpquota`, `.well-known` and `cgi-bin`.
4. Upload `installer.php` and the archive to `public_html`. Open `https://{{LIVE_HOST}}/installer.php`: database
   details (the developer types them), URL `https://{{LIVE_HOST}}`. Run it.
5. After the installer: nothing of it is left in `public_html` (anyone could download it): `installer.php` and
   `installer-backup.php` answer 404; `dup-installer/`, `dup-installer-bootlog__*.txt` and the archive (`.zip` or
   `.daf`) are gone. Duplicator keeps the original `.htaccess` in its `original_files_` folder.
6. `wp-config.php` (Duplicator copied the local one): `WP_ENVIRONMENT_TYPE` `production` (on "local" the seeder
   loads and every lead goes to the admin only), `WP_DEBUG`, `WP_DEBUG_LOG`, `WP_DEBUG_DISPLAY` false,
   `DISALLOW_FILE_EDIT` true. The `ACF_PRO_LICENSE` line from the local profile: removed, unless the developer
   chooses to keep it (it activates this URL too).
7. `.htaccess` = `_setup/launch/htaccess-live.txt` (paste the cPanel handler block back at the top if there was one).

## 4. Switch on (wp-admin, live)

1. Settings > Reading: untick "Discourage search engines". Settings > Permalinks: Save.
2. Local addresses: the installer replaced the local address, but other local hosts (a sister site's `.test` link,
   a setting saved with `localhost`) stay in the content and settings. Replace them, dry run first, then check:
   - [ ] `wp search-replace '//{{LOCAL_HOST}}' '//{{LIVE_HOST}}' --all-tables --dry-run --report-changed-only`, then
         without `--dry-run`; the same for each other local host the check below finds (its live address from the
         client or the plan).
   - [ ] `wp search-replace 'http://{{LIVE_HOST}}' 'https://{{LIVE_HOST}}' --all-tables --report-changed-only` (links
         saved over http).
   - [ ] `wp db search '[a-z0-9-]+\.test|localhost' --all-tables --regex` finds nothing (no WP-CLI: the same search in
         phpMyAdmin); live-qa.py's "local" check (section 5) finds no local host on any page.
3. **The live plugin checklist** (the one list; live only, staging gets none of it). Live has exactly ACF PRO,
   Contact Form 7, Yoast SEO, the plugins below and Duplicator until the clean-up (section 5), nothing else unless
   the task asks for it (site.json "task_plugins"). Each installed and active:
{{LIVE_PLUGINS}}
   - [ ] Contact Form CFDB7 (every enquiry kept in wp-admin).
   - [ ] Converter for Media (WebP and AVIF), then run: `wp converter-for-media regenerate` (or Settings >
         Converter for Media > the bulk optimisation); live-qa.py's WebP check (section 5) proves it.
<!-- if:redirects -->
   - [ ] Redirection: Tools > Redirection, import `_setup/seed/redirects.json` (the real list, not the sample). Every
         live redirect goes here, never in `.htaccess` (host rules only) or theme code.
<!-- /if:redirects -->
   - [ ] reCAPTCHA v3: Contact > Integration > reCAPTCHA, the keys for {{LIVE_HOST}} (the developer pastes them),
         active on every form: the test leads in section 5 go through with it.
<!-- if:leadsitem -->
   - [ ] {{LEADS_ITEM}}
<!-- /if:leadsitem -->
   - [ ] {{CACHE_PLUGIN}} (the cache plugin) on the kit's defaults, LiteSpeed Cache's Essentials preset:
         `wp litespeed-presets apply essentials` (page and browser cache on; CSS, JS and media optimisation off);
         `wp litespeed-purge all` after "Discourage search engines" is unticked and after every change. Any other
         setting only on request (then CSS and JS options one at a time, each with a parity spot check and
         `live-qa.py`).
<!-- unless:comments -->
   - [ ] Comments off: `wp-content/mu-plugins/kitwp-comments-off.php` came in the package;
         `wp comment list --status=hold --format=count` says 0 (live-qa.py's Comments off, section 5).
<!-- /unless:comments -->
   - [ ] WPS Hide Login (live only): `wp plugin install wps-hide-login --activate`, then
         `wp option update whl_page "$(python3 _plan/tools/kitprofile.py --login-slug)"` (the profile's login_slug;
         never typed into a file or a log); LiteSpeed Cache > Cache > Excludes > Do Not Cache URIs: `/<slug>/`.
         live-qa.py's Login check (section 5): /wp-admin/ and /wp-login.php 404, the login at /<slug>/.
   - [ ] Wordfence: NOT here. It is the very last step (section 5, after the clean-up and the report).
   Profile plugins come only from the developer's plugin folder (`plugin_zips`), never downloaded elsewhere. Prove
   the list and that nothing has an update left: on the server `wp plugin list --format=json
   --fields=name,status,title,version,update` > `_plan/live-plugins.json`, `wp theme list --format=json
   --fields=name,status,version,update` > `_plan/live-themes.json`, `wp core check-update --format=json` >
   `_plan/live-core.txt` (or the Plugins screen, one per line), then
   `python3 _plan/tools/report/plugin-check.py _plan/site.json --env live --profile ~/.config/convert-to-wordpress/profile.local.json --list _plan/live-plugins.json --themes _plan/live-themes.json --core _plan/live-core.txt`
   says OK (missing, inactive, extra, or an update left: FAIL); the report lists the versions (`-v`).
<!-- if:tracking -->
<!-- if:trackplugin -->
4. Tracking goes through {{TRACKING_WHERE}} only (the profile's tracking plugin): the Google Tag Manager ID
   {{GTM_ID}} goes in it, on live only. The theme has no tracking fields and loads no GTM of its own
   (`self-check.py --profile` flags it), so the container loads once.
<!-- /if:trackplugin -->
<!-- unless:trackplugin -->
4. Tracking: the Google Tag Manager ID {{GTM_ID}} goes where this build loads it ({{TRACKING_WHERE}}), on live
   only (local and staging stay empty). If a tracking plugin loads the same container, leave the theme's setting
   empty so it loads once.
<!-- /unless:trackplugin -->
<!-- /if:tracking -->
<!-- unless:tracking -->
<!-- if:trackplugin -->
4. Tracking: {{TRACKING_WHERE}} is installed and stays empty until the tracking task brings the GTM ID or the
   numbers; tracking goes through it only (no tracking fields or GTM in the theme).
<!-- /if:trackplugin -->
<!-- unless:trackplugin -->
4. Tracking: none in this build (site.json "gtm" is empty). If the tracking task brings an ID, add it here first.
<!-- /unless:trackplugin -->
<!-- /unless:tracking -->
5. ACF > Updates: the ACF PRO licence active (the developer). The ACF menu must show (never hide it on live).
6. Read `wp-content/debug.log` once (a second copy of a plugin gives "Cannot redeclare" fatals); list the live
   plugins for the handoff.
7. Users: the client's own login (Editor role) if they edit; never share the admin account.

**Staging** (a public copy before live, when the build has one): ACF PRO, Contact Form 7 and Yoast SEO only
(<!-- if:redirects -->Redirection for the redirects, <!-- /if:redirects -->Duplicator for the move); none of the live
plugin checklist and no reCAPTCHA keys (`plugin-check.py ... --env staging` says OK); it stays noindex
(`live-qa.py --hidden`). The import replaces wp-config, the root .htaccess and the Reading setting: the must-use
file `wp-content/mu-plugins/kitwp-environment.php` and the theme's `acf-json/.htaccess` travel in the package;
`wp eval 'echo wp_get_environment_type();'` on staging says `staging` (paste the output).

## 5. Checks (references/qa-report.md has the full list)

- [ ] `python3 _plan/tools/report/live-qa.py https://{{LIVE_HOST}}<!-- if:tracking --> --gtm {{GTM_ID}}<!-- /if:tracking --> --local {{LOCAL_HOST}} --theme wp-content/themes/{{THEME}}<!-- if:redirects --> --redirects _setup/seed/redirects.json<!-- /if:redirects --> --wp "wp @live"<!-- if:comments --> --comments-open<!-- /if:comments -->`
<!-- if:redirects -->
      (export the real redirects first, the seed file is a sample)
<!-- /if:redirects -->
      ALL PASS, WebP, Cache, Comments off and Login included (add `--profile ~/.config/convert-to-wordpress/profile.local.json`) (bot filter: run `live-qa-console.js` in a real browser
      instead).
<!-- if:tracking -->
- [ ] `node _plan/tools/report/track.mjs https://{{LIVE_HOST}} {{GTM_ID}} / /thank-you/`: GTM loaded; the conversion
      request only on /thank-you/.
<!-- /if:tracking -->
<!-- if:forms -->
- [ ] One real test lead per form ({{FORMS_LIST}}) with the real submit button: lands on /thank-you/, the email
      arrives, every recipient "Accepted" in cPanel > Track Delivery. Open the first form's page with
      `?utm_source=google&utm_medium=cpc&utm_campaign=Test&gclid=TEST`: its email starts with the intent line and
      shows Source "Paid Search (Google Ads)", Campaign "Test" and what the visitor did (CFDB7's eleven columns and
      the new ones too), a plain visit's lead shows Source "Direct", and GTM's preview shows `generate_lead` on
      /thank-you/ with `lead_channel` and `intent_score`.
      Both emails meet references/forms-email.md > The lead-email standard (the saved emails:
      `lead_email_check.py <file> --expect paid`, and `--expect direct`).
<!-- if:portal -->
      Each test lead also shows in the leads portal's form counts.
<!-- /if:portal -->
<!-- /if:forms -->
<!-- unless:forms -->
- [ ] No lead forms on this site (site.json "forms" is empty): no test leads.
<!-- /unless:forms -->
- [ ] Real phones (iOS Safari, Android Chrome): menu, forms, call links.
- [ ] `python3 _plan/tools/report/nova-ready.py https://{{LIVE_HOST}} --profile ~/.config/convert-to-wordpress/profile.local.json --wp "wp @live" --user <Nova's login>` OK;
      the report says "Nova: {{DEVELOPER}} connects and confirms." (the lead confirms it; never claimed).
- [ ] PageSpeed Insights, mobile and desktop, on Home, one template page, Contact (numbers go in the report as they are).
- [ ] Search Console: sitemap `sitemap_index.xml` submitted (whoever owns SEO).
<!-- if:redirects -->
- [ ] Next 30 days: Tools > Redirection > 404s weekly; add a redirect for anything real.
<!-- /if:redirects -->
<!-- unless:redirects -->
- [ ] Next 30 days: Search Console > Pages > Not found weekly; an old URL that is really used gets planned as a
      redirect (the Redirection plugin then joins the live plugins).
<!-- /unless:redirects -->

**Clean-up, the last step before the report**, once live QA is at 0 (the Go-live covered it, no extra ask):
- [ ] Duplicator > Backups: delete every backup; then Plugins: deactivate and delete Duplicator (Pro).
- [ ] File Manager: `wp-content/backups-dup-pro/` (or `backups-dup-lite/`, `duplicator-backups/`) and any installer
      or archive file in `public_html` deleted.
- [ ] Then the report (references/qa-report.md > The report), filled with the plugin versions; not sent yet.

**Wordfence, the very last step** (references/launch.md > Go-live finish, item 7):
- [ ] Wordfence (free) installed and active. All Options > Brute Force Protection: on, lock out after 5 login
      failures, "Disable WordPress application passwords" OFF (on by default; Nova needs them). Login Security >
      Settings: 2FA required for Administrator (each admin enrols with their own app). REST API not blocked.
- [ ] `nova-ready.py` again: OK (else fix the Wordfence setting it names); `live-qa.py` again: ALL PASS; one real
      admin login with 2FA at the hidden login (the developer). A clash on the hidden login: deactivate WPS Hide
      Login first, tell the lead.
- [ ] `plugin-check.py _plan/site.json --env live --profile ~/.config/convert-to-wordpress/profile.local.json --list _plan/live-plugins.json
      --files _plan/live-files.txt --done` says OK with a fresh plugin list and `ls -a ~/public_html
      ~/public_html/wp-content` saved as `_plan/live-files.txt` ("Duplicator gone", Wordfence active).
- [ ] The report gets these outputs, then the PDF and the hand-over.

## 6. Rollback (a check fails and cannot be fixed quickly)

1. Move the WordPress files out of `public_html` into `wp-failed-YYYYMMDD` (keep them for the fix).
2. Move `<old>-old` back into `public_html`; restore the old `.htaccess`.
3. A static site needs no database, so it is back at once. Check Home, a template page, the form.
