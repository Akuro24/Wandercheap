"""
/api/settings — Site settings (read/write for admin)
GET  /api/settings/public   safe public subset (GA ID, author name etc.)
GET  /api/settings           all settings (admin)
POST /api/settings/<key>     update a setting (admin)

/api/settings/gear  — Gear items
GET /api/settings/gear              all gear, grouped by category
GET /api/settings/gear/<category>   items for one category
"""
from flask import Blueprint, request, jsonify
from database.db import query, mutate

settings_bp = Blueprint('settings', __name__)

# Keys safe to expose publicly
PUBLIC_KEYS = {
    'site_name', 'site_tagline', 'author_name', 'author_email', 'author_bio',
    'ga_tracking_id', 'emailjs_public', 'emailjs_service', 'emailjs_template',
    'posts_per_page', 'countries_count', 'years_traveling', 'trips_count',
    'social_instagram', 'social_youtube', 'social_tiktok',
    'social_twitter', 'social_pinterest', 'social_facebook',
}


@settings_bp.route('/public', methods=['GET'])
def public_settings():
    rows = query("SELECT key, value FROM settings")
    data = {r['key']: r['value'] for r in rows if r['key'] in PUBLIC_KEYS}
    return jsonify(data)


@settings_bp.route('', methods=['GET'])
def all_settings():
    rows = query("SELECT key, value, updated_at FROM settings ORDER BY key")
    return jsonify(settings=rows)


@settings_bp.route('/<key>', methods=['POST'])
def update_setting(key):
    data  = request.get_json(silent=True) or {}
    value = data.get('value', '')
    mutate(
        "INSERT OR REPLACE INTO settings(key, value) VALUES (?,?)",
        (key, value)
    )
    return jsonify(success=True, key=key, value=value)


# ── Gear items ─────────────────────────────────────────

@settings_bp.route('/gear', methods=['GET'])
def all_gear():
    """Return all active gear items grouped by category."""
    items = query(
        """SELECT id, name, category, emoji, image_url, price_range, description,
                  affiliate_url, affiliate_partner, rating, badge, badge_class
           FROM gear_items
           WHERE active = 1
           ORDER BY category, sort_order"""
    )
    # Group by category
    grouped: dict = {}
    for item in items:
        cat = item['category']
        grouped.setdefault(cat, []).append(item)

    return jsonify(categories=list(grouped.keys()), gear=grouped)


@settings_bp.route('/gear/<category>', methods=['GET'])
def gear_by_category(category):
    items = query(
        """SELECT id, name, category, emoji, image_url, price_range, description,
                  affiliate_url, affiliate_partner, rating, badge, badge_class
           FROM gear_items
           WHERE active = 1 AND category = ?
           ORDER BY sort_order""",
        (category,)
    )
    if not items:
        return jsonify(error='Category not found'), 404
    return jsonify(category=category, items=items)
