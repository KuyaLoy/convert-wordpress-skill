# Live QA and the report

Read this right after the move. The tools are in `_plan/tools/report/` (README there); the report template is
`_setup/launch/report.html`. Everything here only reads the live site, except live-qa.py's one empty comment POST
(it cannot store anything) and the three test leads, which the developer agrees to first.

## Contents

- The checks
- Test leads
- wp-admin on live
- Speed
- The report
- The task tracker and the stakeholder message
- The client pack
- Done means

## The checks

1. One command checks what we used to check by hand (GET requests, 0.5 s apart, plus the empty comment POST):

   ```
   python3 _plan/tools/report/live-qa.py https://<canonical host> <GTM-ID> _setup/seed/redirects.json <local_host> \
     --leftovers <name>_archive.zip,<name>_installer.php --image /wp-content/uploads/<an image>.jpg --json live-qa.json
   ```

   Give the site on its canonical host (with www if the site uses www). Each check prints PASS or FAIL, and the run
   ends with ALL PASS or N FAIL. It checks:
   - Pages: every route answers 200. Routes come from the theme's `tests/parity/routes.json` (or `--routes`), plus
     every sitemap URL, `/` and the thank-you page. A made-up path answers 404, twice.
   - Old links: every rule in `redirects.json` answers one 301 to its target, also with `?utm_source=qa` kept.
   - Host rules: `http://`, `http://www.` and the other https host each answer one 301 to the canonical host.
   - Private files: planning, handoff, installer, Duplicator, log and config files answer 403 or 404. Add the
     Duplicator archive and installer names with `--leftovers`.
   - Certificate: it covers the domain and www and runs more than 14 days. The expiry date is printed.
   - Search engines: every page is index (the thank-you page noindex), with a canonical on the canonical host.
     robots.txt has a Sitemap line and the sitemap answers 200.
   - Local leftovers: no `.test` or `localhost` URL in any page.
   - Page content: one H1 and a meta description. With a GTM ID: the container and the noscript on every page.
   - WebP: up to 6 images under `/wp-content/uploads/` on the checked pages, and `--image` (an original JPG),
     answer `image/webp` or `image/avif` (Converter for Media run). Cache: on LiteSpeed a second GET of `/` is
     `x-litespeed-cache: hit`. Comments off: the empty POST to `wp-comments-post.php` gets 403 "Comments are off on
     this site." (`--comments-open` when the site needs them; with `--wp`, no held comments).
   - reCAPTCHA: every checked page with a Contact Form 7 form loads the reCAPTCHA script (include the contact page
     in `--routes`). The rest of the live plugin checklist is ticked in RUNBOOK section 4.
   - Plugins: `plugin-check.py _plan/site.json --env live --profile ~/.config/convert-to-wordpress/profile.local.json --list <wp plugin list
     JSON> --themes <JSON> --core <file>` says OK: exactly the live list, each active, nothing else unless the task
     asked, no update left (staging: `--env staging`). Once live QA is at 0: Duplicator deleted, the report filled,
     Wordfence last, then `--done --files <listing>` (Duplicator gone, Wordfence active; `references/launch.md` >
     Go-live finish). The Login check needs `--profile` (the hidden login; the slug is never printed).

   Before launch (and on staging), add `--hidden`: then every page must be noindex, robots.txt must block
   everything, and no form page loads reCAPTCHA (staging gets no keys and none of the live plugins). Exit 3
   means the host's bot filter blocked it: run `live-qa-console.js` in a real browser tab instead.
2. `node _plan/tools/report/track.mjs https://<domain> <GTM-ID> / /thank-you/`: the container loaded, the
   dataLayer events, the tag hosts; the ads conversion request only on `/thank-you/`.
3. Real phones (the developer): iOS Safari and Android Chrome: menu, pop-up, forms, call links.
4. A quick visual pass at 1440, 768 and 390 on Home, one page per template, Contact and the thank-you page.
5. Nova readiness: `python3 _plan/tools/report/nova-ready.py https://<domain> --profile ~/.config/convert-to-wordpress/profile.local.json`
   (add `--wp "wp @live" --user <Nova's login>` with WP-CLI) says OK: REST API, application passwords, the bridge's
   recovery endpoint, the Administrator role. It never proves the connection; the lead confirms it
   (`references/launch.md` > After the installer).

## Test leads

- Ask the developer first. Three leads: the inline form, the pop-up, the chat, each named
  `TEST <developer> - please ignore (<form>)`.
- Use the real submit button so reCAPTCHA runs. With a browser tool: scroll the button into view, take a screenshot,
  click by coordinate, then confirm the URL is `/thank-you/` (a click by element reference can fire before the
  scroll finishes).
- The developer confirms the emails arrived; the host's delivery log (cPanel > Track Delivery) shows every
  recipient Accepted. Each email meets `references/forms-email.md` > The lead-email standard: pass/fail lines
  (`lead_email_check.py` on the saved emails, `--expect paid` or `direct`). The screenshots go in the report.
- Some tracking tasks have an "email enquiry test received" box: the developer ticks it.

## wp-admin on live

The ACF menu is there and the licence is Active; every field group shows as saved (nothing to sync); Theme
Settings and a template page open without errors; Contact Form 7 lists the forms; `debug.log` has nothing new.

## Speed

PageSpeed Insights, mobile and desktop, on the live site (and on staging before launch when there is a public
one): Home, one template page and Contact, in one call: `python3 _plan/tools/report/speed.py https://<domain>/
https://<domain>/<template page>/ https://<domain>/contact/` (the API: score, LCP, CLS, INP per URL and strategy;
an own key in `PSI_API_KEY`, never printed). Exit 2 (the API failed, often the shared quota): the browser check,
pagespeed.web.dev, mobile and desktop for each URL. Local Lighthouse (command in the tools README) is only
a regression guard during the build and when the PageSpeed key runs out. Report the numbers as they are, with one
plain sentence on what limits them (usually third-party scripts and icon fonts).

## The report

One PDF for the task tracker:

1. Screenshots: `node shots.mjs https://<domain> /:1440:home-desktop /thank-you/:1440:thankyou-desktop
   /<page>/:390:page-mobile /<page2>/:1440:page2-desktop`, plus the email screenshots.
2. Fill `report.html` with verified facts only: the summary, what was checked, the website task's requests one by
   one, the tracking task's requests, the test leads, the plugin versions (`plugin-check.py -v`) and the clean-up
   output, the screenshots, next steps (with every placeholder still on the
   site as a client to-do: page, field, what to send; `references/build.md` > The seeder; and every image on
   `_setup/seed/sharpness.md` as "a higher-resolution file can replace it": build.md > Media). `grep -n "\[\[" report.html`
   prints nothing when done (any shell: `python3 _plan/tools/report/text-check.py fill report.html` says OK).
3. The Nova row keeps the line "Nova: <lead> connects and confirms." (the lead's name, never a claim that Nova
   works).
4. `node pdf.mjs report.html Final-Live-Check.pdf ../handover/How-to-Edit-Your-Website.pdf` (the editing guide
   from the client pack appended; make it first: "The client pack" below).

Plain language for the client: no phase or step numbers, no tool names, no internal notes.

## The task tracker and the stakeholder message

Draft both and show them first. In a Command Center task the task tab posts each one only on the lead's OK typed
in that tab on that draft (zoho-command-center; no standing OK skips the draft); otherwise the developer posts them.

- **Task comment:** the live URL; what was checked (pages, old links and campaign URLs, GTM, the thank-you
  conversion, forms and emails, spam protection); the WordPress login (username and `[PASTE PASSWORD HERE]`; the
  login address is in the private client pack only, never in the comment: `references/launch.md` > Go-live
  finish); the images on `_setup/seed/sharpness.md`, said plainly ("only a small version exists; a larger file can replace it");
  where enquiry emails go; who does future edits; the PDF attached.
- **Stakeholder message** (the profile's role and channel, for example a chat message to the account manager):
  five to eight lines, the same facts, the login (username and the password placeholder; the address only in the
  private client pack), the same PDF.
- It says done: no question or "let me know", unless the task can't be finished without the answer. Search Console,
  indexing, sitemaps, rankings and new copy belong to whoever owns SEO: never asked for, offered or claimed as ours, and
  their supplied content gets no remark on its length or wording.

## The client pack

After the checks pass, make the client pack: a one-page "Your new website" sheet, the "How to edit your website"
guide (screenshots taken as the client's Editor) and a plain-language message, from `_setup/handover/`. Make the
guide's PDF before the report's, so the report can append it. Steps, the plain-English check and who gets what:
`references/handover.md`.

## Done means

Every route 1:1 and editable; forms and emails proven on live; GTM and the conversion proven; old URLs redirect;
installer and planning files private; the ACF PRO licence active (none with SCF); the board, both handoff files and
the project's lessons current; the report PDF, the client pack, the task comment and the stakeholder message handed to
the developer.
