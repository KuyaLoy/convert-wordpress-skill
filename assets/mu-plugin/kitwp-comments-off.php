<?php
/**
 * Plugin Name: {{SITE_NAME}} comments off
 * Description: Comments and pings closed on the whole site, the comment endpoint answers 403. Hiding the Comments
 * menu does not stop spam posted straight to wp-comments-post.php; this does.
 * Version: 1.0.0
 *
 * Made by the convert-to-wordpress kit (new-site.py, unless site.json "comments" is true) into
 * wp-content/mu-plugins/; it works on any WordPress site (copy it with the prefix swap). Settings > Discussion
 * shows comments and pings off. The theme's client-admin.php hides Comments from the client while
 * KITWP_COMMENTS_OFF is defined. The site's blog needs comments: delete this file.
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

define( 'KITWP_COMMENTS_OFF', true );

/**
 * A Discussion option read as closed.
 *
 * @return string
 */
function kitwp_comments_off_closed() {
	return 'closed';
}

/**
 * The pingback flag read as off.
 *
 * @return string
 */
function kitwp_comments_off_no_flag() {
	return '0';
}

/**
 * A request to wp-comments-post.php is answered 403 with a plain-text marker (live-qa.py looks for it) before
 * WordPress reads the post, so nothing is stored.
 *
 * @return void
 */
function kitwp_comments_off_block_post() {
	$script = isset( $_SERVER['SCRIPT_NAME'] ) ? sanitize_text_field( wp_unslash( $_SERVER['SCRIPT_NAME'] ) ) : '';
	if ( 'wp-comments-post.php' !== basename( $script ) ) {
		return;
	}
	status_header( 403 );
	header( 'Content-Type: text/plain; charset=utf-8' );
	echo 'Comments are off on this site.';
	exit;
}

/**
 * No post type supports comments or trackbacks (after every post type is registered).
 *
 * @return void
 */
function kitwp_comments_off_support() {
	foreach ( get_post_types() as $type ) {
		remove_post_type_support( $type, 'comments' );
		remove_post_type_support( $type, 'trackbacks' );
	}
}

/**
 * No X-Pingback header.
 *
 * @param array<string, string> $headers The response headers.
 * @return array<string, string>
 */
function kitwp_comments_off_headers( $headers ) {
	unset( $headers['X-Pingback'] );
	return $headers;
}

/**
 * No pingback methods in XML-RPC.
 *
 * @param array<string, mixed> $methods The XML-RPC methods.
 * @return array<string, mixed>
 */
function kitwp_comments_off_xmlrpc( $methods ) {
	unset( $methods['pingback.ping'], $methods['pingback.extensions.getPingbacks'] );
	return $methods;
}

add_filter( 'comments_open', '__return_false', 20 );
add_filter( 'pings_open', '__return_false', 20 );
add_filter( 'pre_option_default_comment_status', 'kitwp_comments_off_closed' );
add_filter( 'pre_option_default_ping_status', 'kitwp_comments_off_closed' );
add_filter( 'pre_option_default_pingback_flag', 'kitwp_comments_off_no_flag' );
add_filter( 'wp_headers', 'kitwp_comments_off_headers' );
add_filter( 'xmlrpc_methods', 'kitwp_comments_off_xmlrpc' );
add_filter( 'feed_links_show_comments_feed', '__return_false' );
add_action( 'init', 'kitwp_comments_off_block_post', 0 );
add_action( 'init', 'kitwp_comments_off_support', 100 );
