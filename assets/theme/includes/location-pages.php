<?php
/**
 * Location pages at scale (site.json "location_pages", KITWP_LOCATION_PAGES): one page per page type x suburb, all
 * filled from one Default text, each page editable on its own. references/build.md > Location pages.
 *
 * Under the hood (the client only sees "Location Pages" with All location pages, Suburbs, Default text, Add suburbs):
 * - KITWP_LOC_PAGE (public): the pages, real posts (Yoast, revisions, the sitemap and normal editing all work).
 * - KITWP_LOC_SUBURB (not public): the suburbs (name = the title; state, postcode, nearby suburbs, photo, review).
 * - KITWP_LOC_DEFAULT (not public): one Default text per page type (a one-type site has one): the section fields,
 *   the page name and web address patterns, the search description, where a deleted page sends visitors.
 * A page's section field left empty shows the default's value (front end only; the edit screen shows it in grey);
 * typed = this page only; cleared = the default again. {location} {suburb} {state} {postcode} {service} (and the
 * same names in [square brackets]) are filled from the page's suburb everywhere the kit fills {tokens}
 * (helpers-tokens.php, global-values.php). One read per request for the suburb data and the default.
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

const KITWP_LOC_PAGE    = 'kitk_location';
const KITWP_LOC_SUBURB  = 'kitk_suburb';
const KITWP_LOC_DEFAULT = 'kitk_loc_default';

if ( ! KITWP_LOCATION_PAGES ) {
	return;
}

/**
 * The location names, without braces: one list for the tokens, the [alias] and the typo check.
 *
 * @return array<int, string>
 */
function kitwp_loc_names() {
	return [ 'location', 'suburb', 'state', 'postcode', 'service' ];
}

/**
 * Register the three post types. Plain labels: the client never sees a developer word.
 *
 * @return void
 */
function kitwp_loc_register() {
	register_post_type(
		KITWP_LOC_PAGE,
		[
			'labels'          => [
				'name'               => __( 'Location Pages', 'kitwp' ),
				'singular_name'      => __( 'Location page', 'kitwp' ),
				'menu_name'          => __( 'Location Pages', 'kitwp' ),
				'all_items'          => __( 'All location pages', 'kitwp' ),
				'edit_item'          => __( 'Edit location page', 'kitwp' ),
				'view_item'          => __( 'View location page', 'kitwp' ),
				'search_items'       => __( 'Search location pages', 'kitwp' ),
				'not_found'          => __( 'No location pages yet: use Add suburbs.', 'kitwp' ),
				'not_found_in_trash' => __( 'No location pages in the bin.', 'kitwp' ),
			],
			'public'          => true,
			'show_in_rest'    => false,
			'menu_position'   => 21,
			'menu_icon'       => 'dashicons-location',
			'capability_type' => 'page',
			'map_meta_cap'    => true,
			'capabilities'    => [ 'create_posts' => 'do_not_allow' ], // Pages come from Add suburbs, never one by one.
			'hierarchical'    => false,
			'has_archive'     => false,
			'supports'        => [ 'title', 'revisions' ],
			'rewrite'         => [
				'slug'       => '' !== KITWP_LOCATION_BASE ? KITWP_LOCATION_BASE : 'locations',
				'with_front' => false,
			],
		]
	);
	$sub = 'edit.php?post_type=' . KITWP_LOC_PAGE;
	register_post_type(
		KITWP_LOC_SUBURB,
		[
			'labels'          => [
				'name'          => __( 'Suburbs', 'kitwp' ),
				'singular_name' => __( 'Suburb', 'kitwp' ),
				'all_items'     => __( 'Suburbs', 'kitwp' ),
				'edit_item'     => __( 'Edit suburb', 'kitwp' ),
				'search_items'  => __( 'Search suburbs', 'kitwp' ),
				'not_found'     => __( 'No suburbs yet: use Add suburbs.', 'kitwp' ),
			],
			'public'          => false,
			'show_ui'         => true,
			'show_in_menu'    => $sub,
			'show_in_rest'    => false,
			'capability_type' => 'page',
			'map_meta_cap'    => true,
			'capabilities'    => [ 'create_posts' => 'do_not_allow' ],
			'supports'        => [ 'title' ],
			'rewrite'         => false,
			'query_var'       => false,
		]
	);
	register_post_type(
		KITWP_LOC_DEFAULT,
		[
			'labels'          => [
				'name'          => __( 'Default text', 'kitwp' ),
				'singular_name' => __( 'Default text', 'kitwp' ),
				'all_items'     => __( 'Default text', 'kitwp' ),
				'add_new'       => __( 'Add a page type', 'kitwp' ),
				'add_new_item'  => __( 'Add a page type', 'kitwp' ),
				'edit_item'     => __( 'Default text for all location pages', 'kitwp' ),
				'not_found'     => __( 'No default text yet.', 'kitwp' ),
			],
			'public'          => false,
			'show_ui'         => true,
			'show_in_menu'    => $sub,
			'show_in_rest'    => false,
			'capability_type' => 'page',
			'map_meta_cap'    => true,
			'supports'        => [ 'title', 'revisions' ],
			'rewrite'         => false,
			'query_var'       => false,
		]
	);
}
add_action( 'init', 'kitwp_loc_register', 5 );

/**
 * The Default text posts (published), id => post, one read per request.
 *
 * @param bool $fresh Read again.
 * @return array<int, WP_Post>
 */
function kitwp_loc_defaults( $fresh = false ) {
	static $list = null;
	if ( null === $list || $fresh ) {
		$list = [];
		$rows = get_posts(
			[
				'post_type'        => KITWP_LOC_DEFAULT,
				'post_status'      => 'publish',
				'numberposts'      => 50,
				'orderby'          => 'menu_order title',
				'order'            => 'ASC',
				'no_found_rows'    => true,
				'suppress_filters' => true,
			]
		);
		foreach ( $rows as $row ) {
			$list[ (int) $row->ID ] = $row;
		}
	}
	return $list;
}

/**
 * A Default text's pattern (the page name or the web address), with a sensible fallback.
 *
 * @param int    $default_id Default text id.
 * @param string $which      title or address.
 * @return string
 */
function kitwp_loc_pattern( $default_id, $which ) {
	$value = trim( (string) get_post_meta( $default_id, 'loc_' . $which, true ) );
	if ( '' === $value ) {
		$value = 'title' === $which ? get_the_title( $default_id ) . ' in {location}' : '{location}';
	}
	return $value;
}

/**
 * Seed the Default text posts once, from site.json "location_pages" "types" (KITWP_LOCATION_TYPES), when none
 * exists (any status). Then the client owns them.
 *
 * @return int How many were made.
 */
function kitwp_loc_seed_defaults() {
	$any = get_posts(
		[
			'post_type'        => KITWP_LOC_DEFAULT,
			'post_status'      => 'any',
			'numberposts'      => 1,
			'fields'           => 'ids',
			'suppress_filters' => true,
		]
	);
	if ( $any ) {
		return 0;
	}
	$types = KITWP_LOCATION_TYPES ? KITWP_LOCATION_TYPES : [
		[
			'name'    => __( 'Location pages', 'kitwp' ),
			'title'   => '{location}',
			'address' => '{location}',
		],
	];
	$made = 0;
	foreach ( $types as $i => $type ) {
		$id = wp_insert_post(
			[
				'post_type'   => KITWP_LOC_DEFAULT,
				'post_status' => 'publish',
				'post_title'  => (string) ( $type['name'] ?? '' ),
				'menu_order'  => (int) $i,
			]
		);
		if ( $id && ! is_wp_error( $id ) ) {
			foreach ( [ 'title', 'address' ] as $which ) {
				kitwp_loc_set_meta( (int) $id, 'loc_' . $which, (string) ( $type[ $which ] ?? '' ), 'field_kitk_lpset_loc_' . $which );
			}
			++$made;
		}
	}
	if ( $made ) {
		kitwp_loc_defaults( true );
		update_option( 'kitwp_loc_flush', 1, false );
	}
	return $made;
}
add_action( 'admin_init', 'kitwp_loc_seed_defaults' );

/**
 * Save a value the ACF way when ACF is active (so the field shows it), else as plain post meta.
 *
 * @param int    $post_id Post.
 * @param string $name    Field name.
 * @param mixed  $value   Value.
 * @param string $key     ACF field key.
 * @return void
 */
function kitwp_loc_set_meta( $post_id, $name, $value, $key ) {
	if ( function_exists( 'update_field' ) && function_exists( 'acf_get_field' ) && acf_get_field( $key ) ) {
		update_field( $key, $value, $post_id );
		return;
	}
	update_post_meta( $post_id, $name, $value );
}

/**
 * Flush the rewrite rules once after the address patterns changed (seeded, or a Default text saved).
 *
 * @return void
 */
function kitwp_loc_maybe_flush() {
	if ( get_option( 'kitwp_loc_flush' ) ) {
		delete_option( 'kitwp_loc_flush' );
		flush_rewrite_rules( false );
	}
}
add_action( 'init', 'kitwp_loc_maybe_flush', 99 );

/**
 * Before a Default text is saved: its address pattern so far joins the earlier ones when the box changes.
 *
 * @param mixed $post_id Post being saved.
 * @return void
 */
function kitwp_loc_keep_old_address( $post_id ) {
	if ( ! is_numeric( $post_id ) || KITWP_LOC_DEFAULT !== get_post_type( (int) $post_id ) ) {
		return;
	}
	$was = trim( (string) get_post_meta( (int) $post_id, 'loc_address', true ) );
	$new = isset( $_POST['acf']['field_kitk_lpset_loc_address'] ) ? trim( sanitize_text_field( wp_unslash( $_POST['acf']['field_kitk_lpset_loc_address'] ) ) ) : $was; // phpcs:ignore WordPress.Security.NonceVerification -- ACF checked its nonce before acf/save_post.
	if ( '' !== $was && $was !== $new ) {
		$old = array_filter( (array) get_post_meta( (int) $post_id, '_kitk_loc_old_addresses', true ) );
		update_post_meta( (int) $post_id, '_kitk_loc_old_addresses', array_values( array_unique( array_merge( $old, [ $was ] ) ) ) );
	}
}
add_action( 'acf/save_post', 'kitwp_loc_keep_old_address', 5 );

/**
 * A Default text saved: the address rules are built again on the next load.
 *
 * @param mixed $post_id Saved post.
 * @return void
 */
function kitwp_loc_default_saved( $post_id ) {
	if ( is_numeric( $post_id ) && KITWP_LOC_DEFAULT === get_post_type( (int) $post_id ) ) {
		update_option( 'kitwp_loc_flush', 1, false );
	}
}
add_action( 'acf/save_post', 'kitwp_loc_default_saved', 20 );
