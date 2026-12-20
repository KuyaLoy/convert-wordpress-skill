<?php
/**
 * Site values for the kit's includes. new-site.py fills the {{...}} values from site.json; after that, edit them
 * here. The other files in includes/ stay generic and read these constants.
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

/** The schema.org type of the static site's JSON-LD org block (Organization, LocalBusiness, or a more specific type such as Dentist, LegalService, Restaurant, Store). */
const KITWP_SCHEMA_TYPE = '{{SCHEMA_TYPE}}';

/** Area served, as the static JSON-LD prints it (a City name). */
const KITWP_AREA_SERVED = '{{AREA_SERVED}}';

/** Country calling code for the JSON-LD phone ("44": 020 7946 0000 becomes +442079460000); empty when the number is already international. */
const KITWP_COUNTRY_CODE = '{{COUNTRY_CODE}}';

/** The priceRange in the JSON-LD; empty leaves it out. */
const KITWP_PRICE_RANGE = '{{PRICE_RANGE}}';

/** Brand colour: the theme-color meta and the link colour in the lead email. */
const KITWP_BRAND_COLOUR = '{{BRAND_COLOUR}}';

/**
 * Agency badge in the footer of the lead email AND the auto-reply ([_kitk_badge]), from the profile's "branding":
 * a PNG in the theme (email clients do not show SVG or WebP), 2x size, shown at the width below; its link and alt.
 * The fallback: Theme Settings > Branding "Email badge" (Media Library) and "Agency badge link" win when set.
 * Empty path and no Theme Settings badge: no badge. A white badge needs the dark footer strip of the email templates.
 */
const KITWP_EMAIL_BADGE       = '{{EMAIL_BADGE}}';
const KITWP_EMAIL_BADGE_LINK  = '{{EMAIL_BADGE_LINK}}';
const KITWP_EMAIL_BADGE_ALT   = '{{EMAIL_BADGE_ALT}}';
const KITWP_EMAIL_BADGE_WIDTH = {{EMAIL_BADGE_WIDTH}};

/**
 * The map's default while the address is not confirmed (kitwp_map_src()): usually the city, as words. Theme
 * Settings > Business "Map" replaces it (a Google Maps link, the embed code or the address).
 */
const KITWP_MAP_DEFAULT = '{{MAP_DEFAULT}}';

/**
 * Agency badge in the SITE footer (kitwp_agency_badge(), placed in the footer's bottom bar): a theme file (SVG is
 * fine on the web), its link, alt and height. Theme Settings > Branding can replace the image and link, or hide it.
 */
const KITWP_SITE_BADGE        = '{{SITE_BADGE}}';
const KITWP_SITE_BADGE_LINK   = '{{EMAIL_BADGE_LINK}}';
const KITWP_SITE_BADGE_ALT    = '{{EMAIL_BADGE_ALT}}';
const KITWP_SITE_BADGE_HEIGHT = 40;

/**
 * The agency badge is in every site's footer and both emails. Theme Settings > Branding "Hide agency badge" works
 * only when the build recorded that the client asked for it (site.json "agency_badge_hide": the task's note, for
 * example "client asked by email"); empty: the toggle does nothing. self-check.py and live-qa.py read it too.
 */
const KITWP_BADGE_HIDE_NOTE = '{{BADGE_HIDE_NOTE}}';

/**
 * Leads portal (mandatory on live for a site with a lead form): every lead form is also POSTed (JSON, Bearer key) to
 * the endpoint with the write key from Theme Settings > Leads portal (administrators only; the developer pastes them
 * on live), also when the email fails. wp-config constants <PREFIX>_ENDPOINT and <PREFIX>_KEY win when defined; the
 * prefix names only those (forms-portal.php kitwp_leads_settings()). Never on local, development or staging.
 */
const KITWP_LEADS_PREFIX = '{{LEADS_PREFIX}}';

/**
 * The static site has a blog (a news or articles listing; site.json "blog"): true keeps WordPress's category,
 * tag, date and author archives, paged listings (/page/2/) and feeds. False (most conversions): they answer 404 as
 * on the static site (cleanup.php kitwp_static_routes()).
 */
const KITWP_KEEP_BLOG = 'true' === '{{KEEP_BLOG}}';

/**
 * The design has a mega menu (site.json "mega_menu": true): its panels live on their own top-level options page, Mega
 * Menu (right after Theme Settings), and mega-menu.php reads them (kitwp_mega_menu()). False: no such page and nothing is read.
 */
const KITWP_MEGA_MENU = {{MEGA_MENU_ON}};

/**
 * Location pages (site.json "location_pages", references/build.md > Location pages): one page per page type x suburb
 * from one Default text, each editable on its own (location-pages.php). False: nothing registered, no menu.
 */
const KITWP_LOCATION_PAGES = {{LOCATION_PAGES_ON}};

/**
 * The first part of every location page address: '' (the default) lets each Default text's address pattern decide
 * (dental-{location} gives /dental-sydney/; a pattern of only {location} gives /locations/sydney/); 'areas' gives
 * /areas/sydney/ for every page type.
 */
const KITWP_LOCATION_BASE = '{{LOCATION_BASE}}';

/**
 * The page types seeded once as Default text posts (then the client owns them): name, page name pattern (title) and
 * address pattern, from site.json "location_pages" "types". Empty: one type, "Location pages", {location} for both.
 */
const KITWP_LOCATION_TYPES = {{LOCATION_TYPES}};

/** The static site has a search page: true keeps WordPress search. False: /?s= is ignored and /search/... is a 404. */
const KITWP_SITE_SEARCH = 'true' === '{{SITE_SEARCH}}';

/** Client wp-admin (client-admin.php): hide Posts and Comments from the client. Set false when the site uses them. */
const KITWP_CLIENT_HIDE_POSTS = true;

/** Client wp-admin: the "Need help?" line on the client's dashboard (an email, a web address or a phone number); empty hides it. */
const KITWP_CLIENT_HELP = '{{CLIENT_HELP}}';

/** The <html> lang and dir exactly as the static site prints them (lang="en", lang="ar" dir="rtl"); empty: WordPress's own. */
const KITWP_HTML_ATTRIBUTES = '{{HTML_ATTRIBUTES}}';

/** Open Graph locale, as the static head (en_US, en_GB, en_AU...). */
const KITWP_OG_LOCALE = '{{OG_LOCALE}}';

/**
 * The live domain, without www (lead emails: the envelope sender and Message-ID are checked against it, so local
 * mail is built exactly as on live).
 */
const KITWP_DOMAIN = '{{DOMAIN}}';

/** Where lead forms land (303) and the page kept out of the index. */
const KITWP_THANK_YOU = '/thank-you/';

/** Class of the static form element; the CF7 output is rewritten to <form class="..."> with it. */
const KITWP_FORM_CLASS = '{{FORM_CLASS}}';

/** CSS selector of the chat widget's launcher and panel, so reCAPTCHA can warm up on first touch (lazy mode). */
const KITWP_CHAT_SELECTOR = '{{CHAT_SELECTOR}}';

/**
 * The kit's quote pop-up (site.json "quote": true): the "kitwp_quote_form" action prints the Quote Form with the
 * Theme Settings service list (forms.php kitwp_popup_form()). False (the default): the action prints nothing.
 */
const KITWP_QUOTE_POPUP = 'true' === '{{QUOTE_POPUP}}';

/**
 * The reCAPTCHA mode. false: CF7's own script loads Google's on every page and the theme asks for a token on submit
 * (proven on a live site). true: Google's script loads on the first form or chat touch, with a 10 s
 * fallback (faster on phones; tested locally only, so retest every form on live before relying on it).
 */
const KITWP_RECAPTCHA_LAZY = false;

/**
 * With reCAPTCHA on: keep a lead posted without JavaScript (no token) when its signed time stamp shows the form was open
 * 3 seconds or more. Off by default because a bot that loads the form and waits passes it (the honeypot is then the
 * only check); off, such a post stays spam and the visitor sees the failure note with the phone number.
 */
const KITWP_NOJS_LEADS = false;

/**
 * Form attribution (includes/forms-attribution.php): how many days each touch (the first visit, the latest campaign)
 * is kept in the visitor's browser (first party; nothing leaves it until a form is sent). 0: this visit only
 * (sessionStorage), for a site whose consent rules allow no stored data before consent.
 */
const KITWP_ATTRIBUTION_DAYS = 90;

/**
 * Form attribution and the consent banner (assets/attribution.js): "auto" reads Google Consent Mode (a page that
 * sets a consent default has a banner: the first visit is kept only after an accept); "banner" for a banner without
 * Consent Mode, which then calls window.kitwpConsent( true | false ); "none" when the site has no banner.
 */
const KITWP_ATTRIBUTION_CONSENT = 'auto';

/**
 * Form attribution settings for this site, each key replacing the standard's default (kitwp_attribution_config() in
 * includes/forms-lead-source.php lists them): page_names (path => name on the lead email's Path line, e.g.
 * '/our-prices-2025/' => 'Pricing'), referral_exclusions (hosts never counted as a referral: a booking or payment
 * site), intent_weights, intent_words, intent_labels, message_fields, click_names. Empty: the standard as it is.
 */
const KITWP_ATTRIBUTION = [];

/**
 * The static build's image widths (the next/image sizes it serves) and its first deviceSize, which decides the
 * srcset when sizes uses vw. Read both from the static site's next.config (images.imageSizes, images.deviceSizes).
 */
const KITWP_IMAGE_WIDTHS       = [ 256, 384, 640, 828, 1080, 1200, 1920, 2048 ];
const KITWP_FIRST_DEVICE_SIZE  = 640;

/**
 * The static site's own stylesheets, byte for byte and in its order, as theme files (copied from its build, for
 * example [ 'assets/css/style.min.css', 'assets/css/responsive.min.css' ]). Empty: the starter's stylesheet
 * (Barebones' built CSS, _tw's style.css). Filled: the starter's stylesheet is left out. Proven by the swap test.
 */
const KITWP_STYLESHEETS = [];

/**
 * The static site's inline <style> in <head> (critical CSS), as theme files printed in order. "url(assets/" in
 * them becomes the theme's assets URL, so the theme keeps the static site's assets/ layout.
 */
const KITWP_INLINE_CSS = [];

/**
 * CSS printed only while the logged-in WordPress toolbar shows (visitors never get it). A sticky or fixed static
 * header needs it, or the toolbar covers the header: move the header, any panel that opens below it and anchor
 * offsets down by WordPress's own --wp-admin--admin-bar--height (32px; 46px at 782px and below). WordPress lets the
 * toolbar scroll away at 600px and below; keep it fixed there so a mobile menu's close button is never covered.
 * Example for a sticky header (check the static CSS for every use of the header height):
 * '@media screen and (max-width:600px){#wpadminbar{position:fixed}}header.site-header{top:var(--wp-admin--admin-bar--height,32px)}'
 * Empty: WordPress's default (fine for a header that scrolls with the page).
 */
const KITWP_ADMIN_BAR_CSS = '';

/** Google Fonts preconnects: only when the static head has them (sites with self-hosted fonts do not). */
const KITWP_PRECONNECT_FONTS = 'true' === '{{PRECONNECT_FONTS}}';

/** Font files preloaded on every page, as the static head (theme files, for example 'assets/fonts/Brand-Bold.woff2'). */
const KITWP_PRELOAD_FONTS = [];

/** Theme files preloaded on every page, as the static head (usually the logos). */
const KITWP_PRELOAD_ASSETS = [ 'assets/brand/logo.svg' ];

/**
 * The robots.txt once the site is public: the static site's file, with {site} for the home URL. The Sitemap line
 * points to Yoast's index.
 */
const KITWP_ROBOTS_TXT = "User-Agent: *\nAllow: /\nDisallow: /thank-you/\n\nHost: {site}\nSitemap: {site}/sitemap_index.xml\n";

/**
 * Opening hours in the JSON-LD, as the static site prints them (schema.org OpeningHoursSpecification rows); empty:
 * none. Example: [ [ 'dayOfWeek' => [ 'Monday', 'Tuesday' ], 'opens' => '09:00', 'closes' => '17:00' ] ].
 */
const KITWP_OPENING_HOURS = [];
