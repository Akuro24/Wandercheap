"""
/admin/auth  — Session-based admin authentication
POST /admin/auth/login    verify credentials, set session
POST /admin/auth/logout   clear session
GET  /admin/auth/me       returns current admin status

Credentials are stored in the settings table (hashed with SHA-256 + salt).
First-time setup: run  python setup_admin.py  to create admin user.
"""
import hashlib
import os
import secrets
from functools import wraps
from flask import Blueprint, request, jsonify, session
from db import query, mutate

auth_bp = Blueprint('auth', __name__)


def _hash_password(password: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}{password}{salt}".encode()).hexdigest()


def login_required(f):
    """Decorator — protects admin API endpoints."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return jsonify(error='Unauthorized', code=401), 401
        return f(*args, **kwargs)
    return decorated


@auth_bp.route('/login', methods=['POST', 'OPTIONS'])
def login():
    if request.method == 'OPTIONS':
        return '', 204

    data     = request.get_json(silent=True) or {}
    username = data.get('username', '').strip().lower()
    password = data.get('password', '')

    if not username or not password:
        return jsonify(success=False, error='Username and password required.'), 400

    # Fetch stored credentials
    stored_user = query(
        "SELECT value FROM settings WHERE key = 'admin_username'", one=True
    )
    stored_hash = query(
        "SELECT value FROM settings WHERE key = 'admin_password_hash'", one=True
    )
    stored_salt = query(
        "SELECT value FROM settings WHERE key = 'admin_salt'", one=True
    )

    if not stored_user or not stored_hash or not stored_salt:
        return jsonify(
            success=False,
            error='Admin account not set up. Run: python setup_admin.py'
        ), 403

    if username != stored_user['value']:
        return jsonify(success=False, error='Invalid credentials.'), 401

    expected = _hash_password(password, stored_salt['value'])
    if not secrets.compare_digest(expected, stored_hash['value']):
        return jsonify(success=False, error='Invalid credentials.'), 401

    # Set session
    session.permanent = True
    session['admin_logged_in'] = True
    session['admin_username']  = username

    # Log the login
    mutate(
        "UPDATE settings SET value = ?, updated_at = datetime('now') WHERE key = 'admin_last_login'",
        (request.remote_addr,)
    )

    return jsonify(success=True, username=username)


@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify(success=True)


@auth_bp.route('/me', methods=['GET'])
def me():
    if session.get('admin_logged_in'):
        return jsonify(
            logged_in=True,
            username=session.get('admin_username', 'admin')
        )
    return jsonify(logged_in=False)
