/**
 * Form attribution, the record (the company standard, references/forms-email.md): the first touch and the latest
 * touch that came with campaign tags, an ad click id or from another website (each kept `days` from its own time,
 * KITWP_ATTRIBUTION_DAYS; 0 = this visit only), and the journey since the last enquiry: visits (a new one after 30
 * minutes idle or with a new touch), engaged time (only while the tab is visible, each gap between inputs at most 30
 * seconds), pages viewed and the last 20 page names (a reload is not a new page), the clicks the AIIMS Click
 * Tracking plugin reports ("aiims:click") and earlier enquiries. includes/forms-attribution.php enqueues it with its
 * settings (window.kitwpAttributionConfig) and checks every value again; assets/attribution-lead.js puts it in the
 * forms. First party only: nothing leaves the browser until the visitor sends a form.
 *
 * Consent: localStorage only with no consent banner or after an accept; else this visit only (sessionStorage), and a
 * decline removes the record. "auto" reads Google Consent Mode in the dataLayer (a consent default means a banner;
 * ad_storage or analytics_storage "granted" is an accept, an update with neither a decline); "banner": the banner
 * calls window.kitwpConsent(true or false) or dispatches "kitwp:consent" (detail true or false); "none": no banner.
 */
(function () {
	'use strict';

	var c = window.kitwpAttributionConfig || {};
	var days = parseInt(c.days, 10);
	days = isNaN(days) || days < 0 ? 90 : days;
	var KEY = 'kitwp_attr';
	var TOUCH = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'utm_id', 'gclid', 'gbraid', 'wbraid'];
	TOUCH = TOUCH.concat('msclkid', 'fbclid', 'ttclid', 'li_fat_id', 'gad_campaignid'); // as kitwp_attribution_touch()
	var PERSONAL = /e-?mail|phone|mobile|^tel$|name|surname|address|street|post_?code|zip|dob|birth|user|pass|token/i;
	var SAFE = /^(gad_|hsa_|gclid|gbraid|wbraid|fbclid|msclkid|ttclid|li_fat_id)/i;
	var now = Date.now();
	var obj = (v) => (v && typeof v === 'object' ? v : {});
	var list = (v) => (Array.isArray(v) ? v : []);
	var bare = (host) => String(host || '').toLowerCase().replace(/^www\./, '');
	var alive = (t) => (t && t.t && (days === 0 || now - t.t <= days * 864e5) ? t : null);
	var stamp = (t) => new Date(t).toISOString().slice(0, 16).replace('T', ' '); // UTC

	function storage(kind) {
		try {
			var s = window[kind];
			s.setItem('kitwp_t', '1');
			s.removeItem('kitwp_t');
			return s;
		} catch (e) {
			return null; // blocked (private mode, strict settings): the form still gets this visit's values
		}
	}
	function get(s, key) {
		try {
			return s ? JSON.parse(s.getItem(key) || 'null') : null;
		} catch (e) {
			return null; // blocked or not JSON
		}
	}
	// Store a value, or remove the key (value null).
	function put(s, key, value) {
		try {
			if (s && value === null) {
				s.removeItem(key);
			} else if (s) {
				s.setItem(key, JSON.stringify(value));
			}
		} catch (e) {
			// full or blocked: nothing to keep
		}
	}
	// A host is one of these, or a subdomain of one; "google.*" is google.<any country ending>, with or without www.
	function hostIs(host, sites) {
		return list(sites).some(function (site) {
			var s = String(site).toLowerCase();
			var base = s.slice(0, -2).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
			var any = /\.\*$/.test(s) && new RegExp('^(www\\.)?' + base + '\\.[a-z.]+$').test(host);
			return host !== '' && (any || host === s || host.slice(-s.length - 1) === '.' + s);
		});
	}
	// An address with its query, without personal values (a parameter named for a person's details or holding an
	// email address; the ad platforms' ids are kept) and the fragment; '' when it is not a web address.
	function cleanPage(url) {
		try {
			var u = new URL(url, window.location.href);
			if (!/^https?:$/.test(u.protocol)) {
				return '';
			}
			Array.from(u.searchParams.keys()).forEach(function (k) {
				if ((!SAFE.test(k) && PERSONAL.test(k)) || (u.searchParams.get(k) || '').indexOf('@') !== -1) {
					u.searchParams.delete(k);
				}
			});
			u.hash = '';
			return (decodeURIComponent(u.pathname).indexOf('@') !== -1 ? u.origin + '/' + u.search : u.href).slice(0, 1000);
		} catch (e) {
			return '';
		}
	}
	// Another website's address, host and path only; '' for this site (www or not) and the referral exclusions.
	function otherSite(ref) {
		try {
			var u = new URL(ref);
			var own = bare(u.hostname) === bare(window.location.hostname) || hostIs(u.hostname, c.referralExclusions);
			if (!/^https?:$/.test(u.protocol) || own) {
				return '';
			}
			return decodeURIComponent(u.pathname).indexOf('@') !== -1 ? u.origin + '/' : u.origin + u.pathname;
		} catch (e) {
			return '';
		}
	}
	// This page's short name: config pageNames by path, else the title without the site name, else the last path part.
	function pageName() {
		var p = window.location.pathname.replace(/\/+$/, '') || '/';
		var names = {};
		Object.keys(obj(c.pageNames)).forEach((k) => {
			names[k.replace(/\/+$/, '') || '/'] = c.pageNames[k];
		});
		var site = String(c.siteName || '').toLowerCase();
		var title = String(document.title || '')
			.split(/\s[|–—-]\s/)
			.map((s) => s.trim())
			.filter((s) => s && (!site || s.toLowerCase().indexOf(site) !== 0))[0];
		var slug = p.split('/').pop().replace(/[-_]+/g, ' ');
		var name = Object.prototype.hasOwnProperty.call(names, p) && names[p];
		return String(name || title || slug.charAt(0).toUpperCase() + slug.slice(1) || 'Page').slice(0, 60);
	}
	// mobile, tablet or desktop: the screen's short side, and a touch screen as the main pointer.
	function device() {
		var sc = window.screen || {};
		var side = sc.width && sc.height ? Math.min(sc.width, sc.height) : window.innerWidth || 1280;
		var touch = !!(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
		return side < 600 ? 'mobile' : touch && side < 1100 ? 'tablet' : 'desktop';
	}

	var session = storage('sessionStorage');
	var local = days > 0 ? storage('localStorage') : null;
	var mode = c.consent === 'banner' || c.consent === 'none' ? c.consent : 'auto';
	var choice = null; // the banner's answer through window.kitwpConsent(): true or false
	// 'free' (no banner), 'yes' (accepted), 'no' (declined) or 'pending'; Google Consent Mode when the page sets it.
	function consent() {
		var seen = false;
		var updated = false;
		var granted = false;
		list(window.dataLayer).forEach(function (e) {
			if (e && e[0] === 'consent' && (e[1] === 'default' || e[1] === 'update') && e[2]) {
				seen = true;
				updated = updated || e[1] === 'update';
				if (e[2].ad_storage || e[2].analytics_storage) {
					granted = e[2].ad_storage === 'granted' || e[2].analytics_storage === 'granted';
				}
			}
		});
		if (mode === 'none' || choice !== null) {
			return mode === 'none' ? 'free' : choice ? 'yes' : 'no';
		}
		if (seen) {
			return granted ? 'yes' : updated ? 'no' : 'pending';
		}
		return mode === 'banner' ? 'pending' : 'free';
	}
	var mayKeep = () => !!local && (consent() === 'free' || consent() === 'yes');

	var state;
	var since = null; // time of the last input while the tab is visible; null while hidden
	// Session always; localStorage after an accept (or with no banner); a decline removes the stored record.
	function save() {
		put(session, KEY, state);
		if (mayKeep() || consent() === 'no') {
			put(local, KEY, mayKeep() ? state : null);
		}
	}
	function tick(t) {
		if (since !== null && state) {
			state.engaged += Math.min(t - since, 30e3);
			since = t;
		}
	}
	// Before 0.16.0 the two touches had their own keys: carry them over once, then remove them. A touch kept by
	// 0.9.9 has source, medium and campaign: as utm_*.
	function migrate() {
		var old = {};
		['first', 'last'].forEach(function (k) {
			[local, session].forEach(function (s) {
				old[k] = old[k] || get(s, 'kitwp_attr_' + k);
				put(s, 'kitwp_attr_' + k, null);
			});
			var v = old[k];
			if (v && v.source !== undefined && !v.utm_source) {
				v.utm_source = v.source;
				v.utm_medium = v.medium;
				v.utm_campaign = v.campaign;
			}
		});
		return old.first ? { first: old.first, last: old.last } : null;
	}

	// This page view as a touch; a new one when it came with tags, a click id or from another site.
	var here = { t: now, landing: cleanPage(window.location.href) };
	var query = new URLSearchParams(window.location.search);
	TOUCH.forEach(function (k) {
		var v = query.get(k);
		if (v && v.indexOf('@') === -1) {
			here[k] = v.slice(0, 200);
		}
	});
	here.referrer = otherSite(document.referrer) || undefined;
	var campaign = TOUCH.concat('referrer').some((k) => here[k]);
	var kept = obj((mayKeep() && get(local, KEY)) || get(session, KEY) || migrate());
	var last = alive(kept.last);
	var known = alive(kept.first) || last; // an old first visit gone: the latest touch is the first one kept
	var changed = campaign && (!known || TOUCH.concat('referrer').some((k) => (here[k] || '') !== ((last || known)[k] || '')));
	var stale = !kept.seen || (days > 0 && now - kept.seen > days * 864e5);
	state = {
		first: known || here,
		last: changed && known ? here : last && last !== known ? last : undefined,
		visits: stale ? 0 : kept.visits || 0,
		engaged: stale ? 0 : kept.engaged || 0,
		pages: stale ? 0 : kept.pages || 0,
		path: stale ? [] : list(kept.path),
		clicks: stale ? [] : list(kept.clicks),
		enq: list(kept.enq).filter((t) => days === 0 || now - t <= days * 864e5),
		seen: kept.seen,
		at: stale ? '' : kept.at,
	};
	var visit = !state.seen || now - state.seen > 30 * 60e3 || changed;
	var nav = window.performance && window.performance.getEntriesByType ? window.performance.getEntriesByType('navigation') : [];
	state.visits += visit ? 1 : 0;
	if (visit || (state.at !== here.landing && !(nav[0] && nav[0].type === 'reload'))) {
		state.pages += 1;
		state.path = state.path.concat(pageName()).slice(-20);
	}
	state.at = here.landing;
	state.seen = now;
	save();

	since = document.visibilityState === 'hidden' ? null : now;
	function input() {
		if (document.visibilityState !== 'hidden') {
			var t = Date.now();
			tick(t);
			since = t;
			state.seen = t;
		}
	}
	['pointerdown', 'pointermove', 'keydown', 'scroll', 'wheel', 'touchstart'].forEach(function (type) {
		window.addEventListener(type, input, { passive: true, capture: true });
	});
	document.addEventListener('visibilitychange', function () {
		tick(Date.now());
		since = document.visibilityState === 'hidden' ? null : Date.now();
		save();
	});
	window.addEventListener('pagehide', function () {
		tick(Date.now());
		save();
	});
	window.kitwpConsent = function (accepted) {
		choice = accepted === true || accepted === 'granted';
		save();
	};
	document.addEventListener('kitwp:consent', (e) => window.kitwpConsent(e && e.detail));
	// Any page script can fire the event: only a known click type, or a GA4-shaped event name, is kept.
	document.addEventListener('aiims:click', function (e) {
		var d = obj(e && e.detail);
		var names = obj(c.clickNames);
		var known = typeof d.type === 'string' && Object.prototype.hasOwnProperty.call(names, d.type);
		var name = known ? String(names[d.type]) : typeof d.event === 'string' && /^[a-z][a-z0-9_]{0,39}$/.test(d.event) ? d.event : '';
		if (name) {
			state.clicks = state.clicks.filter((n) => n !== name).concat(name).slice(-10);
			save();
		}
	});

	// The values a form sends: the latest touch (else the first) as utm_*, the click ids, landing_page, referrer,
	// last_seen; the first as first_source ... first_gad_campaignid, first_landing_page, first_referrer, first_seen;
	// the journey as visits, engaged_seconds, pages_viewed, page_path, device, sent_page, clicks, previous_enquiries.
	function fields() {
		tick(Date.now());
		save();
		var touch = state.last || state.first;
		var f = {};
		TOUCH.forEach(function (k) {
			f[k] = touch[k];
			f['first_' + k.replace('utm_', '')] = state.first[k];
		});
		return Object.assign(f, {
			landing_page: touch.landing,
			referrer: touch.referrer,
			last_seen: stamp(touch.t),
			first_landing_page: state.first.landing,
			first_referrer: state.first.referrer,
			first_seen: stamp(state.first.t),
			visits: Math.max(1, state.visits),
			engaged_seconds: Math.round(state.engaged / 1000),
			pages_viewed: state.pages,
			page_path: state.path,
			device: device(),
			sent_page: pageName(),
			clicks: state.clicks.length ? state.clicks : undefined,
			previous_enquiries: state.enq.length ? state.enq.map(stamp) : undefined,
		}); // an undefined value is left out of the JSON
	}
	// window.kitwpAttribution(): the values a form sends; .enquiry(): a form was sent (its thank-you page), keep the
	// date for the next enquiry and start a new journey; .hostIs(): the host rule the channel rules share.
	fields.enquiry = function () {
		Object.assign(state, { enq: state.enq.concat(Date.now()).slice(-5), visits: 1, engaged: 0, pages: 0, path: [], clicks: [] });
		save();
	};
	fields.hostIs = hostIs;
	window.kitwpAttribution = fields;
})();
