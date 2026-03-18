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

    author_initial = (author or 'B')[0].upper()

    # Cover media
    thumb   = p.get('thumbnail_url', '') or ''
    vid     = p.get('cover_video', '') or ''
    if vid:
        cover_media = f'<video src="{vid}" autoplay muted loop playsinline class="post-hero-video"></video>'
    elif thumb:
        cover_media = f'<img src="{thumb}" alt="{title}" class="post-hero-image" loading="eager">'
    else:
        cover_media = ''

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
    <div class="post-author-avatar">{author_initial}</div>
    <div><strong>{author}</strong><span>WanderCheap · Budget traveller since 2019</span></div>
  </div>
</div>
{cover_media}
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
    body_html  = body_html.format(
        author=author, author_initial=author_initial,
        cover_media=cover_media
    )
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
<footer class="site-footer" id="site-footer">

  <!-- Newsletter strip -->
  <div class="footer-nl">
    <div class="footer-nl-text">
      <h3>Get the best deals in your inbox</h3>
      <p>Weekly budget guides, flight deals, and honest reviews. No spam — ever.</p>
    </div>
    <div class="footer-nl-form">
      <input type="email" id="footer-email" placeholder="your@email.com">
      <button onclick="subscribeNewsletter('footer')">Subscribe</button>
    </div>
  </div>

  <!-- Main grid -->
  <div class="footer-main">
    <div class="footer-brand">
      <div class="footer-logo">Wander<span>Cheap</span></div>
      <p>Honest budget travel guides since 2019. Real costs, real experiences, zero fluff.</p>
      <a class="footer-brand-email" href="mailto:hello@wandercheap.com">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/></svg>
        <span id="footer-email-display">hello@wandercheap.com</span>
      </a>
    </div>
    <div class="footer-col">
      <h4>Explore</h4>
      <ul>
        <li onclick="location.href='/destinations'">All Destinations</li>
        <li onclick="location.href='/destinations'">Asia</li>
        <li onclick="location.href='/destinations'">Europe</li>
        <li onclick="location.href='/destinations'">Americas</li>
        <li onclick="location.href='/destinations'">Caucasus</li>
      </ul>
    </div>
    <div class="footer-col">
      <h4>Blog</h4>
      <ul>
        <li onclick="location.href='/blog'">All Posts</li>
        <li onclick="location.href='/blog'">Budget Guides</li>
        <li onclick="location.href='/blog'">Flight Deals</li>
        <li onclick="location.href='/blog'">City Guides</li>
        <li onclick="location.href='/gear'">Gear &amp; Resources</li>
      </ul>
    </div>
    <div class="footer-col">
      <h4>Tools</h4>
      <ul>
        <li onclick="location.href='/about'">About</li>
        <li onclick="location.href='/contact'">Contact</li>
        <li onclick="location.href='/search'">Search</li>
        <li onclick="location.href='/privacy'">Privacy &amp; Disclosure</li>
      </ul>
    </div>
  </div>

  <!-- Social bar - populated by JS from API -->
  <div class="footer-social" id="footer-social-bar" style="display:none">
    <span class="footer-social-label">Follow along</span>
    <div class="footer-social-links" id="footer-social-links"></div>
  </div>

  <!-- Bottom bar -->
  <div class="footer-bottom">
    <div class="footer-bottom-left">
      &copy; <span id="footer-year">2025</span> WanderCheap &mdash; Budget travel for real people
    </div>
    <div class="footer-bottom-links">
      <a href="/privacy">Privacy &amp; Disclosure</a>
      <a href="/sitemap.xml">Sitemap</a>
      <a href="/about">About</a>
    </div>
  </div>

</footer>

<script>
/* ── Footer social links from API ── */
(async function initFooter() {
  document.getElementById('footer-year').textContent = new Date().getFullYear();
  try {
    const res  = await fetch('/api/settings/public');
    const s    = await res.json();  // flat object, no .settings wrapper

    if (s.author_email) {
      const el = document.getElementById('footer-email-display');
      const lk = el?.closest('a');
      if (el) el.textContent = s.author_email;
      if (lk) lk.href = 'mailto:' + s.author_email;
    }

    const socials = [
      { key: 'social_instagram', label: 'Instagram', icon: '<path d="M16 11.37A4 4 0 1112.63 8 4 4 0 0116 11.37z"/><line x1="17.5" y1="6.5" x2="17.51" y2="6.5"/><rect x="2" y="2" width="20" height="20" rx="5" ry="5"/>' },
      { key: 'social_youtube',   label: 'YouTube',   icon: '<path d="M22.54 6.42a2.78 2.78 0 00-1.95-1.96C18.88 4 12 4 12 4s-6.88 0-8.59.46a2.78 2.78 0 00-1.95 1.96A29 29 0 001 12a29 29 0 00.46 5.58A2.78 2.78 0 003.41 19.6C5.12 20 12 20 12 20s6.88 0 8.59-.46a2.78 2.78 0 001.95-1.95A29 29 0 0023 12a29 29 0 00-.46-5.58z"/><polygon points="9.75 15.02 15.5 12 9.75 8.98 9.75 15.02"/>' },
      { key: 'social_tiktok',    label: 'TikTok',    icon: '<path d="M9 12a4 4 0 104 4V4a5 5 0 005 5"/>' },
      { key: 'social_twitter',   label: 'X / Twitter', icon: '<path d="M23 3a10.9 10.9 0 01-3.14 1.53 4.48 4.48 0 00-7.86 3v1A10.66 10.66 0 013 4s-4 9 5 13a11.64 11.64 0 01-7 2c9 5 20 0 20-11.5a4.5 4.5 0 00-.08-.83A7.72 7.72 0 0023 3z"/>' },
      { key: 'social_pinterest', label: 'Pinterest', icon: '<path d="M12 2C6.48 2 2 6.48 2 12c0 4.24 2.65 7.86 6.39 9.29-.09-.78-.17-1.98.04-2.83.18-.77 1.22-5.17 1.22-5.17s-.31-.63-.31-1.56c0-1.46.85-2.55 1.9-2.55.9 0 1.33.67 1.33 1.48 0 .9-.58 2.26-.87 3.51-.25 1.05.52 1.9 1.54 1.9 1.84 0 3.08-2.37 3.08-5.17 0-2.14-1.44-3.63-3.5-3.63-2.39 0-3.79 1.79-3.79 3.64 0 .72.28 1.49.62 1.91.07.08.08.15.06.24-.06.26-.2.84-.23.95-.04.15-.13.18-.3.11-1.13-.53-1.83-2.18-1.83-3.51 0-2.85 2.07-5.47 5.97-5.47 3.13 0 5.57 2.23 5.57 5.21 0 3.11-1.96 5.61-4.67 5.61-.91 0-1.77-.47-2.06-1.03l-.56 2.09c-.2.78-.75 1.75-1.12 2.34.85.26 1.74.4 2.67.4 5.52 0 10-4.48 10-10S17.52 2 12 2z"/>'},
      { key: 'social_facebook',  label: 'Facebook',  icon: '<path d="M18 2h-3a5 5 0 00-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 011-1h3z"/>' },
    ];

    const active = socials.filter(s2 => s[s2.key] && s[s2.key].startsWith('http'));
    if (active.length > 0) {
      const bar   = document.getElementById('footer-social-bar');
      const links = document.getElementById('footer-social-links');
      if (bar && links) {
        links.innerHTML = active.map(s2 => `
          <a href="${s[s2.key]}" target="_blank" rel="noopener" class="footer-social-link" aria-label="${s2.label}">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">${s2.icon}</svg>
            ${s2.label}
          </a>`).join('');
        bar.style.display = 'flex';
      }
    }
  } catch(e) {}
})();
</script>
"""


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



@pages_bp.route('/currency')
def currency_page():
    body = '''
<div class="dest-hero fade-in" style="min-height:auto;padding-bottom:3rem">
  <div class="post-hero-meta"><span class="post-cat-tag">Travel Tool</span></div>
  <h1>Currency <em style="color:var(--sun);font-style:italic;font-weight:300">Converter</em></h1>
  <p>Live exchange rates for 50+ currencies. Updated every 6 hours.</p>
</div>
<div class="about-body" style="max-width:900px">
  <div id="currency-converter"></div>
</div>'''
    return Response(_shell(
        'Currency Converter | WanderCheap',
        'Convert between 50+ currencies with live exchange rates. Essential for budget travellers.',
        body, '/currency'
    ), mimetype='text/html')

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
