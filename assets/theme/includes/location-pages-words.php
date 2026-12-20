<?php
/**
 * Location pages: the page's data ({location} and the other tokens, the [alias]) and the typo check.
 * Loaded after location-pages.php (functions.php); does nothing unless the feature is on (site.json "location_pages").
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

if ( ! KITWP_LOCATION_PAGES ) {
	return;
}

// ------------------------------------------------------------------ the page's data

/**
 * The location page in view on the front end (or the one set with kitwp_loc_context()), else 0.
 *
 * @param int|null $set Set the page (WP-CLI, a listing); 0 clears it.
 * @return int
 */
function kitwp_loc_context( $set = null ) {
	static $forced = 0;
	if ( null !== $set ) {
		$forced = (int) $set;
	}
	if ( $forced ) {
		return $forced;
	}
	if ( did_action( 'wp' ) && is_singular( KITWP_LOC_PAGE ) ) {
		return (int) get_queried_object_id();
	}
	return 0;
}

/**
 * The page's Default text id (its page type); a page without one on a one-type site uses that one.
 *
 * @param int $post_id Location page.
 * @return int
 */
function kitwp_loc_default_id( $post_id ) {
	$id       = (int) get_post_meta( $post_id, '_kitk_loc_type', true );
	$defaults = kitwp_loc_defaults();
	if ( $id && isset( $defaults[ $id ] ) ) {
		return $id;
	}
	return 1 === count( $defaults ) ? (int) array_key_first( $defaults ) : 0;
}

/**
 * The location values of a page, name => value: location, suburb, state, postcode, service. One read per page.
 *
 * @param int $post_id Location page.
 * @return array<string, string>
 */
function kitwp_loc_values( $post_id ) {
	static $cache = [];
	$post_id = (int) $post_id;
	if ( ! isset( $cache[ $post_id ] ) ) {
		$suburb             = (int) get_post_meta( $post_id, '_kitk_loc_suburb', true );
		$default            = kitwp_loc_default_id( $post_id );
		$name               = $suburb ? (string) get_post_field( 'post_title', $suburb, 'raw' ) : '';
		$cache[ $post_id ] = [
			'location' => $name,
			'suburb'   => $name,
			'state'    => $suburb ? (string) get_post_meta( $suburb, 'state', true ) : '',
			'postcode' => $suburb ? (string) get_post_meta( $suburb, 'postcode', true ) : '',
			'service'  => $default ? (string) get_post_field( 'post_title', $default, 'raw' ) : '',
		];
	}
	return $cache[ $post_id ];
}

/**
 * The page's local proof from its suburb (each optional): address (text), photo (attachment ID), review (text).
 * The template prints them, so a page has something of its own (build.md > Location pages, doorway pages).
 *
 * @param int $post_id Location page ID (0: the page in view).
 * @return array{address: string, photo: int, review: string}
 */
function kitwp_loc_local( $post_id = 0 ) {
	$post_id = $post_id ? (int) $post_id : kitwp_loc_context();
	$suburb  = $post_id ? (int) get_post_meta( $post_id, '_kitk_loc_suburb', true ) : 0;
	return [
		'address' => $suburb ? (string) get_post_meta( $suburb, 'address', true ) : '',
		'photo'   => $suburb ? (int) get_post_meta( $suburb, 'photo', true ) : 0,
		'review'  => $suburb ? (string) get_post_meta( $suburb, 'review', true ) : '',
	];
}

/**
 * The location tokens join the kit's one token list on a location page.
 *
 * @param mixed $tokens Name => value.
 * @return array<string, string>
 */
function kitwp_loc_tokens( $tokens ) {
	$tokens = (array) $tokens;
	$id     = kitwp_loc_context();
	return $id ? array_merge( $tokens, kitwp_loc_values( $id ) ) : $tokens;
}
add_filter( 'kitwp_tokens', 'kitwp_loc_tokens' );

/**
 * [location] and the other location names in square brackets work as well as {location}.
 *
 * @param mixed $names Names with a [name] alias.
 * @return array<int, string>
 */
function kitwp_loc_aliases( $names ) {
	return array_merge( (array) $names, kitwp_loc_names() );
}
add_filter( 'kitwp_token_aliases', 'kitwp_loc_aliases' );

// ------------------------------------------------------------------ typo check

/**
 * After a location page or Default text is saved: a {word} that is not a known value (a typo such as {locaton})
 * becomes a notice on the next screen, with the closest known word.
 *
 * @param mixed $post_id Saved post.
 * @return void
 */
function kitwp_loc_typo_check( $post_id ) {
	if ( ! is_numeric( $post_id ) || ! in_array( get_post_type( (int) $post_id ), [ KITWP_LOC_PAGE, KITWP_LOC_DEFAULT ], true ) ) {
		return;
	}
	$bad = kitwp_loc_unknown_words( (int) $post_id );
	if ( $bad ) {
		set_transient( 'kitwp_loc_typo_' . get_current_user_id(), $bad, 120 );
	}
}
add_action( 'acf/save_post', 'kitwp_loc_typo_check', 30 );

/**
 * The unknown {words} (and near-miss [words]) in a post's text and fields: typed => closest known word ('' when none).
 *
 * @param int $post_id Post.
 * @return array<string, string>
 */
function kitwp_loc_unknown_words( $post_id ) {
	$known = array_unique( array_merge( array_keys( kitwp_token_map() ), kitwp_loc_names() ) );
	$texts = [ (string) get_post_field( 'post_content', $post_id, 'raw' ), (string) get_post_field( 'post_title', $post_id, 'raw' ) ];
	foreach ( (array) get_post_meta( $post_id ) as $meta_key => $rows ) {
		if ( '_' !== substr( (string) $meta_key, 0, 1 ) ) {
			foreach ( (array) $rows as $row ) {
				if ( is_string( $row ) && ! is_serialized( $row ) ) {
					$texts[] = $row;
				}
			}
		}
	}
	$bad = [];
	foreach ( $texts as $text ) {
		preg_match_all( '/\{([A-Za-z][A-Za-z0-9_ -]{0,30})\}/', $text, $curly );
		preg_match_all( '/\[([A-Za-z][A-Za-z0-9_]{2,30})\]/', $text, $square );
		foreach ( $curly[1] as $word ) {
			if ( ! in_array( $word, $known, true ) ) {
				$bad[ '{' . $word . '}' ] = kitwp_loc_closest( $word, $known );
			}
		}
		foreach ( $square[1] as $word ) {
			$near = kitwp_loc_closest( $word, kitwp_loc_names() );
			if ( '' !== $near && $near !== $word && ! shortcode_exists( $word ) ) {
				$bad[ '[' . $word . ']' ] = $near;
			}
		}
	}
	return $bad;
}

/**
 * The known word closest to a typo (two letters off at most), else ''.
 *
 * @param string             $word  Typed word.
 * @param array<int, string> $known Known words.
 * @return string
 */
function kitwp_loc_closest( $word, $known ) {
	$best = '';
	$min  = 3;
	foreach ( $known as $name ) {
		$distance = levenshtein( strtolower( $word ), (string) $name );
		if ( $distance < $min ) {
			$min  = $distance;
			$best = (string) $name;
		}
	}
	return $best;
}

/**
 * The typo notice, in plain words.
 *
 * @return void
 */
function kitwp_loc_typo_notice() {
	$key = 'kitwp_loc_typo_' . get_current_user_id();
	$bad = get_transient( $key );
	if ( ! $bad || ! is_array( $bad ) ) {
		return;
	}
	delete_transient( $key );
	foreach ( $bad as $typed => $near ) {
		$open  = '[' === $typed[0] ? '[' : '{';
		$close = '[' === $typed[0] ? ']' : '}';
		$line  = sprintf(
			/* translators: %s: the word as typed, for example {locaton}. */
			__( 'Check %s: it is not a word the site knows, so visitors will see it exactly as typed.', 'kitwp' ),
			$typed
		);
		if ( '' !== $near ) {
			/* translators: %s: the closest known word, for example {location}. */
			$line .= ' ' . sprintf( __( 'Did you mean %s?', 'kitwp' ), $open . $near . $close );
		}
		echo '<div class="notice notice-warning"><p>' . esc_html( $line ) . '</p></div>';
	}
}
add_action( 'admin_notices', 'kitwp_loc_typo_notice' );
