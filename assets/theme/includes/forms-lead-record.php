<?php
/**
 * Lead forms: the lead record. Every lead's attribution as flat, spreadsheet-safe values: the company standard's
 * eleven fields and the columns after them (channel, platform, intent score, the journey), for Contact Form CFDB7's
 * labelled columns and the leads portal (forms-portal.php). The values come from the posted fields
 * kitwp_attribution_posted() worked out (includes/forms-attribution.php).
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

/**
 * The eleven fields every lead record carries (CFDB7 columns, the leads portal, a CRM mapping), as posted names and
 * their labels, in this order. The server works them out (kitwp_attribution_values()); an empty one is "none".
 *
 * @return array<string, string> Posted name => label.
 */
function kitwp_attribution_standard() {
	return [
		'lead_source'              => 'Lead Source',
		'google_ads_campaign_id'   => 'Google Ads Campaign ID',
		'google_click_id'          => 'Google Click ID',
		'landing_page'             => 'Landing Page',
		'referrer'                 => 'Referrer',
		'lead_source_date'         => 'Lead Source Date',
		'form_submitted_from'      => 'Form Submitted From',
		'first_touch_source'       => 'First Touch Source',
		'first_visit_date'         => 'First Visit Date',
		'first_touch_landing_page' => 'First Touch Landing Page',
		'first_touch_referrer'     => 'First Touch Referrer',
	];
}

/**
 * The lead record's columns after the standard's eleven: the channel, platform, intent score and the journey.
 *
 * @return array<string, string> Posted name => label (the CFDB7 column).
 */
function kitwp_attribution_columns() {
	return [
		'lead_channel'       => 'Lead Channel',
		'lead_platform'      => 'Lead Platform',
		'intent_score'       => 'Intent Score',
		'visits'             => 'Visits',
		'engaged_seconds'    => 'Engaged Seconds',
		'pages_viewed'       => 'Pages Viewed',
		'page_path'          => 'Page Path',
		'device'             => 'Device',
		'previous_enquiries' => 'Previous Enquiries',
	];
}

/**
 * A text value made safe for a spreadsheet: a leading = + - @ tab or return would run as a formula when a CFDB7
 * export or the CRM's CSV is opened, so it gets a leading apostrophe.
 *
 * @param string $value Value.
 * @return string
 */
function kitwp_attribution_csv_safe( $value ) {
	$value = (string) $value;
	return preg_match( '/^[=+\-@\t\r]/', $value ) ? "'" . $value : $value;
}

/**
 * The lead record: the standard's eleven ("none" when empty) and the columns, flat and CSV-safe, from the posted
 * fields kitwp_attribution_posted() worked out.
 *
 * @param array<string, mixed> $posted Posted fields.
 * @return array<string, string> Posted name => value.
 */
function kitwp_attribution_record( $posted ) {
	$standard = kitwp_attribution_standard();
	$out      = [];
	foreach ( array_keys( $standard + kitwp_attribution_columns() ) as $name ) {
		$value        = is_scalar( $posted[ $name ] ?? null ) ? trim( (string) $posted[ $name ] ) : '';
		$out[ $name ] = kitwp_attribution_csv_safe( '' === $value && isset( $standard[ $name ] ) ? 'none' : $value );
	}
	return $out;
}

/**
 * Contact Form CFDB7 stores only the form's own tags (cfdb7_strict_keys): add the lead record as labelled columns,
 * the eleven in the standard's order, then the columns, HTML-escaped as CFDB7 escapes its own. The form's own
 * fields stay first; raw browser fields never go in.
 *
 * @param array<string, mixed> $data What CFDB7 is about to store.
 * @return array<string, mixed>
 */
function kitwp_attribution_cfdb7( $data ) {
	$sub    = class_exists( 'WPCF7_Submission' ) ? WPCF7_Submission::get_instance() : null;
	$posted = $sub ? (array) $sub->get_posted_data() : [];
	if ( ! is_array( $data ) || ! isset( $posted['lead_source'] ) ) {
		return $data;
	}
	$labels = kitwp_attribution_standard() + kitwp_attribution_columns();
	$rows   = [];
	foreach ( kitwp_attribution_record( $posted ) as $name => $value ) {
		$rows[ $labels[ $name ] ] = esc_html( $value );
	}
	return array_diff_key( $data, [ 'attribution' => 1 ] + kitwp_attribution_fields() + $labels ) + $rows;
}
add_filter( 'cfdb7_before_save_data', 'kitwp_attribution_cfdb7' );
