"""
/api/i18n  — Internationalisation (translations)
GET /api/i18n/<lang>   returns translation strings for that language
Supported: en, fr, es

The frontend loads the user's preferred language from localStorage
('wc_lang') and replaces [data-i18n="key"] elements.
"""
from flask import Blueprint, jsonify, request

i18n_bp = Blueprint('i18n', __name__)

TRANSLATIONS = {

# ══ ENGLISH (default) ════════════════════════════════
'en': {
    # Nav
    'nav.home':         'Home',
    'nav.destinations': 'Destinations',
    'nav.blog':         'Blog',
    'nav.gear':         'Gear',
    'nav.about':        'About',
    'nav.contact':      'Contact',
    'nav.search':       'Search',
    # Hero
    'hero.eyebrow':     'Budget Travel for Real People',
    'hero.h1a':         'See the world',
    'hero.h1b':         'without',
    'hero.h1em':        'breaking',
    'hero.h1c':         'the bank',
    'hero.sub':         'Honest guides, real prices, and hand-picked deals from 48 countries on a shoestring.',
    'hero.cta1':        'Explore Destinations',
    'hero.cta2':        'Read the Blog',
    # Sections
    'section.featured': 'Featured Guides',
    'section.top_dest': 'Top Destinations',
    'section.viewall':  'View all →',
    # Blog
    'blog.title':       'The Blog',
    'blog.sub':         'Real stories, honest costs, and practical tips from the road.',
    'blog.cat.all':     'All Posts',
    'blog.cat.budget':  'Budget Guides',
    'blog.cat.flights': 'Flight Deals',
    'blog.cat.gear':    'Gear Reviews',
    'blog.cat.tips':    'Travel Tips',
    'blog.cat.city':    'City Guides',
    # Destinations
    'dest.title':       'Explore Destinations',
    'dest.sub':         'Every country covered — real daily budgets, honest tips.',
    'dest.search':      'Search destinations…',
    'dest.filter.all':  'All Regions',
    # Gear
    'gear.title':       'Gear & Resources',
    'gear.sub':         'Everything I actually travel with — tested across 48 countries.',
    # Newsletter
    'nl.title':         'Get the best deals in your inbox',
    'nl.sub':           'Weekly budget tips, flight deals, and honest reviews. No spam — ever.',
    'nl.placeholder':   'your@email.com',
    'nl.button':        'Subscribe',
    # General
    'loading':          'Loading…',
    'read_more':        'Read guide →',
    'per_day':          '/day',
    'min_read':         'min read',
    'guides':           'guides',
    'back_to_blog':     '← Back to Blog',
},

# ══ FRENCH ═══════════════════════════════════════════
'fr': {
    # Nav
    'nav.home':         'Accueil',
    'nav.destinations': 'Destinations',
    'nav.blog':         'Blog',
    'nav.gear':         'Équipement',
    'nav.about':        'À propos',
    'nav.contact':      'Contact',
    'nav.search':       'Rechercher',
    # Hero
    'hero.eyebrow':     'Voyager petit budget, pour de vrai',
    'hero.h1a':         'Découvrez le monde',
    'hero.h1b':         'sans',
    'hero.h1em':        'vous ruiner',
    'hero.h1c':         '',
    'hero.sub':         'Guides honnêtes, vrais prix et bonnes adresses pour voyager léger dans 48 pays.',
    'hero.cta1':        'Explorer les destinations',
    'hero.cta2':        'Lire le blog',
    # Sections
    'section.featured': 'Guides à la une',
    'section.top_dest': 'Destinations phares',
    'section.viewall':  'Voir tout →',
    # Blog
    'blog.title':       'Le Blog',
    'blog.sub':         'Récits vrais, coûts réels et conseils pratiques depuis la route.',
    'blog.cat.all':     'Tous les articles',
    'blog.cat.budget':  'Guides budget',
    'blog.cat.flights': 'Bons plans vols',
    'blog.cat.gear':    'Tests matériel',
    'blog.cat.tips':    'Conseils voyage',
    'blog.cat.city':    'Guides de ville',
    # Destinations
    'dest.title':       'Explorer les destinations',
    'dest.sub':         'Tous les pays couverts — budgets quotidiens réels, conseils honnêtes.',
    'dest.search':      'Rechercher une destination…',
    'dest.filter.all':  'Toutes les régions',
    # Gear
    'gear.title':       'Matériel & Ressources',
    'gear.sub':         'Tout ce que j\'utilise vraiment — testé dans 48 pays.',
    # Newsletter
    'nl.title':         'Recevez les meilleures offres',
    'nl.sub':           'Conseils budget, bons plans vols et avis honnêtes chaque semaine. Zéro spam.',
    'nl.placeholder':   'votre@email.com',
    'nl.button':        'S\'abonner',
    # General
    'loading':          'Chargement…',
    'read_more':        'Lire le guide →',
    'per_day':          '/jour',
    'min_read':         'min de lecture',
    'guides':           'guides',
    'back_to_blog':     '← Retour au blog',
},

# ══ SPANISH ══════════════════════════════════════════
'es': {
    # Nav
    'nav.home':         'Inicio',
    'nav.destinations': 'Destinos',
    'nav.blog':         'Blog',
    'nav.gear':         'Equipaje',
    'nav.about':        'Acerca de',
    'nav.contact':      'Contacto',
    'nav.search':       'Buscar',
    # Hero
    'hero.eyebrow':     'Viajes con presupuesto real',
    'hero.h1a':         'Conoce el mundo',
    'hero.h1b':         'sin',
    'hero.h1em':        'gastar de más',
    'hero.h1c':         '',
    'hero.sub':         'Guías honestas, precios reales y ofertas seleccionadas de 48 países con presupuesto ajustado.',
    'hero.cta1':        'Explorar destinos',
    'hero.cta2':        'Leer el blog',
    # Sections
    'section.featured': 'Guías destacadas',
    'section.top_dest': 'Destinos principales',
    'section.viewall':  'Ver todo →',
    # Blog
    'blog.title':       'El Blog',
    'blog.sub':         'Historias reales, costos honestos y consejos prácticos desde el camino.',
    'blog.cat.all':     'Todos los artículos',
    'blog.cat.budget':  'Guías de presupuesto',
    'blog.cat.flights': 'Ofertas de vuelos',
    'blog.cat.gear':    'Reseñas de equipo',
    'blog.cat.tips':    'Consejos de viaje',
    'blog.cat.city':    'Guías de ciudad',
    # Destinations
    'dest.title':       'Explorar destinos',
    'dest.sub':         'Todos los países cubiertos — presupuestos diarios reales, consejos honestos.',
    'dest.search':      'Buscar destinos…',
    'dest.filter.all':  'Todas las regiones',
    # Gear
    'gear.title':       'Equipo y Recursos',
    'gear.sub':         'Todo lo que realmente uso — probado en 48 países.',
    # Newsletter
    'nl.title':         'Recibe las mejores ofertas',
    'nl.sub':           'Consejos de presupuesto, ofertas de vuelos y reseñas honestas cada semana.',
    'nl.placeholder':   'tu@email.com',
    'nl.button':        'Suscribirse',
    # General
    'loading':          'Cargando…',
    'read_more':        'Leer guía →',
    'per_day':          '/día',
    'min_read':         'min de lectura',
    'guides':           'guías',
    'back_to_blog':     '← Volver al blog',
},

}

SUPPORTED = list(TRANSLATIONS.keys())


@i18n_bp.route('/<lang>', methods=['GET'])
def get_translations(lang):
    lang = lang.lower().strip()
    if lang not in TRANSLATIONS:
        lang = 'en'
    return jsonify(
        lang         = lang,
        supported    = SUPPORTED,
        translations = TRANSLATIONS[lang],
    )


@i18n_bp.route('/supported', methods=['GET'])
def supported_languages():
    return jsonify(languages=[
        {'code': 'en', 'name': 'English',  'flag': '🇬🇧'},
        {'code': 'fr', 'name': 'Français', 'flag': '🇫🇷'},
        {'code': 'es', 'name': 'Español',  'flag': '🇪🇸'},
    ])
