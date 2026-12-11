<?php
/**
 * Global values: the one list of every {name} token and its value (kitwp_token_map()). Built in: the Theme
 * Settings details below; custom: Theme Settings > Global values. kitwp_tokens() (helpers.php) and the front-end
 * filters (global-values.php) read this map only, so a token name changes here and nowhere else.
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

/**
 * A token as typed in text: the name in braces. The token syntax lives here only.
 *
 * @param string $name Token name.
 * @return string
 */
function kitwp_token_tag( $name ) {
	return '{' . $name . '}';
}

/**
 * A custom token name as saved: lowercase letters, numbers and _ only (spaces and dashes become _).
 *
 * @param string $name Name as typed.
 * @return string
 */
function kitwp_token_name( $name ) {
	$name = (string) preg_replace( '/[\s-]+/', '_', strtolower( trim( (string) $name ) ) );
	return (string) preg_replace( '/[^a-z0-9_]/', '', $name );
}

/**
 * The built-in tokens, name => value (Theme Settings > Business). Rename a token here only.
 *
 * @return array<string, string>
 */
function kitwp_token_builtins() {
	return [
		'phone'          => kitwp_phone(),
		'tel'            => kitwp_tel(),
		'email'          => (string) kitwp_opt( 'email' ),
		'year'           => wp_date( 'Y' ),
		'legal_name'     => (string) kitwp_opt( 'legal_name' ),
		'company_number' => (string) kitwp_opt( 'company_number' ),
		'registration'   => (string) kitwp_opt( 'registration' ),
	];
}

/**
 * The custom tokens from Theme Settings > Global values, name => value (rows without a name are skipped).
 *
 * @return array<string, string>
 */
function kitwp_token_custom() {
	$out = [];
	foreach ( kitwp_rows( kitwp_setting( 'global_values' ) ) as $row ) {
		$name = kitwp_token_name( $row['name'] ?? '' );
		if ( '' !== $name && ! isset( $out[ $name ] ) ) {
			$out[ $name ] = (string) ( $row['value'] ?? '' );
		}
	}
	return $out;
}

/**
 * Every token, name (without braces) => value: built-ins, then the custom rows (a built-in wins over a row with
 * the same name), then the "kitwp_tokens" filter (name => value, as before; it is applied on every call). The
 * settings part is read once per request; pass true after changing a setting in the same request.
 *
 * @param bool $fresh Read the settings again.
 * @return array<string, string>
 */
function kitwp_token_map( $fresh = false ) {
	static $base = null, $busy = false;
	if ( $busy ) {
		return []; // Reading the settings formats ACF values, which may ask for the map again.
	}
	if ( null === $base || $fresh ) {
		$busy = true;
		$base = kitwp_token_builtins() + kitwp_token_custom();
		$busy = false;
	}
	$map = $base;
	foreach ( (array) apply_filters( 'kitwp_tokens', [] ) as $key => $value ) {
		$map[ (string) $key ] = (string) $value;
	}
	return $map;
}

/**
 * Replace the tokens of $values in $text. Unknown tokens stay as typed.
 *
 * @param string                $text   Text.
 * @param array<string, string> $values Name => value.
 * @return string
 */
function kitwp_token_replace( $text, $values ) {
	$pairs = [];
	foreach ( $values as $name => $value ) {
		$pairs[ kitwp_token_tag( (string) $name ) ] = (string) $value;
	}
	return $pairs ? strtr( (string) $text, $pairs ) : (string) $text;
}

/**
 * Tokens in HTML (post content, widgets, WYSIWYG fields): each value escaped with esc_html().
 *
 * @param string $html HTML.
 * @return string
 */
function kitwp_tokens_html( $html ) {
	if ( ! is_string( $html ) || ! str_contains( $html, '{' ) ) {
		return $html;
	}
	return kitwp_token_replace( $html, array_map( 'esc_html', kitwp_token_map() ) );
}
