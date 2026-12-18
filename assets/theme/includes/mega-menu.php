<?php
/**
 * Mega menu, only for a design that has one (KITWP_MEGA_MENU, from site.json "mega_menu"): its panels live on their
 * own options page, Theme Settings > Mega Menu (acf-json, written by build_field_groups.py), never in the theme.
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
 * registered here, with the same slug, under Theme Settings.
 *
 * @return void
 */
function kitwp_mega_menu_options_page() {
	if ( ! KITWP_MEGA_MENU || ! function_exists( 'acf_add_options_sub_page' ) ) {
		return;
	}
	if ( function_exists( 'acf_get_options_page' ) && acf_get_options_page( 'kitk-mega-menu' ) ) {
		return;
	}
	acf_add_options_sub_page(
		[
			'page_title'  => __( 'Mega Menu', 'kitwp' ),
			'menu_title'  => __( 'Mega Menu', 'kitwp' ),
			'menu_slug'   => 'kitk-mega-menu',
			'parent_slug' => 'kitk-theme-settings',
			'capability'  => 'edit_pages',
		]
	);
}
add_action( 'acf/init', 'kitwp_mega_menu_options_page', 21 );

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
