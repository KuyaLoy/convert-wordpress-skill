#!/usr/bin/env python3
"""
Builds the ACF field group JSON for the theme: Theme Settings, component groups, template groups, Page Sections
and the menu item icon. Run from the WordPress root (or anywhere: paths are relative to this file):

    python3 _plan/tools/acf/build_field_groups.py            write acf-json/group_kitk_*.json
    python3 _plan/tools/acf/build_field_groups.py --check    only report what would change

Keys: group_kitk_<group>, field_kitk_<group>_<path>_<name>, layout_kitk_<group>_<layout>. They never change once
content is seeded (ACF stores values against the key). "modified" is bumped only for groups whose content changed,
so ACF > Field Groups lists exactly those under "Sync available". Then sync them into the database:
wp eval-file _plan/tools/acf/sync.php (ACF's own sync, every pending item; or each group's own Sync link). Done
means ACF > Field Groups and ACF > Options Pages show nothing under "Sync available". Defaults are the static
site's copy, so a field nobody has saved still renders 1:1 (read Theme Settings by field key: kitwp_setting()).

Theme Settings is written as an ACF options page too (ui_options_page_kitk_theme_settings.json): it shows in
ACF > Options Pages, where the client's developer can find and change it, instead of being hidden in theme code.
A design with a mega menu (site.json "mega_menu": true) also gets its own "Mega Menu" options page under Theme
Settings (build.md > Mega menu): every panel, column, link and card is a field, nothing fixed in the theme.
A site with location pages (site.json "location_pages") also gets their three groups (build.md > Location pages):
the page sections (keys field_<KEY>_lp_*: an empty one shows the Default text), the Default text's page settings
and the suburb details.

Fields are for a client who is not technical: follow the source's content model (one field per real piece of
content: a heading, a paragraph with Bold and Link, an image, a button), lists as repeaters, tabs per section,
plain labels with short instructions on every field (the build refuses a field without them, or with developer
words such as slug, key or a snake_case name: instruction_problems()). Never one field per rendered text node
(sentence pieces, separators, breadcrumbs, the same words twice): a real build did that and the developer rejected
it (gotchas.md, ACF).

The library is at the top; replace the EXAMPLE SPEC with the site's content model (CONTENT-MODEL.md).
"""
import json
import os
import re
import sys
import time

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dev_words  # noqa: E402  the developer-word list self-check.py reads too

KEY = 'kitk'                     # ACF key prefix (new-site.py fills it)
THEME = '{{THEME}}'              # theme folder name
LEADS_PORTAL = '{{LEADS_PORTAL}}' == 'yes'  # new-site.py: yes only when the profile names a leads portal
MEGA_MENU = '{{MEGA_MENU}}' == 'yes'  # new-site.py: yes only when site.json "mega_menu" is true (the design has one)
LOCATION_PAGES = '{{LOCATION_PAGES}}' == 'yes'  # new-site.py: yes only when site.json "location_pages" is set (build.md > Location pages)
QUOTE_FORM = '{{QUOTE_FORM}}' == 'yes'  # new-site.py: yes only when site.json "quote" is true (the kit's Quote Form)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
THEME_DIR = os.path.join(ROOT, 'wp-content', 'themes', THEME)
if os.path.exists(os.path.join(THEME_DIR, 'theme', 'functions.php')):  # _tw: WordPress loads <theme>/theme/
    THEME_DIR = os.path.join(THEME_DIR, 'theme')
OUT = os.path.join(THEME_DIR, 'acf-json')
NOW = int(time.time())
ICON_HELP = 'Material Symbols name, for example verified_user (fonts.google.com/icons).'
HIDE = ['the_content', 'excerpt', 'discussion', 'comments', 'author', 'format', 'featured_image', 'categories', 'tags', 'send-trackbacks']


# ---------------------------------------------------------------- library
def f(kind, key, name, label, **o):
    """One ACF field with every setting ACF writes for that type."""
    base = {'key': key, 'label': label, 'name': name, 'type': kind, 'instructions': o.pop('instructions', ''),
            'required': o.pop('required', 0), 'conditional_logic': 0,
            'wrapper': {'width': o.pop('width', ''), 'class': '', 'id': ''}}
    if kind in ('text', 'textarea', 'url', 'email', 'number'):
        base['default_value'] = o.pop('default', '')
        if kind in ('text', 'textarea', 'number'):
            base['placeholder'] = ''
        if kind == 'text':
            base.update({'maxlength': '', 'prepend': '', 'append': ''})
        if kind == 'textarea':
            base.update({'maxlength': '', 'rows': o.pop('rows', 3), 'new_lines': ''})
        if kind == 'number':
            base.update({'min': '', 'max': '', 'step': '', 'prepend': '', 'append': ''})
    elif kind == 'password':
        base.update({'placeholder': '', 'prepend': '', 'append': ''})
    elif kind == 'true_false':
        base.update({'message': o.pop('message', ''), 'default_value': o.pop('default', 0), 'ui': 1,
                     'ui_on_text': '', 'ui_off_text': ''})
    elif kind == 'color_picker':
        base.update({'default_value': o.pop('default', ''), 'enable_opacity': 0, 'return_format': 'string'})
    elif kind == 'image':
        base.update({'return_format': 'id', 'library': 'all', 'min_width': '', 'min_height': '', 'min_size': '',
                     'max_width': '', 'max_height': '', 'max_size': '', 'mime_types': '', 'preview_size': 'medium'})
    elif kind == 'link':
        base.update({'return_format': 'array'})
    elif kind == 'gallery':
        base.update({'return_format': 'id', 'library': 'all', 'min': o.pop('min', ''), 'max': o.pop('max', ''), 'min_width': '',
                     'min_height': '', 'min_size': '', 'max_width': '', 'max_height': '', 'max_size': '', 'mime_types': '',
                     'insert': 'append', 'preview_size': 'medium'})
    elif kind == 'wysiwyg':
        base.update({'default_value': o.pop('default', ''), 'tabs': 'all', 'toolbar': o.pop('toolbar', 'basic'), 'media_upload': 0, 'delay': 1})
    elif kind == 'post_object':
        base.update({'post_type': o.pop('post_type'), 'post_status': '', 'taxonomy': '', 'return_format': 'id',
                     'multiple': 0, 'allow_null': 1, 'bidirectional': 0, 'ui': 1, 'bidirectional_target': []})
    elif kind == 'select':
        base.update({'choices': o.pop('choices'), 'default_value': o.pop('default', ''), 'return_format': 'value',
                     'multiple': 0, 'allow_null': 0, 'ui': 0, 'ajax': 0, 'placeholder': ''})
    elif kind == 'relationship':
        base.update({'post_type': o.pop('post_type'), 'post_status': ['publish'], 'taxonomy': '', 'filters': ['search'],
                     'return_format': 'id', 'min': o.pop('min', ''), 'max': o.pop('max', ''), 'elements': '',
                     'bidirectional': 0, 'bidirectional_target': []})
    elif kind == 'tab':
        base.update({'placement': o.pop('placement', 'top'), 'endpoint': 0, 'selected': 0})  # tabs across the top
        base['name'] = ''
    elif kind == 'message':
        base.update({'message': o.pop('message', ''), 'new_lines': 'wpautop', 'esc_html': 0})  # screen text only
        base['name'] = ''
    elif kind == 'group':
        base.update({'layout': 'block', 'sub_fields': o.pop('sub_fields')})
    elif kind == 'repeater':
        base.update({'layout': o.pop('layout', 'table'), 'pagination': 0, 'min': o.pop('min', 0), 'max': o.pop('max', 0),
                     'collapsed': '', 'button_label': o.pop('button', 'Add row'), 'rows_per_page': 20,
                     'sub_fields': o.pop('sub_fields')})
    elif kind == 'flexible_content':
        base.update({'layouts': {lay['key']: lay for lay in o.pop('layouts')}, 'min': '', 'max': '',
                     'button_label': o.pop('button', 'Add section')})
    assert not o, (key, o)
    return base


class G:
    """Builds fields for one group; keys are field_<KEY>_<prefix>_<path...>_<name>."""

    def __init__(self, prefix):
        self.p = prefix

    def k(self, *parts):
        return f'field_{KEY}_' + '_'.join((self.p,) + parts)

    def tab(self, label, **o):
        """A tab: across the top by default (placement='left' only when the developer asks)."""
        return f('tab', self.k('tab', label.lower().replace(' & ', '_').replace(' ', '_')), '', label, **o)

    def text(self, name, label, default='', *path, **o):
        return f('text', self.k(*path, name), name, label, default=default, **o)

    def area(self, name, label, default='', *path, **o):
        return f('textarea', self.k(*path, name), name, label, default=default, **o)

    def any(self, kind, name, label, *path, **o):
        return f(kind, self.k(*path, name), name, label, **o)

    def rep(self, name, label, subs, *path, **o):
        return f('repeater', self.k(*path, name), name, label, sub_fields=subs, **o)

    def group(self, name, label, subs, *path, **o):
        return f('group', self.k(*path, name), name, label, sub_fields=subs, **o)

    def layout(self, name, label, subs):
        return {'key': f'layout_{KEY}_{self.p}_{name}', 'name': name, 'label': label, 'display': 'block',
                'sub_fields': subs, 'min': '', 'max': ''}

    def flex(self, name, label, layouts, *path, **o):
        return f('flexible_content', self.k(*path, name), name, label, layouts=layouts, **o)


def field_group(key, title, fields, location, **o):
    return {'key': key, 'title': title, 'fields': fields, 'location': location, 'menu_order': o.get('menu_order', 0),
            'position': 'normal', 'style': o.get('style', 'default'), 'label_placement': 'top',
            'instruction_placement': 'label', 'hide_on_screen': o.get('hide', ''), 'active': o.get('active', True),
            'description': o.get('description', ''), 'show_in_rest': 0, 'display_title': '', 'modified': NOW}


def options_page(slug, title, **o):
    """An ACF options page as JSON (ACF > Options Pages; ACF registers it from the theme's acf-json)."""
    key = 'ui_options_page_' + slug.replace('-', '_')
    return {'key': key, 'title': title, 'menu_order': 0, 'page_title': title, 'menu_slug': slug,
            'parent_slug': o.get('parent', 'none'), 'advanced_configuration': True, 'icon_url': '',
            'menu_title': o.get('menu_title', title), 'position': o.get('position', 59), 'redirect': False,
            'description': o.get('description', ''),
            'menu_icon': {'type': 'dashicons', 'value': o.get('icon', 'dashicons-admin-customizer')},
            'update_button': o.get('update_button', 'Save settings'),
            'updated_message': o.get('updated_message', title + ' saved.'),
            'capability': o.get('capability', 'edit_pages'), 'data_storage': 'options', 'post_id': '',
            'autoload': True, 'active': True, 'modified': NOW}


groups = {}
pages = {}
INACTIVE_LOC = [[{'param': 'post_type', 'operator': '==', 'value': 'post'}]]

# Theme Settings options page (Editors can open it: capability edit_pages). Its fields: the group below.
pages[f'ui_options_page_{KEY}_theme_settings'] = options_page(f'{KEY}-theme-settings', 'Theme Settings',
                                                              description='Site-wide content: one place, many pages.')

# Leads portal (only when the profile names a portal, 0.10.2; keep it when the spec below is replaced): forms-portal.php
# reads these two fields (kitwp_leads_settings(); wp-config constants win when defined). Administrators only: the
# location below hides the group from everyone else and forms-portal.php keeps the stored values on anyone else's
# save. Seeded empty: the developer pastes the live values on live. The write key is a password field (masked) and is
# stored in the database.
if LEADS_PORTAL:
    lp = G('ts')
    groups[f'group_{KEY}_leads_portal'] = field_group(f'group_{KEY}_leads_portal', 'Leads portal', [
        lp.any('url', 'leads_endpoint', 'Leads portal address', width=60,
               instructions='The address the leads portal gave for this site (it starts with https://). Every form '
                            'sent on the live site also goes there. Empty: forms are emailed only.'),
        lp.any('password', 'leads_key', 'Leads portal password', width=40,
               instructions='The password the leads portal gave for this site, from its admin. Only administrators see '
                            'it. Never send it by email or chat.'),
    ], [[{'param': 'options_page', 'operator': '==', 'value': f'{KEY}-theme-settings'},
         {'param': 'current_user_role', 'operator': '==', 'value': 'administrator'}]], menu_order=90,
        description='Leads portal (forms-portal.php). Administrators only.')

# Global values (keep this tab in the Theme Settings group when the spec below is replaced): the rows
# helpers-tokens.php reads (kitwp_token_custom()); global-values.php cleans each name on save and fills the message
# with the built-in tokens from kitwp_token_builtins(), so the JSON holds no second list of them.
def global_values_fields(g):
    return [
        g.tab('Global values'),
        g.rep('global_values', 'Global values', [
            g.text('name', 'Name', '', 'global_values', width=35,
                   instructions='Lowercase letters, numbers and _ only. Write {name} in any text to show the value '
                                'there.'),
            g.text('value', 'Value', '', 'global_values', width=65,
                   instructions='What {name} becomes on the site, for example a price or opening hours.')],
            button='Add value',
            instructions='Values used on many pages. Change one here and every page that uses it shows the new value.'),
        g.any('message', 'global_values_builtin', 'Ready-made values',
              message='The ready-made values (phone, email and more) are listed on Theme Settings > Site help.'),
    ]


# ---------------------------------------------------------------- EXAMPLE SPEC (replace with the site's model)
# Theme Settings: the fields the kit's PHP reads (helpers.php, schema.php, forms.php) plus the 404 copy.
g = G('ts')
groups[f'group_{KEY}_theme_settings'] = field_group(f'group_{KEY}_theme_settings', 'Theme Settings', [
    g.tab('Business'),
    g.text('business_name', 'Business name', '{{SITE_NAME}}', width=50,
           instructions='The name visitors see across the site and in Google results.'),
    g.text('legal_name', 'Legal name', '{{LEGAL_NAME}}', width=50, instructions='The registered name, in the footer.'),
    g.text('phone_display', 'Phone, as shown', '{{PHONE_DISPLAY}}', width=50, instructions='Used everywhere a phone number is shown.'),
    g.text('phone_tel', 'Phone, to dial', '{{PHONE_TEL}}', width=50,
           instructions='Digits only (with + and the country code): what phones dial when the number is tapped.'),
    g.any('email', 'email', 'Email', default='{{EMAIL}}', width=50,
          instructions='The email address shown on the site.'),
    g.text('company_number', 'Company number', '', width=25,
           instructions='As the site shows it (ABN, EIN, company registration). '
                        'Write {company_number} in any text to show it there.'),
    g.text('registration', 'Licence or registration', '', width=25,
           instructions='Optional, as the site shows it. Write {registration} in any text to show it there.'),
    g.group('address', 'Address', [
        g.text('locality', 'Locality', '', 'address', width=25, instructions='The town or suburb.'),
        g.text('region', 'Region', '', 'address', width=25, instructions='The state, county or region.'),
        g.text('postcode', 'Postcode', '', 'address', width=25, instructions='The postcode or ZIP code.'),
        g.text('country', 'Country', 'AU', 'address', width=25, instructions='Two letters, for example AU or US.')],
        instructions='The business address Google reads (search results and maps).'),
    g.any('image', 'schema_image', 'Business image (structured data)', width=35,
          instructions='A photo of the business that Google may show next to it in search results.'),
    g.area('map', 'Map', '', rows=2,
           instructions='Paste the Google Maps link from the address bar, the embed code (Share > Embed a map) or just '
                        'the address. Empty: the default city until the address is confirmed.'),
    # The kit's Quote Form only (site.json "quote": true): the service list of its pop-up (forms.php).
    *([g.tab('Quote form'),
       g.rep('qf_service_options', 'General service options',
             [g.text('label', 'Option', '', 'qf_service_options', instructions='One service, as the list shows it.')],
             button='Add option',
             instructions='The service list on pages without their own list, and in the pop-up.')] if QUOTE_FORM else []),
    g.tab('Branding'),
    g.any('image', 'logo', 'Logo', width=35, instructions='The header logo (SVG or PNG).'),
    g.any('image', 'email_logo', 'Email logo', width=35, instructions='The logo at the top of the emails: a PNG (emails do not show SVG).'),
    g.any('image', 'email_badge', 'Email badge', width=30, instructions='The agency badge in the email footers: a PNG at 2x. Empty: the theme default.'),
    g.any('image', 'agency_badge', 'Agency badge', width=35,
          instructions='The badge at the bottom of the footer. Empty: the theme default.'),
    g.any('url', 'agency_link', 'Agency badge link', width=40, instructions='Empty: the theme default.'),
    g.any('true_false', 'agency_badge_hide', 'Hide agency badge', width=25,
          instructions='On: the footer and the emails show no agency badge. Works only when the client asked for it '
                       'and the build recorded that.'),
    g.tab('Auto-reply'),
    g.text('review_rating', 'Rating line', '', width=50,
           instructions='Plain text in the reply visitors get after a form, for example "Rated 4.9 on Google". '
                        'Empty: no rating line.'),
    g.any('url', 'review_link', 'Reviews link', width=50,
          instructions='The page with your reviews; the reply links it as "Read our reviews". Empty: no link.'),
    g.rep('autoreply_services', 'Services in the reply',
          [g.text('label', 'Service', '', 'autoreply_services', width=40, instructions='The service name, as the link text.'),
           g.any('url', 'link', 'Link', 'autoreply_services', width=60, instructions='The page about that service.')],
          max=4, button='Add service',
          instructions='Up to four service links in the reply visitors get. Empty: the reply shows none.'),
    g.any('true_false', 'autoreply_posts', 'Show the newest posts', default=1, width=50,
          instructions='On: the reply shows your two newest blog posts (only when the site has posts).'),
    g.tab('404'),
    g.text('e404_heading', 'Heading (H1)', '', width=75,
           instructions='The heading on the page visitors see when an address does not exist.'),
    g.area('e404_text', 'Text', '', rows=2, instructions='The text under that heading.'),
    *global_values_fields(g),
], [[{'param': 'options_page', 'operator': '==', 'value': f'{KEY}-theme-settings'}]], style='seamless',
    description='Site-wide content (CONTENT-MODEL.md, Theme Settings).')

# Component group, inactive, for cloning or copying into layouts.
c = G('cmp')
groups[f'group_{KEY}_cmp_heading'] = field_group(f'group_{KEY}_cmp_heading', 'Component: Heading', [
    c.text('eyebrow', 'Eyebrow', '', 'heading', width=30, instructions='The small line above the heading.'),
    c.text('heading', 'Heading', '', 'heading', width=70, instructions='The section heading.'),
    c.area('sub', 'Sub', '', 'heading', rows=2, instructions='The line under the heading.')],
    INACTIVE_LOC, active=False, description='Cloned by layouts.')

# A template group: fixed sections for pages that share a layout (here a Service page).
sv = G('service')
groups[f'group_{KEY}_tpl_service'] = field_group(f'group_{KEY}_tpl_service', 'Template: Service', [
    sv.tab('Hero'),
    sv.text('hero_h1', 'H1', '', width=50, required=1, instructions='The main heading at the top of the page.'),
    sv.text('hero_em', 'H1 emphasis', '', width=50, instructions='The highlighted words after the heading.'),
    sv.area('hero_sub', 'Sub', '', rows=2,
            instructions='The line under the heading. Put <b> and </b> around words to make them bold.'),
    sv.any('image', 'hero_image', 'Hero image', width=35, instructions='The large picture at the top of the page.'),
    sv.tab('FAQs'),
    sv.rep('faqs', 'FAQs', [
        sv.text('question', 'Question', '', 'faqs', instructions='The question, as a visitor asks it.'),
        sv.area('answer', 'Answer', '', 'faqs', rows=3, instructions='The answer shown when the question is opened.')],
           layout='block', button='Add FAQ', instructions='The questions and answers, in the order they show.'),
], [[{'param': 'page_template', 'operator': '==', 'value': 'page-templates/service.php'}]],
    description='Service pages (CONTENT-MODEL.md).', hide=HIDE)

# Page Sections: one Flexible Content field for one-off pages (and posts).
ps = G('ps')
PS = ('page_sections',)
layouts = [
    ps.layout('page_head', 'Page head', [
        ps.text('eyebrow', 'Eyebrow', '', *PS, 'page_head', width=30, instructions='The small line above the heading.'),
        ps.text('h1', 'H1', '', *PS, 'page_head', width=35, required=1, instructions='The main heading of the page.'),
        ps.text('em', 'H1 emphasis', '', *PS, 'page_head', width=35,
                instructions='The highlighted words after the heading.'),
        ps.area('sub', 'Sub', '', *PS, 'page_head', rows=2, instructions='The line under the heading.')]),
    ps.layout('faq', 'FAQ block', [
        ps.text('heading', 'Heading', '', *PS, 'faq', instructions='The heading above the questions.'),
        ps.rep('faqs', 'FAQs', [
            ps.text('question', 'Question', '', *PS, 'faq', 'faqs', instructions='The question, as a visitor asks it.'),
            ps.area('answer', 'Answer', '', *PS, 'faq', 'faqs', rows=3,
                    instructions='The answer shown when the question is opened.')],
               *PS, 'faq', layout='block', button='Add FAQ', instructions='The questions and answers, in order.')]),
    ps.layout('final_cta', 'Final CTA', [ps.text('heading', 'Heading', '', *PS, 'final_cta', width=50,
                                                 instructions='The heading of the closing call to action.'),
                                         ps.area('text', 'Text', '', *PS, 'final_cta', rows=2, instructions='{phone} is the phone number.')]),
]
groups[f'group_{KEY}_page_sections'] = field_group(f'group_{KEY}_page_sections', 'Page Sections', [
    ps.tab('Sections'),
    ps.flex('page_sections', 'Page sections', layouts, instructions='The page, section by section. The first row holds the H1.'),
    ps.tab('Breadcrumbs'),
    ps.any('true_false', 'crumbs_hide', 'Hide breadcrumbs', default=0, width=25,
           instructions='On: no breadcrumb trail above this page.'),
    ps.text('crumbs_label', 'Label (empty: the page title)', '', width=25,
            instructions="This page's name in the breadcrumb trail."),
    ps.text('crumbs_parent_label', 'Parent label (optional)', '', width=25,
            instructions='A page shown before this one in the trail, for example Services.'),
    ps.text('crumbs_parent_url', 'Parent link', '', width=25,
            instructions='The address of that page, for example /services/.'),
], [[{'param': 'page_template', 'operator': '==', 'value': 'default'}, {'param': 'post_type', 'operator': '==', 'value': 'page'}],
    [{'param': 'post_type', 'operator': '==', 'value': 'post'}]], description='Flexible pages and posts.', hide=HIDE)

# Menu item icon (read by the menu walker and written by the seeder: field_<KEY>_menu_item_icon).
m = G('menu_item')
groups[f'group_{KEY}_menu_item'] = field_group(f'group_{KEY}_menu_item', 'Menu item', [
    m.text('icon', 'Icon', '', instructions=ICON_HELP + ' Leave empty for none.')],
    [[{'param': 'nav_menu_item', 'operator': '==', 'value': 'all'}]], description='Icon shown before the menu label.')


# Mega menu (only when the design has one, 0.23.0; keep it when the spec below is replaced): its own top-level options
# page, right after Theme Settings (0.23.1; mega-menu.php puts it there). mega-menu.php reads it (kitwp_mega_menu(), one read); the header and the mobile menu both print it.
# Every part is a row, so the client can add, remove and reorder panels, columns, links and the card without code.
if MEGA_MENU:
    pages[f'ui_options_page_{KEY}_mega_menu'] = options_page(f'{KEY}-mega-menu', 'Mega Menu',
                                                             icon='dashicons-menu-alt3',
                                                             description='The large drop-down panels of the main menu.')
    mm = G('mm')
    link_subs = [
        mm.any('link', 'link', 'Link', 'panels', 'columns', 'links', width=40,
               instructions='The words shown and the page they open.'),
        mm.text('description', 'Short description (optional)', '', 'panels', 'columns', 'links', width=40,
                instructions='One short line under the link. Empty: none.'),
        mm.any('image', 'image', 'Icon or image (optional)', 'panels', 'columns', 'links', width=20,
               instructions='A small picture before the link. Empty: none.'),
    ]
    column_subs = [
        mm.text('heading', 'Column heading (optional)', '', 'panels', 'columns', width=30,
                instructions='The title above this column of links. Empty: none.'),
        mm.rep('links', 'Links', link_subs, 'panels', 'columns', layout='block', button='Add link', width=70,
               instructions='The links in this column, in the order shown. Drag to reorder.'),
    ]
    featured_subs = [
        mm.any('true_false', 'show', 'Show the card', 'panels', 'featured', default=0, width=20,
               instructions='On: a highlighted card at the side of this panel.'),
        mm.any('image', 'image', 'Card image', 'panels', 'featured', width=20,
               instructions='The picture on the card.'),
        mm.text('heading', 'Card heading', '', 'panels', 'featured', width=20,
                instructions='The card title.'),
        mm.area('text', 'Card text', '', 'panels', 'featured', width=20, rows=2,
                instructions='One or two short sentences.'),
        mm.any('link', 'button', 'Card button', 'panels', 'featured', width=20,
               instructions='The button words and the page it opens.'),
    ]
    groups[f'group_{KEY}_mega_menu'] = field_group(f'group_{KEY}_mega_menu', 'Mega Menu', [
        mm.rep('mega_panels', 'Panels', [
            mm.text('menu_item', 'Opens under the menu item', '', 'panels', width=40,
                    instructions='The words of the top menu item this panel opens under, exactly as in '
                                 'Appearance > Menus (for example Services).'),
            mm.any('link', 'footer_link', 'Link at the bottom (optional)', 'panels', width=60,
                   instructions='For example View all services. Empty: none.'),
            mm.rep('columns', 'Columns', column_subs, 'panels', layout='block', button='Add column',
                   instructions='The columns of this panel, left to right. Drag to reorder.'),
            mm.group('featured', 'Card (optional)', featured_subs, 'panels',
                     instructions='A highlighted card beside the columns, for an offer or an important page.'),
        ], layout='block', button='Add panel',
            instructions='One panel per top menu item that opens a large drop-down. The desktop menu and the mobile '
                         'menu both show these.'),
    ], [[{'param': 'options_page', 'operator': '==', 'value': f'{KEY}-mega-menu'}]], style='seamless',
        description='Mega menu panels (mega-menu.php).')


# Location pages (only when site.json "location_pages" is set, 0.26.0; keep it when the spec below is replaced):
# location-pages.php reads these. The SECTIONS below are an example: replace them with the site's location page
# sections (CONTENT-MODEL.md), keeping the G('lp') prefix (field_<KEY>_lp_*: an empty one on a page shows the Default
# text's value; location-pages.php kitwp_loc_fallback_field()) and the hint message first. One group, two places:
# every location page and every Default text, so the client edits the same boxes in both.
if LOCATION_PAGES:
    LOC_PAGE, LOC_SUBURB, LOC_DEFAULT = f'{KEY}_location', f'{KEY}_suburb', f'{KEY}_loc_default'
    lp = G('lp')
    groups[f'group_{KEY}_location_page'] = field_group(f'group_{KEY}_location_page', 'Location page', [
        lp.any('message', 'hint', 'How this page works',
               message='Write {location} where the suburb name should appear.'),  # location-pages.php sets the words per screen
        lp.text('heading', 'Main heading', '{service} in {location}', width=60,
                instructions='The big title at the top. Write {location} where the suburb name should appear.'),
        lp.any('image', 'image', 'Top picture', width=40,
               instructions='The large picture beside the heading. A photo taken in the suburb works best.'),
        lp.any('wysiwyg', 'intro', 'Introduction', default='',
               instructions='The opening paragraphs. Write {location} where the suburb name should appear.'),
        lp.rep('points', 'Why choose us', [
            lp.text('text', 'Point', '', 'points',
                    instructions='One short reason. Write {location} where the suburb name should appear.')],
            button='Add point', instructions='Short reasons, shown as a list. Drag to reorder.'),
        lp.text('cta_heading', 'Call to action heading', 'Need help in {location}? Call {phone}', width=100,
                instructions='The line above the enquiry form. Write {location} where the suburb name should appear.'),
    ], [[{'param': 'post_type', 'operator': '==', 'value': LOC_PAGE}],
        [{'param': 'post_type', 'operator': '==', 'value': LOC_DEFAULT}]], hide=HIDE,
        description='Location page sections (location-pages.php: empty on a page = the Default text).')
    ls = G('lpset')
    groups[f'group_{KEY}_location_settings'] = field_group(f'group_{KEY}_location_settings', 'Page settings', [
        ls.text('loc_title', 'Page name', '{location}', width=50,
                instructions='The name of each new page. Write {location} where the suburb name goes, for example '
                             'Dental in {location}.'),
        ls.text('loc_address', 'Web address', '{location}', width=50,
                instructions='The end of each new page web address. Write {location} where the suburb name goes, '
                             'for example dental-{location} gives /dental-sydney/.'),
        ls.area('loc_description', 'Search result description', '', rows=2,
                instructions='The short text Google shows under the page name, for pages without their own. Write '
                             '{location} where the suburb name should appear.'),
        ls.any('post_object', 'loc_moved_to', 'When a page is deleted, send visitors to', post_type=['page'],
               instructions='A page that lists all areas is best. Empty: the home page.'),
    ], [[{'param': 'post_type', 'operator': '==', 'value': LOC_DEFAULT}]], menu_order=10,
        description='Page names, addresses and search text for one page type (location-pages.php).')
    sb = G('sub')
    groups[f'group_{KEY}_suburb'] = field_group(f'group_{KEY}_suburb', 'Suburb details', [
        sb.text('state', 'State', '', width=25, instructions='For example NSW. Shown where {state} is written.'),
        sb.text('postcode', 'Postcode', '', width=25, instructions='Shown where {postcode} is written.'),
        sb.area('address', 'Local address (optional)', '', width=50, rows=2,
                instructions='Only when the business has a real office or clinic here.'),
        sb.any('relationship', 'nearby', 'Nearby suburbs', post_type=[LOC_SUBURB],
               instructions='Suburbs close to this one: their pages are linked at the bottom of this suburb pages.'),
        sb.any('image', 'photo', 'Local photo (optional)', width=50,
               instructions='A real photo from this suburb makes its pages more useful to visitors and to Google.'),
        sb.area('review', 'Local review (optional)', '', width=50, rows=3,
                instructions='A real review from a customer in this suburb, with their first name.'),
    ], [[{'param': 'post_type', 'operator': '==', 'value': LOC_SUBURB}]],
        description='Suburb details read by the location pages (location-pages.php).')


# ---------------------------------------------------------------- checks and write
# Fields that only arrange the screen need no instructions; every other field tells the editor what it is for.
LAYOUT_ONLY = ('tab', 'message', 'accordion')
# Words a client does not know: one list with self-check.py, in dev_words.py next to this file.
DEV_WORDS = dev_words.DEV_WORDS
# Real values an editor types that look like code names (an icon name, for example): allowed in instructions.
PLAIN_OK = {'verified_user'}
# A {placeholder} is fine once the instruction says what to do with it or what it becomes.
EXPLAINED = r'(?:\b(?:write|type|put|add|use)\s+\{%s\}|\{%s\}\s+(?:is|shows|becomes|prints|stands))'


def instruction_problems(groups):
    """One line per field without instructions or with developer words in them (group > label: what is wrong)."""
    problems = []

    def walk(fields, where):
        for x in fields:
            label = f"{where} > {x.get('label') or x.get('name')}"
            text = str(x.get('instructions') or '').strip()
            if x.get('type') not in LAYOUT_ONLY:
                if not text:
                    problems.append(f'{label}: no instructions')
                else:
                    bad = [w for w in DEV_WORDS if re.search(r'\b' + w + r'\b', text, re.I)]
                    bare = re.sub(r'\{\w+\}', '', text)  # {placeholders} are checked on their own below
                    bad += [w for w in re.findall(r'\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b', bare) if w not in PLAIN_OK]
                    bad += [f'{{{p}}} not explained' for p in re.findall(r'\{(\w+)\}', text)
                            if not re.search(EXPLAINED % (p, p), text, re.I)]
                    if bad:
                        problems.append(f"{label}: developer words ({'; '.join(dict.fromkeys(bad))})")
            walk(x.get('sub_fields', []), label)
            for lay in (x.get('layouts') or {}).values():
                walk(lay['sub_fields'], f"{label} > {lay['label']}")

    for grp in groups.values():
        walk(grp['fields'], grp['title'])
    return problems


def check(groups):
    """Every key unique, every key on the naming rule, field names unique within their parent."""
    seen = set()

    def walk(fields, where):
        names = [x['name'] for x in fields if x.get('name')]
        dup = {n for n in names if names.count(n) > 1}
        assert not dup, f'duplicate field names {dup} in {where}'
        for x in fields:
            assert x['key'] not in seen, 'duplicate key ' + x['key']
            assert x['key'].startswith(f'field_{KEY}_'), 'key off the naming rule: ' + x['key']
            seen.add(x['key'])
            walk(x.get('sub_fields', []), x['key'])
            for lay in (x.get('layouts') or {}).values():
                assert lay['key'] not in seen, 'duplicate key ' + lay['key']
                assert lay['key'].startswith(f'layout_{KEY}_'), 'key off the naming rule: ' + lay['key']
                seen.add(lay['key'])
                walk(lay['sub_fields'], lay['key'])

    for key, grp in groups.items():
        assert key == grp['key'] and key.startswith(f'group_{KEY}_'), 'group key ' + key
        walk(grp['fields'], key)
    return len(seen)


def write(groups, only_check=False):
    os.makedirs(OUT, exist_ok=True)
    changed = []
    for key, grp in groups.items():
        path = os.path.join(OUT, key + '.json')
        old = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else None
        if old is not None:
            same = {k: v for k, v in old.items() if k != 'modified'} == {k: v for k, v in grp.items() if k != 'modified'}
            if same:
                continue
        changed.append(key)
        if not only_check:
            with open(path, 'w', encoding='utf-8') as fh:
                json.dump(grp, fh, indent=4, ensure_ascii=False)
                fh.write('\n')
    return changed


if __name__ == '__main__':
    n = check(groups)
    plain = instruction_problems(groups)
    if plain:
        # Nothing is written: the editor reads these instructions, so each field says in plain words what it does.
        print(f'FAIL build_field_groups: {len(plain)} fields need plain instructions (nothing written):')
        for line in plain[:20]:
            print('- ' + line)
        if len(plain) > 20:
            print(f'- and {len(plain) - 20} more')
        print('Fix: instructions=\'...\' on each field: what it shows and where, in the words the editor sees. Layout '
              'fields (tab, message, accordion) need none.')
        sys.exit(1)
    for key, page in pages.items():
        assert key == page['key'] and key.startswith('ui_options_page_'), 'options page key ' + key
    changed = write({**groups, **pages}, '--check' in sys.argv)
    verb = 'would change' if '--check' in sys.argv else 'written (modified ' + str(NOW) + ')'
    print(f'{len(groups)} groups, {len(pages)} options pages, {n} keys; {len(changed)} {verb}: '
          f'{", ".join(changed) or "none"}; folder {OUT}')
    if changed and '--check' not in sys.argv:
        print('Next: wp eval-file _plan/tools/acf/sync.php (or each item\'s Sync link in ACF).')
