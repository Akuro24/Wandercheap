"""
/admin/auth  — Session-based admin authentication with rate limiting
POST /admin/auth/login
POST /admin/auth/logout
GET  /admin/auth/me
"""
import hashlib, os, secrets, time
from collections import defaultdict
from functools import wraps
from flask import Blueprint, request, jsonify, session
from db import query, mutate

auth_bp = Blueprint('auth', __name__)

# Simple in-memory rate limiter: max 5 attempts per IP per 5 minutes
_attempts = defaultdict(list)
MAX_ATTEMPTS = 5
WINDOW_SECS  = 300


def _check_rate_limit(ip):
    now = time.time()
    _attempts[ip] = [t for t in _attempts[ip] if now - t < WINDOW_SECS]
    if len(_attempts[ip]) >= MAX_ATTEMPTS:
        wait = int(WINDOW_SECS - (now - _attempts[ip][0]))
        return False, wait
    _attempts[ip].append(now)
    return True, 0


def _hash_password(password, salt):
    return hashlib.sha256(f"{salt}{password}{salt}".encode()).hexdigest()


def login_required(f):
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

    ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    ok, wait = _check_rate_limit(ip)
    if not ok:
        return jsonify(
            success=False,
            error=f'Too many login attempts. Try again in {wait} seconds.'
        ), 429

    data     = request.get_json(silent=True) or {}
    username = data.get('username', '').strip().lower()
    password = data.get('password', '')

    if not username or not password:
        return jsonify(success=False, error='Username and password required.'), 400

    stored_user = query("SELECT value FROM settings WHERE key='admin_username'", one=True)
    stored_hash = query("SELECT value FROM settings WHERE key='admin_password_hash'", one=True)
    stored_salt = query("SELECT value FROM settings WHERE key='admin_salt'", one=True)

    if not stored_user or not stored_hash or not stored_salt:
        return jsonify(
            success=False,
            error='Admin account not set up. Run: python setup_admin.py'
        ), 403

    # Always hash to prevent timing attacks
    expected = _hash_password(password, stored_salt['value'])
    user_ok  = secrets.compare_digest(username, stored_user['value'])
    pass_ok  = secrets.compare_digest(expected, stored_hash['value'])

    if not (user_ok and pass_ok):
        return jsonify(success=False, error='Invalid credentials.'), 401

    # Clear rate limit on success
    _attempts[ip] = []

    session.permanent = True
    session['admin_logged_in'] = True
    session['admin_username']  = username
    mutate(
        "INSERT OR REPLACE INTO settings(key,value) VALUES('admin_last_login',?)",
        (ip,)
    )
    return jsonify(success=True, username=username)


@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify(success=True)


@auth_bp.route('/me', methods=['GET'])
def me():
    if session.get('admin_logged_in'):
        return jsonify(logged_in=True, username=session.get('admin_username', 'admin'))
    return jsonify(logged_in=False)
