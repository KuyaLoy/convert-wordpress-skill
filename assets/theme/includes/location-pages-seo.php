<?php
/**
 * Location pages: bin = 301, Yoast, schema, nearby suburbs and the template.
 * Loaded after location-pages.php (functions.php); does nothing unless the feature is on (site.json "location_pages").
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

if ( ! KITWP_LOCATION_PAGES ) {
	return;
}

// ------------------------------------------------------------------ bin = 301

/**
 * Where a deleted page sends visitors: the page set on its Default text, else the home page.
 *
 * @param int $post_id Location page.
 * @return string
 */
function kitwp_loc_moved_to( $post_id ) {
	$default = kitwp_loc_default_id( $post_id );
	$page    = $default ? (int) get_post_meta( $default, 'loc_moved_to', true ) : 0;
	return $page && 'publish' === get_post_status( $page ) ? (string) get_permalink( $page ) : home_url( '/' );
}

/**
 * A location page moved to the bin gets a 301 at once: a Redirection item when the plugin is set up (the client
 * sees it in Tools > Redirection), and the built-in lookup below either way. A suburb moved to the bin takes its
 * pages with it.
 *
 * @param mixed $post_id Post going to the bin.
 * @return void
 */
function kitwp_loc_trash( $post_id ) {
	global $wpdb;
	$post_id = (int) $post_id;
	$type    = get_post_type( $post_id );
	if ( KITWP_LOC_SUBURB === $type ) {
		foreach ( get_posts(
			[
				'post_type'        => KITWP_LOC_PAGE,
				'post_status'      => 'any',
				'numberposts'      => -1,
				'fields'           => 'ids',
				'meta_key'         => '_kitk_loc_suburb', // phpcs:ignore WordPress.DB.SlowDBQuery -- indexed meta key, admin action only.
				'meta_value'       => $post_id, // phpcs:ignore WordPress.DB.SlowDBQuery -- as above.
				'suppress_filters' => true,
			]
		) as $page ) {
			wp_trash_post( (int) $page );
		}
		return;
	}
	if ( KITWP_LOC_PAGE !== $type || 'publish' !== get_post_status( $post_id ) ) {
		return;
	}
	$from = (string) wp_parse_url( (string) get_permalink( $post_id ), PHP_URL_PATH );
	$to   = kitwp_loc_moved_to( $post_id );
	update_post_meta( $post_id, '_kitk_loc_from', $from );
	if ( class_exists( 'Red_Item' ) && class_exists( 'Red_Group' ) ) {
		$table = $wpdb->prefix . 'redirection_items';
		if ( $wpdb->get_var( $wpdb->prepare( 'SHOW TABLES LIKE %s', $table ) ) === $table ) { // phpcs:ignore WordPress.DB.DirectDatabaseQuery -- the plugin's table exists only after its setup.
			$groups = (array) Red_Group::get_all();
			$item   = $groups ? Red_Item::create(
				[
					'url'         => $from,
					'match_type'  => 'url',
					'action_type' => 'url',
					'action_code' => 301,
					'action_data' => [ 'url' => $to ],
					'group_id'    => (int) $groups[0]['id'],
					'title'       => __( 'Location page moved to the bin', 'kitwp' ),
				]
			) : null;
			if ( $item && ! is_wp_error( $item ) ) {
				update_post_meta( $post_id, '_kitk_loc_redirect', (int) $item->get_id() );
			}
		}
	}
}
add_action( 'wp_trash_post', 'kitwp_loc_trash' );

/**
 * Back from the bin: its redirect goes.
 *
 * @param mixed $post_id Restored post.
 * @return void
 */
function kitwp_loc_untrash( $post_id ) {
	$post_id = (int) $post_id;
	if ( KITWP_LOC_PAGE !== get_post_type( $post_id ) ) {
		return;
	}
	$item = (int) get_post_meta( $post_id, '_kitk_loc_redirect', true );
	if ( $item && class_exists( 'Red_Item' ) ) {
		$found = Red_Item::get_by_id( $item );
		if ( $found ) {
			$found->delete();
		}
	}
	delete_post_meta( $post_id, '_kitk_loc_redirect' );
	delete_post_meta( $post_id, '_kitk_loc_from' );
}
add_action( 'untrashed_post', 'kitwp_loc_untrash' );

/**
 * The built-in 301 for a page in the bin (no Redirection, or its item was removed).
 *
 * @return void
 */
function kitwp_loc_moved() {
	if ( ! is_404() ) {
		return;
	}
	$path = (string) wp_parse_url( (string) ( $_SERVER['REQUEST_URI'] ?? '' ), PHP_URL_PATH ); // phpcs:ignore WordPress.Security.ValidationSanitization -- compared with stored paths only.
	if ( '' === $path ) {
		return;
	}
	$found = get_posts(
		[
			'post_type'        => KITWP_LOC_PAGE,
			'post_status'      => 'trash',
			'numberposts'      => 1,
			'fields'           => 'ids',
			'meta_key'         => '_kitk_loc_from', // phpcs:ignore WordPress.DB.SlowDBQuery -- 404s only.
			'meta_value'       => trailingslashit( $path ), // phpcs:ignore WordPress.DB.SlowDBQuery -- as above.
			'suppress_filters' => true,
		]
	);
	if ( $found ) {
		wp_safe_redirect( kitwp_loc_moved_to( (int) $found[0] ), 301 );
		exit;
	}
}
add_action( 'template_redirect', 'kitwp_loc_moved', 1 );

// ------------------------------------------------------------------ SEO

/**
 * Yoast's variable picker gets %%location%% (the suburb name), so the snippet preview shows it.
 *
 * @return void
 */
function kitwp_loc_yoast_vars() {
	if ( function_exists( 'wpseo_register_var_replacement' ) ) {
		wpseo_register_var_replacement( '%%location%%', 'kitwp_loc_yoast_location', 'advanced', __( 'The suburb name of a location page.', 'kitwp' ) );
	}
}
add_action( 'wpseo_register_extra_replacements', 'kitwp_loc_yoast_vars' );

/**
 * %%location%% for a location page.
 *
 * @param string $name Variable.
 * @param mixed  $args The post (Yoast passes it).
 * @return string
 */
function kitwp_loc_yoast_location( $name, $args ) {
	unset( $name );
	$id = ( is_object( $args ) && isset( $args->ID ) ) ? (int) $args->ID : kitwp_loc_context();
	return ( $id && KITWP_LOC_PAGE === get_post_type( $id ) ) ? kitwp_loc_values( $id )['location'] : '';
}

/**
 * A location page without its own search description uses its Default text's (then the tokens fill it in).
 *
 * @param mixed $text Description from Yoast.
 * @return mixed
 */
function kitwp_loc_description( $text ) {
	$id = kitwp_loc_context();
	if ( ! $id || ( is_string( $text ) && '' !== trim( $text ) ) ) {
		return $text;
	}
	$default = kitwp_loc_default_id( $id );
	$value   = $default ? trim( (string) get_post_meta( $default, 'loc_description', true ) ) : '';
	return '' !== $value ? $value : $text;
}
foreach ( [ 'wpseo_metadesc', 'wpseo_opengraph_desc', 'wpseo_twitter_description' ] as $kitwp_hook ) {
	add_filter( $kitwp_hook, 'kitwp_loc_description', 10 );
}
unset( $kitwp_hook );

/**
 * The location page's Service schema: what, by whom, where (areaServed with the suburb's state and postcode).
 *
 * @param mixed $blocks Schema blocks.
 * @return array<int, mixed>
 */
function kitwp_loc_schema( $blocks ) {
	$blocks = (array) $blocks;
	$id     = kitwp_loc_context();
	if ( ! $id ) {
		return $blocks;
	}
	$values  = kitwp_loc_values( $id );
	$address = array_filter(
		[
			'@type'           => 'PostalAddress',
			'addressLocality' => $values['location'],
			'addressRegion'   => $values['state'],
			'postalCode'      => $values['postcode'],
		]
	);
	$blocks[] = [
		'@context'    => 'https://schema.org',
		'@type'       => 'Service',
		'name'        => kitwp_title( $id ),
		'serviceType' => '' !== $values['service'] ? $values['service'] : kitwp_title( $id ),
		'url'         => (string) get_permalink( $id ),
		'provider'    => [ '@id' => untrailingslashit( home_url() ) . '/#org' ],
		'areaServed'  => [
			'@type'   => 'Place',
			'name'    => $values['location'],
			'address' => $address,
		],
	];
	return $blocks;
}
add_filter( 'kitwp_schema_blocks', 'kitwp_loc_schema', 10 );

/**
 * Links to the same page type in this suburb's nearby suburbs (Suburbs > Nearby suburbs), for the template.
 *
 * @param int $post_id Location page; default the one in view.
 * @return array<int, array{title: string, url: string}>
 */
function kitwp_loc_nearby( $post_id = 0 ) {
	$post_id = $post_id ? (int) $post_id : kitwp_loc_context();
	$suburb  = $post_id ? (int) get_post_meta( $post_id, '_kitk_loc_suburb', true ) : 0;
	$near    = $suburb ? array_filter( array_map( 'intval', (array) get_post_meta( $suburb, 'nearby', true ) ) ) : [];
	if ( ! $near ) {
		return [];
	}
	$pages = get_posts(
		[
			'post_type'        => KITWP_LOC_PAGE,
			'post_status'      => 'publish',
			'numberposts'      => 20,
			'no_found_rows'    => true,
			'orderby'          => 'title',
			'order'            => 'ASC',
			'suppress_filters' => true,
			// phpcs:ignore WordPress.DB.SlowDBQuery -- one query for all nearby pages.
			'meta_query'       => [
				[
					'key'     => '_kitk_loc_suburb',
					'value'   => $near,
					'compare' => 'IN',
				],
				[
					'key'   => '_kitk_loc_type',
					'value' => kitwp_loc_default_id( $post_id ),
				],
			],
		]
	);
	return array_map(
		static function ( $page ) {
			return [
				'title' => kitwp_title( $page ),
				'url'   => (string) get_permalink( $page ),
			];
		},
		$pages
	);
}

/**
 * The location page template: the theme's template-parts/location-page.php (the site's sections).
 *
 * @param string $template Template file.
 * @return string
 */
function kitwp_loc_template( $template ) {
	if ( is_singular( KITWP_LOC_PAGE ) ) {
		$ours = locate_template( 'template-parts/location-page.php' );
		if ( $ours ) {
			return $ours;
		}
	}
	return $template;
}
add_filter( 'template_include', 'kitwp_loc_template' );
