"""
/api/currency  — Currency converter for travellers
GET /api/currency/rates          latest rates (cached 6h)
GET /api/currency/convert?from=USD&to=THB&amount=100
GET /api/currency/popular        popular travel currency pairs

Uses exchangerate-api.com free tier (1500 req/month) or
falls back to hardcoded rates if API key not set.

Add to settings table:
  key='exchange_api_key', value='YOUR_FREE_KEY'
Get free key at: https://www.exchangerate-api.com (no credit card needed)
"""
import json
import urllib.request
import urllib.parse
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from db import query, mutate

currency_bp = Blueprint('currency', __name__)

# Fallback rates (USD base) — updated manually, good enough when API is down
FALLBACK_RATES = {
    'USD': 1.0,    'EUR': 0.92,  'GBP': 0.79,  'JPY': 149.5,
    'THB': 35.2,   'VND': 24500, 'IDR': 15600, 'MYR': 4.72,
    'SGD': 1.34,   'PHP': 56.8,  'KHR': 4100,  'LAK': 21000,
    'MMK': 2100,   'BDT': 110,   'NPR': 133,   'LKR': 318,
    'INR': 83.2,   'PKR': 278,   'AED': 3.67,  'SAR': 3.75,
    'TRY': 32.1,   'EGP': 30.9,  'MAD': 10.1,  'TZS': 2520,
    'KES': 130,    'GHS': 12.5,  'NGN': 1550,  'ZAR': 18.9,
    'BRL': 4.97,   'ARS': 870,   'COP': 3940,  'PEN': 3.72,
    'CLP': 946,    'BOB': 6.91,  'PYG': 7350,  'UYU': 38.5,
    'MXN': 17.2,   'CAD': 1.36,  'AUD': 1.53,  'NZD': 1.63,
    'CHF': 0.89,   'SEK': 10.5,  'NOK': 10.7,  'DKK': 6.89,
    'PLN': 4.01,   'CZK': 22.9,  'HUF': 357,   'RON': 4.57,
    'BGN': 1.80,   'HRK': 6.92,  'RSD': 107,   'BAM': 1.80,
    'MKD': 56.8,   'ALL': 95.8,  'GEL': 2.69,  'AMD': 400,
    'AZN': 1.70,   'UAH': 37.3,  'RUB': 90.5,  'KZT': 450,
    'UZS': 12300,  'KGS': 89.2,  'TJS': 10.9,
}

# Popular travel pairs shown in the converter widget
POPULAR_PAIRS = [
    ('USD', 'THB',  'US Dollar → Thai Baht'),
    ('USD', 'EUR',  'US Dollar → Euro'),
    ('USD', 'VND',  'US Dollar → Vietnamese Dong'),
    ('GBP', 'EUR',  'British Pound → Euro'),
    ('EUR', 'TRY',  'Euro → Turkish Lira'),
    ('USD', 'COP',  'US Dollar → Colombian Peso'),
    ('USD', 'GEL',  'US Dollar → Georgian Lari'),
    ('EUR', 'MAD',  'Euro → Moroccan Dirham'),
    ('USD', 'IDR',  'US Dollar → Indonesian Rupiah'),
    ('GBP', 'THB',  'British Pound → Thai Baht'),
]

CACHE_TTL_HOURS = 6


def _get_api_key():
    row = query("SELECT value FROM settings WHERE key='exchange_api_key'", one=True)
    return (row['value'] if row else '') or ''


def _get_cached_rates():
    """Return cached rates if still valid."""
    row = query(
        """SELECT response_json, expires_at FROM flight_cache
           WHERE cache_key='currency_rates' AND expires_at > datetime('now')""",
        one=True
    )
    if row:
        try:
            return json.loads(row['response_json'])
        except Exception:
            pass
    return None


def _store_cached_rates(rates: dict):
    expires = (datetime.utcnow() + timedelta(hours=CACHE_TTL_HOURS)).isoformat()
    try:
        mutate(
            """INSERT OR REPLACE INTO flight_cache
               (cache_key, origin, destination, response_json, expires_at)
               VALUES ('currency_rates','','',?,?)""",
            (json.dumps(rates), expires)
        )
    except Exception:
        pass


def _fetch_live_rates() -> dict:
    api_key = _get_api_key()
    if not api_key or api_key == 'YOUR_EXCHANGE_API_KEY':
        return FALLBACK_RATES.copy()

    url = f'https://v6.exchangerate-api.com/v6/{api_key}/latest/USD'
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read())
            if data.get('result') == 'success':
                rates = data.get('conversion_rates', {})
                _store_cached_rates(rates)
                return rates
    except Exception:
        pass
    return FALLBACK_RATES.copy()


def _get_rates() -> dict:
    cached = _get_cached_rates()
    if cached:
        return cached
    rates = _fetch_live_rates()
    return rates


@currency_bp.route('/rates', methods=['GET'])
def get_rates():
    """Return all USD-base rates."""
    rates = _get_rates()
    return jsonify(
        base      = 'USD',
        rates     = rates,
        source    = 'live' if _get_api_key() else 'fallback',
        note      = 'Add exchange_api_key to settings for live rates' if not _get_api_key() else None,
    )


@currency_bp.route('/convert', methods=['GET'])
def convert():
    """Convert an amount between two currencies."""
    from_cur = request.args.get('from', 'USD').upper().strip()
    to_cur   = request.args.get('to',   'THB').upper().strip()
    try:
        amount = float(request.args.get('amount', 1))
    except ValueError:
        return jsonify(error='amount must be a number'), 400

    if amount < 0 or amount > 1_000_000_000:
        return jsonify(error='amount out of range'), 400

    rates = _get_rates()

    if from_cur not in rates:
        return jsonify(error=f'Unknown currency: {from_cur}'), 400
    if to_cur not in rates:
        return jsonify(error=f'Unknown currency: {to_cur}'), 400

    # Convert via USD base
    usd_amount = amount / rates[from_cur]
    result     = usd_amount * rates[to_cur]

    # Format nicely
    if result >= 1000:
        formatted = f'{result:,.2f}'
    elif result >= 1:
        formatted = f'{result:.4f}'.rstrip('0').rstrip('.')
    else:
        formatted = f'{result:.6f}'.rstrip('0').rstrip('.')

    return jsonify(
        from_currency  = from_cur,
        to_currency    = to_cur,
        amount         = amount,
        result         = round(result, 6),
        result_display = formatted,
        rate           = round(rates[to_cur] / rates[from_cur], 6),
        inverse_rate   = round(rates[from_cur] / rates[to_cur], 6),
    )


@currency_bp.route('/popular', methods=['GET'])
def popular_pairs():
    """Return popular travel currency pairs with live rates."""
    rates  = _get_rates()
    result = []
    for frm, to, label in POPULAR_PAIRS:
        if frm in rates and to in rates:
            rate = rates[to] / rates[frm]
            result.append({
                'from': frm, 'to': to,
                'label': label,
                'rate': round(rate, 4),
                'example': f'1 {frm} = {rate:.2f} {to}',
            })
    return jsonify(pairs=result)


@currency_bp.route('/currencies', methods=['GET'])
def list_currencies():
    """Return all available currency codes and names."""
    NAMES = {
        'USD':'US Dollar','EUR':'Euro','GBP':'British Pound','JPY':'Japanese Yen',
        'THB':'Thai Baht','VND':'Vietnamese Dong','IDR':'Indonesian Rupiah',
        'MYR':'Malaysian Ringgit','SGD':'Singapore Dollar','PHP':'Philippine Peso',
        'KHR':'Cambodian Riel','INR':'Indian Rupee','TRY':'Turkish Lira',
        'EGP':'Egyptian Pound','MAD':'Moroccan Dirham','TZS':'Tanzanian Shilling',
        'KES':'Kenyan Shilling','GHS':'Ghanaian Cedi','NGN':'Nigerian Naira',
        'ZAR':'South African Rand','BRL':'Brazilian Real','COP':'Colombian Peso',
        'PEN':'Peruvian Sol','CLP':'Chilean Peso','BOB':'Bolivian Boliviano',
        'MXN':'Mexican Peso','CAD':'Canadian Dollar','AUD':'Australian Dollar',
        'NZD':'New Zealand Dollar','CHF':'Swiss Franc','SEK':'Swedish Krona',
        'NOK':'Norwegian Krone','DKK':'Danish Krone','PLN':'Polish Zloty',
        'CZK':'Czech Koruna','HUF':'Hungarian Forint','RON':'Romanian Leu',
        'GEL':'Georgian Lari','AMD':'Armenian Dram','AZN':'Azerbaijani Manat',
        'UAH':'Ukrainian Hryvnia','RUB':'Russian Ruble','KZT':'Kazakhstani Tenge',
        'AED':'UAE Dirham','SAR':'Saudi Riyal','ALL':'Albanian Lek',
        'MKD':'Macedonian Denar','RSD':'Serbian Dinar','BAM':'Bosnia Mark',
        'ARS':'Argentine Peso',
    }
    rates = _get_rates()
    currencies = [
        {'code': k, 'name': NAMES.get(k, k)}
        for k in sorted(rates.keys())
        if k in NAMES
    ]
    return jsonify(currencies=currencies)
