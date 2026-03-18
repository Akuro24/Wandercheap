"""
/admin/*  — Protected admin CRUD API
All routes require login_required decorator.

Posts        GET/POST /admin/posts
             GET/PUT/DELETE /admin/posts/<id>
             POST /admin/posts/<id>/publish
             POST /admin/posts/<id>/draft

Destinations GET/POST /admin/destinations
             GET/PUT/DELETE /admin/destinations/<id>

Gear         GET/POST /admin/gear
             GET/PUT/DELETE /admin/gear/<id>

Subscribers  GET /admin/subscribers
             DELETE /admin/subscribers/<id>

Messages     GET /admin/messages
             POST /admin/messages/<id>/read
             DELETE /admin/messages/<id>

Analytics    GET /admin/analytics/overview
             GET /admin/analytics/posts

Settings     GET/POST /admin/settings/credentials  (change password)
             GET /admin/settings/keys               (API keys)
             POST /admin/settings/keys

Utils        POST /admin/utils/backup               (download DB)
             POST /admin/utils/clear-cache          (flight cache)
             GET  /admin/utils/health
"""
import json
import re
import os
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file
from db import query, mutate
from api.auth import login_required

admin_bp = Blueprint('admin', __name__)


def _slug(title: str) -> str:
    """Generate URL slug from title."""
    s = title.lower().strip()
    s = re.sub(r'[^\w\s-]', '', s)
    s = re.sub(r'[\s_-]+', '-', s)
    return s[:80].strip('-')


# ════════════════════════════════════════════
#  POSTS
# ════════════════════════════════════════════

@admin_bp.route('/posts', methods=['GET'])
@login_required
def list_posts():
    status   = request.args.get('status', 'all')  # all|published|draft
    category = request.args.get('category', '')
    q        = request.args.get('q', '').strip()
    limit    = min(int(request.args.get('limit', 50)), 200)
    offset   = int(request.args.get('offset', 0))

    conds  = []
    params = []

    if status == 'published': conds.append('published = 1')
    if status == 'draft':     conds.append('published = 0')
    if category:
        conds.append('category = ?'); params.append(category)
    if q:
        conds.append('(title LIKE ? OR excerpt LIKE ?)')
        params += [f'%{q}%', f'%{q}%']

    where = ('WHERE ' + ' AND '.join(conds)) if conds else ''
    sql   = f"""
        SELECT id, slug, title, subtitle, category, region, country,
               emoji, author, read_minutes, excerpt, daily_budget,
               published, featured, views, created_at, updated_at
        FROM posts {where}
        ORDER BY created_at DESC
        LIMIT ? OFFSET ?
    """
    total  = query(f"SELECT COUNT(*) as n FROM posts {where}", params, one=True)
    posts  = query(sql, params + [limit, offset])
    return jsonify(total=total['n'] if total else 0, posts=posts)


@admin_bp.route('/posts', methods=['POST'])
@login_required
def create_post():
    d = request.get_json(silent=True) or {}

    title = d.get('title', '').strip()
    if not title:
        return jsonify(error='Title is required.'), 422

    slug = d.get('slug') or _slug(title)

    # Ensure slug is unique
    existing = query("SELECT id FROM posts WHERE slug = ?", (slug,), one=True)
    if existing:
        slug = f"{slug}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

    row_id = mutate("""
        INSERT INTO posts
            (slug, title, subtitle, category, region, country, emoji,
             thumbnail_url, cover_video, author, read_minutes, excerpt,
             body_html, daily_budget, published, featured)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        slug,
        title,
        d.get('subtitle', ''),
        d.get('category', 'tips'),
        d.get('region', ''),
        d.get('country', ''),
        d.get('emoji', '✈️'),
        d.get('thumbnail_url', ''),
        d.get('cover_video', ''),
        d.get('author', 'Brandon'),
        int(d.get('read_minutes', 5)),
        d.get('excerpt', ''),
        d.get('body_html', ''),
        d.get('daily_budget', ''),
        1 if d.get('published') else 0,
        1 if d.get('featured')  else 0,
    ))

    post = query("SELECT * FROM posts WHERE id = ?", (row_id,), one=True)
    return jsonify(success=True, post=post), 201


@admin_bp.route('/posts/<int:post_id>', methods=['GET'])
@login_required
def get_post(post_id):
    post = query("SELECT * FROM posts WHERE id = ?", (post_id,), one=True)
    if not post:
        return jsonify(error='Not found'), 404
    return jsonify(post=post)


@admin_bp.route('/posts/<int:post_id>', methods=['PUT'])
@login_required
def update_post(post_id):
    post = query("SELECT id FROM posts WHERE id = ?", (post_id,), one=True)
    if not post:
        return jsonify(error='Not found'), 404

    d = request.get_json(silent=True) or {}

    fields = []
    params = []
    allowed = [
        'title', 'subtitle', 'slug', 'category', 'region', 'country',
        'emoji', 'thumbnail_url', 'cover_video', 'author', 'read_minutes',
        'excerpt', 'body_html', 'daily_budget', 'published', 'featured'
    ]
    for key in allowed:
        if key in d:
            fields.append(f"{key} = ?")
            params.append(d[key])

    if not fields:
        return jsonify(error='No fields to update'), 400

    params.append(post_id)
    mutate(f"UPDATE posts SET {', '.join(fields)} WHERE id = ?", params)

    updated = query("SELECT * FROM posts WHERE id = ?", (post_id,), one=True)
    return jsonify(success=True, post=updated)


@admin_bp.route('/posts/<int:post_id>', methods=['DELETE'])
@login_required
def delete_post(post_id):
    post = query("SELECT title FROM posts WHERE id = ?", (post_id,), one=True)
    if not post:
        return jsonify(error='Not found'), 404
    mutate("DELETE FROM posts WHERE id = ?", (post_id,))
    return jsonify(success=True, deleted=post['title'])


@admin_bp.route('/posts/<int:post_id>/publish', methods=['POST'])
@login_required
def publish_post(post_id):
    mutate("UPDATE posts SET published = 1 WHERE id = ?", (post_id,))
    return jsonify(success=True, status='published')


@admin_bp.route('/posts/<int:post_id>/draft', methods=['POST'])
@login_required
def draft_post(post_id):
    mutate("UPDATE posts SET published = 0 WHERE id = ?", (post_id,))
    return jsonify(success=True, status='draft')


# ════════════════════════════════════════════
#  DESTINATIONS
# ════════════════════════════════════════════

@admin_bp.route('/destinations', methods=['GET'])
@login_required
def list_destinations():
    dests = query("SELECT * FROM destinations ORDER BY region, name")
    return jsonify(destinations=dests, total=len(dests))


@admin_bp.route('/destinations', methods=['POST'])
@login_required
def create_destination():
    d    = request.get_json(silent=True) or {}
    name = d.get('name', '').strip()
    if not name:
        return jsonify(error='Name is required'), 422

    slug = d.get('slug') or _slug(name)
    row_id = mutate("""
        INSERT INTO destinations
            (slug, name, country_code, region, emoji, image_url, daily_budget,
             budget_usd, description, guide_count, featured)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
    """, (
        slug, name,
        d.get('country_code', ''),
        d.get('region', 'asia'),
        d.get('emoji', '🌍'),
        d.get('image_url', ''),
        d.get('daily_budget', ''),
        int(d.get('budget_usd', 0)),
        d.get('description', ''),
        int(d.get('guide_count', 0)),
        1 if d.get('featured') else 0,
    ))
    dest = query("SELECT * FROM destinations WHERE id = ?", (row_id,), one=True)
    return jsonify(success=True, destination=dest), 201


@admin_bp.route('/destinations/<int:dest_id>', methods=['PUT'])
@login_required
def update_destination(dest_id):
    d = request.get_json(silent=True) or {}
    allowed = ['name', 'slug', 'country_code', 'region', 'emoji',
               'daily_budget', 'budget_usd', 'description', 'guide_count', 'featured']
    fields, params = [], []
    for key in allowed:
        if key in d:
            fields.append(f"{key} = ?")
            params.append(d[key])
    if not fields:
        return jsonify(error='Nothing to update'), 400
    params.append(dest_id)
    mutate(f"UPDATE destinations SET {', '.join(fields)} WHERE id = ?", params)
    updated = query("SELECT * FROM destinations WHERE id = ?", (dest_id,), one=True)
    return jsonify(success=True, destination=updated)


@admin_bp.route('/destinations/<int:dest_id>', methods=['DELETE'])
@login_required
def delete_destination(dest_id):
    d = query("SELECT name FROM destinations WHERE id = ?", (dest_id,), one=True)
    if not d:
        return jsonify(error='Not found'), 404
    mutate("DELETE FROM destinations WHERE id = ?", (dest_id,))
    return jsonify(success=True, deleted=d['name'])


# ════════════════════════════════════════════
#  GEAR ITEMS
# ════════════════════════════════════════════

@admin_bp.route('/gear', methods=['GET'])
@login_required
def list_gear():
    items = query("SELECT * FROM gear_items ORDER BY category, sort_order")
    return jsonify(items=items, total=len(items))


@admin_bp.route('/gear', methods=['POST'])
@login_required
def create_gear():
    d = request.get_json(silent=True) or {}
    row_id = mutate("""
        INSERT INTO gear_items
            (name, category, emoji, image_url, price_range, description,
             affiliate_url, affiliate_partner, rating, badge, badge_class, sort_order, active)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,1)
    """, (
        d.get('name', ''),
        d.get('category', 'bags'),
        d.get('emoji', '🎒'),
        d.get('image_url', ''),
        d.get('price_range', ''),
        d.get('description', ''),
        d.get('affiliate_url', ''),
        d.get('affiliate_partner', ''),
        float(d.get('rating', 4.5)),
        d.get('badge', ''),
        d.get('badge_class', ''),
        int(d.get('sort_order', 99)),
    ))
    item = query("SELECT * FROM gear_items WHERE id = ?", (row_id,), one=True)
    return jsonify(success=True, item=item), 201


@admin_bp.route('/gear/<int:item_id>', methods=['PUT'])
@login_required
def update_gear(item_id):
    d = request.get_json(silent=True) or {}
    allowed = ['name', 'category', 'emoji', 'image_url', 'price_range', 'description',
               'affiliate_url', 'affiliate_partner', 'rating',
               'badge', 'badge_class', 'sort_order', 'active']
    fields, params = [], []
    for key in allowed:
        if key in d:
            fields.append(f"{key} = ?"); params.append(d[key])
    if not fields:
        return jsonify(error='Nothing to update'), 400
    params.append(item_id)
    mutate(f"UPDATE gear_items SET {', '.join(fields)} WHERE id = ?", params)
    item = query("SELECT * FROM gear_items WHERE id = ?", (item_id,), one=True)
    return jsonify(success=True, item=item)


@admin_bp.route('/gear/<int:item_id>', methods=['DELETE'])
@login_required
def delete_gear(item_id):
    g = query("SELECT name FROM gear_items WHERE id = ?", (item_id,), one=True)
    if not g:
        return jsonify(error='Not found'), 404
    mutate("DELETE FROM gear_items WHERE id = ?", (item_id,))
    return jsonify(success=True, deleted=g['name'])


# ════════════════════════════════════════════
#  SUBSCRIBERS
# ════════════════════════════════════════════

@admin_bp.route('/subscribers', methods=['GET'])
@login_required
def list_subscribers():
    active_only = request.args.get('active', 'true') == 'true'
    where  = 'WHERE active = 1' if active_only else ''
    rows   = query(f"SELECT * FROM subscribers {where} ORDER BY created_at DESC LIMIT 500")
    totals = query("""
        SELECT
            COUNT(*) as total,
            SUM(active) as active,
            COUNT(*) - SUM(active) as unsubscribed
        FROM subscribers
    """, one=True)
    return jsonify(subscribers=rows, stats=totals)


@admin_bp.route('/subscribers/<int:sub_id>', methods=['DELETE'])
@login_required
def delete_subscriber(sub_id):
    mutate("UPDATE subscribers SET active = 0 WHERE id = ?", (sub_id,))
    return jsonify(success=True)


@admin_bp.route('/subscribers/export', methods=['GET'])
@login_required
def export_subscribers():
    """CSV export of active subscribers."""
    rows = query("SELECT email, name, source, created_at FROM subscribers WHERE active = 1 ORDER BY created_at DESC")
    lines = ['email,name,source,subscribed_at']
    for r in rows:
        lines.append(f"{r['email']},{r.get('name','')},{r.get('source','')},{r['created_at']}")
    csv = '\n'.join(lines)
    from flask import Response
    return Response(
        csv,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=subscribers.csv'}
    )


# ════════════════════════════════════════════
#  CONTACT MESSAGES
# ════════════════════════════════════════════

@admin_bp.route('/messages', methods=['GET'])
@login_required
def list_messages():
    unread_only = request.args.get('unread', 'false') == 'true'
    where  = 'WHERE read = 0' if unread_only else ''
    rows   = query(f"SELECT * FROM contact_messages {where} ORDER BY created_at DESC LIMIT 100")
    unread = query("SELECT COUNT(*) as n FROM contact_messages WHERE read = 0", one=True)
    return jsonify(messages=rows, unread=unread['n'] if unread else 0)


@admin_bp.route('/messages/<int:msg_id>/read', methods=['POST'])
@login_required
def mark_read(msg_id):
    mutate("UPDATE contact_messages SET read = 1 WHERE id = ?", (msg_id,))
    return jsonify(success=True)


@admin_bp.route('/messages/<int:msg_id>', methods=['DELETE'])
@login_required
def delete_message(msg_id):
    mutate("DELETE FROM contact_messages WHERE id = ?", (msg_id,))
    return jsonify(success=True)


# ════════════════════════════════════════════
#  ANALYTICS
# ════════════════════════════════════════════

@admin_bp.route('/analytics/overview', methods=['GET'])
@login_required
def analytics_overview():
    days = int(request.args.get('days', 30))

    # Page views
    views = query(f"""
        SELECT COUNT(*) as total,
               COUNT(DISTINCT date(created_at)) as days_with_traffic
        FROM page_views
        WHERE created_at >= datetime('now', '-{days} days')
    """, one=True)

    # Daily trend
    daily = query(f"""
        SELECT date(created_at) as date, COUNT(*) as views
        FROM page_views
        WHERE created_at >= datetime('now', '-{days} days')
        GROUP BY date(created_at)
        ORDER BY date ASC
    """)

    # Top pages
    top_pages = query(f"""
        SELECT path, COUNT(*) as views
        FROM page_views
        WHERE created_at >= datetime('now', '-{days} days')
        GROUP BY path
        ORDER BY views DESC
        LIMIT 10
    """)

    # Top posts by views
    top_posts = query("""
        SELECT title, slug, views, category
        FROM posts
        WHERE published = 1
        ORDER BY views DESC
        LIMIT 10
    """)

    # Content counts
    counts = query("""
        SELECT
          (SELECT COUNT(*) FROM posts WHERE published = 1) as published_posts,
          (SELECT COUNT(*) FROM posts WHERE published = 0) as draft_posts,
          (SELECT COUNT(*) FROM destinations) as destinations,
          (SELECT COUNT(*) FROM subscribers WHERE active = 1) as subscribers,
          (SELECT COUNT(*) FROM contact_messages WHERE read = 0) as unread_messages,
          (SELECT COUNT(*) FROM gear_items WHERE active = 1) as gear_items
    """, one=True)

    # Recent activity (last 7 days)
    recent_subs = query("""
        SELECT COUNT(*) as n FROM subscribers
        WHERE created_at >= datetime('now', '-7 days')
    """, one=True)

    recent_msgs = query("""
        SELECT COUNT(*) as n FROM contact_messages
        WHERE created_at >= datetime('now', '-7 days')
    """, one=True)

    return jsonify(
        period_days    = days,
        page_views     = views,
        daily_views    = daily,
        top_pages      = top_pages,
        top_posts      = top_posts,
        counts         = counts,
        recent_subs    = recent_subs['n'] if recent_subs else 0,
        recent_msgs    = recent_msgs['n'] if recent_msgs else 0,
    )


# ════════════════════════════════════════════
#  SETTINGS & CREDENTIALS
# ════════════════════════════════════════════

@admin_bp.route('/settings/credentials', methods=['POST'])
@login_required
def change_credentials():
    import hashlib, secrets as sec
    d            = request.get_json(silent=True) or {}
    new_username = d.get('username', '').strip().lower()
    new_password = d.get('password', '')

    if not new_username or len(new_password) < 8:
        return jsonify(error='Username required and password must be at least 8 characters.'), 422

    salt     = sec.token_hex(16)
    pw_hash  = hashlib.sha256(f"{salt}{new_password}{salt}".encode()).hexdigest()

    mutate("INSERT OR REPLACE INTO settings(key,value) VALUES('admin_username',?)",  (new_username,))
    mutate("INSERT OR REPLACE INTO settings(key,value) VALUES('admin_password_hash',?)", (pw_hash,))
    mutate("INSERT OR REPLACE INTO settings(key,value) VALUES('admin_salt',?)",       (salt,))

    return jsonify(success=True, message='Credentials updated.')


@admin_bp.route('/settings/keys', methods=['GET'])
@login_required
def get_api_keys():
    safe_keys = ['ga_tracking_id', 'emailjs_service', 'emailjs_template',
                 'emailjs_public', 'kiwi_partner_id', 'site_name',
                 'site_tagline', 'author_name', 'author_email', 'author_bio',
                 'posts_per_page', 'cache_ttl_hours', 'countries_count',
                 'years_traveling', 'trips_count',
                 'social_instagram', 'social_youtube', 'social_tiktok',
                 'social_twitter', 'social_pinterest', 'social_facebook']
    rows = query("SELECT key, value, updated_at FROM settings WHERE key IN ({})".format(
        ','.join('?' * len(safe_keys))
    ), safe_keys)
    # Mask the Kiwi API key
    kiwi = query("SELECT value FROM settings WHERE key='kiwi_api_key'", one=True)
    masked = '••••••••' if (kiwi and kiwi['value'] and kiwi['value'] != 'YOUR_KIWI_API_KEY') else 'Not set'
    return jsonify(settings={r['key']: r['value'] for r in rows}, kiwi_api_configured=masked)


@admin_bp.route('/settings/keys', methods=['POST'])
@login_required
def update_api_keys():
    d = request.get_json(silent=True) or {}
    allowed = ['ga_tracking_id', 'emailjs_service', 'emailjs_template',
               'emailjs_public', 'kiwi_api_key', 'kiwi_partner_id',
               'site_name', 'site_tagline', 'author_name', 'author_email', 'author_bio',
               'countries_count', 'years_traveling', 'trips_count',
               'social_instagram', 'social_youtube', 'social_tiktok',
               'social_twitter', 'social_pinterest', 'social_facebook',
               'exchange_api_key']
    updated = []
    for key in allowed:
        if key in d and d[key]:
            mutate("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, d[key]))
            updated.append(key)
    return jsonify(success=True, updated=updated)


# ════════════════════════════════════════════
#  UTILS
# ════════════════════════════════════════════

@admin_bp.route('/utils/clear-cache', methods=['POST'])
@login_required
def clear_cache():
    result = query("SELECT COUNT(*) as n FROM flight_cache", one=True)
    mutate("DELETE FROM flight_cache")
    return jsonify(success=True, cleared=result['n'] if result else 0)


@admin_bp.route('/utils/health', methods=['GET'])
@login_required
def health():
    db_size = 0
    try:
        db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'wandercheap.db')
        db_size = os.path.getsize(db_path) // 1024
    except Exception:
        pass

    cache_count = query("SELECT COUNT(*) as n FROM flight_cache WHERE expires_at > datetime('now')", one=True)
    return jsonify(
        status     = 'ok',
        db_size_kb = db_size,
        live_cache = cache_count['n'] if cache_count else 0,
        timestamp  = datetime.utcnow().isoformat(),
    )


@admin_bp.route('/utils/backup', methods=['GET'])
@login_required
def backup_db():
    db_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'database', 'wandercheap.db'
    )
    if not os.path.exists(db_path):
        return jsonify(error='Database not found'), 404
    return send_file(
        db_path,
        as_attachment=True,
        download_name=f"wandercheap-backup-{datetime.utcnow().strftime('%Y%m%d-%H%M')}.db",
        mimetype='application/octet-stream'
    )


@admin_bp.route('/utils/stats', methods=['GET'])
@login_required
def quick_stats():
    """Lightweight stats for the admin header bar."""
    unread = query("SELECT COUNT(*) as n FROM contact_messages WHERE read=0", one=True)
    drafts = query("SELECT COUNT(*) as n FROM posts WHERE published=0", one=True)
    subs   = query("SELECT COUNT(*) as n FROM subscribers WHERE active=1", one=True)
    return jsonify(
        unread_messages = unread['n'] if unread else 0,
        draft_posts     = drafts['n'] if drafts else 0,
        subscribers     = subs['n'] if subs else 0,
    )


# ── Affiliate stats proxy (admin) ──────────────────────
@admin_bp.route('/affiliate/stats', methods=['GET'])
@login_required
def affiliate_stats_admin():
    """Proxy to affiliate blueprint with admin auth."""
    from api.affiliate import affiliate_stats
    return affiliate_stats()
