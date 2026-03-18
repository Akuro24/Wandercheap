"""
/api/flights — Kiwi.com Tequila API wrapper with SQLite caching
GET /api/flights/search   ?origin=LHR&destination=BKK&date_from=2025-06-01&date_to=2025-06-30
GET /api/flights/popular  popular routes from the blog
GET /api/flights/cache    cache stats (admin)

Free Kiwi Tequila API: https://tequila.kiwi.com
Register at https://tequila.kiwi.com/portal to get your free API key.
Rate limit: 500 calls/day on free tier — we cache aggressively (6h TTL).
"""
import hashlib
import json
import urllib.request
import urllib.parse
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from db import query, mutate

flights_bp = Blueprint('flights', __name__)

KIWI_API_BASE = 'https://tequila-api.kiwi.com/v2/search'
CACHE_TTL_H   = 6   # hours


def _get_api_key():
    row = query("SELECT value FROM settings WHERE key = 'kiwi_api_key'", one=True)
    return row['value'] if row else ''


def _cache_key(params: dict) -> str:
    canonical = json.dumps(params, sort_keys=True)
    return hashlib.md5(canonical.encode()).hexdigest()


def _get_cached(key: str):
    now = datetime.utcnow().isoformat()
    row = query(
        "SELECT response_json FROM flight_cache WHERE cache_key = ? AND expires_at > ?",
        (key, now), one=True
    )
    if row:
        mutate("UPDATE flight_cache SET hit_count = hit_count + 1 WHERE cache_key = ?", (key,))
        return json.loads(row['response_json'])
    return None


def _store_cache(key: str, origin: str, dest: str, params: dict, data: dict):
    expires = (datetime.utcnow() + timedelta(hours=CACHE_TTL_H)).isoformat()
    try:
        mutate(
            """INSERT OR REPLACE INTO flight_cache
               (cache_key, origin, destination, response_json, expires_at)
               VALUES (?,?,?,?,?)""",
            (key, origin, dest, json.dumps(data), expires)
        )
    except Exception:
        pass  # Cache write failure is non-fatal


def _call_kiwi(params: dict) -> dict:
    """
    Call the Kiwi Tequila API.
    Returns dict with 'data' list of flights or 'error'.
    """
    api_key = _get_api_key()

    if not api_key or api_key == 'YOUR_KIWI_API_KEY':
        # Return mock data so frontend works during development
        return _mock_flights(params)

    qs  = urllib.parse.urlencode(params)
    url = f"{KIWI_API_BASE}?{qs}"
    req = urllib.request.Request(url, headers={'apikey': api_key})

    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return {'error': f'Kiwi API error {e.code}', 'data': []}
    except Exception as e:
        return {'error': str(e), 'data': []}


def _mock_flights(params: dict) -> dict:
    """Realistic mock data returned when no API key is configured."""
    origin = params.get('fly_from', 'LHR')
    dest   = params.get('fly_to', 'BKK')
    return {
        'data': [
            {
                'id':           'mock-001',
                'flyFrom':      origin,
                'flyTo':        dest,
                'cityFrom':     'London',
                'cityTo':       'Bangkok',
                'price':        342,
                'currency':     'USD',
                'dTime':        1748822400,
                'aTime':        1748865600,
                'airlines':     ['QR', 'FD'],
                'duration':     {'total': 43200},
                'deep_link':    f'https://kiwi.tpo.lu/x91Fgm03',
                '_note':        'Mock result — add your Kiwi API key in Settings',
            },
            {
                'id':           'mock-002',
                'flyFrom':      origin,
                'flyTo':        dest,
                'cityFrom':     'London',
                'cityTo':       'Bangkok',
                'price':        418,
                'currency':     'USD',
                'dTime':        1748908800,
                'aTime':        1748952000,
                'airlines':     ['TK'],
                'duration':     {'total': 43200},
                'deep_link':    f'https://kiwi.tpo.lu/x91Fgm03',
                '_note':        'Mock result — add your Kiwi API key in Settings',
            },
        ],
        '_mock': True
    }


def _format_flight(f: dict) -> dict:
    """Normalise a Kiwi flight object to our API shape."""
    duration_min = f.get('duration', {}).get('total', 0) // 60
    hours, mins  = divmod(duration_min, 60)
    return {
        'id':         f.get('id'),
        'from_code':  f.get('flyFrom'),
        'from_city':  f.get('cityFrom'),
        'to_code':    f.get('flyTo'),
        'to_city':    f.get('cityTo'),
        'price_usd':  f.get('price'),
        'airlines':   f.get('airlines', []),
        'duration':   f'{hours}h {mins}m',
        'depart_ts':  f.get('dTime'),
        'arrive_ts':  f.get('aTime'),
        'book_url':   f.get('deep_link', 'https://kiwi.tpo.lu/x91Fgm03'),
        'is_mock':    f.get('_note') is not None,
    }


# ─── Routes ────────────────────────────────────────────

@flights_bp.route('/search', methods=['GET'])
def search_flights():
    """
    Search for cheap flights via Kiwi Tequila API (cached).
    Required: origin, destination
    Optional: date_from, date_to, adults, max_stopovers, currency
    """
    origin      = request.args.get('origin', '').upper()
    destination = request.args.get('destination', '').upper()
    date_from   = request.args.get('date_from', '')
    date_to     = request.args.get('date_to', '')
    adults      = request.args.get('adults', 1, type=int)
    max_stops   = request.args.get('max_stopovers', 2, type=int)
    currency    = request.args.get('currency', 'USD')
    limit       = min(request.args.get('limit', 10, type=int), 30)

    if not origin or not destination:
        return jsonify(error='origin and destination are required'), 400

    # Build Kiwi params
    kiwi_params = {
        'fly_from':      origin,
        'fly_to':        destination,
        'adults':        adults,
        'max_stopovers': max_stops,
        'curr':          currency,
        'limit':         limit,
        'sort':          'price',
    }
    if date_from: kiwi_params['date_from'] = date_from
    if date_to:   kiwi_params['date_to']   = date_to

    # Try cache first
    key    = _cache_key(kiwi_params)
    cached = _get_cached(key)

    if cached:
        flights = [_format_flight(f) for f in cached.get('data', [])]
        return jsonify(
            origin      = origin,
            destination = destination,
            count       = len(flights),
            cached      = True,
            is_mock     = cached.get('_mock', False),
            flights     = flights,
            book_all    = 'https://kiwi.tpo.lu/x91Fgm03',
        )

    # Live call
    raw = _call_kiwi(kiwi_params)
    _store_cache(key, origin, destination, kiwi_params, raw)

    flights = [_format_flight(f) for f in raw.get('data', [])]
    return jsonify(
        origin      = origin,
        destination = destination,
        count       = len(flights),
        cached      = False,
        is_mock     = raw.get('_mock', False),
        flights     = flights,
        book_all    = 'https://kiwi.tpo.lu/x91Fgm03',
        error       = raw.get('error'),
    )


@flights_bp.route('/popular', methods=['GET'])
def popular_routes():
    """Curated popular budget routes from the blog."""
    routes = [
        {'from': 'LHR', 'to': 'BKK', 'label': 'London → Bangkok',   'typical': '$340–480'},
        {'from': 'LHR', 'to': 'TBS', 'label': 'London → Tbilisi',   'typical': '$180–260'},
        {'from': 'LHR', 'to': 'LIS', 'label': 'London → Lisbon',    'typical': '$80–140'},
        {'from': 'LHR', 'to': 'BOG', 'label': 'London → Bogotá',    'typical': '$500–620'},
        {'from': 'JFK', 'to': 'MDE', 'label': 'New York → Medellín','typical': '$280–380'},
        {'from': 'CDG', 'to': 'HAN', 'label': 'Paris → Hanoi',      'typical': '$420–560'},
        {'from': 'BCN', 'to': 'TBS', 'label': 'Barcelona → Tbilisi','typical': '$120–200'},
    ]
    return jsonify(routes=routes)


@flights_bp.route('/cache', methods=['GET'])
def cache_stats():
    """Return flight cache statistics."""
    stats = query(
        """SELECT COUNT(*) as total,
                  SUM(hit_count) as total_hits,
                  SUM(CASE WHEN expires_at > datetime('now') THEN 1 ELSE 0 END) as live
           FROM flight_cache"""
        , one=True
    )
    return jsonify(stats)
