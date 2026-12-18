<?php
/**
 * Yoast SEO output matched to the static site's head: Open Graph type "website" and the static locale, robots
 * "index, follow" (or noindex) without Yoast's max-* directives, and the static robots.txt. Titles, descriptions,
 * social images, noindex and page types are per page in Yoast's fields (seeded by Tools > Seeder > SEO). Note:
 * WordPress core still adds max-image-preview:large through wp_robots; remove that core filter only if the static
 * head must match byte for byte.
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

add_filter(
	'wpseo_opengraph_type',
	static function () {
		return 'website';
	}
);

add_filter(
	'wpseo_og_locale',
	static function () {
		return KITWP_OG_LOCALE;
	}
);

/**
 * Robots meta as the static site: index or noindex, follow or nofollow, nothing else.
 *
 * @param array<string, string> $robots Yoast's robots values.
 * @return array<string, string>
 */
function kitwp_seo_robots( $robots ) {
	return array_intersect_key( (array) $robots, array_flip( [ 'index', 'follow' ] ) );
}
add_filter( 'wpseo_robots_array', 'kitwp_seo_robots' );

/**
 * The robots.txt as the static site (KITWP_ROBOTS_TXT), pointing to Yoast's sitemap. While "Discourage search
 * engines" is on (local, staging), WordPress's own blocking file is kept.
 *
 * @param string $output    robots.txt so far.
 * @param bool   $is_public Whether the site is public.
 * @return string
 */
function kitwp_seo_robots_txt( $output, $is_public ) {
	if ( ! $is_public ) {
		// Discourage search engines on (local, staging, before launch): block everything, whatever WordPress prints.
		unset( $output );
		return "User-agent: *\nDisallow: /\n";
	}
	return str_replace( '{site}', untrailingslashit( home_url() ), KITWP_ROBOTS_TXT );
}
add_filter( 'robots_txt', 'kitwp_seo_robots_txt', 999999, 2 );

/**
 * The thank-you page never goes into Yoast's sitemap (it is noindex and only reached after a form).
 *
 * @param int[] $ids Post IDs left out.
 * @return int[]
 */
function kitwp_seo_sitemap_exclude( $ids ) {
	$page = get_page_by_path( trim( KITWP_THANK_YOU, '/' ) );
	if ( $page ) {
		$ids[] = (int) $page->ID;
	}
	return $ids;
}
add_filter( 'wpseo_exclude_from_sitemap_by_post_ids', 'kitwp_seo_sitemap_exclude' );
