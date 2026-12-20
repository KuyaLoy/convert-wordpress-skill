<?php
/**
 * {{SITE_NAME}} theme functions.
 *
 * Barebones' own files first (new-site.py moved its sample block, shortcodes, acf.php and functions.php to
 * _setup/starter-removed/), then the kit's files in this order: config first, seed.php before its seed-*.php parts.
 * The seed and snapshot files do nothing outside WP_ENVIRONMENT_TYPE "local". A _tw theme keeps its own
 * functions.php: new-site.py appends the kit's lines there instead (the same list as below).
 * After every PHP save: php -l, PHPCS, and the duplicate function check below (it must print nothing).
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

// Duplicate function check (php -l cannot catch it; a duplicate took the reference build down twice):
// grep -h "^function" includes/*.php | sed 's/(.*//' | sort | uniq -d   (it must print nothing).

$kitwp_inc = get_template_directory() . '/includes/';

// Barebones' files.
foreach ( [ 'setup', 'admin', 'menus', 'loaders', 'custom' ] as $kitwp_file ) {
	if ( file_exists( $kitwp_inc . $kitwp_file . '.php' ) ) {
		require_once $kitwp_inc . $kitwp_file . '.php';
	}
}

// The kit.
$kitwp_kit = [
	'config',
	'cleanup',
	'head',
	'acf',
	'helpers',
	'helpers-maps',
	'helpers-tokens',
	'media',
	'media-svg',
	'forms',
	'forms-controls',
	'forms-spam',
	'forms-mail',
	'forms-autoreply',
	'forms-local-mail',
	'forms-portal',
	'forms-attribution',
	'forms-lead-source',
	'forms-lead-record',
	'forms-lead-email',
	'client-admin',
	'mega-menu',
	'location-pages',
	'location-pages-words',
	'location-pages-fields',
	'location-pages-make',
	'location-pages-admin',
	'location-pages-seo',
	'login',
	'global-values',
	'schema',
	'seo',
	'seed',
	'seed-media',
	'seed-settings',
	'seed-pages',
	'seed-menus',
	'seed-forms',
	'seed-seo',
	'snapshot',
];
foreach ( $kitwp_kit as $kitwp_file ) {
	require_once $kitwp_inc . $kitwp_file . '.php';
}
