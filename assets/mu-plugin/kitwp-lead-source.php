<?php
/**
 * Plugin Name: Lead source
 * Description: Where each Contact Form 7 lead came from and what the visitor did first, as the company attribution standard (browser storage only, first party), checked on the server: an intent line and "Where this lead came from" and "What they did" in each enquiry email, the eleven fields and the channel, intent score and journey as labelled columns in Contact Form CFDB7 and fields for a leads portal or CRM connector. For a WordPress site the convert-to-wordpress kit did not build.
 * Version: {{VERSION}}
 * Requires PHP: 7.4
 * License: GPL-2.0-or-later
 *
 * Made by the kit's scripts/launch/lead-source-plugin.py from the theme kit's own files (kitwp-lead-source/:
 * forms-attribution.php, forms-lead-source.php, forms-lead-record.php, forms-lead-email.php, attribution.js,
 * attribution-lead.js), so both stay the same code. Goes in wp-content/mu-plugins/ with its folder. A theme built
 * with the kit has all of this already: then this does nothing. The scripts put one hidden "attribution" field in
 * every CF7 form, so no form needs new tags. The intent line and the two sections go where the Mail tab has
 * <!-- kitwp-lead-source -->, else before </body>, else at the end; a plain-text mail gets the same rows as text. Any
 * error leaves the email as it was: the enquiry always goes out.
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

/**
 * Load the attribution once the theme is known (a kit theme defines the same functions: then skip).
 *
 * @return void
 */
function kitwp_lead_source_load() {
	if ( function_exists( 'kitwp_attribution_clean' ) ) {
		return;
	}
	defined( 'KITWP_BRAND_COLOUR' ) || define( 'KITWP_BRAND_COLOUR', '{{BRAND_COLOUR}}' );
	defined( 'KITWP_ATTRIBUTION_DAYS' ) || define( 'KITWP_ATTRIBUTION_DAYS', (int) '{{DAYS}}' );
	defined( 'KITWP_ATTRIBUTION_CONSENT' ) || define( 'KITWP_ATTRIBUTION_CONSENT', '{{CONSENT}}' );
	defined( 'KITWP_THANK_YOU' ) || define( 'KITWP_THANK_YOU', '{{THANK_YOU}}' );
	foreach ( [ 'forms-attribution', 'forms-lead-source', 'forms-lead-record', 'forms-lead-email' ] as $file ) {
		require_once __DIR__ . '/kitwp-lead-source/' . $file . '.php';
	}
	add_action( 'wp_enqueue_scripts', 'kitwp_lead_source_script', 31 );
	add_filter( 'wpcf7_mail_components', 'kitwp_lead_source_mail', 10, 3 );
}
add_action( 'after_setup_theme', 'kitwp_lead_source_load', 0 );

/**
 * The two scripts from this folder on every page (a visitor may land on a page without a form), the settings
 * printed before them.
 *
 * @return void
 */
function kitwp_lead_source_script() {
	$args = [
		'in_footer' => true,
		'strategy'  => 'defer',
	];
	foreach ( [ 'attribution' => [], 'attribution-lead' => [ 'kitwp-attribution' ] ] as $name => $deps ) {
		$file = __DIR__ . '/kitwp-lead-source/' . $name . '.js';
		if ( ! file_exists( $file ) ) {
			return;
		}
		wp_enqueue_script( 'kitwp-' . $name, content_url( 'mu-plugins/kitwp-lead-source/' . $name . '.js' ), $deps, (string) filemtime( $file ), $args );
	}
	wp_add_inline_script( 'kitwp-attribution', 'window.kitwpAttributionConfig=' . wp_json_encode( kitwp_attribution_script_config() ) . ';', 'before' );
}

/**
 * Add the intent line and the attribution to the main email of every CF7 form (not Mail (2), the copy to the
 * visitor).
 *
 * @param array<string, mixed> $components Mail parts (subject, sender, body, recipient...).
 * @param object|null          $form       Contact form.
 * @param object|null          $mail       The mail being built.
 * @return array<string, mixed>
 */
function kitwp_lead_source_mail( $components, $form = null, $mail = null ) {
	try {
		if ( ! is_array( $components ) || ! isset( $components['body'] ) || ! is_object( $mail ) || ! method_exists( $mail, 'name' ) || 'mail' !== $mail->name() ) {
			return $components;
		}
		$sub = class_exists( 'WPCF7_Submission' ) ? WPCF7_Submission::get_instance() : null;
		if ( ! $sub ) {
			return $components;
		}
		$body  = (string) $components['body'];
		$props = is_object( $form ) && method_exists( $form, 'prop' ) ? (array) $form->prop( 'mail' ) : [];
		$html  = ! empty( $props['use_html'] ) || false !== stripos( $body, '</body>' ) || false !== stripos( $body, '</table>' );
		$posted = (array) $sub->get_posted_data();
		$title  = is_object( $form ) && method_exists( $form, 'title' ) ? (string) $form->title() : '';
		$block  = kitwp_attribution_table( $posted, (string) $sub->get_meta( 'url' ), $html, $title );
		$header = kitwp_attribution_header( $posted );
		if ( ! $html ) {
			$components['body'] = rtrim( $body ) . "\n\n" . $header . "\n\n" . $block . "\n";
			return $components;
		}
		$block = '<p style="margin:16px 0 0;padding:10px;border-left:4px solid ' . esc_attr( (string) KITWP_BRAND_COLOUR ) . ';background-color:#fafafa;font-size:16px;font-weight:bold;">' . esc_html( $header ) . '</p>' . $block;
		$marker = '<!-- kitwp-lead-source -->';
		$end    = stripos( $body, '</body>' );
		if ( false !== strpos( $body, $marker ) ) {
			$body = str_replace( $marker, $block, $body );
		} elseif ( false !== $end ) {
			$body = substr_replace( $body, $block, $end, 0 );
		} else {
			$body .= $block;
		}
		$components['body'] = $body;
	} catch ( \Throwable $e ) {
		unset( $e ); // Never stop an enquiry email.
	}
	return $components;
}
