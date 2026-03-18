"""
/api/analytics — Page view tracking + GA4 configuration
POST /api/analytics/track   record an internal page view
GET  /api/analytics/summary admin summary (top pages, recent)
GET  /api/analytics/ga-config  returns GA4 tracking ID for frontend

Google Analytics 4 setup:
  1. Go to https://analytics.google.com  → create a GA4 property
  2. Get your Measurement ID (format: G-XXXXXXXXXX)
  3. Update the 'ga_tracking_id' value in the settings table
  4. The frontend (wandercheap.js) will load the GA4 script automatically

This module also tracks page views internally in SQLite as a lightweight
backup/supplement to GA — useful if users have ad-blockers.
"""
from flask import Blueprint, request, jsonify
from database.db import query, mutate

analytics_bp = Blueprint('analytics', __name__)


@analytics_bp.route('/ga-config', methods=['GET'])
def ga_config():
    """Return the GA4 tracking ID to the frontend."""
    row = query(
        "SELECT value FROM settings WHERE key = 'ga_tracking_id'", one=True
    )
    tracking_id = row['value'] if row else ''
    configured  = bool(tracking_id and tracking_id != 'G-XXXXXXXXXX')
    return jsonify(
        tracking_id = tracking_id,
        configured  = configured,
        gtag_url    = f'https://www.googletagmanager.com/gtag/js?id={tracking_id}' if configured else None,
    )


@analytics_bp.route('/track', methods=['POST', 'OPTIONS'])
def track_view():
    """Record an internal page view."""
    if request.method == 'OPTIONS':
        return '', 204

    data = request.get_json(silent=True) or {}
    path = data.get('path', '/').strip()

    # Don't track admin/API paths
    if path.startswith('/api') or path.startswith('/admin'):
        return jsonify(tracked=False)

    ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    ua = request.headers.get('User-Agent', '')[:500]
    referrer = data.get('referrer', request.referrer or '')[:500]

    mutate(
        "INSERT INTO page_views (path, referrer, user_agent) VALUES (?,?,?)",
        (path, referrer, ua)
    )
    return jsonify(tracked=True)


@analytics_bp.route('/summary', methods=['GET'])
def summary():
    """Admin: top pages and recent views."""
    days = request.args.get('days', 30, type=int)

    top_pages = query(
        f"""SELECT path,
                   COUNT(*) as views,
                   COUNT(DISTINCT user_agent) as approx_visitors
            FROM page_views
            WHERE created_at >= datetime('now', '-{days} days')
            GROUP BY path
            ORDER BY views DESC
            LIMIT 20"""
    )

    daily = query(
        f"""SELECT date(created_at) as date, COUNT(*) as views
            FROM page_views
            WHERE created_at >= datetime('now', '-{days} days')
            GROUP BY date(created_at)
            ORDER BY date ASC"""
    )

    total = query(
        f"""SELECT COUNT(*) as total
            FROM page_views
            WHERE created_at >= datetime('now', '-{days} days')""",
        one=True
    )

    return jsonify(
        period_days = days,
        total_views = total['total'] if total else 0,
        top_pages   = top_pages,
        daily       = daily,
    )
