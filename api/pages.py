"""
WanderCheap — Page serving + SEO routes
Handles both static HTML pages and dynamic post rendering from DB.
"""
import os, re
from datetime import datetime
from flask import Blueprint, send_from_directory, Response, abort, current_app
from db import query

pages_bp = Blueprint('pages', __name__)
BASE_URL  = 'https://wandercheap.com'

def STATIC():
    return current_app.static_folder

def _send(filename, subdir=None):
    folder = os.path.join(STATIC(), subdir) if subdir else STATIC()
    full   = os.path.join(folder, filename)
    if not os.path.exists(full):
        abort(404)
    return send_from_directory(folder, filename)

# Slug → static file map (pre-written posts)
STATIC_POST_MAP = {
    'thailand-on-30-dollars':   'post-thailand.html',
    'how-i-find-200-flights':   'post-flights.html',
    'lisbon-under-55':          'post-lisbon.html',
    'colombia-on-35':           'post-colombia.html',
    'georgia-22-dollars':       'post-georgia.html',
    'travel-insurance-2025':    'post-insurance.html',
    'airalo-esim-vs-local-sim': 'post-esim.html',
    # short aliases
    'thailand':  'post-thailand.html',
    'flights':   'post-flights.html',
    'lisbon':    'post-lisbon.html',
    'colombia':  'post-colombia.html',
    'georgia':   'post-georgia.html',
    'insurance': 'post-insurance.html',
    'esim':      'post-esim.html',
}

# ── Static pages ───────────────────────────────────────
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

@pages_bp.route('/contact')
def contact():
    return _send_or_dynamic_page('contact')

@pages_bp.route('/search')
def search():
    return _send_or_dynamic_page('search')

@pages_bp.route('/privacy')
def privacy():
    return _render_simple_page('Privacy Policy & Disclosure', _privacy_content())

@pages_bp.route('/admin')
@pages_bp.route('/admin/')
def admin_panel():
    return send_from_directory(os.path.join(STATIC(), 'admin'), 'index.html')

# ── Post routing ───────────────────────────────────────
@pages_bp.route('/post/<slug>')
def post(slug):
    # 1. Try static file first
    if slug in STATIC_POST_MAP:
        fname = STATIC_POST_MAP[slug]
        fpath = os.path.join(STATIC(), 'pages', fname)
        if os.path.exists(fpath):
            return send_from_directory(os.path.join(STATIC(), 'pages'), fname)

    # 2. Try DB (posts written from admin dashboard)
    post_data = query(
        "SELECT * FROM posts WHERE slug = ? AND published = 1", (slug,), one=True
    )
    if post_data:
        return Response(_render_post(post_data), mimetype='text/html')

    abort(404)

from flask import redirect
@pages_bp.route('/pages/<filename>')
def legacy_page(filename):
    reverse = {v: k for k, v in STATIC_POST_MAP.items()}
    slug = reverse.get(filename, filename.replace('post-','').replace('.html',''))
    return redirect(f'/post/{slug}', 301)

# ── Dynamic renderers ──────────────────────────────────
def _shell(title, meta_desc, body_html, canonical='', og_type='website'):
    """Wraps any content in the full site shell (nav, footer, CSS)."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="{meta_desc[:160]}">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{BASE_URL}{canonical}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{meta_desc[:200]}">
<meta property="og:url" content="{BASE_URL}{canonical}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="WanderCheap">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/static/img/favicon.ico" type="image/x-icon">
<link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
<a href="#main-content" class="skip-link">Skip to content</a>
<nav id="main-nav">
  <a class="logo" href="/"><div>Wander<span>Cheap</span><small>Budget Travel Blog</small></div></a>
  <ul class="nav-links">
    <li><a href="/">Home</a></li>
    <li><a href="/destinations">Destinations</a></li>
    <li><a href="/blog">Blog</a></li>
    <li><a href="/gear">Gear</a></li>
    <li><a href="/about">About</a></li>
    <li><a href="/contact" class="nav-cta">Contact</a></li>
  </ul>
  <div class="nav-ham" onclick="toggleMobile()"><span></span><span></span><span></span></div>
</nav>
<div class="mobile-menu" id="mobile-menu">
  <a href="/">Home</a><a href="/destinations">Destinations</a>
  <a href="/blog">Blog</a><a href="/gear">Gear</a>
  <a href="/about">About</a><a href="/contact">Contact</a>
</div>
<div id="main-content">
{body_html}
</div>
{_footer_html()}
<div class="scroll-top" id="scroll-top">↑</div>
<div id="cookie-banner" style="display:none;position:fixed;bottom:0;left:0;right:0;background:#012A4A;color:rgba(255,255,255,.85);padding:1rem 2rem;display:flex;align-items:center;justify-content:space-between;gap:1rem;z-index:800;flex-wrap:wrap;border-top:2px solid #FFD166">
  <p style="font-size:.82rem;margin:0">🍪 This site uses cookies for analytics. <a href="/privacy" style="color:#48CAE4">Privacy Policy</a></p>
  <button onclick="acceptCookies()" style="background:#FF4757;color:#fff;border:none;padding:8px 20px;border-radius:6px;cursor:pointer;font-size:.82rem;font-weight:600;white-space:nowrap">Accept & Close</button>
</div>
<script src="/static/js/main.js"></script>
<script src="/static/js/api.js"></script>
<script>
if (!localStorage.getItem('wc_cookies_ok')) {{
  document.getElementById('cookie-banner').style.display = 'flex';
}}
function acceptCookies() {{
  localStorage.setItem('wc_cookies_ok', '1');
  document.getElementById('cookie-banner').style.display = 'none';
}}
</script>
</body></html>"""


def _render_post(p):
    """Render a DB post as a full HTML page."""
    slug     = p['slug']
    title    = p['title']
    subtitle = p.get('subtitle', '')
    category = p.get('category', 'tips')
    author   = p.get('author', 'Brandon')
    read_min = p.get('read_minutes', 5)
    excerpt  = p.get('excerpt', '')
    body     = p.get('body_html', '<p>Coming soon.</p>')
    date_raw = p.get('created_at', '')
    emoji    = p.get('emoji', '✈️')
    budget   = p.get('daily_budget', '')

    try:
        date_fmt = datetime.strptime(date_raw[:10], '%Y-%m-%d').strftime('%B %d, %Y')
    except Exception:
        date_fmt = date_raw[:10]

    # Related posts
    related = query(
        """SELECT slug, title, emoji, category, excerpt
           FROM posts WHERE category=? AND slug!=? AND published=1
           ORDER BY featured DESC LIMIT 3""",
        (category, slug)
    )
    related_html = ''
    if related:
        cards = ''.join(f"""
        <a href="/post/{r['slug']}" class="card" style="text-decoration:none">
          <div class="card-img">{r['emoji']}</div>
          <div class="card-body">
            <span class="card-tag">{r['category'].title()}</span>
            <h3>{r['title']}</h3>
            <p>{r['excerpt'][:100]}…</p>
          </div>
        </a>""" for r in related)
        related_html = f"""
        <div class="section">
          <div class="section-head"><h2>More <em>Guides</em></h2></div>
          <div class="cards-grid">{cards}</div>
        </div>"""

    body_html = f"""
<div class="read-progress" id="read-progress"></div>
<a class="post-back" href="/blog">← Back to Blog</a>
<div class="post-hero fade-in">
  <div class="post-hero-meta">
    <span class="post-cat-tag">{category.title()}</span>
    <span class="post-read-time">{read_min} min read · {date_fmt}</span>
    {f'<span class="post-cat-tag" style="background:var(--seafoam);color:var(--ink)">{budget}</span>' if budget else ''}
  </div>
  <h1>{title}</h1>
  {f'<p class="post-hero-sub">{subtitle}</p>' if subtitle else ''}
  {f'<p class="post-hero-sub">{excerpt}</p>' if excerpt and not subtitle else ''}
  <div class="post-author">
    <div class="post-author-avatar">{author[0].upper()}</div>
    <div><strong>{author}</strong><span>WanderCheap · Budget traveller since 2019</span></div>
  </div>
</div>
<div class="post-body-wrap">
  <article class="post-body">
    {body}
  </article>
  <aside class="post-sidebar">
    <div class="psw"><h4>In this post</h4><p style="font-size:.8rem;color:var(--smoke)">Use the headings to jump to any section.</p></div>
    <div class="psw dark">
      <h4>Cheapest flights</h4>
      <p>Kiwi.com multi-airline routes — often $100+ cheaper than standard search.</p>
      <a href="https://kiwi.tpo.lu/x91Fgm03" target="_blank" rel="noopener" class="btn btn-primary btn-full btn-sm">Search Kiwi.com →</a>
    </div>
    <div class="psw dark">
      <h4>eSIM from $5 — Airalo</h4>
      <p>Buy before you fly, connected the moment you land in 190+ countries.</p>
      <a href="https://airalo.tpo.lu/fCHtQrfe" target="_blank" rel="noopener" class="btn btn-primary btn-full btn-sm">Get Airalo eSIM →</a>
    </div>
  </aside>
</div>
{related_html}
<div class="post-signup">
  <h2>Want more guides like this?</h2>
  <p>Weekly budget breakdowns, flight deals, and honest reviews.</p>
  <div class="post-signup-form">
    <input type="email" id="ps-email" placeholder="your@email.com">
    <button class="btn btn-primary" onclick="subscribeNewsletter('post')">Subscribe</button>
  </div>
  <p class="post-signup-note">Join 4,200+ budget travellers. Unsubscribe anytime.</p>
</div>"""

    full_title = f"{title} | WanderCheap"
    return _shell(full_title, excerpt or subtitle, body_html, f'/post/{slug}', 'article')


def _render_simple_page(title, body_content):
    return Response(_shell(
        f"{title} | WanderCheap", title, body_content, ''
    ), mimetype='text/html')


def _send_or_dynamic_page(name):
    # Check if a static file exists
    fpath = os.path.join(STATIC(), f'{name}.html')
    if os.path.exists(fpath):
        return _send(f'{name}.html')
    # Otherwise render dynamic
    if name == 'contact':
        return Response(_shell(
            'Contact Brandon | WanderCheap',
            'Send Brandon a message — destination questions, partnerships, or just saying hi.',
            _contact_content(),
            '/contact'
        ), mimetype='text/html')
    if name == 'search':
        return Response(_shell(
            'Search | WanderCheap',
            'Search all budget travel guides, destination tips, and gear reviews on WanderCheap.',
            _search_content(),
            '/search'
        ), mimetype='text/html')
    abort(404)


def _contact_content():
    return """
<div class="post-hero fade-in" style="min-height:auto;padding-bottom:3rem">
  <div class="post-hero-meta"><span class="post-cat-tag">Get in Touch</span></div>
  <h1>Say <em style="color:var(--sun);font-style:italic;font-weight:300">hello</em></h1>
  <p class="post-hero-sub">Questions about a destination, trip planning, partnerships, or just want to share your travel story — I read every single message.</p>
</div>
<div id="contact-form-container"></div>"""


def _search_content():
    return """
<div class="dest-hero fade-in">
  <h1>Search <em>WanderCheap</em></h1>
  <p>Find budget guides, destination tips, gear reviews, and flight tricks.</p>
</div>
<div style="max-width:800px;margin:3rem auto;padding:0 2rem">
  <div class="dest-search" style="border-radius:12px;padding:1rem 1.5rem;margin-bottom:2rem;border:2px solid var(--border)">
    <span style="font-size:1.2rem">🔍</span>
    <input type="text" id="global-search" placeholder="Search destinations, guides, gear…"
           style="font-size:1rem;width:100%"
           oninput="runSearch(this.value)">
  </div>
  <div id="search-results"></div>
</div>
<script>
let _allPosts = [], _allDests = [];
async function loadSearchData() {
  const [pr, dr] = await Promise.all([
    fetch('/api/posts').then(r=>r.json()),
    fetch('/api/destinations').then(r=>r.json()),
  ]);
  _allPosts = pr.results || [];
  _allDests = dr.results || [];
}
function runSearch(q) {
  q = q.toLowerCase().trim();
  const el = document.getElementById('search-results');
  if (!q) { el.innerHTML = ''; return; }
  const posts = _allPosts.filter(p =>
    p.title.toLowerCase().includes(q) ||
    (p.excerpt||'').toLowerCase().includes(q) ||
    (p.category||'').toLowerCase().includes(q) ||
    (p.country||'').toLowerCase().includes(q)
  );
  const dests = _allDests.filter(d =>
    d.name.toLowerCase().includes(q) ||
    (d.region||'').toLowerCase().includes(q) ||
    (d.description||'').toLowerCase().includes(q)
  );
  if (!posts.length && !dests.length) {
    el.innerHTML = '<div class="empty"><div class="empty-icon">🔍</div><p>No results for <strong>"'+q+'"</strong>. Try a destination name or topic.</p></div>';
    return;
  }
  let html = '';
  if (dests.length) {
    html += '<h3 style="font-family:Fraunces,serif;font-size:1.3rem;margin-bottom:1rem;color:var(--ink)">Destinations</h3>';
    html += '<div class="cards-grid" style="margin-bottom:2rem">' +
      dests.map(d=>`<a href="/destinations" class="card" style="text-decoration:none">
        <div class="card-img">${d.emoji||'🌍'}</div>
        <div class="card-body"><h3>${d.name}</h3><p>${d.description||''}</p>
        <div class="card-meta"><span class="card-tag">${d.region}</span><span>${d.daily_budget||''}</span></div></div>
      </a>`).join('') + '</div>';
  }
  if (posts.length) {
    html += '<h3 style="font-family:Fraunces,serif;font-size:1.3rem;margin-bottom:1rem;color:var(--ink)">Blog Posts</h3>';
    html += posts.map(p=>`<a href="/post/${p.slug}" class="post-item" style="display:grid;grid-template-columns:80px 1fr;gap:1rem;text-decoration:none;padding:1rem;border-bottom:1px solid var(--border);border-radius:8px;transition:background .15s" onmouseover="this.style.background='var(--surface-2)'" onmouseout="this.style.background=''">
      <div class="post-thumb">${p.emoji||'✈️'}</div>
      <div><p class="post-cat-label">${p.category||''}</p><h3 style="font-family:Fraunces,serif;font-size:1rem;color:var(--ink);margin-bottom:.3rem">${p.title}</h3><p style="font-size:.82rem;color:var(--smoke)">${(p.excerpt||'').slice(0,120)}…</p></div>
    </a>`).join('');
  }
  el.innerHTML = html;
}
loadSearchData();
</script>"""


def _footer_html():
    return """
<div class="social-footer">
  <p class="social-footer-label">Follow Brandon on</p>
  <div class="social-links">
    <a href="YOUR_INSTAGRAM_URL" target="_blank" rel="noopener" class="social-link instagram"><span class="sicon">📸</span><span>Instagram</span></a>
    <a href="YOUR_YOUTUBE_URL"   target="_blank" rel="noopener" class="social-link youtube"><span class="sicon">▶</span><span>YouTube</span></a>
    <a href="YOUR_TIKTOK_URL"    target="_blank" rel="noopener" class="social-link tiktok"><span class="sicon">🎵</span><span>TikTok</span></a>
    <a href="YOUR_TWITTER_URL"   target="_blank" rel="noopener" class="social-link twitter"><span class="sicon">𝕏</span><span>Twitter / X</span></a>
    <a href="YOUR_PINTEREST_URL" target="_blank" rel="noopener" class="social-link pinterest"><span class="sicon">📌</span><span>Pinterest</span></a>
    <a href="YOUR_FACEBOOK_URL"  target="_blank" rel="noopener" class="social-link facebook"><span class="sicon">f</span><span>Facebook</span></a>
  </div>
  <p class="social-footer-tagline">Real budget travel every week 🌍 · <a href="mailto:hello@wandercheap.com">hello@wandercheap.com</a></p>
</div>
<footer>
  <div>
    <div class="footer-logo">Wander<span>Cheap</span></div>
    <p>Honest budget travel since 2019. Real costs, zero fluff.</p>
  </div>
  <div><h4>Explore</h4><ul>
    <li onclick="location.href='/destinations'">Destinations</li>
    <li onclick="location.href='/blog'">Blog</li>
    <li onclick="location.href='/gear'">Gear &amp; Resources</li>
  </ul></div>
  <div><h4>Info</h4><ul>
    <li onclick="location.href='/about'">About Brandon</li>
    <li onclick="location.href='/contact'">Contact</li>
    <li onclick="location.href='/privacy'">Privacy &amp; Disclosure</li>
    <li onclick="location.href='/search'">Search</li>
  </ul></div>
  <div><h4>Tools Used</h4><ul>
    <li><a href="https://kiwi.tpo.lu/x91Fgm03"               target="_blank">Kiwi.com Flights</a></li>
    <li><a href="https://www.trip.com/t/D7h96HY9wT2"          target="_blank">Trip.com Hotels</a></li>
    <li><a href="https://airalo.tpo.lu/fCHtQrfe"              target="_blank">Airalo eSIM</a></li>
    <li><a href="https://klook.tpo.lu/xh2cAmGk"               target="_blank">Klook Activities</a></li>
  </ul></div>
</footer>
<div class="footer-bottom">© 2025 WanderCheap · <a href="/privacy">Disclosure</a> · Built with ❤ on the road</div>"""


def _privacy_content():
    return """
<div class="post-hero fade-in" style="min-height:auto;padding-bottom:3rem">
  <div class="post-hero-meta"><span class="post-cat-tag">Legal</span></div>
  <h1>Privacy Policy &amp; <em style="color:var(--sun);font-style:italic;font-weight:300">Disclosure</em></h1>
  <p class="post-hero-sub">Last updated: January 2025</p>
</div>
<div class="about-body">
  <h2>Affiliate Disclosure</h2>
  <p>WanderCheap participates in affiliate programmes. Some links on this site are affiliate links — if you click them and make a purchase, I earn a small commission at <strong>no extra cost to you</strong>. I only recommend products and services I personally use and trust.</p>
  <p>Current partners include: Kiwi.com, Trip.com, Klook, Airalo, NordVPN, and AirHelp. Every recommendation is based on genuine personal experience.</p>

  <h2>What Data We Collect</h2>
  <p>When you subscribe to the newsletter, we store your email address to send you travel content. You can unsubscribe at any time. When you use the contact form, your message is stored so I can reply to you.</p>
  <p>This site uses Google Analytics to understand how visitors find and use the content. GA4 collects anonymised usage data including pages visited and approximate location (country level). No personally identifying information is shared with Google Analytics.</p>

  <h2>Cookies</h2>
  <p>Google Analytics uses cookies to distinguish visitors. We show a cookie consent banner on your first visit. You can decline analytics tracking by not accepting the banner — the site works fully without it.</p>

  <h2>Your Rights</h2>
  <p>You can request deletion of your email from our newsletter list at any time by emailing <a href="mailto:hello@wandercheap.com">hello@wandercheap.com</a>. EU/UK visitors have rights under GDPR including access, rectification, and erasure of personal data.</p>

  <h2>Contact</h2>
  <p>For any privacy-related questions: <a href="mailto:hello@wandercheap.com">hello@wandercheap.com</a></p>
</div>"""


# ── Sitemap ────────────────────────────────────────────
@pages_bp.route('/sitemap.xml')
def sitemap():
    posts = query(
        "SELECT slug, updated_at FROM posts WHERE published=1 ORDER BY updated_at DESC"
    )
    destinations = query("SELECT slug FROM destinations")
    today = datetime.utcnow().strftime('%Y-%m-%d')

    static_pages = [
        ('/', '1.0', 'daily'),
        ('/blog', '0.9', 'daily'),
        ('/destinations', '0.8', 'weekly'),
        ('/gear', '0.7', 'weekly'),
        ('/about', '0.5', 'monthly'),
        ('/contact', '0.4', 'yearly'),
        ('/privacy', '0.3', 'yearly'),
        ('/search', '0.4', 'monthly'),
    ]

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']

    for path, priority, freq in static_pages:
        lines.append(f'  <url><loc>{BASE_URL}{path}</loc><lastmod>{today}</lastmod><changefreq>{freq}</changefreq><priority>{priority}</priority></url>')

    for p in posts:
        date = (p['updated_at'] or today)[:10]
        lines.append(f'  <url><loc>{BASE_URL}/post/{p["slug"]}</loc><lastmod>{date}</lastmod><changefreq>monthly</changefreq><priority>0.8</priority></url>')

    for d in destinations:
        lines.append(f'  <url><loc>{BASE_URL}/destinations/{d["slug"]}</loc><lastmod>{today}</lastmod><changefreq>monthly</changefreq><priority>0.6</priority></url>')

    lines.append('</urlset>')
    return Response('\n'.join(lines), mimetype='application/xml')


# ── Robots ─────────────────────────────────────────────
@pages_bp.route('/robots.txt')
def robots():
    return Response(
        f"User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /admin/\n\nSitemap: {BASE_URL}/sitemap.xml\n",
        mimetype='text/plain'
    )


# ── Custom 404 ─────────────────────────────────────────
@pages_bp.app_errorhandler(404)
def not_found(e):
    html = _shell(
        '404 — Page Not Found | WanderCheap',
        'This page does not exist.',
        """<div style="min-height:60vh;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:4rem 2rem">
          <div style="font-size:5rem;margin-bottom:1rem">🗺️</div>
          <h1 style="font-family:Fraunces,serif;font-size:3rem;color:var(--ink);margin-bottom:.5rem">Lost?</h1>
          <p style="color:var(--smoke);font-size:1.05rem;margin-bottom:2rem;max-width:400px">This page doesn't exist — but 48 countries worth of budget travel guides do.</p>
          <div style="display:flex;gap:1rem;flex-wrap:wrap;justify-content:center">
            <a href="/blog" class="btn btn-primary">Browse the Blog</a>
            <a href="/destinations" class="btn btn-ghost">Explore Destinations</a>
          </div>
        </div>""", '/', 'website')
    return Response(html, status=404, mimetype='text/html')
