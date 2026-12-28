# Launch: Duplicator on cPanel, and changes after go-live

Read this after P5 closes with the developer's Go-live. The project's own step list is `_setup/launch/RUNBOOK.md` (from
`assets/launch/RUNBOOK.template.md`): go/no-go, backup, package, move, switch on, checks, rollback. The developer
does every hosting step; the agent gives one step at a time, waits for "done", checks, then gives the next.

## Contents

- Before the day
- The package
- The move
- After the installer
- Go-live finish
- The client's login
- Other hosts
- Changes on live after launch
- Host quirks

## Before the day

- gate.py has closed P5 (QA found 0, the Go-live given); the final full parity run is clean; the seeder's second run says "same".
- The launch files are written for this site from site.json: `"www"` (true: the bare domain and http go to
  https://www. in one hop; false: the reverse; without it, a domain written as www.… means www), `"forms"` (the
  test-lead step names only these), `"chat"`, `"blog"` and `"search"` (else the theme answers 404 for archives, feeds and search), `"redirects"` (the Redirection steps only when true or
  OLD-SITE-URLS.md has a 301 row), `"palette"` and `"content_size"` (theme.json). After a site.json change:
  `python3 <kit>/scripts/new-site.py site.json --launch-files` writes RUNBOOK.md and htaccess-live.txt again and
  keeps the old copies in `_setup/launch/before-<time>/`.
- htaccess-live.txt denies readme.html, license.txt, wp-config-sample.php, xmlrpc.php, the theme's acf-json,
  node_modules, vendor, tests, composer and package files, phpcs.xml.dist, *.md and *.log, and sends
  X-Content-Type-Options, Referrer-Policy and X-Frame-Options. The RUNBOOK's switch-on steps replace the local
  addresses in content and settings (then `wp db search` finds none) and fill the tracking ID when the site has one;
  the go/no-go list names where live leads go (each form's To and the settings email: the client's live addresses)
  and the client to-dos (the seeded placeholders).
- The client approved any new copy; new URLs are known to whoever owns SEO.
- reCAPTCHA keys exist for the live domain and the local host; the badge position is decided.
- Mail: SPF includes the server (and the host's outgoing filter, for example MailChannels) and a DMARC record
  exists (cPanel > Email Deliverability).
- A quiet day, not a Friday, with about two hours free.

## The package

- Build the theme assets (Barebones `npm run build`; _tw `npm run prod`), with `npm run dev` stopped.
- Duplicator: the free plugin (`duplicator`) is enough for a normal site; Pro adds scheduled and cloud backups,
  server-to-server import and more. Tested free: Duplicator 5 on WordPress 7.1, with every private path left out.
- Duplicator > Backups > Add New (older versions and Pro: Packages > New). Backup Filters > File Filters: tick
  Enable, then one textarea: full paths, each ending with `;`, one per line, never `;;`. Generate them:
  `python3 _plan/tools/launch/duplicator-filters.py <root as Duplicator shows it> <theme>` (add `--starter tw` for
  _tw, `--check <root on this machine>` to mark paths that do not exist). Left out: the plan, setup and handoff
  files, debug.log, the theme's tests (parity shots can be gigabytes), node_modules, vendor, build configs,
  dotfiles and git folders, readme.html, `wp-content/upgrade*`.
- A size warning in the scan usually points at a folder that should be filtered.
- On serve-wp: macOS and Linux run four PHP workers, so the backup builds on its own in about a minute. On
  Windows it answers one request at a time: Duplicator then lets the browser drive the build ("Client-side
  Kickoff"), so keep the Backups page open until the backup is done, and reload it if it stays on "Initializing"
  for a minute. The scan's Next can take about 45 seconds there.

- **No wp-admin login needed (Duplicator Pro):** `wp duplicator build --template=<id> --phpzip`. Set the
  template once (`wp eval-file`: `TemplateEntity` copy of the default, `archive_filter_on`, `archive_filter_dirs`
  and `archive_filter_files` from the filter lists, `installer_opts_secure_on = 1` with a password, and the global
  installer name mode `withhash`). The agent generates the installer password and writes it to a file OUTSIDE the
  project (never in chat or notes); the developer pastes it into the installer, and the file is deleted after.
- Check the archive before upload: list it (PHP ZipArchive) and grep for the private paths; the database dump is
  in `dup-installer/dup_descriptors_*/db_dumps/`.

### One command with Duplicator Pro

`python3 _plan/tools/launch/package.py <wp_root> <theme> [--starter tw]`

- It needs WP-CLI and an active Duplicator Pro. Pass `--wp "php <path>/wp-cli.phar"` when `wp` is not on PATH.
- It takes the filters from `duplicator-filters.py` and saves them in a Duplicator Pro template named "launch".
  The template turns on the installer password. The installer name gets a hash.
- It makes a new installer password and writes it to a file outside the project (default: the system temp
  folder; the path is printed). The password never shows on screen. The developer pastes it into the installer,
  then deletes the file.
- It builds the backup, checks the archive for private files, a database dump and the wp-config copy, then copies
  the archive and the installer (as `*_installer.php`) to `_setup/launch/upload/`.
- `--dry-run` shows the filter counts and the steps, and builds nothing.
- Exit codes: 0 ok, 1 usage, 2 Duplicator Pro not active, 3 build failed, 4 private files found (nothing copied).

## DNS first (optional): the maintenance page

When the developer wants DNS switched before the install, the docroot is public at once. Put up the 503 page
first: `_setup/launch/maintenance/maintenance.html` and `htaccess-maintenance.txt` (as `.htaccess`; keep any
cPanel block below it). Every path answers 503 with Retry-After, `.well-known` and the installer still pass. Check
with `curl --resolve <host>:443:<server ip>` (GET only; `curl.exe` in Windows PowerShell) before the A record
changes.

## The move

- Back up first: compress `public_html` and download it; download `.htaccess` on its own (keep any
  "cPanel-generated handler" block). Replacing an old WordPress: a full cPanel backup too (home directory and
  database).
- New database and user (the developer keeps the password). PHP 8.3 with zip, mysqli, pdo_mysql, intl, imagick and
  opcache. "Class ZipArchive not found" in the installer means zip is off.
- Move the old site into a sibling folder (`<old>-old`) so rollback is one move. Leave `.ftpquota`, `.well-known`
  and `cgi-bin` where they are (they may not exist: fine).
- **The upload, by size, chosen in the plan** (never found out halfway; the developer hears only the way and his click):

  | Biggest file | Way |
  |---|---|
  | Under 10 MB | the browser's upload tool |
  | 10 to 150 MB | an upload tool that takes a local path (chrome-devtools `upload_file`; Playwright: files inside the project folder only) on the cPanel upload page; the developer signs in once in that window. No such tool: zips under 10 MB, split by folder; one file that cannot be split: the developer uploads it in File Manager |
  | Bigger | SFTP or SSH (rsync `--partial` resumes); the developer signs in or sets the key once. Neither there: the developer uploads it in File Manager |
  | Any size, site already online on another server | server to server: Duplicator Pro import, or the new server downloads it |

  Before: free disk space for the archive plus the unpacked files; old backups and caches left out; a big `uploads`
  folder apart from code and database, by year. After: compare the sizes. (150 MB was tested on a local page; a host
  can set its own limit.)
- Upload `installer.php` and the archive; run the installer with the https live URL; the developer types the
  database details.

## After the installer

- **The installer replaces `.htaccess` the moment it extracts** (the maintenance page and every private-path rule
  are gone) and moves the host's `.htaccess`, `.user.ini` and `php.ini` into
  `dup-installer/dup_descriptors_*/orig_files/installer_host_*`. From then on the archive (with wp-config inside)
  is downloadable by its name until the clean-up. Do the clean-up at once: log in from the installer's last step
  (it removes its files). If the developer's machine cannot reach the site yet (DNS cache), remove the archive,
  the installer, `dup-installer/` and the boot log through cPanel straight away; do not wait.
- Then restore the host's `php.ini` and `.user.ini` from those copies, and append the old `.htaccess`'s
  cPanel-generated block (handler or "php ini directives") below `htaccess-live.txt`.
- **Installer screen:** it fills the site URL from the host you opened it on. Open it on the canonical host, or
  switch to Advanced and set every URL field (site, wp-content, uploads, plugins, mu-plugins) to it. Switching
  to Advanced reloads the form and clears the database fields: switch first, then type them. A MariaDB vs MySQL
  notice is harmless for utf8mb4 tables.
- Nothing of the installer is left in `public_html` (anyone could download it): `installer.php` and
  `installer-backup.php` answer 404, and `dup-installer/`, `dup-installer-bootlog__*.txt` and the archive (`.zip` or
  `.daf`) are gone. The installer's last step offers to remove them; `htaccess-live.txt` blocks them as well.
- wp-config: `WP_ENVIRONMENT_TYPE` production, debug off, `DISALLOW_FILE_EDIT` true; the `ACF_PRO_LICENSE` line
  from the local profile removed, unless the developer chooses to activate the live URL with it. Left on `local`, the seeder
  loads and every lead goes to the admin only.
- `.htaccess` = `htaccess-live.txt`: http and www to https in one hop, the private-files block, the WordPress
  block, compression and caching.
- **The live plugin checklist** is RUNBOOK section 4 (`_setup/launch/RUNBOOK.md`), the one list: the profile's
  live plugins from the developer's plugin folder (`plugin_zips`; `plugin-versions.py` in the go/no-go list shows each
  zip's version; `"where": "live"` ones are installed here first, never on local or staging), Contact Form CFDB7,
  Converter for Media, Redirection when the site has any redirect (every live redirect goes there, never `.htaccess`
  or theme code), the reCAPTCHA v3 keys on every form, the cache plugin (LiteSpeed Cache unless the profile's
  `cache_plugin` names another), and the leads portal on every lead form when the profile names one; how each is
  finished: > Go-live finish. Live has exactly ACF PRO, Contact Form 7, Yoast SEO and this list (Duplicator until
  the clean-up), nothing else unless the task asks (site.json `"task_plugins"`): `plugin-check.py --env live`.
  **Staging** (a public copy before live) gets ACF PRO, Contact Form 7 and Yoast SEO (Redirection if needed), none
  of the list and no reCAPTCHA keys (`plugin-check.py --env staging`), and stays noindex (`--hidden`). A Duplicator
  import replaces wp-config, the root .htaccess and the Reading setting: the must-use file
  `wp-content/mu-plugins/<prefix>-environment.php` (new-site.py writes it; it travels in the package) sets
  `WP_ENVIRONMENT_TYPE` by host when wp-config does not (the live host production, a local address local, any other
  host staging) and keeps staging noindex; `acf-json/.htaccess` blocks the field files inside the theme. After the
  import, check: `wp eval 'echo wp_get_environment_type();'` says staging, and `live-qa.py --hidden` passes.
- wp-admin: untick "Discourage search engines"; save permalinks; the reCAPTCHA keys and the ACF licence (the developer
  types them); tracking set for the live host (in the profile's tracking plugin only, when it names one); Converter for
  Media and Contact Form CFDB7 installed and active (ask first), then the profile's `extra_plugins` (the `required` ones
  must be active; a plugin that registers itself with an outside service on activation is activated again once DNS
  points here); read `debug.log` once; list the live plugins.
- Leads portal (only when the profile names one; then on the live plugin checklist): the address and password go
  into Theme Settings > Leads portal on live (the developer, as an administrator; wp-config constants win when
  defined; the theme never sends from local, development or staging), `leads-check.py --site` on live answers OK,
  then one TEST lead per form shows in the portal's counts.
- After DNS moves: run AutoSSL again (cPanel > SSL/TLS Status) and check the new certificate covers the apex and
  www. An old `_acme-challenge` TXT record left in the zone breaks the wildcard check ("Incorrect TXT record"):
  remove it.
- **Nova readiness** (Nova is the company's AI; it connects through the profile's bridge plugin):
  `python3 _plan/tools/report/nova-ready.py https://<domain> --profile ~/.config/convert-to-wordpress/profile.local.json`, with
  `--wp "<WP-CLI command>" --user <Nova's login>` when WP-CLI runs on the host. It only reads (GET, no login): the
  REST API, application passwords, the bridge's recovery endpoint and the user's role. The go-live report gets the
  line "Nova: <lead> connects and confirms." The skill never installs or connects Nova and never says Nova works:
  only the lead can tell. When the lead reports the connection fails although the plugin is active: look in
  WordPress first (the security plugin's settings, such as Wordfence's option that disables application passwords;
  a `wp_is_application_passwords_available` filter; the user's role), then hosting (a WAF or ModSecurity rule
  blocking `/wp-json`, an `Authorization` header the server strips). A fix that needs a hosting change: draft a
  short client notice for the lead's OK; it is never sent without that OK.
- Then live QA (`references/qa-report.md`).
- Rollback when a check fails and cannot be fixed quickly: move the WordPress files out, move the old site back,
  restore the old `.htaccess`. A static site needs no database, so it is back at once.

## Go-live finish

The one list of what finishes the plugins at go-live, in this order (RUNBOOK sections 0, 4 and 5 follow it):

1. **Updates first**, on local (or staging): a backup (`wp db export`), then `wp core update`,
   `wp plugin update --all`, `wp theme update --all` (ACF PRO through its licence), then the checks again (a parity
   spot check, `forms-check.py`), then the package. On live nothing has an update left: `plugin-check.py` with
   `--list` (`wp plugin list --format=json --fields=name,status,title,version,update`), `--themes` and `--core` says
   OK; the report lists the versions from those JSON files.
2. **Converter for Media** installed and run: `wp converter-for-media regenerate` (or Settings > Converter for
   Media > the bulk optimisation). Proof: live-qa.py's WebP check.
3. **LiteSpeed Cache** (or the profile's `cache_plugin`) on the kit's defaults, LiteSpeed's Essentials preset:
   `wp litespeed-presets apply essentials` (page cache and browser cache on; CSS, JS and media optimisation off; or
   LiteSpeed Cache > Presets > Essentials > Apply). `wp litespeed-purge all` after search engines are allowed (else
   pages keep the old robots meta for a week) and after every change. Any other setting, or removing it, only on
   request: then CSS and JS options one at a time, each with a parity spot check and live-qa.py. Proof: live-qa.py's
   cache check.
4. **Comments off** unless the brief needs them (`build.md` > Comments off). Proof: live-qa.py's comments check.
5. **Hidden login: WPS Hide Login** (live only, never local or staging): `wp plugin install wps-hide-login
   --activate`, then `wp option update whl_page "$(python3 _plan/tools/kitprofile.py --login-slug)"` (the profile's
   `login_slug`: one team slug for every site, never a word bots try; inside `"$(...)"` nothing shows it; never
   run it bare). Without
   WP-CLI: Settings > WPS Hide Login > Login url (the developer types it). "Redirection url" stays `404`. Logged
   out, /wp-admin/ (redirected to /404/) and /wp-login.php then answer 404 and the login lives at /<slug>/; WP-CLI, admin-ajax.php, cron
   and the REST API are untouched. LiteSpeed Cache > Cache > Excludes > Do Not Cache URIs: add `/<slug>/` (WPS Hide
   Login's own advice for cache plugins). The slug never goes into a file, log, report or task comment; the client
   gets it only in the private client pack (`[[LOGIN_URL]]`). Proof: live-qa.py's Login check.
6. **Duplicator deleted** once live QA is at 0, with no extra ask (the Go-live covered it): its backups (Duplicator
   > Backups), the plugin, its backups folder and any installer or archive. Then the report is filled (not sent).
7. **Wordfence installed, the very last step** (live only; free; after live QA is at 0 and the report is ready, so
   it never blocks our own access while we build and check). Wordfence is the one security plugin: its own
   brute-force protection and 2FA, no other login plugin beside it.
   - All Options > Brute Force Protection: on, "Lock out after how many login failures" 5 (the kit's default), the
     rest Wordfence's defaults, and **"Disable WordPress application passwords" OFF** (in the same section;
     Wordfence switches it on by default; Nova's bridge needs application passwords).
   - Login Security > Settings: 2FA required for the Administrator role (each admin enrols with their own
     authenticator app: the developer and the lead, never the agent). An application password's REST call is not
     asked for 2FA. The REST API stays open (no "disable REST" option), the bridge's recovery endpoint
     is allowed (Firewall > Allowlisted URLs when it is blocked), Nova's user keeps the Administrator role.
   - Then again: `nova-ready.py` OK (else fix the Wordfence setting it names, never skip), `live-qa.py` ALL PASS
     (forms, WebP, cache, the hidden login), and one real admin login with 2FA at /<slug>/ (the developer). A 2FA or
     CAPTCHA screen that fails on the hidden login [unverified: a clash reported with WPS Hide Login]: deactivate
     WPS Hide Login first (access comes first), tell the lead.
   - Last: `plugin-check.py --env live --done --files` proves Duplicator gone and Wordfence and WPS Hide Login
     active. The report gets these outputs and "Nova: <lead> connects and confirms."

## The client's login

The client gets their own login with the Editor role, never an administrator. The theme's `client-admin.php`
gives that role a short, plain wp-admin (`references/build.md` > The client's wp-admin).

- Create it on live once the site works, with the client's own email:
  `wp user create <login> <email> --role=editor --send-email`
  Without WP-CLI: Users > Add New, role Editor, "Send the new user an email" ticked.
- The client sets their own password from that email. The agent never types or sees a password.
- Never share the admin account, not even for a day.
- The developer opens wp-admin once with an Editor login and checks the menu, the dashboard widget and that a page
  saves. `KITWP_CLIENT_HELP` in `config.php` is the "Need help?" line; empty hides it.

## Other hosts

Duplicator works on most hosts. Without cPanel: the same steps through the host's file manager, database tool and
PHP settings. With shell access: WP-CLI (`wp db export`, copy the files, `wp db import`,
`wp search-replace 'http://<local_host>' 'https://<domain>' --skip-columns=guid --report-changed-only`), then the
same wp-config,
`.htaccess` and wp-admin steps. Ask the developer which path the host allows.

## Changes on live after launch

- Surgical: change only what the task needs. Keep a rollback copy of every file you replace
  (`_setup/launch/rollback-<date>/`), and test before and after.
- Backups only as exact copies: cPanel Compress and download, the raw download, WP-CLI or SSH (`wp db export`,
  `cp -a` or tar), the size or checksum read back equal. Never a copy made by opening or saving a file in
  File Manager's editor (it rewrote a page's charset meta; its save turned LF into CRLF). With the zoho-command-center
  skill installed: its `scripts/cpanel_backup.js` (the zoho-command-center skill's `references/safety.md` > Live
  WordPress edits).
- A live page with big ACF fields (Flexible Content): never Preview Changes or Update before PHP `max_input_vars` is
  above the edit form's input count (browser console: `document.querySelectorAll('#post [name]').length`;
  `wp eval 'echo ini_get("max_input_vars");'`). Over it, PHP cuts the POST and the page saves with its fields
  emptied (a Preview became a live Update). Raise it (the host's PHP settings, 5000 or more) or change the content
  through WP-CLI.
- Build a PHP file completely before it replaces a live one (php -l, PHPCS and the duplicate function check).
- Theme fixes ship as `<theme>-theme-update-<date>.zip` with 0644 files and 0755 folders (zips made in some VMs keep
  0700 modes, and LiteSpeed answers 403).
- Field group edits made on live write JSON into the live theme: copy `acf-json/` back to local.
- The developer may install plugins on live after the move: list them before writing the handoff.
- A content task (a doc into a page, a copy edit) may prove its text with the zoho-command-center skill's shared
  checker, `python <zoho skill folder>/scripts/doc_check.py --help`, in any AI tool, instead of writing its own
  checks script. A site conversion keeps this kit's parity checks and `text-check.py`.

## Host quirks

- **LiteSpeed** can answer a repeat request for a missing URL with a soft 404 (status 200): check the 404 twice.
- **Imunify360** (and similar bot filters) can answer scripted requests with "One moment, please" or 415: run the
  checks in a real browser (`live-qa-console.js`).
- `.well-known` must keep working for certificate renewals: the host rules skip it.
