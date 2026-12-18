# Final live check kit

Used by the convert-to-wordpress skill after go-live. new-site.py copies this folder to `_plan/tools/report/` and the
report template to `_setup/launch/report.html`. Nothing here sends anything to a live site that it can store: every
live check reads it, except live-qa.py's one empty POST to wp-comments-post.php (no post id, nothing stored);
forms-check.py posts two test leads per form, on a local site only.

| File | What it does | Run |
|---|---|---|
| `live-qa.py` | One run, PASS or FAIL per check, then ALL PASS or N FAIL. Pages: every route (routes.json or `--routes`), sitemap URL, `/` and the thank-you page answer 200; a made-up path answers 404 twice. Old links: one 301 to the target, `?utm_source=qa` kept. Host rules: http, www and the other https host reach the canonical host in one 301. Private files answer 403 or 404 (`--leftovers` adds archive and installer names). Certificate covers the domain and www, more than 14 days left. Search engines: index (thank-you noindex), canonical on the canonical host, a Sitemap line in robots.txt, the sitemap answers 200 (`--hidden` before launch: noindex everywhere). No `.test` or `localhost` URL. One H1, a description, GTM. WebP: uploads images (and `--image`) answer WebP or AVIF. Cache: on LiteSpeed a second GET of `/` is a hit. Comments off: the empty POST gets 403 with the kit's marker (`--comments-open` skips it). Assets (own images, CSS, JS) answer 200; no mixed content on https; og:image on every page and it loads; form pages load the attribution scripts; `--source <url>`: title, description, canonical and robots as the source. Login (`--profile`, live): /wp-admin/ and /wp-login.php 404, the hidden login answers its form, the slug never printed. Requests run in parallel (`--workers`, default 4). Exit 3 when the host's bot filter blocks it | `python3 live-qa.py https://example.com GTM-XXXXXXX _setup/seed/redirects.json example.test --json live-qa.json` (`-` instead of the GTM ID skips the GTM checks; `-h` lists every option) |
| `forms-check.py` | P3 on the local site: each Contact Form 7 form on the page posted without JavaScript (303 to /thank-you/) with the Test ad tags, then from a plain visit, and the new emails in `_setup/mail/` against the lead-email standard (branded, the intent line first, Source "Paid Search (Google Ads)" and Campaign "Test", then "Direct", no old block). Refuses a host that is not local | `python3 forms-check.py http://site.test/contact/ --mail-dir _setup/mail` |
| `lead_email_check.py` | The lead-email standard (references/forms-email.md > The lead-email standard) on saved emails from any platform: .html, .eml, a raw dry-run file or its JSON; forms-check.py imports its checks | `python3 lead_email_check.py lead.eml --expect paid` |
| `speed.py` | PageSpeed Insights through its API, no browser: score, LCP, CLS, INP (field) per URL, mobile and desktop. Key optional (`PSI_API_KEY`, never printed); exit 2 when the API fails: use pagespeed.web.dev | `python3 speed.py https://example.com/ https://example.com/contact/` |
| `self-check.py` | Before every QA run (local, not live): the classes a build catches itself: field instructions, `(array)` on a field read, the ABSPATH guard, `phpcs:ignore` reasons, functions never called, missing files, files over 300 lines, starter leftovers, the launch files, acf-json and the oEmbed author not public, `img-dims` (an `<img>` without width and height), `comment-id` (a ticket, task, phase or step label in a code comment); with `--wp`, `tokens`: a `{name}` in published content that is not a global value | `python3 self-check.py <wp_root> --url http://site.test` |
| `qa-fast.py` | The fast path (site.json `path`: `fast`) on the local site, in place of a reader per phase: code (PHPCS, WordPress-Docs, npm lint), seeder (a run changes nothing), parity (every route at 1440, 768, 390 with the site.json masks), page-states, placeholders, forms (forms-check.py per form page), seo (seodiff.py), private-files (live-qa.py), self-check. One `PASS\|FAIL <check>: <summary> [log: _plan/logs/qa-fast-<check>.log]` line each, exit 0 only when all pass; `gate.py --fast` reads these lines from checks.md | `python3 qa-fast.py <wp_root> [--only code,seeder] [--wp "wp"]`; in checks.md: `checks.py run <task-dir> "qa-fast" --timeout 1800 -- python3 qa-fast.py <wp_root>` (outside a task: `_plan/checks.md`); `--list`, `--dry-run` |
| `nova-ready.py` | After the move, read-only (GET, no login): what Nova's bridge plugin needs: the REST API, application passwords, the recovery endpoint (path from the profile or `--recovery-path`), and with `--wp`/`--user` the Administrator role. Never says the connection works: the lead confirms it | `python3 nova-ready.py https://example.com --profile ~/.config/convert-to-wordpress/profile.local.json --wp "wp @live" --user <login>` |
| `live-qa-console.js` | The same checks inside a browser tab on the live site, for hosts whose bot filter blocks scripts. Set `window.LIVE_QA` first (see the file), paste, then read `window.__liveQa.summary` | browser console or a browser tool |
| `track.mjs` | Real-browser proof: the GTM container loaded, the dataLayer events, the tag hosts per page (the ads conversion only on /thank-you/) | `node track.mjs https://example.com GTM-XXXXXXX / /thank-you/` |
| `shots.mjs` | Live screenshots for the report: `path:width:name` (390 or less = phone) | `node shots.mjs https://example.com /:1440:home-desktop /thank-you/:1440:thankyou-desktop /a-page/:390:page-mobile` |
| `branding_check.py` | The agency badge and branded-email checks that self-check.py and live-qa.py share (not run on its own) | - |
| `form-layout.mjs` | A lead form against the form layout standard (references/forms-email.md > Form layout) at 1280 and 390 wide | `node form-layout.mjs https://example.test/contact/` |
| `pdf.mjs` | The report HTML to an A4 PDF, with other PDFs (the editing guide) appended | `node pdf.mjs report.html Final-Live-Check.pdf Editing-Guide.pdf` |
| `responsive.mjs` | QA's responsive rows per page and width: overflow, clipped text, text over an image under 4.5:1, tap targets under 24x24 px (figma-to-wordpress owns it; the same file) | `node responsive.mjs --base http://example.test --route / --route /about/ --out _plan/logs` |
| `pw.mjs` | Finds Playwright: the local install, NODE_PATH, then `npm root -g`; none: exit 2 with a FIX line | (used by the scripts above) |

Report: fill `_setup/launch/report.html` with verified facts only (`grep -n "\[\[" report.html` prints nothing when
done), put the screenshots next to it, then make the PDF. Plain language for the client: no phase numbers, no tool
names.

Playwright: `npm i -D playwright` here, then `npx playwright install chromium` (or use a global install; pw.mjs finds
both). Merging PDFs needs `pdf-lib` (`npm i pdf-lib`); without it: `qpdf --empty --pages a.pdf b.pdf -- out.pdf`.

Lighthouse: a regression guard during the build, and the fallback when the shared PageSpeed API key runs out. The
real check is PageSpeed Insights (pagespeed.web.dev) on staging and live:

```
npx -y lighthouse@12 https://example.com --quiet --chrome-flags="--headless=new" \
  --only-categories=performance,accessibility,best-practices,seo --output=json --output-path=_plan/logs/lighthouse.json
```

The JSON is large: read only the scores (`node -e "const r=require('./_plan/logs/lighthouse.json');for(const c of
Object.values(r.categories))console.log(c.id,Math.round(c.score*100))"`), the rest only for a failure.

Set `CHROME_PATH` when Chrome is not found (for example a Playwright Chromium). In a container add `--no-sandbox` to
the Chrome flags.

Blocked by the host: Imunify360 or a similar bot filter can answer scripted requests with "One moment, please" or 415.
Run `live-qa-console.js` in a real browser tab instead. Some browser tools refuse output that looks like cookies or
query strings: the console script prints without `=`, `;` and `?`.
