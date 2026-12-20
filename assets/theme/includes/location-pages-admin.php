<?php
/**
 * Location pages: the admin screens (menu, Add suburbs, list columns) and the WP-CLI commands.
 * Loaded after location-pages.php (functions.php); does nothing unless the feature is on (site.json "location_pages").
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

if ( ! KITWP_LOCATION_PAGES ) {
	return;
}

/**
 * Location Pages > Add suburbs.
 *
 * @return void
 */
function kitwp_loc_menu() {
	add_submenu_page( 'edit.php?post_type=' . KITWP_LOC_PAGE, __( 'Add suburbs', 'kitwp' ), __( 'Add suburbs', 'kitwp' ), 'edit_pages', 'kitk-add-suburbs', 'kitwp_loc_add_page' );
}
add_action( 'admin_menu', 'kitwp_loc_menu' );

/**
 * A one-type site: Default text opens its one screen, not a list of one.
 *
 * @return void
 */
function kitwp_loc_default_list_redirect() {
	// phpcs:ignore WordPress.Security.NonceVerification.Recommended -- read-only: which list is opened.
	if ( KITWP_LOC_DEFAULT !== sanitize_key( wp_unslash( $_GET['post_type'] ?? '' ) ) || isset( $_GET['post_status'] ) ) {
		return;
	}
	$defaults = kitwp_loc_defaults();
	if ( 1 === count( $defaults ) ) {
		wp_safe_redirect( admin_url( 'post.php?post=' . (int) array_key_first( $defaults ) . '&action=edit' ) );
		exit;
	}
}
add_action( 'load-edit.php', 'kitwp_loc_default_list_redirect' );

/**
 * A one-type site never sees "Add a page type".
 *
 * @return void
 */
function kitwp_loc_hide_add_type() {
	if ( count( kitwp_loc_defaults() ) <= 1 ) {
		remove_submenu_page( 'edit.php?post_type=' . KITWP_LOC_PAGE, 'post-new.php?post_type=' . KITWP_LOC_DEFAULT );
	}
}
add_action( 'admin_menu', 'kitwp_loc_hide_add_type', 999 );

/**
 * The Add suburbs screen: paste suburbs (one per line), tick the page types (shown only when there are several),
 * and the pages are made in batches of 100, the screen moving on by itself.
 *
 * @return void
 */
function kitwp_loc_add_page() {
	if ( ! current_user_can( 'edit_pages' ) ) {
		return;
	}
	$defaults = kitwp_loc_defaults();
	$queue    = get_transient( 'kitwp_loc_queue_' . get_current_user_id() );
	echo '<div class="wrap"><h1>' . esc_html__( 'Add suburbs', 'kitwp' ) . '</h1>';
	if ( is_array( $queue ) && ! empty( $queue['suburbs'] ) ) {
		$left = count( $queue['suburbs'] ) * max( 1, count( $queue['types'] ? $queue['types'] : $defaults ) );
		echo '<p>' . esc_html( sprintf( /* translators: %d: pages still to make. */ __( 'Making the pages: about %d to go. Keep this screen open.', 'kitwp' ), $left ) ) . '</p>';
		echo '<form method="post" id="kitwp-loc-next">';
		wp_nonce_field( 'kitwp_loc_add' );
		echo '<input type="hidden" name="kitwp_loc_next" value="1"><noscript><button class="button button-primary">' . esc_html__( 'Next batch', 'kitwp' ) . '</button></noscript></form>';
		echo '<script>document.getElementById("kitwp-loc-next").submit();</script></div>';
		return;
	}
	// phpcs:ignore WordPress.Security.NonceVerification.Recommended -- read-only: the result line after the redirect.
	$done = isset( $_GET['made'] ) ? absint( $_GET['made'] ) : null;
	if ( null !== $done ) {
		echo '<div class="notice notice-success"><p>' . esc_html( sprintf( /* translators: %d: pages made. */ _n( 'Done: %d new page.', 'Done: %d new pages.', $done, 'kitwp' ), $done ) ) . ' <a href="' . esc_url( admin_url( 'edit.php?post_type=' . KITWP_LOC_PAGE ) ) . '">' . esc_html__( 'See all location pages', 'kitwp' ) . '</a></p></div>';
	}
	echo '<form method="post">';
	wp_nonce_field( 'kitwp_loc_add' );
	echo '<p><label for="kitwp-loc-lines"><strong>' . esc_html__( 'Suburbs, one per line', 'kitwp' ) . '</strong></label><br>';
	echo '<span class="description">' . esc_html__( 'Just the name, or the name, state and postcode with commas: Bondi Beach, NSW, 2026. A suburb already in the list is not added twice.', 'kitwp' ) . '</span></p>';
	echo '<textarea id="kitwp-loc-lines" name="kitwp_loc_lines" rows="12" class="large-text"></textarea>';
	if ( count( $defaults ) > 1 ) {
		echo '<p><strong>' . esc_html__( 'Make these pages for each suburb', 'kitwp' ) . '</strong><br><span class="description">' . esc_html__( 'Leave the box above empty to make the ticked pages for every suburb already in the list.', 'kitwp' ) . '</span></p>';
		foreach ( $defaults as $id => $default ) {
			echo '<label style="display:block"><input type="checkbox" name="kitwp_loc_types[]" value="' . (int) $id . '" checked> ' . esc_html( get_the_title( $default ) ) . '</label>';
		}
	}
	echo '<p><button class="button button-primary">' . esc_html__( 'Add suburbs and make their pages', 'kitwp' ) . '</button></p></form></div>';
}

/**
 * Handle the Add suburbs form: make the suburbs, queue every missing page, make 100 per request.
 *
 * @return void
 */
function kitwp_loc_add_submit() {
	// phpcs:ignore WordPress.Security.NonceVerification.Recommended -- the nonce is checked below.
	if ( 'kitk-add-suburbs' !== sanitize_key( wp_unslash( $_GET['page'] ?? '' ) ) || 'POST' !== ( $_SERVER['REQUEST_METHOD'] ?? '' ) ) {
		return;
	}
	check_admin_referer( 'kitwp_loc_add' );
	if ( ! current_user_can( 'edit_pages' ) ) {
		wp_die( esc_html__( 'You cannot add location pages.', 'kitwp' ) );
	}
	$key   = 'kitwp_loc_queue_' . get_current_user_id();
	$total = 'kitwp_loc_made_' . get_current_user_id();
	if ( empty( $_POST['kitwp_loc_next'] ) ) {
		$lines   = preg_split( '/\r\n|\r|\n/', (string) wp_unslash( $_POST['kitwp_loc_lines'] ?? '' ) ); // phpcs:ignore WordPress.Security.ValidationSanitization.InputNotSanitized -- each line is sanitized in kitwp_loc_add_suburbs().
		$suburbs = kitwp_loc_add_suburbs( array_filter( array_map( 'trim', (array) $lines ) ) );
		$types   = array_intersect( array_map( 'absint', (array) wp_unslash( $_POST['kitwp_loc_types'] ?? [] ) ), array_keys( kitwp_loc_defaults() ) );
		if ( ! $suburbs && $types ) {
			$suburbs = kitwp_loc_all_suburbs();
		}
		set_transient(
			$key,
			[
				'suburbs' => array_values( $suburbs ),
				'types'   => array_values( $types ),
			],
			HOUR_IN_SECONDS
		);
		set_transient( $total, 0, HOUR_IN_SECONDS );
	}
	$job = get_transient( $key );
	if ( ! is_array( $job ) ) {
		wp_safe_redirect( admin_url( 'edit.php?post_type=' . KITWP_LOC_PAGE . '&page=kitk-add-suburbs' ) );
		exit;
	}
	$per   = max( 1, count( $job['types'] ? $job['types'] : kitwp_loc_defaults() ) );
	$batch = array_splice( $job['suburbs'], 0, max( 1, (int) floor( 100 / $per ) ) );
	$made  = (int) get_transient( $total ) + kitwp_loc_generate( $batch, $job['types'] )['made'];
	if ( $job['suburbs'] ) {
		set_transient( $key, $job, HOUR_IN_SECONDS );
		set_transient( $total, $made, HOUR_IN_SECONDS );
		wp_safe_redirect( admin_url( 'edit.php?post_type=' . KITWP_LOC_PAGE . '&page=kitk-add-suburbs' ) );
		exit;
	}
	delete_transient( $key );
	delete_transient( $total );
	wp_safe_redirect( admin_url( 'edit.php?post_type=' . KITWP_LOC_PAGE . '&page=kitk-add-suburbs&made=' . $made ) );
	exit;
}
add_action( 'admin_init', 'kitwp_loc_add_submit' );

// ------------------------------------------------------------------ the list screens

/**
 * List columns: the web address and the suburb.
 *
 * @param mixed $columns Columns.
 * @return array<string, string>
 */
function kitwp_loc_columns( $columns ) {
	$columns = (array) $columns;
	$date    = $columns['date'] ?? null;
	unset( $columns['date'] );
	$columns['kitwp_loc_url'] = __( 'Web address', 'kitwp' );
	if ( count( kitwp_loc_defaults() ) > 1 ) {
		$columns['kitwp_loc_type'] = __( 'Page type', 'kitwp' );
	}
	if ( null !== $date ) {
		$columns['date'] = $date;
	}
	return $columns;
}
add_filter( 'manage_' . KITWP_LOC_PAGE . '_posts_columns', 'kitwp_loc_columns' );

/**
 * List column values.
 *
 * @param string $column  Column.
 * @param int    $post_id Post.
 * @return void
 */
function kitwp_loc_column( $column, $post_id ) {
	if ( 'kitwp_loc_url' === $column ) {
		$path = (string) wp_parse_url( (string) get_permalink( $post_id ), PHP_URL_PATH );
		echo '<a href="' . esc_url( get_permalink( $post_id ) ) . '">' . esc_html( $path ) . '</a>';
	} elseif ( 'kitwp_loc_type' === $column ) {
		echo esc_html( kitwp_loc_values( $post_id )['service'] );
	}
}
add_action( 'manage_' . KITWP_LOC_PAGE . '_posts_custom_column', 'kitwp_loc_column', 10, 2 );

// ------------------------------------------------------------------ WP-CLI (for us)

/**
 * The suburbs of a CSV file (header: suburb,state,postcode[,nearby] with nearby as names split by ;).
 *
 * @param string $file CSV path.
 * @return array<int, array<string, string>>
 */
function kitwp_loc_csv( $file ) {
	$rows = [];
	$fh   = fopen( $file, 'r' ); // phpcs:ignore WordPress.WP.AlternativeFunctions -- WP-CLI reads a local file.
	if ( ! $fh ) {
		return $rows;
	}
	$head = array_map( 'strtolower', array_map( 'trim', (array) fgetcsv( $fh, 0, ',', '"', '\\' ) ) );
	while ( ( $line = fgetcsv( $fh, 0, ',', '"', '\\' ) ) !== false ) { // phpcs:ignore Generic.CodeAnalysis.AssignmentInCondition
		if ( count( $line ) === count( $head ) ) {
			$rows[] = array_combine( $head, array_map( 'trim', $line ) );
		}
	}
	fclose( $fh ); // phpcs:ignore WordPress.WP.AlternativeFunctions
	return $rows;
}

if ( defined( 'WP_CLI' ) && WP_CLI ) {
	/**
	 * Import or update suburbs from a CSV and make their pages: wp kitwp locations import <file> [--types=<ids>].
	 * Existing suburbs (same name and state) get their state, postcode and nearby suburbs updated.
	 */
	WP_CLI::add_command(
		'kitwp locations import',
		static function ( $args, $assoc ) {
			$start = microtime( true );
			$q0    = get_num_queries();
			kitwp_loc_seed_defaults();
			$rows = kitwp_loc_csv( (string) $args[0] );
			$ids  = [];
			foreach ( $rows as $row ) {
				$id = kitwp_loc_add_suburbs( [ implode( ',', [ $row['suburb'] ?? '', $row['state'] ?? '', $row['postcode'] ?? '' ] ) ] )[0] ?? 0;
				if ( $id ) {
					foreach ( [ 'state', 'postcode' ] as $field ) {
						if ( '' !== (string) ( $row[ $field ] ?? '' ) ) {
							kitwp_loc_set_meta( $id, $field, sanitize_text_field( $row[ $field ] ), 'field_kitk_sub_' . $field );
						}
					}
					$ids[ $id ] = (string) ( $row['nearby'] ?? '' );
				}
			}
			foreach ( $ids as $id => $nearby ) {
				if ( '' !== $nearby ) {
					$near = kitwp_loc_add_suburbs( array_map( 'trim', explode( ';', $nearby ) ) );
					kitwp_loc_set_meta( $id, 'nearby', array_map( 'strval', $near ), 'field_kitk_sub_nearby' );
				}
			}
			$types  = isset( $assoc['types'] ) ? array_map( 'absint', explode( ',', (string) $assoc['types'] ) ) : [];
			$report = kitwp_loc_generate( array_keys( $ids ), $types );
			WP_CLI::success( sprintf( '%d suburbs, %d pages made, %d already there; %.1f s, %d queries', count( $ids ), $report['made'], $report['skipped'], microtime( true ) - $start, get_num_queries() - $q0 ) );
		}
	);
	/**
	 * Make the missing pages for every suburb: wp kitwp locations generate [--types=<ids>].
	 */
	WP_CLI::add_command(
		'kitwp locations generate',
		static function ( $args, $assoc ) {
			unset( $args );
			$start = microtime( true );
			$q0    = get_num_queries();
			kitwp_loc_seed_defaults();
			$types  = isset( $assoc['types'] ) ? array_map( 'absint', explode( ',', (string) $assoc['types'] ) ) : [];
			$report = kitwp_loc_generate( kitwp_loc_all_suburbs(), $types );
			WP_CLI::success( sprintf( '%d pages made, %d already there; %.1f s, %d queries', $report['made'], $report['skipped'], microtime( true ) - $start, get_num_queries() - $q0 ) );
		}
	);
	/**
	 * Move the suburbs of a CSV (and their pages) to the bin, each page with its 301: wp kitwp locations delete <file>.
	 */
	WP_CLI::add_command(
		'kitwp locations delete',
		static function ( $args ) {
			$count = 0;
			foreach ( kitwp_loc_csv( (string) $args[0] ) as $row ) {
				foreach ( get_posts(
					[
						'post_type'        => KITWP_LOC_SUBURB,
						'post_status'      => 'publish',
						'title'            => (string) ( $row['suburb'] ?? '' ),
						'numberposts'      => 10,
						'fields'           => 'ids',
						'suppress_filters' => true,
					]
				) as $id ) {
					$state = (string) get_post_meta( $id, 'state', true );
					if ( '' === (string) ( $row['state'] ?? '' ) || 0 === strcasecmp( $state, (string) $row['state'] ) ) {
						wp_trash_post( $id );
						++$count;
					}
				}
			}
			WP_CLI::success( sprintf( '%d suburbs moved to the bin with their pages (each page redirects)', $count ) );
		}
	);
}
