/**
 * Form attribution, the lead: every Contact Form 7 form gets one hidden field, "attribution" (JSON of
 * window.kitwpAttribution(), assets/attribution.js), on load, when a form is first used and again as it is sent, so
 * a form needs no tags of its own. After a form is sent, the thank-you page records the enquiry and pushes one
 * generate_lead event to the dataLayer: form_name, lead_source, lead_medium, lead_channel and intent_score, worked
 * out with the server's rules and weights (window.kitwpAttributionConfig; kitwp_attribution_channel() and
 * kitwp_attribution_intent()). A refresh or a direct visit pushes nothing.
 */
(function () {
	'use strict';

	var c = window.kitwpAttributionConfig || {};
	var record = window.kitwpAttribution;
	if (typeof record !== 'function') {
		return;
	}
	var list = (v) => (Array.isArray(v) ? v : []);
	var session = null;
	try {
		session = window.sessionStorage;
	} catch (e) {
		// blocked: the form still gets its field, the conversion just is not counted
	}

	// The channel rules (the company standard), checked in order, first match wins.
	function channel(f) {
		var medium = String(f.utm_medium || '').toLowerCase().replace(/[- ]/g, '_');
		var host = '';
		try {
			host = f.referrer ? new URL(f.referrer).hostname.toLowerCase() : '';
		} catch (e) {
			// not an address: no referrer
		}
		var click = (ids) => ids.some((id) => f[id]);
		var rules = [
			['Paid Search', click(['gclid', 'gbraid', 'wbraid', 'msclkid']) || medium === 'cpc' || medium === 'ppc'],
			['Paid Social', click(['fbclid', 'ttclid', 'li_fat_id']) || medium === 'paid_social'],
			['Email', medium === 'email'],
			['AI Assistant', Object.keys(c.aiHosts || {}).some((site) => record.hostIs(host, [site]))],
			['Organic Search', record.hostIs(host, c.searchHosts)],
			['Organic Social', record.hostIs(host, c.socialHosts)],
			['Other campaign', Object.keys(f).some((k) => /^utm_/.test(k) && f[k])],
			['Referral', host !== ''],
			['Direct', true],
		];
		return rules.filter((r) => r[1])[0][0];
	}
	// The intent score, 0 to 100: engaged time, pages viewed, the visit and the message, capped at 100.
	function intent(f, message) {
		var n = (k) => parseInt((c.weights || {})[k], 10) || 0;
		var text = String(message || '');
		var word = list(c.words).some((w) => String(w) !== '' && text.toLowerCase().indexOf(String(w).toLowerCase()) !== -1);
		var score = f.engaged_seconds > 300 ? n('engaged_over_5_min') : f.engaged_seconds >= 120 ? n('engaged_2_5_min') : 0;
		score += f.pages_viewed >= 6 ? n('pages_6_plus') : f.pages_viewed >= 3 ? n('pages_3_5') : 0;
		score += f.visits >= 3 ? n('visit_3_plus') : f.visits === 2 ? n('visit_2') : 0;
		score += Array.from(text).length > 100 ? n('message_over_100') : 0;
		score += word ? n('message_timing_budget') : 0;
		return Math.max(0, Math.min(100, score));
	}

	function isCf7(form) {
		return !!(form && form.querySelector && form.querySelector('input[name="_wpcf7"]'));
	}
	// One hidden field, updated in place (a page restored from the back button keeps its inputs: never twice).
	function fill(form) {
		if (!isCf7(form)) {
			return;
		}
		var input = form.querySelector('input[type="hidden"][name="attribution"]');
		if (!input) {
			input = document.createElement('input');
			input.type = 'hidden';
			input.name = 'attribution';
			form.appendChild(input);
		}
		input.value = JSON.stringify(record());
	}
	// A form added later (a pop-up) is filled when it is first used.
	document.addEventListener('focusin', (e) => fill(e.target && e.target.form), true);
	document.addEventListener(
		'submit',
		function (e) {
			var form = e.target;
			if (!isCf7(form)) {
				return;
			}
			fill(form);
			var f = record();
			var message = list(c.messageFields)
				.map((name) => form.elements && form.elements[name] && String(form.elements[name].value || '').trim())
				.filter(Boolean)[0];
			try {
				session.setItem(
					'kitwp_lead',
					JSON.stringify({
						form: form.getAttribute('data-form-name') || form.getAttribute('aria-label') || '',
						source: f.utm_source || (f.gclid || f.gad_campaignid ? 'google' : f.referrer ? 'referral' : 'direct'),
						medium: f.utm_medium || (f.gclid ? 'cpc' : ''),
						channel: channel(f),
						score: intent(f, message),
						at: Date.now(),
					})
				);
			} catch (err) {
				// blocked: the thank-you page still shows, the conversion just is not counted
			}
		},
		true
	);
	var fillAll = () => Array.prototype.forEach.call(document.forms, fill);
	if (document.readyState === 'loading') {
		document.addEventListener('DOMContentLoaded', fillAll);
	} else {
		fillAll();
	}

	// The thank-you page within 30 minutes of a sent form: record the enquiry, then generate_lead once.
	var page = (url) => {
		try {
			var u = new URL(url, window.location.href);
			return u.origin + u.pathname;
		} catch (e) {
			return '';
		}
	};
	var lead = null;
	try {
		lead = c.thankYou && page(window.location.href) === page(c.thankYou) ? JSON.parse(session.getItem('kitwp_lead') || 'null') : null;
		if (lead) {
			session.removeItem('kitwp_lead');
		}
	} catch (e) {
		lead = null; // blocked or not JSON: nothing to count
	}
	if (lead && Date.now() - lead.at < 30 * 60e3) {
		record.enquiry();
		window.dataLayer = window.dataLayer || [];
		window.dataLayer.push({
			event: 'generate_lead',
			form_name: lead.form,
			lead_source: lead.source,
			lead_medium: lead.medium,
			lead_channel: lead.channel,
			intent_score: lead.score,
		});
	}
})();
