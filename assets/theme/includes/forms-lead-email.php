<?php
/**
 * Lead forms: the lead email's attribution, in the company standard's format. [_kitk_intent] is the header line
 * ("HOT LEAD · Intent 45/100"); [_kitk_source] is "Where this lead came from" (Source, Campaign, Keyword, Ad, Landing
 * page, Referral URL, First visit) and "What they did" (visits, engaged time, pages, Path, Device, Clicked, Sent
 * from, Previous enquiry), each row only when it has a value, in the style of the email's details table. It reads
 * the clean attribution and the rules (includes/forms-attribution.php, forms-lead-source.php).
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

/**
 * The header line: the label of the highest config intent_labels threshold the score reaches, and the score.
 *
 * @param array<string, mixed> $posted Posted fields.
 * @return string "HOT LEAD · Intent 45/100".
 */
function kitwp_attribution_header( $posted ) {
	$score  = kitwp_attribution_intent( kitwp_attribution_clean( $posted ), kitwp_attribution_message( $posted ) );
	$labels = (array) kitwp_attribution_config()['intent_labels'];
	krsort( $labels );
	foreach ( $labels as $min => $name ) {
		if ( $score >= (int) $min ) {
			return $name . ' · Intent ' . $score . '/100';
		}
	}
	return 'Intent ' . $score . '/100';
}

/**
 * Engaged time in words: "45s", "6m 40s", "1h 5m".
 *
 * @param int $seconds Seconds.
 * @return string
 */
function kitwp_attribution_duration( $seconds ) {
	$seconds = max( 0, (int) $seconds );
	if ( $seconds >= 3600 ) {
		return intdiv( $seconds, 3600 ) . 'h ' . intdiv( $seconds % 3600, 60 ) . 'm';
	}
	return $seconds >= 60 ? intdiv( $seconds, 60 ) . 'm ' . ( $seconds % 60 ) . 's' : $seconds . 's';
}

/**
 * "Sent from": the page's name, the form's name and the site time, e.g. "Contact page (Enquiry form) · Tue 9 Dec,
 * 2:14 pm". The page's name comes from the browser (sent_page), else the address's last part.
 *
 * @param array<string, string> $a     Clean attribution.
 * @param string                $page  The page the form was sent from.
 * @param string                $title The form's title.
 * @param int                   $time  When.
 * @return string
 */
function kitwp_attribution_sent_from( $a, $page, $title, $time ) {
	$name = $a['sent_page'] ?? '';
	if ( '' === $name ) {
		$slug = basename( (string) wp_parse_url( $page, PHP_URL_PATH ) );
		$name = '' !== $slug ? ucfirst( str_replace( [ '-', '_' ], ' ', $slug ) ) : 'Home';
	}
	$form = trim( (string) $title );
	$form = '' !== $form && ! preg_match( '/\bform$/i', $form ) ? $form . ' form' : $form;
	return $name . ( preg_match( '/\bpage$/i', $name ) ? '' : ' page' ) . ( '' !== $form ? ' (' . $form . ')' : '' ) . ' · ' . wp_date( 'D j M, g:i a', $time );
}

/**
 * "26 Nov (12 days ago)": a time's date in the site time zone and how many calendar days before $now.
 *
 * @param int $t   Timestamp.
 * @param int $now Now.
 * @return string
 */
function kitwp_attribution_days_ago( $t, $now ) {
	$day  = static fn( $x ) => ( new DateTimeImmutable( '@' . $x ) )->setTimezone( wp_timezone() )->setTime( 0, 0 );
	$days = (int) $day( $t )->diff( $day( $now ) )->days;
	$ago  = 0 === $days ? 'today' : ( 1 === $days ? 'yesterday' : $days . ' days ago' );
	return wp_date( 'j M', $t ) . ' (' . $ago . ')';
}

/**
 * The landing page as the email shows it: a link only when it is on this site (a posted address can name any site,
 * and staff trust links in their own lead email), else the address as text. Escaped.
 *
 * @param string $url Address.
 * @return string HTML.
 */
function kitwp_attribution_link( $url ) {
	$text = htmlspecialchars( (string) $url, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8' );
	$href = esc_url( (string) $url, [ 'http', 'https' ] );
	if ( '' === $href || ! kitwp_attribution_internal( (string) wp_parse_url( $url, PHP_URL_HOST ), true ) ) {
		return $text;
	}
	return '<a href="' . $href . '" style="color:' . esc_attr( (string) KITWP_BRAND_COLOUR ) . ';">' . $text . '</a>';
}

/**
 * The two sections' rows: [ 'where' => [ [ label, text, html? ], ... ], 'did' => [ ... ] ]; a row with an empty
 * label is a line on its own. Without the page script's data, "where" says "Not recorded" once and "did" keeps
 * Sent from.
 *
 * @param array<string, string> $a     Clean attribution.
 * @param string                $page  The page the form was sent from.
 * @param string                $title The form's title.
 * @param int|null              $now   Now (tests).
 * @return array<string, array<int, string[]>>
 */
function kitwp_attribution_lines( $a, $page, $title = '', $now = null ) {
	$now   = $now ?? time();
	$where = [];
	$did   = [];
	if ( isset( $a['last_seen'] ) || isset( $a['first_seen'] ) ) {
		$touch   = kitwp_attribution_visits( $a );
		$last    = $touch['last'];
		$ch      = kitwp_attribution_channel( $last );
		$where[] = [ 'Source', $ch['label'] ];
		$where[] = [ 'Campaign', $last['utm_campaign'] ?? '' ];
		$where[] = [ 'Keyword', $last['utm_term'] ?? '' ];
		$where[] = [ 'Ad', str_starts_with( $ch['channel'], 'Paid' ) ? $last['utm_content'] ?? '' : '' ];
		$where[] = [ 'Landing page', $last['landing'] ?? '', kitwp_attribution_link( $last['landing'] ?? '' ) ];
		$where[] = [ 'Referral URL', $last['referrer'] ?? '' ];
		$first   = kitwp_attribution_time( $touch['first']['time'] ?? '' );
		if ( $first && ( $touch['first']['time'] ?? '' ) !== ( $last['time'] ?? '' ) ) {
			$where[] = [ 'First visit', kitwp_attribution_days_ago( $first, $now ) . ' via ' . kitwp_attribution_channel( $touch['first'] )['label'] ];
		}
		$visits  = max( 1, (int) ( $a['visits'] ?? 1 ) );
		$pages   = (int) ( $a['pages_viewed'] ?? 0 );
		$summary = [ $visits . ( 1 === $visits ? ' visit' : ' visits' ) ];
		if ( isset( $a['engaged_seconds'] ) ) {
			$summary[] = kitwp_attribution_duration( (int) $a['engaged_seconds'] ) . ' engaged';
		}
		if ( $pages ) {
			$summary[] = $pages . ( 1 === $pages ? ' page' : ' pages' );
		}
		$did[] = [ '', implode( ' · ', $summary ) ];
		$path  = '' !== ( $a['page_path'] ?? '' ) ? explode( ' → ', $a['page_path'] ) : [];
		$more  = max( $pages, count( $path ) ) - 6;
		$did[] = [ 'Path', $path ? implode( ' → ', array_slice( $path, 0, 6 ) ) . ( $more > 0 ? ' +' . $more . ' more' : '' ) : '' ];
		$did[] = [ 'Device', ucfirst( $a['device'] ?? '' ) ];
		$did[] = [ 'Clicked', $a['clicks'] ?? '' ];
	} else {
		$where[] = [ '', "Not recorded (the visitor's browser did not run the page script)." ];
	}
	$did[]  = [ 'Sent from', kitwp_attribution_sent_from( $a, $page, $title, $now ) ];
	$before = array_filter( array_map( 'kitwp_attribution_time', explode( ', ', $a['previous_enquiries'] ?? '' ) ) );
	$did[]  = [ count( $before ) > 1 ? 'Previous enquiries' : 'Previous enquiry', implode( ', ', array_map( static fn( $x ) => wp_date( 'j M', $x ), $before ) ) ];
	$filled = static fn( $rows ) => array_values( array_filter( $rows, static fn( $r ) => '' !== $r[1] ) );
	return [
		'where' => $filled( $where ),
		'did'   => $filled( $did ),
	];
}

/**
 * The lead email's attribution ([_kitk_source]): two sections, each a title row in the email's brand colour (its
 * text black or white, whichever reads better) over label and value rows styled as the email's details table.
 * Plain text: "— Title —" and "Label: value" lines.
 *
 * @param array<string, mixed> $posted The posted fields.
 * @param string               $page   The page the form was sent from.
 * @param bool                 $html   HTML email.
 * @param string               $title  The form's title.
 * @return string
 */
function kitwp_attribution_table( $posted, $page = '', $html = true, $title = '' ) {
	$lines    = kitwp_attribution_lines( kitwp_attribution_clean( $posted ), $page, $title );
	$sections = [
		'Where this lead came from' => $lines['where'],
		'What they did'             => $lines['did'],
	];
	$e        = static fn( $t ) => htmlspecialchars( (string) $t, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8' );
	$out      = [];
	foreach ( $sections as $head => $rows ) {
		$out[] = $html ? $head : ( $out ? "\n" : '' ) . '— ' . $head . ' —';
		foreach ( $rows as $row ) {
			$out[] = $html ? $row : ( '' !== $row[0] ? $row[0] . ': ' : '' ) . $row[1];
		}
	}
	if ( ! $html ) {
		return implode( "\n", $out );
	}
	$cell         = 'padding:10px;border:1px solid #dddddd;';
	[ $bg, $ink ] = kitwp_attribution_title_colours( (string) KITWP_BRAND_COLOUR );
	$body         = '';
	foreach ( $out as $row ) {
		if ( is_string( $row ) ) {
			$body .= '<tr><td colspan="2" style="' . $cell . 'background-color:' . $bg . ';border-color:' . $bg . ';color:' . $ink . ';font-weight:bold;">' . $e( $row ) . '</td></tr>';
			continue;
		}
		$value = $row[2] ?? $e( $row[1] ); // A third value is the row's HTML (a link), already escaped.
		$body .= '' === $row[0]
			? '<tr><td colspan="2" valign="top" style="' . $cell . 'background-color:#ffffff;font-weight:bold;">' . $value . '</td></tr>'
			: '<tr><td width="38%" valign="top" style="' . $cell . 'background-color:#fafafa;font-weight:bold;">' . $e( $row[0] ) . ':</td><td valign="top" style="' . $cell . 'background-color:#ffffff;word-break:break-word;">' . $value . '</td></tr>';
	}
	return '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border-collapse:collapse;font-size:14px;line-height:1.4;margin-top:16px;">' . $body . '</table>';
}

/**
 * The title row's colours: the email's brand colour, and #1a1a1a or #ffffff on it, whichever has the higher
 * contrast (WCAG relative luminance; a yellow brand gets dark text, a dark one white). Not a #rgb or #rrggbb colour:
 * #28292D with white.
 *
 * @param string $brand The brand colour.
 * @return string[] [ background, text ]
 */
function kitwp_attribution_title_colours( $brand ) {
	$hex = ltrim( trim( $brand ), '#' );
	if ( 3 === strlen( $hex ) ) {
		$hex = $hex[0] . $hex[0] . $hex[1] . $hex[1] . $hex[2] . $hex[2];
	}
	if ( ! preg_match( '/^[0-9a-f]{6}$/i', $hex ) ) {
		return [ '#28292D', '#ffffff' ];
	}
	$lum = 0.0;
	foreach ( [ 0.2126, 0.7152, 0.0722 ] as $i => $weight ) {
		$c    = hexdec( substr( $hex, $i * 2, 2 ) ) / 255;
		$lum += $weight * ( $c <= 0.03928 ? $c / 12.92 : ( ( $c + 0.055 ) / 1.055 ) ** 2.4 );
	}
	$dark  = ( $lum + 0.05 ) / ( 0.0103 + 0.05 ); // #1a1a1a's luminance is 0.0103
	$light = 1.05 / ( $lum + 0.05 );
	return [ '#' . strtolower( $hex ), $dark >= $light ? '#1a1a1a' : '#ffffff' ];
}
