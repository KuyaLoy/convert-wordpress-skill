<?php
/**
 * Lead forms: the auto-reply's value blocks (Theme Settings > Auto-reply), each one line of the auto-reply template
 * and empty when it has nothing to show, so "Exclude lines with blank mail-tags" drops it: [_kitk_rating] the rating
 * line and the reviews link, [_kitk_services] up to four service links, [_kitk_posts] the two newest posts at send
 * time (on by default; only when the site has posts). Tags: includes/forms-mail.php.
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

/**
 * A block of links under a bold heading, in the auto-reply's text style. Rows without a text or a web address are
 * left out.
 *
 * @param string     $head  Heading.
 * @param string[][] $links [ text, address ] pairs.
 * @param bool       $html  HTML email.
 * @return string '' when no link is left.
 */
function kitwp_autoreply_links( $head, $links, $html ) {
	$rows = [];
	foreach ( $links as [ $text, $url ] ) {
		$url = preg_match( '#^https?://#i', trim( (string) $url ) ) ? esc_url_raw( trim( (string) $url ), [ 'http', 'https' ] ) : '';
		if ( '' !== trim( (string) $text ) && '' !== $url ) {
			$rows[] = $html ? '<a href="' . esc_url( $url ) . '" style="color:' . esc_attr( (string) KITWP_BRAND_COLOUR ) . ';">' . esc_html( trim( (string) $text ) ) . '</a>' : trim( (string) $text ) . ': ' . $url;
		}
	}
	if ( ! $rows ) {
		return '';
	}
	if ( ! $html ) {
		return $head . "\n" . implode( "\n", $rows );
	}
	return '<p style="margin:0 0 15px;font-size:14px;line-height:1.5;"><strong>' . esc_html( $head ) . '</strong><br>' . implode( '<br>', $rows ) . '</p>';
}

/**
 * [_kitk_rating]: the rating as plain text ("Rated 4.9 on Google") and "Read our reviews" linked to the reviews
 * page; either may be empty. No widget, no script, no review count.
 *
 * @param bool $html HTML email.
 * @return string
 */
function kitwp_autoreply_rating( $html ) {
	$rating = trim( (string) kitwp_setting( 'review_rating' ) );
	$link   = trim( (string) kitwp_setting( 'review_link' ) );
	$link   = preg_match( '#^https?://#i', $link ) ? esc_url_raw( $link, [ 'http', 'https' ] ) : '';
	if ( '' === $rating && '' === $link ) {
		return '';
	}
	$sep = '' !== $rating && '' !== $link ? ' · ' : '';
	if ( ! $html ) {
		return $rating . $sep . ( '' !== $link ? 'Read our reviews: ' . $link : '' );
	}
	$a = '' !== $link ? '<a href="' . esc_url( $link ) . '" style="color:' . esc_attr( (string) KITWP_BRAND_COLOUR ) . ';">Read our reviews</a>' : '';
	return '<p style="margin:0 0 15px;font-size:14px;line-height:1.5;">' . esc_html( $rating ) . $sep . $a . '</p>';
}

/**
 * [_kitk_services]: Theme Settings "Services in the reply", the first four rows (label and link).
 *
 * @param bool $html HTML email.
 * @return string
 */
function kitwp_autoreply_services( $html ) {
	$rows  = kitwp_setting( 'autoreply_services' );
	$links = [];
	foreach ( array_slice( is_array( $rows ) ? $rows : [], 0, 4 ) as $row ) {
		$links[] = is_array( $row ) ? [ (string) ( $row['label'] ?? '' ), (string) ( $row['link'] ?? '' ) ] : [ '', '' ];
	}
	return kitwp_autoreply_links( 'Our services', $links, $html );
}

/**
 * [_kitk_posts]: the two newest published posts when the email is sent, unless Theme Settings "Show the newest
 * posts" is off.
 *
 * @param bool $html HTML email.
 * @return string
 */
function kitwp_autoreply_posts( $html ) {
	$on = kitwp_setting( 'autoreply_posts' );
	if ( null !== $on && ! $on ) {
		return '';
	}
	$links = [];
	$args  = [
		'numberposts' => 2,
		'post_type'   => 'post',
		'post_status' => 'publish',
	];
	foreach ( get_posts( $args ) as $post ) {
		$links[] = [ html_entity_decode( (string) get_the_title( $post ), ENT_QUOTES, 'UTF-8' ), (string) get_permalink( $post ) ];
	}
	return kitwp_autoreply_links( 'From our blog', $links, $html );
}
