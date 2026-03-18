"""
/api/affiliate  — Affiliate link click tracking
GET  /api/affiliate/click?url=<encoded_url>&partner=<name>&post=<slug>
     Logs the click then redirects to the affiliate URL.

GET  /api/affiliate/stats          Admin: full stats
GET  /api/affiliate/stats/summary  Admin: summary by partner
"""
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, redirect
from db import query, mutate
from api.auth import login_required

affiliate_bp = Blueprint('affiliate', __name__)

# Known affiliate partners and their base URLs
PARTNERS = {
    'kiwi':     'kiwi.tpo.lu',
    'trip':     'trip.com',
    'airalo':   'airalo.tpo.lu',
    'klook':    'klook.tpo.lu',
    'nordvpn':  'nordvpn.tpo.lu',
    'airhelp':  'airhelp.tpo.lu',
    'safetywing': 'safetywing.com',
}


def _detect_partner(url: str) -> str:
    url_lower = url.lower()
    for name, domain in PARTNERS.items():
        if domain in url_lower:
            return name
    return 'other'


def _ensure_table():
    """Create affiliate_clicks table if it doesn't exist."""
    mutate("""
        CREATE TABLE IF NOT EXISTS affiliate_clicks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            partner     TEXT    NOT NULL,
            url         TEXT    NOT NULL,
            post_slug   TEXT    DEFAULT '',
            page_path   TEXT    DEFAULT '',
            referrer    TEXT    DEFAULT '',
            ip_hash     TEXT    DEFAULT '',
            created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
        )
    """)
    # Index for fast queries
    try:
        mutate("CREATE INDEX IF NOT EXISTS idx_aff_partner ON affiliate_clicks(partner)")
        mutate("CREATE INDEX IF NOT EXISTS idx_aff_date ON affiliate_clicks(created_at)")
    except Exception:
        pass


@affiliate_bp.route('/click', methods=['GET'])
def track_click():
    """
    Track a click then redirect.
    Usage: <a href="/api/affiliate/click?url=ENCODED_URL&partner=kiwi&post=thailand-on-30-dollars">
    """
    _ensure_table()

    url      = request.args.get('url', '').strip()
    partner  = request.args.get('partner', '').strip() or _detect_partner(url)
    post     = request.args.get('post', '').strip()
    path     = request.args.get('page', request.referrer or '').strip()

    if not url:
        return jsonify(error='url parameter required'), 400

    # Hash IP for privacy (no raw IPs stored)
    import hashlib
    ip      = request.headers.get('X-Forwarded-For', request.remote_addr)
    ip_hash = hashlib.sha256(ip.encode()).hexdigest()[:16]

    try:
        mutate(
            """INSERT INTO affiliate_clicks
               (partner, url, post_slug, page_path, referrer, ip_hash)
               VALUES (?,?,?,?,?,?)""",
            (partner, url, post, path, request.referrer or '', ip_hash)
        )
    except Exception:
        pass  # Never block redirects due to tracking failure

    return redirect(url, 302)


@affiliate_bp.route('/stats', methods=['GET'])
@login_required
def affiliate_stats():
    _ensure_table()
    days   = request.args.get('days', 30, type=int)
    cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()

    # By partner
    by_partner = query(
        """SELECT partner, COUNT(*) as clicks,
                  COUNT(DISTINCT ip_hash) as unique_clicks,
                  MAX(created_at) as last_click
           FROM affiliate_clicks
           WHERE created_at >= ?
           GROUP BY partner
           ORDER BY clicks DESC""",
        (cutoff,)
    )

    # By post
    by_post = query(
        """SELECT post_slug, COUNT(*) as clicks, partner
           FROM affiliate_clicks
           WHERE created_at >= ? AND post_slug != ''
           GROUP BY post_slug
           ORDER BY clicks DESC
           LIMIT 20""",
        (cutoff,)
    )

    # Daily trend
    daily = query(
        """SELECT date(created_at) as date, COUNT(*) as clicks
           FROM affiliate_clicks
           WHERE created_at >= ?
           GROUP BY date(created_at)
           ORDER BY date ASC""",
        (cutoff,)
    )

    # All time total
    total = query("SELECT COUNT(*) as n FROM affiliate_clicks", one=True)

    # Top URLs clicked
    top_urls = query(
        """SELECT url, partner, COUNT(*) as clicks
           FROM affiliate_clicks
           WHERE created_at >= ?
           GROUP BY url
           ORDER BY clicks DESC
           LIMIT 10""",
        (cutoff,)
    )

    return jsonify(
        period_days = days,
        total_all_time = total['n'] if total else 0,
        by_partner  = by_partner,
        by_post     = by_post,
        daily       = daily,
        top_urls    = top_urls,
    )


@affiliate_bp.route('/stats/summary', methods=['GET'])
@login_required
def affiliate_summary():
    """Quick summary for admin dashboard header."""
    _ensure_table()

    today = query(
        """SELECT COUNT(*) as n FROM affiliate_clicks
           WHERE date(created_at) = date('now')""",
        one=True
    )
    week = query(
        """SELECT COUNT(*) as n FROM affiliate_clicks
           WHERE created_at >= datetime('now', '-7 days')""",
        one=True
    )
    top_partner = query(
        """SELECT partner, COUNT(*) as n FROM affiliate_clicks
           WHERE created_at >= datetime('now', '-30 days')
           GROUP BY partner ORDER BY n DESC LIMIT 1""",
        one=True
    )
    return jsonify(
        clicks_today  = today['n'] if today else 0,
        clicks_week   = week['n'] if week else 0,
        top_partner   = top_partner['partner'] if top_partner else '—',
    )
