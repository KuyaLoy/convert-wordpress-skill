<?php
/**
 * One location page (location-pages.php loads it for every page type). An EXAMPLE: replace the sections with the
 * site's location page design, reading the same fields (build_field_groups.py, G('lp')). Empty fields already hold
 * the Default text's value and every {location} is filled in, so the template only prints.
 *
 * @package kitwp
 */

defined( 'ABSPATH' ) || exit;

get_header();
$kitwp_heading = (string) get_field( 'heading' );
$kitwp_image   = (int) get_field( 'image' );
$kitwp_points  = kitwp_rows( get_field( 'points' ) );
$kitwp_cta     = (string) get_field( 'cta_heading' );
$kitwp_nearby  = kitwp_loc_nearby();
$kitwp_local   = kitwp_loc_local();
?>
<main id="main" class="location-page">
	<section class="location-hero">
		<h1><?php echo wp_kses_post( '' !== $kitwp_heading ? $kitwp_heading : kitwp_title() ); ?></h1>
		<?php
		if ( $kitwp_image ) {
			echo wp_get_attachment_image( $kitwp_image, 'large', false, [ 'loading' => 'eager' ] );
		}
		?>
	</section>
	<section class="location-intro"><?php echo wp_kses_post( (string) get_field( 'intro' ) ); ?></section>
	<?php if ( $kitwp_local['photo'] || '' !== $kitwp_local['review'] || '' !== $kitwp_local['address'] ) : ?>
		<section class="location-local">
			<?php
			if ( $kitwp_local['photo'] ) {
				echo wp_get_attachment_image( $kitwp_local['photo'], 'large' );
			}
			?>
			<?php if ( '' !== $kitwp_local['review'] ) : ?>
				<blockquote><?php echo wp_kses_post( wpautop( $kitwp_local['review'] ) ); ?></blockquote>
			<?php endif; ?>
			<?php if ( '' !== $kitwp_local['address'] ) : ?>
				<address><?php echo nl2br( esc_html( $kitwp_local['address'] ) ); ?></address>
			<?php endif; ?>
		</section>
	<?php endif; ?>
	<?php if ( $kitwp_points ) : ?>
		<ul class="location-points">
			<?php foreach ( $kitwp_points as $kitwp_point ) : ?>
				<li><?php echo wp_kses_post( (string) ( $kitwp_point['text'] ?? '' ) ); ?></li>
			<?php endforeach; ?>
		</ul>
	<?php endif; ?>
	<?php if ( $kitwp_nearby ) : ?>
		<nav class="location-nearby" aria-label="<?php esc_attr_e( 'Nearby areas', 'kitwp' ); ?>">
			<?php foreach ( $kitwp_nearby as $kitwp_link ) : ?>
				<a href="<?php echo esc_url( $kitwp_link['url'] ); ?>" style="display:inline-block;padding:0.75rem 1rem 0.75rem 0"><?php echo esc_html( $kitwp_link['title'] ); ?></a>
			<?php endforeach; ?>
		</nav>
	<?php endif; ?>
	<?php if ( '' !== $kitwp_cta ) : ?>
		<section class="location-cta"><h2><?php echo wp_kses_post( $kitwp_cta ); ?></h2><?php do_action( 'kitwp_quote_form' ); ?></section>
	<?php endif; ?>
</main>
<?php
get_footer();
