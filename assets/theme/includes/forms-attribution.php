<?php
/**
 * Lead forms: where each lead came from and what the visitor did first (the company attribution standard,
 * references/forms-email.md), on every lead form by default, with no plugin.
 *
 * assets/attribution.js keeps the first touch, the latest touch and the journey in the browser (first party: nothing
 * is sent anywhere until the visitor sends a form); assets/attribution-lead.js posts them in one hidden field,
 * "attribution" (JSON). Here the server checks them once, as CF7 reads the post: an allow-list of names, cleaned,
 * capped, personal values taken out of addresses; posted on as plain fields with the standard's eleven names and
 * the derived values (channel, platform, intent score: forms-lead-source.php). The lead email (forms-lead-email.php), Contact Form CFDB7 and the
 * leads portal (forms-lead-record.php) and a CRM connector all get the same values. Reporting only: nothing here
 * decides anything about a lead.
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

/**
 * The campaign tags and ad click ids, as they arrive in a link (gad_campaignid: the Google Ads campaign).
 *
 * @return string[]
 */
function kitwp_attribution_touch() {
	return [ 'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'utm_id', 'gclid', 'gbraid', 'wbraid', 'msclkid', 'fbclid', 'ttclid', 'li_fat_id', 'gad_campaignid' ];
}

/**
 * The values the browser posts and their length caps. The latest touch (else the first): utm_*, the click ids,
 * landing_page (with its query), referrer, last_seen; the first touch: first_source ... first_gad_campaignid,
 * first_landing_page, first_referrer, first_seen (times UTC, "YYYY-MM-DD HH:MM"); the journey: visits,
 * engaged_seconds, pages_viewed, page_path (names joined by " → "), device, sent_page, previous_enquiries, clicks.
 *
 * @return array<string, int> Field name => maximum length.
 */
function kitwp_attribution_fields() {
	$fields = [];
	foreach ( kitwp_attribution_touch() as $name ) {
		$fields[ $name ] = 200;
	}
	$fields += [
		'landing_page' => 1000,
		'referrer'     => 500,
		'last_seen'    => 16,
	];
	foreach ( kitwp_attribution_touch() as $name ) {
		$fields[ 'first_' . str_replace( 'utm_', '', $name ) ] = 200;
	}
	return $fields + [
		'first_landing_page' => 1000,
		'first_referrer'     => 500,
		'first_seen'         => 16,
		'visits'             => 5,
		'engaged_seconds'    => 7,
		'pages_viewed'       => 6,
		'page_path'          => 1400,
		'device'             => 7,
		'sent_page'          => 60,
		'previous_enquiries' => 100,
		'clicks'             => 450,
	];
}

/**
 * Whether a host is this site's own (www or not) or one of the referral exclusions: never a referral.
 *
 * @param string $host Host.
 * @param bool   $own_only Only this site's own host.
 * @return bool
 */
function kitwp_attribution_internal( $host, $own_only = false ) {
	$bare = static fn( $h ) => (string) preg_replace( '/^www\./', '', strtolower( (string) $h ) );
	if ( '' !== $host && $bare( $host ) === $bare( wp_parse_url( home_url(), PHP_URL_HOST ) ) ) {
		return true;
	}
	return ! $own_only && kitwp_attribution_host_is( strtolower( (string) $host ), (array) kitwp_attribution_config()['referral_exclusions'] );
}

/**
 * An address as attribution keeps it: http or https, host, path (just "/" when it holds an email address), and
 * (with $query) the query without personal values (a parameter named for a person's details or holding an email
 * address; the ad platforms' ids are kept). The fragment always goes.
 *
 * @param string $url   Address.
 * @param bool   $query Keep the query (landing pages and the form page).
 * @return string '' when it is not a web address.
 */
function kitwp_attribution_url( $url, $query = false ) {
	$parts = wp_parse_url( trim( (string) $url ) );
	if ( ! is_array( $parts ) || empty( $parts['host'] ) || ! in_array( strtolower( $parts['scheme'] ?? '' ), [ 'http', 'https' ], true ) ) {
		return '';
	}
	$keep = [];
	foreach ( $query && ! empty( $parts['query'] ) ? explode( '&', $parts['query'] ) : [] as $pair ) {
		[ $key, $value ] = array_pad( explode( '=', $pair, 2 ), 2, '' );
		$key             = rawurldecode( $key );
		$value           = rawurldecode( str_replace( '+', ' ', $value ) );
		$safe            = preg_match( '/^(gad_|hsa_|gclid|gbraid|wbraid|fbclid|msclkid|ttclid|li_fat_id)/i', $key );
		$personal        = ! $safe && preg_match( '/e-?mail|phone|mobile|^tel$|name|surname|address|street|post_?code|zip|dob|birth|user|pass|token/i', $key );
		if ( '' !== $key && ! $personal && ! str_contains( $value, '@' ) ) {
			$keep[] = $pair;
		}
	}
	$path = $parts['path'] ?? '/';
	$path = str_contains( rawurldecode( $path ), '@' ) ? '/' : $path;
	$port = isset( $parts['port'] ) ? ':' . (int) $parts['port'] : '';
	return esc_url_raw( strtolower( $parts['scheme'] ) . '://' . strtolower( $parts['host'] ) . $port . $path . ( $keep ? '?' . implode( '&', $keep ) : '' ) );
}

/**
 * One attribution value, checked by its field; '' when it is not valid.
 *
 * @param string $name  Field name.
 * @param mixed  $value Value (page_path, previous_enquiries and clicks may be lists).
 * @return string
 */
function kitwp_attribution_value( $name, $value ) {
	if ( in_array( $name, [ 'page_path', 'previous_enquiries', 'clicks' ], true ) ) {
		$split = [
			'page_path'          => '/\s*→\s*/u',
			'previous_enquiries' => '/\s*,\s*/',
			'clicks'             => '/\s*,\s*/',
		];
		$list  = is_array( $value ) ? $value : preg_split( $split[ $name ], is_scalar( $value ) ? (string) $value : '' );
		$list  = array_values( array_filter( array_map( 'strval', array_filter( (array) $list, 'is_scalar' ) ), 'strlen' ) );
		if ( 'previous_enquiries' === $name ) {
			return implode( ', ', array_slice( array_values( preg_grep( '/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/', $list ) ), -5 ) );
		}
		$max  = 'clicks' === $name ? 40 : 60;
		$sep  = 'clicks' === $name ? ',' : '→'; // The list's own separator never inside an item.
		$list = array_map( static fn( $n ) => mb_substr( trim( str_replace( $sep, '-', sanitize_text_field( $n ) ) ), 0, $max, 'UTF-8' ), $list );
		$list = array_filter( $list, static fn( $n ) => '' !== $n && ! str_contains( $n, '@' ) );
		return 'clicks' === $name ? implode( ', ', array_slice( array_values( array_unique( $list ) ), -10 ) ) : implode( ' → ', array_slice( $list, -20 ) );
	}
	$value = is_scalar( $value ) ? trim( (string) $value ) : '';
	if ( '' === $value ) {
		return '';
	}
	if ( str_ends_with( $name, 'landing_page' ) ) {
		return kitwp_attribution_url( $value, true );
	}
	if ( str_ends_with( $name, 'referrer' ) ) {
		$url = kitwp_attribution_url( $value );
		return '' !== $url && ! kitwp_attribution_internal( (string) wp_parse_url( $url, PHP_URL_HOST ) ) ? $url : '';
	}
	if ( str_ends_with( $name, '_seen' ) ) {
		return preg_match( '/^\d{4}-\d{2}-\d{2}( \d{2}:\d{2})?$/', $value ) ? $value : '';
	}
	if ( in_array( $name, [ 'visits', 'engaged_seconds', 'pages_viewed' ], true ) ) {
		return ctype_digit( $value ) ? (string) min( (int) $value, (int) str_repeat( '9', kitwp_attribution_fields()[ $name ] ) ) : '';
	}
	if ( 'device' === $name ) {
		return in_array( $value, [ 'mobile', 'tablet', 'desktop' ], true ) ? $value : '';
	}
	$value = sanitize_text_field( $value );
	return str_contains( $value, '@' ) ? '' : $value;
}

/**
 * Attribution values, checked: only the allow-listed names, cleaned and capped. Without JavaScript nothing is posted,
 * so the form page's own address (the browser's Referer) still gives the tags and click ids it was opened with.
 *
 * @param array<string, mixed> $values  Attribution values (the "attribution" field decoded, or clean posted fields).
 * @param string               $referer The form page's address ('' when unknown).
 * @return array<string, string> Only the non-empty values.
 */
function kitwp_attribution_clean( $values, $referer = '' ) {
	$clean = [];
	foreach ( kitwp_attribution_fields() as $name => $max ) {
		$clean[ $name ] = mb_substr( kitwp_attribution_value( $name, $values[ $name ] ?? '' ), 0, $max, 'UTF-8' );
	}
	$clean = array_filter( $clean, 'strlen' );
	$touch = array_flip( kitwp_attribution_touch() );
	if ( '' !== $referer && ! array_intersect_key( $clean, $touch ) ) {
		parse_str( (string) wp_parse_url( $referer, PHP_URL_QUERY ), $query );
		foreach ( array_keys( $touch ) as $name ) {
			$clean[ $name ] = mb_substr( kitwp_attribution_value( $name, $query[ $name ] ?? '' ), 0, 200, 'UTF-8' );
		}
		$clean = array_filter( $clean, 'strlen' );
		if ( array_intersect_key( $clean, $touch ) ) {
			$clean += [
				'landing_page' => kitwp_attribution_url( $referer, true ),
				'last_seen'    => gmdate( 'Y-m-d H:i' ),
			];
		}
	}
	return array_filter( $clean, 'strlen' );
}

/**
 * The page the form was sent from: the browser's Referer (the kit's forms and the chat post from the form's page;
 * the live .htaccess sends the full address within the site), else the address a native post went to.
 *
 * @return string With its query string, as kitwp_attribution_url() keeps it; '' when unknown.
 */
function kitwp_attribution_form_page() {
	// phpcs:disable WordPress.Security.ValidatedSanitizedInput.InputNotSanitized -- checked by kitwp_attribution_url().
	$referer = isset( $_SERVER['HTTP_REFERER'] ) ? (string) wp_unslash( $_SERVER['HTTP_REFERER'] ) : '';
	$uri     = isset( $_SERVER['REQUEST_URI'] ) ? (string) wp_unslash( $_SERVER['REQUEST_URI'] ) : '';
	// phpcs:enable
	$page = kitwp_attribution_url( $referer, true );
	if ( '' === $page && '' !== $uri && ! str_contains( $uri, '/wp-json/' ) ) {
		$page = kitwp_attribution_url( home_url( $uri ), true );
	}
	return $page;
}

/**
 * As CF7 reads the post: the "attribution" field's JSON becomes the clean plain fields, the standard's eleven
 * (kitwp_attribution_values()) and the derived values, so the email, CFDB7, the portal and a CRM connector see the
 * same checked values. The raw JSON and any attribution or derived name posted on its own are dropped first, so a
 * forged plain field never wins.
 *
 * @param array<string, mixed> $posted Posted fields.
 * @return array<string, mixed>
 */
function kitwp_attribution_posted( $posted ) {
	if ( ! is_array( $posted ) ) {
		return $posted;
	}
	$json = isset( $posted['attribution'] ) && is_string( $posted['attribution'] ) ? json_decode( $posted['attribution'], true ) : null;
	foreach ( array_keys( [ 'attribution' => 1 ] + kitwp_attribution_fields() + kitwp_attribution_standard() + kitwp_attribution_columns() ) as $name ) {
		unset( $posted[ $name ] );
	}
	$page  = kitwp_attribution_form_page();
	$clean = kitwp_attribution_clean( is_array( $json ) ? $json : [], $page );
	return $posted + kitwp_attribution_values( $clean, $page ) + kitwp_attribution_derived( $clean, kitwp_attribution_message( $posted ) ) + $clean;
}
add_filter( 'wpcf7_posted_data', 'kitwp_attribution_posted' );

/**
 * The browser script's settings (window.kitwpAttributionConfig): storage days, consent mode, the thank-you page, the
 * site name (left out of page names) and the same lists and weights the server uses (kitwp_attribution_config()).
 *
 * @return array<string, mixed>
 */
function kitwp_attribution_script_config() {
	$c = kitwp_attribution_config();
	return [
		'days'               => (int) KITWP_ATTRIBUTION_DAYS,
		'consent'            => (string) KITWP_ATTRIBUTION_CONSENT,
		'thankYou'           => home_url( KITWP_THANK_YOU ),
		'siteName'           => wp_specialchars_decode( (string) get_bloginfo( 'name' ), ENT_QUOTES ),
		'pageNames'          => (object) $c['page_names'],
		'referralExclusions' => array_values( (array) $c['referral_exclusions'] ),
		'clickNames'         => (object) $c['click_names'],
		'platforms'          => (object) $c['platforms'],
		'aiHosts'            => (object) $c['ai_hosts'],
		'searchHosts'        => array_values( (array) $c['search_hosts'] ),
		'socialHosts'        => array_values( (array) $c['social_hosts'] ),
		'weights'            => (object) $c['intent_weights'],
		'words'              => array_values( (array) $c['intent_words'] ),
		'messageFields'      => array_values( (array) $c['message_fields'] ),
	];
}

/**
 * The browser side on every page (deferred, versioned by their file dates), so the landing page of any visit is
 * recorded: assets/attribution.js (the record) with its settings printed before it, and assets/attribution-lead.js
 * (the forms' hidden field and generate_lead).
 *
 * @return void
 */
function kitwp_attribution_script() {
	$args = [
		'in_footer' => true,
		'strategy'  => 'defer',
	];
	foreach ( [ 'attribution' => [], 'attribution-lead' => [ 'kitwp-attribution' ] ] as $name => $deps ) {
		$file = get_stylesheet_directory() . '/assets/' . $name . '.js';
		if ( ! file_exists( $file ) ) {
			return;
		}
		wp_enqueue_script( 'kitwp-' . $name, kitwp_asset( 'assets/' . $name . '.js' ), $deps, (string) filemtime( $file ), $args );
	}
	wp_add_inline_script( 'kitwp-attribution', 'window.kitwpAttributionConfig=' . wp_json_encode( kitwp_attribution_script_config() ) . ';', 'before' );
}
add_action( 'wp_enqueue_scripts', 'kitwp_attribution_script', 30 );
