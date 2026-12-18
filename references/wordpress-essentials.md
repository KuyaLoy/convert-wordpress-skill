# WordPress essentials

The WordPress rules every build follows, in one place. This file is a stable entry point: other skills (for
example figma-to-wordpress) read it by path, `<convert-to-wordpress>/references/wordpress-essentials.md`, and follow
the links in it; they never copy its rules. Headings stay the same between versions; details live in the files each
section names. `<kit>` is this skill's folder; in a project the tools are in `_plan/tools/`.

## Contents

- Plugins: local and live
- Local setup in one go
- Theme
- Fields: ACF PRO
- Forms and email
- SEO
- Security
- Speed
- Launch
- Live QA and handover
- Passwords and keys

## Plugins: local and live

| Plugin | Slug | Where | When |
|---|---|---|---|
| ACF PRO | `advanced-custom-fields-pro` (the developer's zip, profile `plugin_zips.acf_pro`) | local, staging, live | Setup (default; Secure Custom Fields `secure-custom-fields` only if the developer asks) |
| Contact Form 7 | `contact-form-7` | local, staging, live | Setup |
| Yoast SEO | `wordpress-seo` | local, staging, live | Setup; seeded in the SEO phase |
| Redirection | `redirection` | local and staging only if needed; live when the site has any redirect | Every live redirect goes here (never `.htaccess`, which keeps the host rules, or theme code) |
| Duplicator (Pro) | `duplicator` or the developer's Pro zip | local; live until the clean-up | The move to live; deleted with its backups as the last go-live step (live QA at 0), before the report |
| Converter for Media | `webp-converter-for-media` | **live only** | Installed and run at launch (`wp converter-for-media regenerate`): WebP and AVIF for the uploads |
| Contact Form CFDB7 | `contact-form-cfdb7` | **live only** | Installed at launch: every enquiry kept in the database |
| WPS Hide Login | `wps-hide-login` | **live only** | Installed at launch: the login at the profile's `login_slug`, /wp-admin and /wp-login.php 404 logged out |
| Wordfence | `wordfence` | **live only** | The very last go-live step: brute-force protection and 2FA for administrators; application passwords left on (Nova) |
| LiteSpeed Cache (or the profile's `cache_plugin`) | wordpress.org | **live only** | The default cache plugin on live, on its Essentials preset (page and browser cache); anything else only on request, one option at a time with a parity check |
| The profile's `extra_plugins` | per entry | `"where": "live"`: **live only**; `"all"` (or `required` without `where`): everywhere | `required` ones: Setup (`all`) or launch (`live`), and active on live; others when the entry says |

Live has exactly this list (Duplicator only until the clean-up) and nothing else unless the task asks for it
(site.json `"task_plugins"`: names or `{"name", "slug", "where"}`). `scripts/report/plugin-check.py` proves it per
environment from `wp plugin list` (missing, inactive, extra, a live-only plugin on staging, Duplicator left after
the clean-up). reCAPTCHA v3 (and the leads portal, when the profile names one) are on every live lead form, proven by one TEST
lead per form.
When the profile names a tracking plugin (`tracking.plugin`), tracking goes through it only: no ACF tracking fields
or options, no GTM in the theme (`self-check.py --profile` flags both). Never ACF PRO and Secure Custom Fields
active together. Read `wp-content/debug.log` after every install.
Details: `references/setup.md` > Starter plugins, `references/launch.md` > After the installer.

## Local setup in one go

After the plan OK, without asking at each step (the plan lists the downloads):

```
python3 _plan/tools/setup/setup.py <wp_root>/_plan/site.json --profile ~/.config/convert-to-wordpress/profile.local.json [--dry-run]
```

One command (doctor.py ran at intake): the local database if missing, WordPress with checksums, wp-config (local,
debug log, the `ACF_PRO_LICENSE` line), serve-wp.py when the local app has no site addresses, then install-wp.py: the default local admin from the profile's `local_admin` (username, e.g. `agency-dev`, email,
password), local sites only; permalinks `/%postname%/`, search engines discouraged, the fresh-install samples,
Hello Dolly and Akismet removed; Contact Form 7 and Yoast from wordpress.org with every file checked; ACF PRO from
the developer's zip; all activated. ACF PRO activates itself when the profile has `acf_pro_license` (written into
local wp-config files only, never printed); otherwise the developer pastes the key into `ACF_PRO_LICENSE`.
Details: `references/setup.md` > WordPress.

## Theme

Classic PHP theme, GPL. **The source is Tailwind, or the site is clearly easier in Tailwind (repeating tokens,
many reusable sections): _tw** (generated with the slug and prefix). **A normal site that doesn't really need
Tailwind: Barebones with CSS-variable tokens.** The plan names the choice and one reason. `new-site.py` prepares it and copies the kit in (head, clean-up, ACF, media, forms, seeder,
schema, client admin). Every global prefixed; PHP 8.1 to 8.4; escape at output; after every PHP save `php -l`,
PHPCS and the duplicate function check. Tokens, not one-off values; ship only what is used; `npm run lint` and
the read-only code review at every phase gate on the full path; on the fast path, once, by the P5 reader
(`references/build.md` > Code quality). Details:
`references/setup.md` > The starter theme, `references/build.md`.

## Fields: ACF PRO

Pages, not custom post types (URLs stay at the root). Fixed templates where pages share a layout; one Flexible
Content field ("Page Sections") for one-off pages. Field groups from `_plan/tools/acf/build_field_groups.py`
(stable keys, local JSON in `acf-json/`), synced with `sync.php`. Anything on two pages lives in Theme Settings (an
options page) with tokens (`{phone}`, `{year}`). Logos, the Site Icon, email images and content images go into the
Media Library and are set in fields, never hard-coded. The ACF menu shows to administrators, on live too. Seeded
by Tools > Seeder (local only; a second run says "same"). Details: `references/build.md` > ACF, Media, The seeder.

## Forms and email

Contact Form 7 holds each form and its email; the theme prints CF7's tags as the design's markup. Forms post
natively and answer 303 to `/thank-you/` (works without JavaScript); autop off. Every notification and auto-reply
uses the branded HTML template (logo and agency badge from Theme Settings), envelope sender and Message-ID on the
domain. Spam: the honeypot plus reCAPTCHA v3. Local mail goes to `_setup/mail/`. Thank-you and 404 pages always
exist (thank-you noindex). Details: `references/forms-email.md`, `references/build.md` > Thank-you and 404.

## SEO

Standard by default: Yoast seeded (its schema replaced by the theme's JSON-LD), a title, description and canonical
per page, one H1 and a clean heading order, alt text, robots and the sitemap, `/thank-you/` noindex, old URLs as
301s (query strings kept), tracking as the task says. Details: `references/seo-security.md`.

## Security

No secrets in files or chats; private files (`_plan/`, `_setup/`, handoff files, BUILD-MAP.md, debug.log) answer
403; REST users hidden; file editing off; nonces and capability checks; input sanitised, output escaped; debug off
on live; the installer removed after the move; the client gets their own Editor login. Details:
`references/seo-security.md` > Security.

## Speed

Built to Core Web Vitals from the first section: LCP preload and `fetchpriority`, sized srcset in WebP, nothing lazy
above the fold, reserved media space, metric-matched fallback font, minimal deferred JavaScript, caching and
compression in `.htaccess`. Aim: PageSpeed Insights passes on live (mobile and desktop); it is a target, not a
must. The live cache plugin is LiteSpeed Cache by default (the profile's `cache_plugin` names another); a heavy
design that misses a pass gets its further options one at a time; the design is never changed for a score, and
parity is checked again after. Details:
`references/seo-security.md` > Performance.

## Launch

Updates first (core, plugins, themes, on local after a backup), a backup of the live site, a Duplicator package
(filters from `duplicator-filters.py`), the old site moved aside for rollback, the installer, then: production in
wp-config, debug off, `.htaccess` from `htaccess-live.txt`, search engines allowed, permalinks saved, licences and
reCAPTCHA keys (the developer), tracking, the live plugins finished (Converter for Media run, the cache preset,
comments off, the hidden login), debug.log read once; Duplicator deleted, then Wordfence last. Details: `references/launch.md` > Go-live finish.

## Live QA and handover

`live-qa.py` on the live host, tracking checked, three test leads with the real submit button, PageSpeed Insights,
the report as one PDF, the client pack (website sheet, editing guide, message). Details: `references/qa-report.md`,
`references/handover.md`.

## Passwords and keys

The agent never types a password, licence key or API key, with one exception: the developer's **default local
admin password**, which install-wp.py reads from `profile.local.json` (never committed) for a local site only,
passes to PHP through the environment, and never prints. The ACF PRO key in the same profile (`acf_pro_license`)
is the developer's own entry too: make-wp-config.py writes it into local wp-config files only. Live admins get their own strong password, typed by the
developer; reports say `[PASTE PASSWORD HERE]`.
