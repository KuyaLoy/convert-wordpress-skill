<?php
/**
 * Location pages: Default text vs this page (an empty box shows the default, grey on the edit screen).
 * Loaded after location-pages.php (functions.php); does nothing unless the feature is on (site.json "location_pages").
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

if ( ! KITWP_LOCATION_PAGES ) {
	return;
}

// ------------------------------------------------------------------ default vs this page

/**
 * Whether a field is one of the location page's section fields that falls back to the Default text: a top-level
 * field or a field inside a group, never a field inside a repeater or flexible row (the whole list falls back).
 *
 * @param array<string, mixed> $field ACF field.
 * @return bool
 */
function kitwp_loc_fallback_field( $field ) {
	if ( ! is_array( $field ) || ! str_starts_with( (string) ( $field['key'] ?? '' ), 'field_kitk_lp_' ) ) {
		return false;
	}
	if ( in_array( (string) ( $field['type'] ?? '' ), [ 'group', 'tab', 'message', 'accordion', 'true_false' ], true ) ) {
		return false;
	}
	$parent = $field['parent'] ?? '';
	while ( $parent && function_exists( 'acf_get_field' ) ) {
		$up = acf_get_field( $parent );
		if ( ! $up ) {
			break;
		}
		if ( in_array( (string) $up['type'], [ 'repeater', 'flexible_content' ], true ) ) {
			return false;
		}
		$parent = $up['parent'] ?? '';
	}
	return true;
}

/**
 * Whether a raw saved value is empty for its field (a list with no rows, an empty text or picture).
 *
 * @param mixed                $raw   Raw meta value.
 * @param array<string, mixed> $field ACF field.
 * @return bool
 */
function kitwp_loc_empty( $raw, $field ) {
	if ( in_array( (string) $field['type'], [ 'repeater', 'gallery', 'relationship', 'checkbox' ], true ) ) {
		return is_array( $raw ) ? [] === array_filter( $raw ) : 0 === (int) $raw;
	}
	if ( 'flexible_content' === $field['type'] ) {
		return empty( $raw );
	}
	if ( is_array( $raw ) ) {
		return [] === array_filter( $raw );
	}
	return null === $raw || '' === trim( (string) $raw ) || ( 'image' === $field['type'] && 0 === (int) $raw );
}

/**
 * Front end: a location page's empty section field shows the Default text's value (the whole field: a list falls
 * back with all its rows). Edit screens get no value, so the field stays empty and shows the default in grey.
 *
 * @param mixed                $value   Null, or a value another filter set.
 * @param mixed                $post_id ACF post id.
 * @param array<string, mixed> $field   ACF field.
 * @return mixed
 */
function kitwp_loc_pre_load( $value, $post_id, $field ) {
	if ( null !== $value || ! is_numeric( $post_id ) || ! kitwp_loc_fallback_field( $field ) || ! kitwp_tokens_front() ) {
		return $value;
	}
	$post_id = (int) $post_id;
	if ( KITWP_LOC_PAGE !== get_post_type( $post_id ) ) {
		return $value;
	}
	if ( ! kitwp_loc_empty( get_post_meta( $post_id, (string) $field['name'], true ), $field ) ) {
		return $value; // This page's own value: ACF loads it as usual.
	}
	$default = kitwp_loc_default_id( $post_id );
	return $default ? acf_get_value( $default, $field ) : $value;
}
add_filter( 'acf/pre_load_value', 'kitwp_loc_pre_load', 10, 3 );

/**
 * The location page group's field names (a field inside a group: group_field) => field keys, read once.
 *
 * @return array<string, string>
 */
function kitwp_loc_field_keys() {
	static $map = null;
	if ( null === $map ) {
		$map  = [];
		$walk = static function ( $fields, $prefix ) use ( &$walk, &$map ) {
			foreach ( (array) $fields as $field ) {
				if ( '' === (string) ( $field['name'] ?? '' ) ) {
					continue;
				}
				$map[ $prefix . $field['name'] ] = (string) $field['key'];
				if ( 'group' === $field['type'] ) {
					$walk( $field['sub_fields'] ?? [], $prefix . $field['name'] . '_' );
				}
			}
		};
		$walk( function_exists( 'acf_get_fields' ) ? acf_get_fields( 'group_kitk_location_page' ) : [], '' );
	}
	return $map;
}

/**
 * A location page made by Add suburbs has no saved values yet, so ACF cannot tell which field get_field( 'heading' )
 * means (it keeps a hidden reference per saved value) and could pick another field of that name. On a location page
 * a field name of the location group always means that group's field.
 *
 * @param mixed  $reference  Field key ACF found, or empty.
 * @param string $field_name Field name.
 * @param mixed  $post_id    ACF post id.
 * @return mixed
 */
function kitwp_loc_reference( $reference, $field_name, $post_id ) {
	if ( $reference || ! is_numeric( $post_id ) || ! in_array( get_post_type( (int) $post_id ), [ KITWP_LOC_PAGE, KITWP_LOC_DEFAULT ], true ) ) {
		return $reference;
	}
	return kitwp_loc_field_keys()[ (string) $field_name ] ?? $reference;
}
add_filter( 'acf/load_reference', 'kitwp_loc_reference', 10, 3 );

/**
 * The stored name of a field as ACF saves it (a field inside a group: group_field).
 *
 * @param array<string, mixed> $field ACF field (as prepared for the screen).
 * @return string
 */
function kitwp_loc_meta_name( $field ) {
	$name   = (string) ( $field['_name'] ?? $field['name'] ?? '' );
	$parent = $field['parent'] ?? '';
	while ( $parent ) {
		$up = acf_get_field( $parent );
		if ( ! $up || 'group' !== $up['type'] ) {
			break;
		}
		$name   = $up['name'] . '_' . $name;
		$parent = $up['parent'] ?? '';
	}
	return $name;
}

/**
 * The edit screen of a location page: each empty section field shows the default in grey (the placeholder of a text
 * box, a grey line for an editor, a picture or a list), with this page's suburb already filled in. The hint at the
 * top says how it works; on a Default text screen it says what {location} does.
 *
 * @param mixed $field ACF field.
 * @return mixed
 */
function kitwp_loc_prepare_field( $field ) {
	if ( ! is_array( $field ) || ! is_admin() ) {
		return $field;
	}
	$post = get_post();
	if ( ! $post ) {
		return $field;
	}
	if ( 'field_kitk_lp_hint' === $field['key'] ) {
		$field['message'] = KITWP_LOC_DEFAULT === $post->post_type
			? __( 'This text shows on every location page. Write {location} where the suburb name should appear.', 'kitwp' )
			: __( 'Empty boxes show the default text in grey: that is what visitors see. Type in a box to change this page only; clear it to go back to the default.', 'kitwp' );
		return $field;
	}
	if ( KITWP_LOC_PAGE !== $post->post_type || ! kitwp_loc_fallback_field( $field ) ) {
		return $field;
	}
	$default = kitwp_loc_default_id( (int) $post->ID );
	if ( ! $default || ! kitwp_loc_empty( get_post_meta( (int) $post->ID, kitwp_loc_meta_name( $field ), true ), $field ) ) {
		return $field;
	}
	// Nothing saved on this page: the box stays empty (never the field's starting text, which a save would copy
	// onto the page and cut it off from the default).
	$field['value'] = in_array( $field['type'], [ 'repeater', 'flexible_content', 'gallery', 'relationship' ], true ) ? [] : '';
	$raw    = get_post_meta( $default, kitwp_loc_meta_name( $field ), true );
	$values = kitwp_loc_values( (int) $post->ID );
	$text   = static function ( $html ) use ( $values ) {
		return kitwp_token_replace( wp_strip_all_tags( (string) $html ), $values );
	};
	switch ( $field['type'] ) {
		case 'text':
		case 'textarea':
		case 'url':
		case 'email':
		case 'number':
			$field['placeholder'] = $text( $raw );
			return $field;
		case 'wysiwyg':
			$shown = wp_trim_words( $text( $raw ), 30 );
			break;
		case 'image':
			$shown = $raw ? __( 'the default picture', 'kitwp' ) : '';
			break;
		case 'link':
			$shown = is_array( $raw ) ? $text( $raw['title'] ?? '' ) : '';
			break;
		case 'repeater':
			$rows = (int) $raw;
			/* translators: %d: number of rows in the default text. */
			$shown = $rows ? sprintf( _n( '%d row from the default text', '%d rows from the default text', $rows, 'kitwp' ), $rows ) : '';
			break;
		default:
			$shown = __( 'the default', 'kitwp' );
	}
	if ( '' !== $shown ) {
		$field['instructions'] = trim( (string) $field['instructions'] . ' <span class="kitwp-loc-default">' . esc_html__( 'Showing the default:', 'kitwp' ) . ' ' . esc_html( $shown ) . '</span>' );
	}
	return $field;
}
add_filter( 'acf/prepare_field', 'kitwp_loc_prepare_field', 20 );

/**
 * Grey for the default lines on the edit screens.
 *
 * @return void
 */
function kitwp_loc_admin_css() {
	$screen = get_current_screen();
	if ( $screen && in_array( $screen->post_type, [ KITWP_LOC_PAGE, KITWP_LOC_DEFAULT ], true ) ) {
		echo '<style>.kitwp-loc-default{display:block;color:#757575;font-style:italic}</style>';
	}
}
add_action( 'admin_head', 'kitwp_loc_admin_css' );
