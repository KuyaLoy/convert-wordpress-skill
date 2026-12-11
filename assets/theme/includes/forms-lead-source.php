<?php
/**
 * Lead forms: the company attribution standard's rules, worked out from the clean values (includes/
 * forms-attribution.php): the settings (kitwp_attribution_config()), the channel rules, the intent score, and the
 * eleven fields of the lead record (dates in the site's time zone, Settings > General).
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

/**
 * The attribution settings: the standard's defaults, then config.php KITWP_ATTRIBUTION (each key it sets replaces
 * the default as a whole), then the "kitwp_attribution_config" filter. The browser gets the same values
 * (kitwp_attribution_script_config()), so the rules and weights live here only.
 *
 * @return array<string, mixed>
 */
function kitwp_attribution_config() {
	$defaults = [
		'page_names'          => [], // Path => name on the lead email's Path line, e.g. '/our-prices-2025/' => 'Pricing'.
		'referral_exclusions' => [], // Hosts that are never a referral (a booking or payment site).
		'click_names'         => [
			'phone'        => 'Phone',
			'email'        => 'Email',
			'directions'   => 'Directions',
			'booking'      => 'Booking',
			'sign_up'      => 'Sign up',
			'app_download' => 'App download',
		],
		'platforms'           => [
			'gclid'     => 'Google Ads',
			'gbraid'    => 'Google Ads',
			'wbraid'    => 'Google Ads',
			'msclkid'   => 'Microsoft Ads',
			'fbclid'    => 'Meta',
			'ttclid'    => 'TikTok Ads',
			'li_fat_id' => 'LinkedIn Ads',
		],
		'ai_hosts'            => [
			'chatgpt.com'           => 'ChatGPT',
			'perplexity.ai'         => 'Perplexity',
			'gemini.google.com'     => 'Gemini',
			'copilot.microsoft.com' => 'Copilot',
			'claude.ai'             => 'Claude',
		],
		'search_hosts'        => [ 'google.*', 'bing.com', 'duckduckgo.com', 'yahoo.com' ],
		'social_hosts'        => [ 'facebook.com', 'instagram.com', 'linkedin.com', 'lnkd.in', 'tiktok.com', 'x.com', 't.co', 'twitter.com', 'youtube.com', 'youtu.be' ],
		'intent_weights'      => [
			'engaged_2_5_min'       => 10,
			'engaged_over_5_min'    => 20,
			'pages_3_5'             => 5,
			'pages_6_plus'          => 10,
			'visit_2'               => 10,
			'visit_3_plus'          => 15,
			'message_over_100'      => 10,
			'message_timing_budget' => 10,
		],
		'intent_words'        => [ 'this week', 'ASAP', '$', 'quote', 'price' ],
		'intent_labels'       => [
			40 => 'HOT LEAD',
			20 => 'WARM LEAD',
			0  => 'NEW LEAD',
		],
		'message_fields'      => [ 'message', 'your-message', 'msg' ],
	];
	$site = defined( 'KITWP_ATTRIBUTION' ) ? (array) KITWP_ATTRIBUTION : [];
	return (array) apply_filters( 'kitwp_attribution_config', array_replace( $defaults, $site ) );
}

/**
 * A UTC "YYYY-MM-DD HH:MM" time (or a date alone) as a timestamp; 0 when it is not one.
 *
 * @param string $utc UTC time.
 * @return int
 */
function kitwp_attribution_time( $utc ) {
	$zone = new DateTimeZone( 'UTC' );
	$date = DateTimeImmutable::createFromFormat( 'Y-m-d H:i|', (string) $utc, $zone );
	$date = $date ? $date : DateTimeImmutable::createFromFormat( 'Y-m-d|', (string) $utc, $zone );
	return $date ? $date->getTimestamp() : 0;
}

/**
 * The two touches of a clean attribution: [ 'first' => touch, 'last' => touch ], each with utm_*, the click ids,
 * referrer, landing and time; 'last' is the first touch when there is no later one. Empty without script data.
 *
 * @param array<string, string> $a Clean attribution (kitwp_attribution_clean()).
 * @return array<string, array<string, string>>
 */
function kitwp_attribution_visits( $a ) {
	$visits = [
		'first' => [],
		'last'  => [],
	];
	foreach ( kitwp_attribution_touch() as $name ) {
		foreach ( [ 'last' => $name, 'first' => 'first_' . str_replace( 'utm_', '', $name ) ] as $which => $key ) {
			if ( isset( $a[ $key ] ) ) {
				$visits[ $which ][ $name ] = $a[ $key ];
			}
		}
	}
	foreach ( [ 'referrer' => 'referrer', 'landing' => 'landing_page', 'time' => 'seen' ] as $key => $name ) {
		foreach ( [ 'last' => 'time' === $key ? 'last_seen' : $name, 'first' => 'first_' . $name ] as $which => $field ) {
			if ( isset( $a[ $field ] ) ) {
				$visits[ $which ][ $key ] = $a[ $field ];
			}
		}
	}
	$visits['last'] = isset( $a['last_seen'] ) ? $visits['last'] : $visits['first'];
	return $visits;
}

/**
 * Whether a host is one of these (or a subdomain of one); "google.*" is google.<any country ending>, with or
 * without www.
 *
 * @param string   $host  Host, lower case.
 * @param string[] $sites Hosts.
 * @return bool
 */
function kitwp_attribution_host_is( $host, $sites ) {
	foreach ( $sites as $site ) {
		$site = strtolower( (string) $site );
		$any  = str_ends_with( $site, '.*' ) && preg_match( '/^(www\.)?' . preg_quote( substr( $site, 0, -2 ), '/' ) . '\.[a-z.]+$/', $host );
		if ( '' !== $host && ( $any || $host === $site || str_ends_with( $host, '.' . $site ) ) ) {
			return true;
		}
	}
	return false;
}

/**
 * The channel rules (the company standard), checked in order, first match wins: 1 Paid Search (gclid, gbraid, wbraid
 * or msclkid, or utm_medium cpc or ppc), 2 Paid Social (fbclid, ttclid or li_fat_id, or utm_medium paid_social),
 * 3 Email (utm_medium email), 4 AI Assistant, 5 Organic Search, 6 Organic Social (the referrer's host, config
 * ai_hosts, search_hosts, social_hosts), 7 Other campaign (any other UTM), 8 Referral (any other referrer), 9 Direct.
 * The platform: the ad platform of the click id (config platforms), the assistant, or the other campaign's source.
 * assets/attribution.js has the same rules (lead_channel in generate_lead).
 *
 * @param array<string, string> $v A touch (kitwp_attribution_visits()).
 * @return array{channel: string, platform: string, label: string} label: "Paid Search (Google Ads)".
 */
function kitwp_attribution_channel( $v ) {
	$c      = kitwp_attribution_config();
	$medium = strtolower( str_replace( [ '-', ' ' ], '_', $v['utm_medium'] ?? '' ) );
	$host   = strtolower( (string) wp_parse_url( $v['referrer'] ?? '', PHP_URL_HOST ) );
	$click  = static function ( $ids ) use ( $v, $c ) {
		foreach ( $ids as $id ) {
			if ( ! empty( $v[ $id ] ) ) {
				return (string) ( $c['platforms'][ $id ] ?? '' );
			}
		}
		return null;
	};
	$ai     = '';
	foreach ( (array) $c['ai_hosts'] as $site => $name ) {
		$ai = '' === $ai && kitwp_attribution_host_is( $host, [ $site ] ) ? (string) $name : $ai;
	}
	$search = $click( [ 'gclid', 'gbraid', 'wbraid', 'msclkid' ] );
	$social = $click( [ 'fbclid', 'ttclid', 'li_fat_id' ] );
	$rules  = [
		[ 'Paid Search', null !== $search || in_array( $medium, [ 'cpc', 'ppc' ], true ), (string) $search ],
		[ 'Paid Social', null !== $social || 'paid_social' === $medium, (string) $social ],
		[ 'Email', 'email' === $medium, '' ],
		[ 'AI Assistant', '' !== $ai, $ai ],
		[ 'Organic Search', kitwp_attribution_host_is( $host, (array) $c['search_hosts'] ), '' ],
		[ 'Organic Social', kitwp_attribution_host_is( $host, (array) $c['social_hosts'] ), '' ],
		[ 'Other campaign', (bool) preg_grep( '/^utm_/', array_keys( array_filter( $v, 'strlen' ) ) ), (string) ( $v['utm_source'] ?? '' ) ],
		[ 'Referral', '' !== $host, '' ],
		[ 'Direct', true, '' ],
	];
	foreach ( $rules as [ $channel, $match, $platform ] ) {
		if ( $match ) {
			break;
		}
	}
	return [
		'channel'  => $channel,
		'platform' => $platform,
		'label'    => $channel . ( '' !== $platform ? ' (' . $platform . ')' : '' ),
	];
}

/**
 * The visitor's message, for the intent score: the first of config message_fields the form posted.
 *
 * @param array<string, mixed> $posted Posted fields.
 * @return string
 */
function kitwp_attribution_message( $posted ) {
	foreach ( (array) kitwp_attribution_config()['message_fields'] as $name ) {
		if ( isset( $posted[ $name ] ) && is_scalar( $posted[ $name ] ) && '' !== trim( (string) $posted[ $name ] ) ) {
			return trim( (string) $posted[ $name ] );
		}
	}
	return '';
}

/**
 * The intent score, 0 to 100: how ready the visitor is to buy. It starts at 0, adds config intent_weights for
 * engaged time (2 to 5 minutes, over 5), pages viewed (3 to 5, 6 or more), the visit (2nd, 3rd or later) and the
 * message (over 100 characters; one of config intent_words, any case), capped at 100. attribution.js scores the same.
 *
 * @param array<string, string> $a       Clean attribution.
 * @param string                $message The visitor's message.
 * @return int
 */
function kitwp_attribution_intent( $a, $message ) {
	$c       = kitwp_attribution_config();
	$w       = static fn( $k ) => (int) ( $c['intent_weights'][ $k ] ?? 0 );
	$engaged = (int) ( $a['engaged_seconds'] ?? 0 );
	$pages   = (int) ( $a['pages_viewed'] ?? 0 );
	$visits  = (int) ( $a['visits'] ?? 1 );
	$score   = $engaged > 300 ? $w( 'engaged_over_5_min' ) : ( $engaged >= 120 ? $w( 'engaged_2_5_min' ) : 0 );
	$score  += $pages >= 6 ? $w( 'pages_6_plus' ) : ( $pages >= 3 ? $w( 'pages_3_5' ) : 0 );
	$score  += $visits >= 3 ? $w( 'visit_3_plus' ) : ( 2 === $visits ? $w( 'visit_2' ) : 0 );
	$score  += mb_strlen( $message, 'UTF-8' ) > 100 ? $w( 'message_over_100' ) : 0;
	foreach ( (array) $c['intent_words'] as $word ) {
		if ( '' !== (string) $word && false !== mb_stripos( $message, (string) $word, 0, 'UTF-8' ) ) {
			$score += $w( 'message_timing_budget' );
			break;
		}
	}
	return max( 0, min( 100, $score ) );
}

/**
 * The derived values for the lead record: lead_channel and lead_platform (with script data) and intent_score.
 *
 * @param array<string, string> $a       Clean attribution.
 * @param string                $message The visitor's message.
 * @return array<string, string>
 */
function kitwp_attribution_derived( $a, $message ) {
	$out = [ 'intent_score' => (string) kitwp_attribution_intent( $a, $message ) ];
	if ( isset( $a['last_seen'] ) || isset( $a['first_seen'] ) ) {
		$ch  = kitwp_attribution_channel( kitwp_attribution_visits( $a )['last'] );
		$out = [
			'lead_channel'  => $ch['channel'],
			'lead_platform' => $ch['platform'],
		] + $out;
	}
	return array_filter( $out, 'strlen' );
}

/**
 * The eleven standard values (kitwp_attribution_standard()) of a clean attribution. Lead Source and First Touch
 * Source: the channel label; Google Ads Campaign ID: gad_campaignid, else utm_id, else a numeric utm_campaign;
 * dates YYYY-MM-DD in the site's time zone; an empty value "none"; no page-script data: Lead Source "Not recorded".
 *
 * @param array<string, string> $a    Clean attribution.
 * @param string                $page The page the form was sent from.
 * @return array<string, string> Posted name => value, in the standard's order.
 */
function kitwp_attribution_values( $a, $page ) {
	$visits   = kitwp_attribution_visits( $a );
	$first    = $visits['first'];
	$last     = $visits['last'];
	$campaign = $last['gad_campaignid'] ?? $last['utm_id'] ?? ( preg_match( '/^\d+$/', $last['utm_campaign'] ?? '' ) ? $last['utm_campaign'] : '' );
	$date     = static function ( $utc ) {
		$t = kitwp_attribution_time( (string) $utc );
		return $t ? (string) wp_date( 'Y-m-d', $t ) : '';
	};
	$values   = [
		'lead_source'              => $last ? kitwp_attribution_channel( $last )['label'] : 'Not recorded',
		'google_ads_campaign_id'   => $campaign,
		'google_click_id'          => $last['gclid'] ?? '',
		'landing_page'             => $last['landing'] ?? '',
		'referrer'                 => $last['referrer'] ?? '',
		'lead_source_date'         => $date( $last['time'] ?? '' ),
		'form_submitted_from'      => (string) $page,
		'first_touch_source'       => $first ? kitwp_attribution_channel( $first )['label'] : '',
		'first_visit_date'         => $date( $first['time'] ?? '' ),
		'first_touch_landing_page' => $first['landing'] ?? '',
		'first_touch_referrer'     => $first['referrer'] ?? '',
	];
	return array_map( static fn( $v ) => '' === trim( (string) $v ) ? 'none' : (string) $v, $values );
}
