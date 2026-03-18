"""
/api/newsletter — Subscriber management
POST /api/newsletter/subscribe    add subscriber
POST /api/newsletter/unsubscribe  remove subscriber
GET  /api/newsletter/count        public subscriber count
GET  /api/newsletter/subscribers  admin list
"""
import re
from flask import Blueprint, request, jsonify
from database.db import query, mutate

newsletter_bp = Blueprint('newsletter', __name__)


def _valid_email(email: str) -> bool:
    return bool(re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email))


@newsletter_bp.route('/subscribe', methods=['POST', 'OPTIONS'])
def subscribe():
    if request.method == 'OPTIONS':
        return '', 204

    data   = request.get_json(silent=True) or {}
    email  = data.get('email', '').strip().lower()
    name   = data.get('name', '').strip()
    source = data.get('source', 'website')

    if not _valid_email(email):
        return jsonify(success=False, error='Please enter a valid email address.'), 422

    # Check if already subscribed
    existing = query(
        "SELECT id, active FROM subscribers WHERE email = ?", (email,), one=True
    )

    if existing:
        if existing['active']:
            return jsonify(
                success = True,
                already = True,
                message = "You're already subscribed! Check your inbox for our latest guide."
            )
        else:
            # Re-activate
            mutate("UPDATE subscribers SET active = 1 WHERE email = ?", (email,))
            return jsonify(success=True, reactivated=True,
                           message="Welcome back! You've been re-subscribed.")

    # New subscriber
    mutate(
        "INSERT INTO subscribers (email, name, source) VALUES (?,?,?)",
        (email, name, source)
    )

    return jsonify(
        success = True,
        message = "You're in! 🌍 Welcome to WanderCheap. Check your inbox for a welcome email."
    )


@newsletter_bp.route('/unsubscribe', methods=['POST'])
def unsubscribe():
    data  = request.get_json(silent=True) or {}
    email = data.get('email', '').strip().lower()

    if not email:
        return jsonify(success=False, error='Email required'), 400

    mutate("UPDATE subscribers SET active = 0 WHERE email = ?", (email,))
    return jsonify(success=True, message='You have been unsubscribed.')


@newsletter_bp.route('/count', methods=['GET'])
def subscriber_count():
    row = query(
        "SELECT COUNT(*) as n FROM subscribers WHERE active = 1", one=True
    )
    count = row['n'] if row else 0
    # Round down to nearest hundred for social proof display
    display = f"{(count // 100) * 100:,}+" if count >= 100 else str(count)
    return jsonify(count=count, display=display)


@newsletter_bp.route('/subscribers', methods=['GET'])
def list_subscribers():
    """Admin: list active subscribers."""
    rows = query(
        """SELECT id, email, name, source, confirmed, created_at
           FROM subscribers WHERE active = 1
           ORDER BY created_at DESC LIMIT 200"""
    )
    total = query(
        "SELECT COUNT(*) as n FROM subscribers WHERE active = 1", one=True
    )
    return jsonify(total=total['n'] if total else 0, subscribers=rows)
