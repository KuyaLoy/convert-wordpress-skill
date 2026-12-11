# Forms and email: Contact Form 7, 1:1

Read this in P3. The code is the theme's `includes/forms.php` (CF7 setup, ids, redirect) with one file per job:
`forms-controls.php` (tag markup), `forms-spam.php` (honeypot, reCAPTCHA), `forms-mail.php` (mail tags, branded
mail), `forms-autoreply.php` (the auto-reply's blocks), `forms-attribution.php` and `forms-lead-*.php` (where the
lead came from), `forms-local-mail.php` (local capture) and `forms-portal.php` (the leads portal); the seed files are
`_setup/seed/forms.json`, `quote-form.txt`, `chat-form.txt`, `lead-email.html` and `autoreply-email.html`.

## Contents

- The pattern: CF7 holds the form, the theme prints the static markup
- Posting, the thank-you redirect, errors
- Field names that break WordPress
- The email: one HTML part
- The auto-reply and the agency badge: one look for both emails
- Spam: honeypot and reCAPTCHA v3
- The chat widget through CF7's REST endpoint
- Where the lead came from (form attribution)
- Upgrading a site on the 11-field block
- Form layout
- The leads portal
- Where leads are stored: CFDB7 only
- Local mail capture
- Proving delivery

## The pattern: CF7 holds the form, the theme prints the static markup

Editors change forms and emails in Contact > Contact Forms, and the visitor sees exactly the static form.

- The **Form tab** holds the form: labels, placeholders, options, the button, in the static markup around CF7's
  tags. The theme prints CF7's text, email, tel, url, select, textarea and hidden tags as the static HTML
  (`kitwp_cf7_control()`) and drops CF7's wrapper (`kitwp_cf7_clean()`), so the `<form>` carries the static class
  (`KITWP_FORM_CLASS`).
- **Remove before you add:** `wpcf7_remove_form_tag()` first, then `wpcf7_add_form_tag()`. Adding never replaces a
  handler CF7 registered.
- Tag syntax: options before quoted values: `[text* name id:name autocomplete:name placeholder "e.g. Sam Lee"]`.
- CF7's JS and CSS are off (`wpcf7_load_js`, the clean-up). **Autop is off on every form** (`forms.php`), so CF7
  adds no stray `<p>` or `<br>` around the fields, and empty paragraphs are removed. CF7's response box becomes the
  static form note.
- Per page: the service options come from the page (`wpcf7_form_tag` filter accepts the posted value), a
  `[hidden source]` tag records where the lead came from (`home`, `service:<slug>`, `popup:<path>`, `chat:<path>`),
  and a compact variant can drop fields.
- **Two forms on one page never share ids:** the pop-up copy gets an id prefix (`qm-`), and every `for` too.

## Posting, the thank-you redirect, errors

- Forms post natively, as the static form did, with or without JavaScript.
- On `template_redirect` the theme answers **303 to `/thank-you/`** (`KITWP_THANK_YOU`) for: mail sent, mail failed
  (logged), honeypot hit. The thank-you page is where the conversion tags fire, so it must be reached every time.
- Any other result (a required field empty, an invalid email) shows the page again with CF7's messages and the
  values kept. Error tips need `wp_strip_all_tags()`.
- Select values post as arrays: flatten with `wpcf7_flat_join()`.
- CF7's `get_id_option()` returns the id once per request: read the raw option instead.

## Field names that break WordPress

WordPress reads query vars from POST. A field named `name`, `s`, `p`, `m`, `page`, `year` (and other public query
vars) makes the form post answer 404: on the reference build it looked for a post named after the visitor.
`kitwp_lead_query_vars()` takes those vars from the URL only for CF7 posts. Keep that filter whenever the static
form uses such names.

## The email: one HTML part

- The **Mail tab** holds the full HTML email (`lead-email.html`, with `<html>` in it so CF7 does not wrap it):
  one table row per field, "Exclude lines with blank mail-tags" on, field values escaped, the message with line
  breaks kept.
- Special mail tags for what CF7 cannot know: `[_<key>_subject]`, `[_<key>_preheader]`, `[_<key>_tel]`,
  `[_<key>_email]`, `[_<key>_when]`, `[_<key>_via]`, `[_<key>_logo]`, `[_<key>_site]`, `[_<key>_year]`, the
  attribution's `[_<key>_intent]` and `[_<key>_source]` (below), the auto-reply's `[_<key>_name]`,
  `[_<key>_rating]`, `[_<key>_services]`, `[_<key>_posts]` (`kitwp_lead_special_tags()`). `[_<key>_page]` and
  `[_<key>_received]` still work for an older template.
- Reply-To `[email]` only when the visitor gave a valid email.
- **Delivery:** ONE HTML part, no attachments, the logo by URL. CF7 adds a plain-text part, so the theme clears
  `AltBody` at `phpmailer_init` priority 20, and sets the envelope sender and a Message-ID on the site's domain.
  On the reference build's host (MailChannels), a multipart email with an inline (CID) logo was blocked:
  "550 5.7.1 Message blocked".
- From: `<Site> <no-reply@domain>` on the site's own domain. To: the client's inbox. Bcc: the profile's list. All
  three come from forms.json, so they stay editable in CF7.

## The auto-reply and the agency badge: one look for both emails

**Every form's notification and auto-reply use the branded HTML template**, never CF7's plain-text default: the
seeder refuses an email file that is not a full HTML document and reports a form that has no auto-reply.

- The visitor gets an auto-reply (CF7 Mail (2)) in the **same branded HTML template** as the lead email
  (`autoreply-email.html`: logo header, "Hi [_<key>_name]," (at most 40 characters; the name never goes in the
  subject), the thank-you line, the client's phone and email, the value blocks, sign-off). Never CF7's plain-text
  default: it reads as an afterthought next to the branded lead email.
- **Value blocks**, each one template line, left out when it has nothing to show ("Exclude lines with blank
  mail-tags" is on for Mail (2) too): `[_<key>_rating]` the rating as plain text and a "Read our reviews" link
  (Theme Settings > Auto-reply "Rating line", "Reviews link"; no widget, script or review count: an email runs no
  JavaScript), `[_<key>_services]` up to four service links ("Services in the reply"), `[_<key>_posts]` the two
  newest published posts at send time ("Show the newest posts", on by default; nothing when the site has no posts).
  forms.json per form: `autoreply_file`, `autoreply_subject`, `autoreply_to` (`[email]`; the referral-style form
  that has `referrerEmail` uses that), `autoreply_reply_to` (the client's inbox). "Use HTML content type" on.
- **Agency badge in both footers, always:** every form's lead email and auto-reply use the branded HTML template
  (`lead-email.html`, `autoreply-email.html`: the logo and badge mail-tags) and end with the badge, linked (hidden
  only with the client's recorded request, as the footer badge: build.md). `self-check.py` (the seeded forms; the
  database with `--wp`) and `live-qa.py --wp "wp @live"` fail on a form whose email or auto-reply is not the
  branded template, is plain text or has no auto-reply. The badge is `[_<key>_badge]`: Theme Settings > Branding
  "Email badge", else config.php `<PREFIX>_EMAIL_BADGE*` (the builder copies the PNG to `theme/assets/email/`).
  Use a **PNG at 2x** (email clients do not show SVG or WebP). A white badge sits on the brand-colour footer strip
  that both templates have.
- The site's own footer always carries the same badge (SVG is fine on the web): build.md > Agency badge.
- Check both emails on live: one test lead per form, then look at the client's copy (lead email) and the
  visitor's copy (auto-reply): same header, same footer, badge showing and linked.

## Spam: honeypot and reCAPTCHA v3

- The static honeypot field (`company` in the example) is checked at `wpcf7_spam` priority 1: a hit goes to the
  thank-you page with no email.
- **reCAPTCHA v3** through CF7's own integration (Contact > Integration, the developer pastes the keys). CF7's
  script only fills forms with its `wpcf7-form` class, which the static markup does not have, so the theme asks
  Google for a fresh token on submit (`assets/recaptcha.js`, the site key passed as data, no inline script) and
  fills `_wpcf7_recaptcha_response` itself.
- **A failed post is never silent:** CF7's response box stays, as `role="alert"`; after spam, an aborted post or a
  failed send it adds the Theme Settings phone (or fills `{phone}` where the Messages tab has it), so the visitor
  can still reach the business.
- Without JavaScript there is no reCAPTCHA token, so CF7 marks the post spam. That stays the default (reCAPTCHA
  strict). `KITWP_NOJS_LEADS` true keeps such a post when the honeypot is empty and a signed time stamp shows the
  form was open 3 seconds to 7 days; turn it on only for a site whose visitors post without JavaScript, and watch
  the spam.
- `KITWP_RECAPTCHA_LAZY` false (the default, proven on a live site): Google's script loads on every page.
  true: it loads on the first touch of a form or the chat, with a 10 second fallback. Faster on phones; retest
  every form on live before shipping it.
- Keys are domain-restricted: add the live domain and the local host in Google's console. Real submits on live are
  the only proof. The badge sits bottom right by default and can cover a chat button: decide its position (D4).

## The chat widget through CF7's REST endpoint

- The static widget is copied unchanged to `assets/chat-widget.js`; `kitwp_chat_widget()` prints its config
  (`window.__KITWP_CHAT`) and loads it after the load event.
- Only its save call changes: `assets/chat-save.js` has the pattern. It posts FormData to
  `/wp-json/contact-form-7/v1/contact-forms/<id>/feedback` with `_wpcf7`, `_wpcf7_version`, `_wpcf7_locale`,
  `_wpcf7_unit_tag` (`wpcf7-f<id>-o1`), `_wpcf7_container_post`, the fields, and the reCAPTCHA token.
- A JSON body gets 415; a missing unit tag gets 400; `mail_sent` is the only success.
- The Chat Lead form's Form tab is the field list; its Mail tab the email.

## Where the lead came from (form attribution)

The company attribution standard, on every lead form on every page and landing page by default, no plugin,
nothing to set up: `assets/attribution.js` (the record) and `assets/attribution-lead.js` (the forms' field and
`generate_lead`) in the browser; `includes/forms-attribution.php` (checks), `forms-lead-source.php` (settings,
channel, intent, the eleven), `forms-lead-record.php` (CFDB7, portal) and `forms-lead-email.php` (the email) on the
server. Every setting lives once, in PHP (`kitwp_attribution_config()`, overridden per site by config.php
`KITWP_ATTRIBUTION` or the `kitwp_attribution_config` filter); the browser gets the same lists and weights.

The lead email, under the form's details (`lead-email.html`):

```
HOT LEAD · Intent 45/100                                   [_<key>_intent], first line of the email

Where this lead came from                                   [_<key>_source]
Source: Paid Search (Google Ads)
Campaign: Acme-Generic
Keyword: emergency plumber                                  only when set
Ad: Banner-A                                                utm_content, paid channels only
Landing page: https://example.com/offer/?utm_source=...    full address; a link only on the site's own host
Referral URL: https://www.example.org/list                  whenever there is a referrer, plain text
First visit: 26 Nov (12 days ago) via Organic Search        only when it differs from the latest touch

What they did
3 visits · 6m 40s engaged · 7 pages
Path: Home → Services → Pricing → About → Reviews → Contact +1 more
Device: Mobile
Clicked: Phone, Directions                                  only with click data
Sent from: Contact page (Quote form) · Tue 9 Dec, 2:14 pm   the site's time zone
Previous enquiry: 2 Dec                                     only when there is one
```

The form's own rows come first (no "Page" or "Received" row: Sent from says both). Each section has a title row in
the email's brand colour (`KITWP_BRAND_COLOUR`; its text black or white, whichever reads better) over label and
value rows in the details table's style; a row with no value is left out; plain text gets "Label: value" lines. No
page-script data (JavaScript off, blocked storage): "Where" says "Not recorded" once, "What they did" keeps Sent from.
The full landing address carries every UTM and click id, so they are not separate rows.

**Channel** (the Source line; checked top to bottom, the first match wins), from the latest touch (else the first):

| Order | Channel | Rule |
|---|---|---|
| 1 | Paid Search | gclid, gbraid, wbraid or msclkid present, or utm_medium is cpc or ppc |
| 2 | Paid Social | fbclid, ttclid or li_fat_id present, or utm_medium is paid_social |
| 3 | Email | utm_medium is email |
| 4 | AI Assistant | Referrer is chatgpt.com, perplexity.ai, gemini.google.com, copilot.microsoft.com or claude.ai |
| 5 | Organic Search | Referrer is a search engine (Google, Bing, DuckDuckGo, Yahoo) |
| 6 | Organic Social | Referrer is a social site (facebook, instagram, linkedin, tiktok, x, youtube) |
| 7 | Other campaign | Any other UTM present |
| 8 | Referral | Any other external referrer |
| 9 | Direct | No referrer and no parameters |

The platform in brackets comes from the click id: gclid, gbraid, wbraid = Google Ads; fbclid = Meta; msclkid =
Microsoft Ads; ttclid = TikTok Ads; li_fat_id = LinkedIn Ads (an AI Assistant shows its name, an Other campaign its
utm_source). The site's own host (with or without www) and config `referral_exclusions` (a booking or payment site)
are never a referrer.

**Intent score** (0 to 100; starts at 0, capped at 100; config `intent_weights`, `intent_words`, `message_fields`):

| Signal | Points |
|---|---|
| Engaged time 2 to 5 min | +10 |
| Engaged time over 5 min | +20 |
| 3 to 5 pages viewed | +5 |
| 6 or more pages viewed | +10 |
| 2nd visit | +10 |
| 3rd visit or later | +15 |
| Message over 100 characters | +10 |
| Message mentions timing or budget ("this week", "ASAP", "$", "quote", "price", any case) | +10 |

The message is the first of `message`, `your-message`, `msg` the form posts. Labels (config `intent_labels`): HOT
LEAD at 40 or more, WARM LEAD 20 to 39, NEW LEAD under 20 (the highest score the defaults allow is 65).

- **The journey script** (first party, browser only; nothing leaves the browser until the visitor sends a form,
  nothing goes to a third party): one record, `kitwp_attr`. Two touches, the **first** and the **latest** that came
  with campaign tags, an ad click id or from another website, each kept `KITWP_ATTRIBUTION_DAYS` (90) from its own
  time, so a recent paid click survives an old first visit (0 = this visit only). Each holds the campaign tags, the
  click ids, `gad_campaignid`, its landing page (with its query; parameters named for a person's details or holding
  an "@" taken out), the other site that sent it (host and path) and its time (UTC). The journey since the last
  enquiry: visits (a new one after 30 minutes idle or with a new touch), engaged time (only while the tab is visible
  and the visitor is active: each gap between inputs counts at most 30 seconds), pages viewed and the last 20 page
  names (the title without the site name, or config `page_names` by path, e.g. `'/our-prices-2025/' => 'Pricing'`;
  a reload is not a new page), the device (mobile, tablet, desktop), the clicks the AIIMS Click Tracking plugin
  reports (its `aiims:click` event, names from config `click_names`; only when that plugin is on) and the dates of
  earlier enquiries from this browser. The thank-you page records the enquiry and starts a new journey. A site on
  0.9.9 to 0.15.x keeps its stored touches (`kitwp_attr_first`, `kitwp_attr_last` are carried over once).
- **Consent:** with a consent banner, the record goes to localStorage only after the visitor accepts (ads or
  analytics, as the banner defines); until then, and after a decline, only this visit is kept (sessionStorage, gone
  with the visit), and a decline removes the stored record. `KITWP_ATTRIBUTION_CONSENT` "auto" reads Google Consent
  Mode from the dataLayer; "banner" for a banner without Consent Mode, which calls `window.kitwpConsent(true |
  false)` when the visitor chooses and on each page with the stored choice; "none": no banner, stored as above.
- **One hidden field on every CF7 form** (`attribution`, JSON; the chat's post too), filled on load, when a form is
  first used and again as it is sent, so no form needs new tags. **Checked on the server** as CF7 reads the post
  (`wpcf7_posted_data`): only the allow-listed names, cleaned, capped, http(s) addresses only; the raw JSON and any
  attribution or record name posted on its own are dropped, so a forged plain field never wins. Without JavaScript
  the form page's own address (the Referer) still gives its campaign tags and click ids. Reporting only: never used
  to decide anything about a lead.
- **The dataLayer:** `generate_lead` on /thank-you/, once per sent form, with `form_name` (the CF7 form's title),
  `lead_source`, `lead_medium`, `lead_channel` and `intent_score` (worked out in the browser with the same rules and
  weights). A refresh pushes nothing.

### The lead record

Contact Form CFDB7 (`cfdb7_before_save_data`), the leads portal and a CRM connector get the same eleven posted names
as before, worked out on the server (an empty one is "none"; a CRM mapped to them keeps working), then the new
columns. Every text value of a lead's CFDB7 row and portal payload is spreadsheet-safe (a leading `=`, `+`, `-`, `@`,
tab or return gets an apostrophe), the form's own fields and the portal's gclid, fbp and fbc included.

| Label | Posted name | Value |
|---|---|---|
| Lead Source | `lead_source` | The channel with its platform ("Paid Search (Google Ads)"); no script data: "Not recorded" |
| Google Ads Campaign ID | `google_ads_campaign_id` | `gad_campaignid`, else `utm_id`, else numeric `utm_campaign` |
| Google Click ID | `google_click_id` | `gclid` |
| Landing Page | `landing_page` | The latest touch's full landing address |
| Referrer | `referrer` | The other site that sent the latest touch |
| Lead Source Date | `lead_source_date` | YYYY-MM-DD in the site's time zone |
| Form Submitted From | `form_submitted_from` | The page the form was sent from |
| First Touch Source | `first_touch_source` | The first visit's channel |
| First Visit Date | `first_visit_date` | YYYY-MM-DD in the site's time zone |
| First Touch Landing Page | `first_touch_landing_page` | Full address |
| First Touch Referrer | `first_touch_referrer` | Host and path |
| Lead Channel, Lead Platform | `lead_channel`, `lead_platform` | "Paid Search", "Google Ads" |
| Intent Score | `intent_score` | 0 to 100 |
| Visits, Engaged Seconds, Pages Viewed | `visits`, `engaged_seconds`, `pages_viewed` | Numbers |
| Page Path, Device, Previous Enquiries | `page_path`, `device`, `previous_enquiries` | Names joined by " → "; mobile, tablet or desktop; UTC times |

- **The CRM or app:** on live, every lead form is mapped in the app the profile's connector plugin feeds
  (`extra_plugins` entry with `"lead_forms": true`: the live plugin checklist has the box) with the posted names
  above; the TEST lead shows them there.
- **A WordPress site the kit did not build:** `python3 <kit>/scripts/launch/lead-source-plugin.py <out_dir>
  --brand '#rrggbb'` makes a must-use plugin from these same files (the loader and a `kitwp-lead-source/` folder):
  copy both into `wp-content/mu-plugins/`. Its scripts put the hidden field in every CF7 form; it adds the intent
  line and the two sections where the Mail tab has `<!-- kitwp-lead-source -->`, else before `</body>`, else at the
  end (a plain-text mail gets the rows as text), to the main email only; an error leaves the email as it was.
  `--consent banner` for a banner without Consent Mode. Never on a kit-built site.
- **Prove it:** open a form page with `?utm_source=google&utm_medium=cpc&utm_campaign=Test&gclid=TEST`, look at two
  more pages, send a TEST lead: the email starts with the intent line; Source "Paid Search (Google Ads)", Campaign
  "Test", the landing page linked; "What they did" counts the pages; CFDB7 shows the eleven columns in order (Lead
  Source "Paid Search (Google Ads)", Google Click ID TEST) and the new ones. A lead from a plain visit shows Source
  "Direct" and "none" in the record.

## Upgrading a site on the 11-field block

A live site built with an older kit (0.12.0 to 0.15.x: the "Lead Attribution" table of eleven rows) is brought up
to this format as its own task:

1. Back up the theme, then copy from the kit over the theme's own copies (prefix swap only, as new-site.py does:
   `kitwp` to the site's prefix, `kitk` to its key): `assets/attribution.js`, `assets/attribution-lead.js` (new),
   `includes/forms-attribution.php`, `includes/forms-lead-source.php`, `includes/forms-lead-record.php` (new),
   `includes/forms-lead-email.php` (new), `includes/forms-autoreply.php` (new), `includes/forms-mail.php` and
   `includes/forms-portal.php`, and `assets/chat-save.js` on a site with the chat widget; add the three new includes
   to `functions.php`'s list and the `KITWP_ATTRIBUTION` constant to config.php, and copy the Theme Settings >
   Auto-reply fields (`build_field_groups.py`, then sync). A site whose `forms-mail.php` was changed by hand: copy
   only the new mail-tag lines.
2. Copy the two templates (`lead-email.html`, `autoreply-email.html`, prefix swap and the site's tokens) and paste
   each into every CF7 form's Mail and Mail (2) tab (Mail (2): "Exclude lines with blank mail-tags" on), or re-seed
   locally and push. Old forms need no new tags: the script adds the hidden field.
3. Fill Theme Settings > Auto-reply (rating line, reviews link, up to four services; the newest posts are on by
   default).
4. A WordPress site the kit did not build: run `lead-source-plugin.py` again and replace both the loader and its
   folder.
5. PHPCS and `php -l` on the theme; then one TEST lead per form with the Prove-it address above. Old CFDB7 rows keep
   their old columns.

## Form layout

Every lead form on every page and landing page looks the same and looks right:

- **The design has a form:** that form, 1:1 (the static markup and CSS; `site.json` `form_class` is its class).
- **No form in the design** (a landing page or section without one): the kit default. Set `site.json`
  `"form_class": "kitwp-form"`; `new-site.py` ships `assets/form-default.css` and the theme prints it inline once,
  before the first form on the page (`kitwp_form_default_style()`). Labels above their fields, two short fields
  per row from 640px (name and phone, email and service), the message and the button full width, inputs at least
  16px (no zoom on phones), a visible focus ring, a red border and note on a field with an error, the theme's own
  `.btn` for the button. `--kitwp-form-accent` and `--kitwp-form-error` take the theme's colours.
- **Prove it:** `node _plan/tools/report/form-layout.mjs <page url> [--form <selector>]` at 1280 and 390 wide:
  labels above, two per row on desktop and one on a phone, message full width, inputs 16px or more, a focus outline.

## The leads portal

**Optional, none by default.** Without a portal in the profile, leads go by email (with where the lead came from) and
Contact Form CFDB7 on live (rule 17): no Theme Settings group, no runbook item, no leads-check step, nothing blocks
the launch. The profile names a portal with `leads_portal.constant_prefix` (for example `ACME_LEADS`; also `admin`
and how a project is made); then every lead form also sends there, which catches the lead when the host's mail
fails. One site can still opt out in site.json: `"leads_portal": "none: <reason>"`. `kitwp_leads_send()` POSTs each lead form whether the email went out or failed (`wpcf7_mail_sent` and
`wpcf7_mail_failed`; CF7 fires one of them, spam neither; one send per submission): JSON with `form`, an
`idempotency_key`, the posted fields and `source_url`, `ip_address`, `gclid`, `fbp`, `fbc`; header `Authorization:
Bearer <key>`; 5 second timeout; 200 and 202 count as delivered; a failure is logged with the status only. The code and
the empty Theme Settings group (with a portal) are in from P3; only the values wait for live.

- The address (endpoint) and password (write key) live in **Theme Settings > Leads portal**: an ACF group of two
  fields (`leads_endpoint`, a URL; `leads_key`, a password field, masked) that `build_field_groups.py` writes when
  the profile names a portal, seeded empty. Administrators only: the group's location shows it to them alone, and a save by anyone else
  keeps the stored values (`kitwp_leads_settings_guard()`). The developer pastes both on live, logged in as an
  administrator. The key is never printed on the site or in an email; it is stored in the database, so it travels
  in Duplicator packages and database backups (keep those private, and rotate the key in the portal admin if one
  leaks).
- wp-config constants `<PREFIX>_ENDPOINT` and `<PREFIX>_KEY` (the profile's `constant_prefix`) win when defined,
  each on its own (`kitwp_leads_settings()` says which source it used).
- Off while `WP_ENVIRONMENT_TYPE` is local, development or staging. A local copy with the live key would
  otherwise send its test leads to the real portal, where they often cannot be deleted one by one.
- Only the form's own fields go, each capped in length (500 characters, 5000 for a message); the forwarded IP
  only when it is a valid public address, else REMOTE_ADDR.
- Files, consent and the honeypot never go; leave out health details, dates of birth and other sensitive fields
  with the `kitwp_leads_skip_fields` filter (per form).
- Prove the key without storing anything: `python3 _plan/tools/report/leads-check.py` (the developer runs it; the key
  from `KITWP_LEADS_KEY` or a hidden prompt, never printed) sends a GET, which the portal answers 200 for a good
  endpoint and key and stores nothing. On the site itself: `leads-check.py --site [<root>]` (WP-CLI; `--wp "wp @live"`
  for an alias) reads the values the site uses and sends the same GET from inside WordPress, so the key never leaves
  PHP; it says where the values came from (Theme Settings or wp-config). 401: wrong key or the project is off; 404:
  wrong project slug. Run it before launch with the live key, and on the go/no-go list. Never prove it with a POST from
  a script: that stores a real lead, and test leads often cannot be deleted one by one.
- Prove it on live: one TEST lead per form reaches the portal (its admin shows the count per form). The live plugin
  checklist (RUNBOOK section 4) has the item.
- A WordPress site the kit did not build: the same sender goes in as a small must-use plugin
  (`wp-content/mu-plugins/leads-portal.php`) made from `kitwp_leads_send()`, `kitwp_leads_tracking()` and their two
  hooks in the kit's `includes/forms-portal.php`, with the site's prefix and the constant prefix defined (such a
  site has no Theme Settings group: its endpoint and key go in the wp-config constants).

## Where leads are stored: CFDB7 only

Leads are stored only by Contact Form CFDB7, installed on live (the kit's plugin list). Never create a database
table, custom post type, option rows, files or an admin page of your own for enquiries or submissions; local mail
capture (_setup/mail) is local only. The email, CFDB7 and (when the profile names one) the leads portal are where a lead goes, and
none of them is the theme's own code. `self-check.py` reports any such storage in the theme or a must-use plugin as
`lead-storage` (a table created, a `$wpdb` write, or a post type or admin page named for enquiries, leads,
submissions, contacts, messages or form entries): remove it, CFDB7 on live keeps the leads.

## Local mail capture

While `WP_ENVIRONMENT_TYPE` is `local`, every email goes to the admin email only, the real recipients are kept in
an `X-<Prefix>-Original-To` header, and a copy is saved in `_setup/mail/` (a local mail catcher shows it too). When
PHP has no way to send mail here (XAMPP, MAMP, WampServer, serve-wp), the copy is the email: wp_mail() stops there
and reports success, so forms answer as on live (filter `<prefix>_mail_to_file`). A live wp-config left on `local`
sends every lead to the admin only: switch it at launch.

## Proving delivery

- Locally: each form once with JavaScript off and once on; the 303; the honeypot; the saved copy in `_setup/mail/`.
- On live: three test leads (inline form, pop-up, chat) named `TEST <developer> - please ignore (<form>)`, sent with
  the real submit button so reCAPTCHA runs. The developer confirms the emails arrived, and the host's delivery log
  (cPanel > Track Delivery) shows every recipient Accepted.
- Before launch: SPF includes the server (and any relay such as MailChannels) and a DMARC record exists (cPanel >
  Email Deliverability).
