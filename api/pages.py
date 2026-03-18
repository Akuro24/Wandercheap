"""
WanderCheap — Page serving + SEO routes
"""
import os
from datetime import datetime
from flask import Blueprint, send_from_directory, Response, abort, current_app
from db import query

pages_bp  = Blueprint('pages', __name__)
BASE_URL  = 'https://wandercheap.com'

# ── helpers ────────────────────────────────────────────
def STATIC():
    return current_app.static_folder

def _send(filename, subdir=None):
    folder = os.path.join(STATIC(), subdir) if subdir else STATIC()
    full   = os.path.join(folder, filename)
    if not os.path.exists(full):
        abort(404)
    return send_from_directory(folder, filename)

# ── Slug → filename map (blog post URLs) ───────────────
POST_SLUG_MAP = {
    'thailand-on-30-dollars':  'post-thailand.html',
    'how-i-find-200-flights':  'post-flights.html',
    'lisbon-under-55':         'post-lisbon.html',
    'colombia-on-35':          'post-colombia.html',
    'georgia-22-dollars':      'post-georgia.html',
    'travel-insurance-2025':   'post-insurance.html',
    'airalo-esim-vs-local-sim':'post-esim.html',
    # short aliases so old /pages/ links still work
    'thailand':   'post-thailand.html',
    'flights':    'post-flights.html',
    'lisbon':     'post-lisbon.html',
    'colombia':   'post-colombia.html',
    'georgia':    'post-georgia.html',
    'insurance':  'post-insurance.html',
    'esim':       'post-esim.html',
}

# ── Page routes ────────────────────────────────────────
@pages_bp.route('/')
def home():         return _send('index.html')

@pages_bp.route('/blog')
def blog():         return _send('blog.html')

@pages_bp.route('/destinations')
def destinations(): return _send('destinations.html')

@pages_bp.route('/gear')
def gear():         return _send('gear.html')

@pages_bp.route('/about')
def about():        return _send('about.html')

@pages_bp.route('/post/<slug>')
def post(slug):
    filename = POST_SLUG_MAP.get(slug)
    if not filename:
        abort(404)
    return _send(filename, subdir='pages')

# ── Legacy .html file redirects ────────────────────────
from flask import redirect
@pages_bp.route('/pages/<filename>')
def legacy_page(filename):
    # /pages/post-thailand.html → /post/thailand
    reverse = {v: k for k, v in POST_SLUG_MAP.items()
               if not any(c in k for c in ['-on-', '-under-', '-22-', '-vs-', 'how-i', 'travel-', 'airalo'])}
    slug = reverse.get(filename, filename.replace('post-','').replace('.html',''))
    return redirect(f'/post/{slug}', 301)

# ── Sitemap ────────────────────────────────────────────
@pages_bp.route('/sitemap.xml')
def sitemap():
    posts        = query("SELECT slug, updated_at FROM posts WHERE published=1 ORDER BY updated_at DESC")
    destinations = query("SELECT slug FROM destinations")
    today = datetime.utcnow().strftime('%Y-%m-%d')

    static_pages = [
        ('/',             '1.0', 'daily'),
        ('/blog',         '0.9', 'daily'),
        ('/destinations', '0.8', 'weekly'),
        ('/gear',         '0.7', 'weekly'),
        ('/about',        '0.5', 'monthly'),
    ]

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']

    for path, priority, freq in static_pages:
        lines.append(f'  <url><loc>{BASE_URL}{path}</loc>'
                     f'<lastmod>{today}</lastmod>'
                     f'<changefreq>{freq}</changefreq>'
                     f'<priority>{priority}</priority></url>')

    for p in posts:
        date = (p['updated_at'] or today)[:10]
        lines.append(f'  <url><loc>{BASE_URL}/post/{p["slug"]}</loc>'
                     f'<lastmod>{date}</lastmod>'
                     f'<changefreq>monthly</changefreq>'
                     f'<priority>0.8</priority></url>')

    for d in destinations:
        lines.append(f'  <url><loc>{BASE_URL}/destinations/{d["slug"]}</loc>'
                     f'<lastmod>{today}</lastmod>'
                     f'<changefreq>monthly</changefreq>'
                     f'<priority>0.6</priority></url>')

    lines.append('</urlset>')
    return Response('\n'.join(lines), mimetype='application/xml')

# ── Robots ─────────────────────────────────────────────
@pages_bp.route('/robots.txt')
def robots():
    return Response(
        f"User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: {BASE_URL}/sitemap.xml\n",
        mimetype='text/plain'
    )

@pages_bp.route('/admin')
@pages_bp.route('/admin/')
def admin_panel():
    return send_from_directory(
        os.path.join(STATIC(), 'admin'), 'index.html'
    )
