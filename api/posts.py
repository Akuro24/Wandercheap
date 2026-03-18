"""
/api/posts — Blog post CRUD + SEO helpers
GET    /api/posts              list (filter: category, region, featured, q)
GET    /api/posts/<slug>       single post + SEO meta
POST   /api/posts/<slug>/view  increment view counter
"""
from flask import Blueprint, request, jsonify
from database.db import query, mutate

posts_bp = Blueprint('posts', __name__)


def _seo_meta(post, base_url='https://wandercheap.com'):
    """Build Open Graph + Twitter Card meta dict for a post."""
    url = f"{base_url}/post/{post['slug']}"
    return {
        'title':          f"{post['title']} | WanderCheap",
        'description':    post.get('excerpt', '')[:160],
        'canonical':      url,
        'og_title':       post['title'],
        'og_description': post.get('excerpt', '')[:200],
        'og_url':         url,
        'og_type':        'article',
        'og_image':       f"{base_url}/static/img/og/{post['slug']}.jpg",
        'twitter_card':   'summary_large_image',
        'twitter_title':  post['title'],
        'article_author': post.get('author', 'Brandon'),
        'article_published': post.get('created_at', ''),
        'article_modified':  post.get('updated_at', ''),
        'article_section':   post.get('category', ''),
    }


@posts_bp.route('', methods=['GET'])
def list_posts():
    category = request.args.get('category', '')
    region   = request.args.get('region', '')
    featured = request.args.get('featured', '')
    q        = request.args.get('q', '').strip()
    limit    = min(int(request.args.get('limit', 20)), 100)
    offset   = int(request.args.get('offset', 0))

    conditions = ["published = 1"]
    params     = []

    if category:
        conditions.append("category = ?"); params.append(category)
    if region:
        conditions.append("region = ?");   params.append(region)
    if featured:
        conditions.append("featured = 1")
    if q:
        conditions.append("(title LIKE ? OR excerpt LIKE ?)")
        params += [f'%{q}%', f'%{q}%']

    where = " AND ".join(conditions)
    sql   = f"""
        SELECT id, slug, title, subtitle, category, region, country,
               emoji, thumbnail_url, author, read_minutes, excerpt, daily_budget,
               featured, views, created_at
        FROM posts
        WHERE {where}
        ORDER BY featured DESC, created_at DESC
        LIMIT ? OFFSET ?
    """
    params += [limit, offset]

    total = query(f"SELECT COUNT(*) as n FROM posts WHERE {where}", params[:-2], one=True)
    posts = query(sql, params)

    return jsonify(
        total   = total['n'] if total else 0,
        offset  = offset,
        limit   = limit,
        results = posts
    )


@posts_bp.route('/<slug>', methods=['GET'])
def get_post(slug):
    post = query(
        "SELECT * FROM posts WHERE slug = ? AND published = 1",
        (slug,), one=True
    )
    if not post:
        return jsonify(error='Post not found'), 404

    # Related posts: same category, excluding self
    related = query(
        """SELECT slug, title, emoji, category, read_minutes, excerpt
           FROM posts
           WHERE category = ? AND slug != ? AND published = 1
           ORDER BY featured DESC, created_at DESC
           LIMIT 3""",
        (post['category'], slug)
    )

    return jsonify(
        post    = post,
        seo     = _seo_meta(post),
        related = related
    )


@posts_bp.route('/<slug>/view', methods=['POST'])
def increment_view(slug):
    mutate("UPDATE posts SET views = views + 1 WHERE slug = ?", (slug,))
    post = query("SELECT views FROM posts WHERE slug = ?", (slug,), one=True)
    return jsonify(views=post['views'] if post else 0)


@posts_bp.route('/sitemap', methods=['GET'])
def sitemap_data():
    """Return all published post slugs + dates for sitemap generation."""
    posts = query(
        "SELECT slug, updated_at FROM posts WHERE published = 1 ORDER BY updated_at DESC"
    )
    return jsonify(posts=posts)
