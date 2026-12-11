<?php
/**
 * Global values on the site: every {name} token of kitwp_token_map() is replaced on the front end in post content,
 * widgets, ACF text, textarea and WYSIWYG values (each value escaped) and in the Yoast title and description tags
 * (plain text, Yoast escapes them). Admin screens and the editor's REST requests keep the token as typed, so an
 * edit never saves the value in place of the token. Also: the Theme Settings > Global values names are cleaned on
 * save, and the "Site help" page under Theme Settings lists the live tokens with short how-tos.
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

/**
 * Whether tokens are replaced in this request: the front end (and its AJAX), not wp-admin, not REST "edit" context.
 *
 * @return bool
 */
function kitwp_tokens_front() {
	if ( is_admin() && ! wp_doing_ajax() ) {
		return false;
	}
	if ( defined( 'REST_REQUEST' ) && REST_REQUEST ) {
		// phpcs:ignore WordPress.Security.NonceVerification.Recommended -- read-only: which context the request asks for.
		$context = isset( $_GET['context'] ) ? sanitize_key( wp_unslash( $_GET['context'] ) ) : 'view';
		return 'edit' !== $context;
	}
	return true;
}

/**
 * Tokens in HTML on the front end: post content and widgets.
 *
 * @param string $html HTML.
 * @return string
 */
function kitwp_tokens_front_html( $html ) {
	return kitwp_tokens_front() ? kitwp_tokens_html( $html ) : $html;
}
add_filter( 'the_content', 'kitwp_tokens_front_html', 20 );
add_filter( 'widget_text', 'kitwp_tokens_front_html', 20 );
add_filter( 'widget_text_content', 'kitwp_tokens_front_html', 20 );
add_filter( 'widget_block_content', 'kitwp_tokens_front_html', 20 );

/**
 * Tokens in the Yoast SEO title and description tags (Open Graph and X too): plain text.
 *
 * @param mixed $text Text from Yoast.
 * @return mixed
 */
function kitwp_tokens_front_plain( $text ) {
	return ( is_string( $text ) && kitwp_tokens_front() ) ? kitwp_tokens( $text ) : $text;
}
foreach ( [ 'wpseo_title', 'wpseo_metadesc', 'wpseo_opengraph_title', 'wpseo_opengraph_desc', 'wpseo_twitter_title', 'wpseo_twitter_description' ] as $kitwp_hook ) {
	add_filter( $kitwp_hook, 'kitwp_tokens_front_plain', 20 );
}
unset( $kitwp_hook );

/**
 * Tokens in structured data on the front end: the kit's own JSON-LD (kitwp_schema_org, kitwp_schema_blocks) and
 * Yoast's graph where a site turns it back on. Plain text: the JSON encoder escapes it.
 *
 * @param mixed $data A schema block, or any value inside one.
 * @return mixed
 */
function kitwp_tokens_deep( $data ) {
	if ( is_string( $data ) ) {
		return kitwp_tokens( $data );
	}
	if ( is_array( $data ) ) {
		foreach ( $data as $key => $value ) {
			$data[ $key ] = kitwp_tokens_deep( $value );
		}
	}
	return $data;
}

/**
 * Hook wrapper for kitwp_tokens_deep(): front end only.
 *
 * @param mixed $data Schema data.
 * @return mixed
 */
function kitwp_tokens_schema( $data ) {
	return kitwp_tokens_front() ? kitwp_tokens_deep( $data ) : $data;
}
foreach ( [ 'kitwp_schema_org', 'kitwp_schema_blocks', 'wpseo_schema_graph' ] as $kitwp_hook ) {
	add_filter( $kitwp_hook, 'kitwp_tokens_schema', 20 );
}
unset( $kitwp_hook );

/**
 * Tokens in ACF text, textarea and WYSIWYG values on the front end, each value escaped.
 *
 * @param mixed $value Formatted value.
 * @return mixed
 */
function kitwp_tokens_acf( $value ) {
	return ( is_string( $value ) && kitwp_tokens_front() ) ? kitwp_tokens_html( $value ) : $value;
}
foreach ( [ 'text', 'textarea', 'wysiwyg' ] as $kitwp_type ) {
	add_filter( 'acf/format_value/type=' . $kitwp_type, 'kitwp_tokens_acf', 20 );
}
unset( $kitwp_type );

/**
 * Theme Settings > Global values: the name is saved as lowercase letters, numbers and _ ("Day Pass!" saves as
 * day_pass), so it always matches the {name} typed in text.
 *
 * @param mixed $value Name as typed.
 * @return string
 */
function kitwp_global_value_name_save( $value ) {
	return kitwp_token_name( (string) $value );
}
add_filter( 'acf/update_value/key=field_kitk_ts_global_values_name', 'kitwp_global_value_name_save' );

/**
 * The built-in tokens under the Global values rows, live from kitwp_token_builtins() (no second list in the JSON).
 *
 * @param array<string, mixed> $field The message field.
 * @return array<string, mixed>
 */
function kitwp_global_values_builtin_note( $field ) {
	$items = [];
	foreach ( array_keys( kitwp_token_builtins() ) as $name ) {
		$items[] = '<code>' . esc_html( kitwp_token_tag( $name ) ) . '</code>';
	}
	$field['message'] = esc_html__( 'Ready-made, from the other tabs:', 'kitwp' ) . ' ' . implode( ' ', $items ) . '. '
		. esc_html__( 'Each value and how to use them: Theme Settings > Site help.', 'kitwp' );
	return $field;
}
add_filter( 'acf/prepare_field/key=field_kitk_ts_global_values_builtin', 'kitwp_global_values_builtin_note' );

/**
 * The "Site help" page under Theme Settings (after ACF adds that menu at priority 99).
 *
 * @return void
 */
function kitwp_site_help_menu() {
	add_submenu_page( 'kitk-theme-settings', __( 'Site help', 'kitwp' ), __( 'Site help', 'kitwp' ), 'edit_pages', 'kitk-site-help', 'kitwp_site_help_page' );
}
add_action( 'admin_menu', 'kitwp_site_help_menu', 100 );

/**
 * The Site help page: the live tokens and their values, and five how-tos.
 *
 * @return void
 */
function kitwp_site_help_page() {
	if ( ! current_user_can( 'edit_pages' ) ) {
		wp_die( esc_html__( 'Sorry, you are not allowed to open this page.', 'kitwp' ) );
	}
	$builtin  = kitwp_token_builtins();
	$custom   = kitwp_token_custom();
	$settings = admin_url( 'admin.php?page=kitk-theme-settings' );
	echo '<div class="wrap"><h1>' . esc_html__( 'Site help', 'kitwp' ) . '</h1>';
	echo '<h2>' . esc_html__( 'Global values', 'kitwp' ) . '</h2>';
	echo '<p>' . esc_html__( 'Type the code in any text, page, post or SEO title: the website shows the value. Change the value once and every page shows the new one.', 'kitwp' ) . '</p>';
	echo '<table class="widefat striped" style="max-width:60em"><thead><tr><th>' . esc_html__( 'Type this', 'kitwp' ) . '</th><th>'
		. esc_html__( 'The website shows', 'kitwp' ) . '</th><th>' . esc_html__( 'Change it in', 'kitwp' ) . '</th></tr></thead><tbody>';
	foreach ( kitwp_token_map() as $name => $value ) {
		if ( isset( $builtin[ $name ] ) ) {
			$where = 'year' === $name ? __( 'Automatic (this year)', 'kitwp' ) : __( 'Theme Settings > Business', 'kitwp' );
		} elseif ( isset( $custom[ $name ] ) ) {
			$where = __( 'Theme Settings > Global values', 'kitwp' );
		} else {
			$where = __( 'The theme (ask your developer)', 'kitwp' );
		}
		printf(
			'<tr><td><code>%1$s</code></td><td>%2$s</td><td>%3$s</td></tr>',
			esc_html( kitwp_token_tag( (string) $name ) ),
			'' === (string) $value ? '<em>' . esc_html__( '(empty)', 'kitwp' ) . '</em>' : esc_html( (string) $value ),
			esc_html( $where )
		);
	}
	echo '</tbody></table>';
	$how = [
		/* translators: %s: Theme Settings link. */
		sprintf( __( 'Change the phone or email: %s, Business tab, then Save settings.', 'kitwp' ), '<a href="' . esc_url( $settings ) . '">' . esc_html__( 'Theme Settings', 'kitwp' ) . '</a>' ),
		esc_html__( 'Add a global value: Theme Settings > Global values > Add value. Give it a name (lowercase letters, numbers and _) and a value.', 'kitwp' ),
		esc_html__( 'Use it: type the name in braces, for example {phone}, in a page, a post, a text box or the SEO title and description.', 'kitwp' ),
		esc_html__( 'A code the website does not know (a typo such as {phnoe}) shows on the page exactly as typed: check the spelling against the table above.', 'kitwp' ),
		esc_html__( 'The full editing guide is the website guide your developer sent at handover; ask them for a copy.', 'kitwp' ),
	];
	echo '<h2>' . esc_html__( 'How to', 'kitwp' ) . '</h2><ul style="list-style:disc;padding-left:2em">';
	foreach ( $how as $line ) {
		echo '<li>' . wp_kses( $line, [ 'a' => [ 'href' => true ] ] ) . '</li>';
	}
	echo '</ul></div>';
}
