"""
/api/destinations — Destination CRUD + filters
GET /api/destinations            list (filter: region, max_budget, q)
GET /api/destinations/<slug>     single destination + related posts
"""
from flask import Blueprint, request, jsonify
from db import query

dest_bp = Blueprint('destinations', __name__)


@dest_bp.route('', methods=['GET'])
def list_destinations():
    region     = request.args.get('region', '')
    max_budget = request.args.get('max_budget', '')
    q          = request.args.get('q', '').strip().lower()
    sort       = request.args.get('sort', 'featured')   # featured|budget_asc|budget_desc|name

    conditions = ["1=1"]
    params     = []

    if region:
        conditions.append("region = ?"); params.append(region)
    if max_budget:
        conditions.append("budget_usd <= ?"); params.append(int(max_budget))
    if q:
        conditions.append("(lower(name) LIKE ? OR lower(description) LIKE ?)")
        params += [f'%{q}%', f'%{q}%']

    sort_map = {
        'featured':    'featured DESC, budget_usd ASC',
        'budget_asc':  'budget_usd ASC',
        'budget_desc': 'budget_usd DESC',
        'name':        'name ASC',
    }
    order = sort_map.get(sort, 'featured DESC, budget_usd ASC')

    where = " AND ".join(conditions)
    sql   = f"""
        SELECT id, slug, name, country_code, region, emoji, image_url,
               daily_budget, budget_usd, description, guide_count, featured
        FROM destinations
        WHERE {where}
        ORDER BY {order}
    """

    destinations = query(sql, params)
    return jsonify(
        total   = len(destinations),
        results = destinations
    )


@dest_bp.route('/<slug>', methods=['GET'])
def get_destination(slug):
    dest = query(
        "SELECT * FROM destinations WHERE slug = ?", (slug,), one=True
    )
    if not dest:
        return jsonify(error='Destination not found'), 404

    # Posts related to this destination
    posts = query(
        """SELECT slug, title, emoji, category, read_minutes, excerpt, daily_budget
           FROM posts
           WHERE (lower(country) = lower(?) OR lower(region) = lower(?))
             AND published = 1
           ORDER BY featured DESC, created_at DESC
           LIMIT 6""",
        (dest['name'], dest['region'])
    )

    return jsonify(destination=dest, posts=posts)


@dest_bp.route('/regions', methods=['GET'])
def list_regions():
    """Return distinct regions with counts."""
    rows = query(
        """SELECT region, COUNT(*) as count
           FROM destinations
           GROUP BY region
           ORDER BY count DESC"""
    )
    return jsonify(regions=rows)
