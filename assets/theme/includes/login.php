<?php
/**
 * The login page in the site's own design (every environment; no plugin): the site's fonts and favicon, the
 * client's logo from Theme Settings > Branding linked to the home page instead of the WordPress logo, the brand
 * colour on the button and links, the form card styled like the site's forms (assets/login.css: set its variables
 * from the site's design tokens), and a footer strip "Website by" + the agency badge (kitwp_agency_badge(), the same
 * hide rule as the site footer). Where the login lives on live (WPS Hide Login) is launch.md > Go-live finish.
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

// The site's own font links, preconnects and favicon on the login page too (head.php).
add_action( 'login_head', 'kitwp_head_tags', 2 );

/**
 * The login stylesheet, with the brand colour and the client's logo as CSS variables.
 *
 * @return void
 */
function kitwp_login_styles() {
	$file = get_stylesheet_directory() . '/assets/login.css';
	wp_enqueue_style( 'kitwp-login', kitwp_asset( 'assets/login.css' ), [ 'login' ], file_exists( $file ) ? (string) filemtime( $file ) : null );
	$logo = (int) kitwp_setting( 'logo' );
	$url  = $logo ? (string) wp_get_attachment_url( $logo ) : '';
	$css  = ':root{--kitwp-login-brand:' . esc_attr( (string) KITWP_BRAND_COLOUR ) . ';}';
	if ( '' !== $url ) {
		$css .= '#login h1 a{background-image:url("' . esc_url( $url ) . '");}';
	} else {
		// No logo in Theme Settings > Branding yet: the site's name, never WordPress's logo.
		$css .= '#login h1 a{background-image:none;text-indent:0;height:auto;font-size:28px;line-height:1.2;color:inherit;}';
	}
	wp_add_inline_style( 'kitwp-login', $css );
}
add_action( 'login_enqueue_scripts', 'kitwp_login_styles' );

/**
 * The logo links to the site, not to wordpress.org.
 *
 * @return string
 */
function kitwp_login_logo_url() {
	return home_url( '/' );
}
add_filter( 'login_headerurl', 'kitwp_login_logo_url' );

/**
 * The logo's text is the site's name.
 *
 * @return string
 */
function kitwp_login_logo_text() {
	return get_bloginfo( 'name' );
}
add_filter( 'login_headertext', 'kitwp_login_logo_text' );

/**
 * The footer strip under the form: "Website by" and the agency badge, as in the site footer.
 *
 * @return void
 */
function kitwp_login_footer() {
	ob_start();
	kitwp_agency_badge();
	$badge = (string) ob_get_clean();
	if ( '' === $badge ) {
		return;
	}
	echo '<div class="kitwp-login-footer"><span>' . esc_html__( 'Website by', 'kitwp' ) . '</span>' . $badge . '</div>'; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- kitwp_agency_badge() escapes its own markup.
}
add_action( 'login_footer', 'kitwp_login_footer' );
