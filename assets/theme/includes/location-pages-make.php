<?php
/**
 * Location pages: making pages (Add suburbs, CSV) and their web addresses.
 * Loaded after location-pages.php (functions.php); does nothing unless the feature is on (site.json "location_pages").
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

if ( ! KITWP_LOCATION_PAGES ) {
	return;
}

// ------------------------------------------------------------------ making pages

/**
 * A page's web address part and name for a page type and a suburb, from the Default text's patterns.
 *
 * @param int $default_id Default text.
 * @param int $suburb_id  Suburb.
 * @return array{title: string, slug: string}
 */
function kitwp_loc_page_names( $default_id, $suburb_id ) {
	$name   = (string) get_post_field( 'post_title', $suburb_id, 'raw' );
	$values = [
		'location' => $name,
		'suburb'   => $name,
		'state'    => (string) get_post_meta( $suburb_id, 'state', true ),
		'postcode' => (string) get_post_meta( $suburb_id, 'postcode', true ),
		'service'  => (string) get_post_field( 'post_title', $default_id, 'raw' ),
	];
	return [
		'title' => trim( kitwp_token_replace( kitwp_loc_pattern( $default_id, 'title' ), $values ) ),
		'slug'  => sanitize_title( kitwp_token_replace( kitwp_loc_pattern( $default_id, 'address' ), $values ) ),
	];
}

/**
 * Make the missing pages for these suburbs x page types (existing pairs are skipped; any status counts, so a page
 * in the bin is not made again). Two suburbs with the same name get the state in the address (richmond-vic).
 *
 * @param array<int, int> $suburb_ids  Suburbs.
 * @param array<int, int> $default_ids Page types (Default text ids); empty: all.
 * @return array{made: int, skipped: int}
 */
function kitwp_loc_generate( $suburb_ids, $default_ids = [] ) {
	global $wpdb;
	$default_ids = $default_ids ? array_map( 'intval', $default_ids ) : array_keys( kitwp_loc_defaults() );
	$have        = [];
	$rows        = $wpdb->get_results( // phpcs:ignore WordPress.DB.DirectDatabaseQuery -- one read of every existing pair instead of one query per page.
		$wpdb->prepare(
			"SELECT s.meta_value AS suburb, t.meta_value AS type FROM {$wpdb->posts} p
			JOIN {$wpdb->postmeta} s ON s.post_id = p.ID AND s.meta_key = '_kitk_loc_suburb'
			LEFT JOIN {$wpdb->postmeta} t ON t.post_id = p.ID AND t.meta_key = '_kitk_loc_type'
			WHERE p.post_type = %s",
			KITWP_LOC_PAGE
		),
		ARRAY_A
	);
	foreach ( (array) $rows as $row ) {
		$have[ (int) $row['suburb'] . ':' . (int) $row['type'] ] = true;
	}
	$report = [
		'made'    => 0,
		'skipped' => 0,
	];
	wp_defer_term_counting( true );
	foreach ( array_map( 'intval', $suburb_ids ) as $suburb ) {
		foreach ( $default_ids as $default ) {
			if ( isset( $have[ $suburb . ':' . $default ] ) ) {
				++$report['skipped'];
				continue;
			}
			$names = kitwp_loc_page_names( $default, $suburb );
			$taken = $wpdb->get_var( $wpdb->prepare( "SELECT ID FROM {$wpdb->posts} WHERE post_type = %s AND post_name = %s LIMIT 1", KITWP_LOC_PAGE, $names['slug'] ) ); // phpcs:ignore WordPress.DB.DirectDatabaseQuery -- is this address free.
			$state = (string) get_post_meta( $suburb, 'state', true );
			if ( $taken && '' !== $state ) {
				$names['slug'] .= '-' . sanitize_title( $state );
			}
			$id = wp_insert_post(
				[
					'post_type'   => KITWP_LOC_PAGE,
					'post_status' => 'publish',
					'post_title'  => $names['title'],
					'post_name'   => $names['slug'],
					'meta_input'  => [
						'_kitk_loc_suburb' => $suburb,
						'_kitk_loc_type'   => $default,
					],
				],
				true
			);
			if ( ! is_wp_error( $id ) ) {
				++$report['made'];
				$have[ $suburb . ':' . $default ] = true;
			}
		}
	}
	wp_defer_term_counting( false );
	return $report;
}

/**
 * Find or make the suburbs of pasted lines ("Sydney" or "Sydney, NSW, 2000"); an existing suburb with the same name
 * and state is kept (its empty state or postcode filled in).
 *
 * @param array<int, string> $lines Lines.
 * @return array<int, int> Suburb ids.
 */
function kitwp_loc_add_suburbs( $lines ) {
	$ids = [];
	foreach ( $lines as $line ) {
		$parts = array_map( 'trim', explode( ',', wp_strip_all_tags( (string) $line ) ) );
		$name  = sanitize_text_field( $parts[0] ?? '' );
		if ( '' === $name ) {
			continue;
		}
		$state    = sanitize_text_field( $parts[1] ?? '' );
		$postcode = sanitize_text_field( $parts[2] ?? '' );
		$found    = 0;
		foreach ( get_posts(
			[
				'post_type'        => KITWP_LOC_SUBURB,
				'post_status'      => 'publish',
				'title'            => $name,
				'numberposts'      => 10,
				'fields'           => 'ids',
				'suppress_filters' => true,
			]
		) as $candidate ) {
			$has = (string) get_post_meta( $candidate, 'state', true );
			if ( '' === $state || '' === $has || 0 === strcasecmp( $has, $state ) ) {
				$found = (int) $candidate;
				break;
			}
		}
		if ( ! $found ) {
			$found = (int) wp_insert_post(
				[
					'post_type'   => KITWP_LOC_SUBURB,
					'post_status' => 'publish',
					'post_title'  => $name,
				]
			);
		}
		if ( $found ) {
			foreach ( [
				'state'    => $state,
				'postcode' => $postcode,
			] as $field => $value ) {
				if ( '' !== $value && '' === (string) get_post_meta( $found, $field, true ) ) {
					kitwp_loc_set_meta( $found, $field, $value, 'field_kitk_sub_' . $field );
				}
			}
			$ids[] = $found;
		}
	}
	return array_values( array_unique( $ids ) );
}

/**
 * Every published suburb id.
 *
 * @return array<int, int>
 */
function kitwp_loc_all_suburbs() {
	return array_map(
		'intval',
		get_posts(
			[
				'post_type'        => KITWP_LOC_SUBURB,
				'post_status'      => 'publish',
				'numberposts'      => -1,
				'fields'           => 'ids',
				'no_found_rows'    => true,
				'suppress_filters' => true,
			]
		)
	);
}

// ------------------------------------------------------------------ addresses

/**
 * The fixed part of an address pattern for the root-level rule ("dental-{location}" gives "dental-[^/]+"), or ''
 * when the pattern is only the suburb (then the page lives under the base: /locations/sydney/).
 *
 * @param string $pattern Address pattern.
 * @return string
 */
function kitwp_loc_pattern_regex( $pattern ) {
	$parts = preg_split( '/\{\w+\}/', strtolower( trim( $pattern, '/ ' ) ) );
	$fixed = preg_replace( '/[^a-z0-9-]/', '', implode( '', (array) $parts ) );
	if ( '' === $fixed || count( (array) $parts ) < 2 ) {
		return '';
	}
	$quoted = array_map(
		static function ( $part ) {
			return preg_quote( (string) preg_replace( '/[^a-z0-9-]/', '', str_replace( ' ', '-', $part ) ), '#' );
		},
		(array) $parts
	);
	return implode( '[^/]+', $quoted );
}

/**
 * Every address pattern a page type has had: today's first, then the earlier ones (kept when the Web address box
 * changes, so pages made with an earlier pattern keep their address and their rule).
 *
 * @param int $default_id Default text post ID.
 * @return array<int, string>
 */
function kitwp_loc_address_patterns( $default_id ) {
	$old = array_filter( array_map( 'strval', (array) get_post_meta( $default_id, '_kitk_loc_old_addresses', true ) ) );
	return array_values( array_unique( array_merge( [ kitwp_loc_pattern( $default_id, 'address' ) ], $old ) ) );
}

/**
 * Root-level address rules for the page types whose pattern has fixed words (no base set): /dental-sydney/.
 *
 * @param mixed $rules Rewrite rules.
 * @return array<string, string>
 */
function kitwp_loc_rewrite_rules( $rules ) {
	if ( '' !== KITWP_LOCATION_BASE ) {
		return (array) $rules;
	}
	$ours = [];
	foreach ( array_keys( kitwp_loc_defaults( true ) ) as $id ) {
		foreach ( kitwp_loc_address_patterns( $id ) as $pattern ) {
			$regex = kitwp_loc_pattern_regex( $pattern );
			if ( '' !== $regex ) {
				$ours[ '^(' . $regex . ')/?$' ] = 'index.php?' . KITWP_LOC_PAGE . '=$matches[1]';
			}
		}
	}
	return $ours + (array) $rules;
}
add_filter( 'rewrite_rules_array', 'kitwp_loc_rewrite_rules' );

/**
 * A page links to its root-level address only when its name matches one of its type's root rules (today's pattern
 * or an earlier one); else the base address (/locations/bondi-beach/), so a pattern changed to or from a bare
 * {location} never leaves a page without a working address.
 *
 * @param string  $link Permalink.
 * @param WP_Post $post Post.
 * @return string
 */
function kitwp_loc_link( $link, $post ) {
	if ( KITWP_LOC_PAGE !== $post->post_type || '' !== KITWP_LOCATION_BASE || '' === $post->post_name || ! get_option( 'permalink_structure' ) ) {
		return $link;
	}
	$default = kitwp_loc_default_id( (int) $post->ID );
	foreach ( $default ? kitwp_loc_address_patterns( $default ) : [] as $pattern ) {
		$regex = kitwp_loc_pattern_regex( $pattern );
		if ( '' !== $regex && preg_match( '#^(?:' . $regex . ')$#', $post->post_name ) ) {
			return home_url( user_trailingslashit( $post->post_name ) );
		}
	}
	return $link;
}
add_filter( 'post_type_link', 'kitwp_loc_link', 10, 2 );

/**
 * A normal page or blog post whose address matches a root-level rule wins (dental-implants stays the Page,
 * /choosing-an-orthodontist/ stays the post): one lookup, only for an address our rule matched.
 *
 * @param mixed $vars Query vars.
 * @return array<string, mixed>
 */
function kitwp_loc_request( $vars ) {
	$vars = (array) $vars;
	if ( empty( $vars[ KITWP_LOC_PAGE ] ) || ! isset( $GLOBALS['wp'] ) || ! str_starts_with( (string) $GLOBALS['wp']->matched_rule, '^(' ) ) {
		return $vars;
	}
	$name  = (string) $vars[ KITWP_LOC_PAGE ];
	$found = get_page_by_path( $name, OBJECT, [ 'page', 'post' ] );
	if ( $found ) {
		return 'page' === $found->post_type ? [ 'pagename' => $name ] : [ 'name' => $name ];
	}
	return $vars;
}
add_filter( 'request', 'kitwp_loc_request' );
