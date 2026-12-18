<?php
/**
 * Mega menu, only for a design that has one (KITWP_MEGA_MENU, from site.json "mega_menu"): its panels live on their
 * own top-level options page, Mega Menu, right after Theme Settings in wp-admin (acf-json, written by
 * build_field_groups.py), never in the theme.
 *
 * The header and the mobile menu both print the same data: for each top menu item, kitwp_mega_menu_panel( $title )
 * gives its panel (columns > heading and links, the optional card and bottom link) or null for a plain item. The
 * markup stays the static design's (references/build.md > Mega menu); only the content comes from here.
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

/**
 * Fallback for the Mega Menu options page: ACF registers it from its JSON first; only when ACF has not is it
 * registered here, with the same slug, as its own top-level menu.
 *
 * @return void
 */
function kitwp_mega_menu_options_page() {
	if ( ! KITWP_MEGA_MENU || ! function_exists( 'acf_add_options_page' ) ) {
		return;
	}
	if ( function_exists( 'acf_get_options_page' ) && acf_get_options_page( 'kitk-mega-menu' ) ) {
		return;
	}
	acf_add_options_page(
		[
			'page_title'      => __( 'Mega Menu', 'kitwp' ),
			'menu_title'      => __( 'Mega Menu', 'kitwp' ),
			'menu_slug'       => 'kitk-mega-menu',
			'capability'      => 'edit_pages',
			'position'        => 59,
			'icon_url'        => 'dashicons-menu-alt3',
			'redirect'        => false,
			'autoload'        => true,
			'update_button'   => __( 'Save settings', 'kitwp' ),
			'updated_message' => __( 'Mega Menu saved.', 'kitwp' ),
		]
	);
}
add_action( 'acf/init', 'kitwp_mega_menu_options_page', 21 );

/**
 * The Mega Menu item sits right after Theme Settings. ACF rounds a menu position to a whole number and both use 59,
 * where WordPress would order them by a hash; this order is fixed. Every other item keeps its place.
 *
 * @param mixed $order Top-level menu slugs, in order.
 * @return mixed
 */
function kitwp_mega_menu_order( $order ) {
	if ( ! is_array( $order ) || ! in_array( 'kitk-mega-menu', $order, true )
		|| ! in_array( 'kitk-theme-settings', $order, true ) ) {
		return $order;
	}
	$order = array_values( array_diff( $order, [ 'kitk-mega-menu' ] ) );
	array_splice( $order, (int) array_search( 'kitk-theme-settings', $order, true ) + 1, 0, [ 'kitk-mega-menu' ] );
	return $order;
}
if ( KITWP_MEGA_MENU ) {
	add_filter( 'custom_menu_order', '__return_true' );
	add_filter( 'menu_order', 'kitwp_mega_menu_order', 20 );
}

/**
 * Every panel with at least one column, read once per request.
 *
 * @return array<int, array<string, mixed>>
 */
function kitwp_mega_menu() {
	static $panels = null;
	if ( null !== $panels ) {
		return $panels;
	}
	$panels   = [];
	$defaults = [
		'menu_item'   => '',
		'footer_link' => null,
		'featured'    => [],
	];
	if ( ! KITWP_MEGA_MENU || ! function_exists( 'get_field' ) ) {
		return $panels;
	}
	foreach ( kitwp_rows( get_field( 'field_kitk_mm_mega_panels', 'option' ) ) as $row ) {
		if ( ! kitwp_rows( $row['columns'] ?? null ) ) {
			continue;
		}
		$row              = array_merge( $defaults, $row );
		$row['menu_item'] = trim( (string) $row['menu_item'] );
		$panels[]         = $row;
	}
	return $panels;
}

/**
 * The panel that opens under a top menu item, matched by its words (case and outer spaces ignored).
 *
 * @param string $title The menu item's title, as WordPress prints it.
 * @return array<string, mixed>|null
 */
function kitwp_mega_menu_panel( $title ) {
	$title = strtolower( trim( wp_strip_all_tags( (string) $title ) ) );
	foreach ( kitwp_mega_menu() as $panel ) {
		if ( '' !== $title && strtolower( $panel['menu_item'] ) === $title ) {
			return $panel;
		}
	}
	return null;
}
