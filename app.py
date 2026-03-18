"""
WanderCheap — Flask Application
Run dev  : python app.py
Run prod : gunicorn app:app --workers 2
"""
import os
from datetime import datetime, timedelta
from flask import Flask, jsonify

app = Flask(__name__, static_folder='static', template_folder='templates')

app.config.update(
    SECRET_KEY        = os.environ.get('SECRET_KEY', 'wc-dev-secret-CHANGE-IN-PROD'),
    DATABASE          = os.path.join(os.path.dirname(__file__), 'database', 'wandercheap.db'),
    DEBUG             = os.environ.get('FLASK_DEBUG', 'true').lower() == 'true',
    JSON_SORT_KEYS    = False,
    # Session config
    SESSION_COOKIE_HTTPONLY  = True,
    SESSION_COOKIE_SAMESITE  = 'Lax',
    SESSION_COOKIE_SECURE    = os.environ.get('FLASK_ENV') == 'production',
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8),
)

@app.teardown_appcontext
def close_db(error):
    from flask import g
    db = g.pop('db', None)
    if db: db.close()

# ── Blueprints ─────────────────────────────────────────
from api.posts        import posts_bp
from api.destinations import dest_bp
from api.flights      import flights_bp
from api.contact      import contact_bp
from api.newsletter   import newsletter_bp
from api.analytics    import analytics_bp
from api.settings     import settings_bp
from api.pages        import pages_bp
from api.auth         import auth_bp
from api.admin        import admin_bp
from api.upload       import upload_bp
from api.affiliate    import affiliate_bp
from api.currency     import currency_bp
from api.i18n         import i18n_bp

app.register_blueprint(posts_bp,      url_prefix='/api/posts')
app.register_blueprint(dest_bp,       url_prefix='/api/destinations')
app.register_blueprint(flights_bp,    url_prefix='/api/flights')
app.register_blueprint(contact_bp,    url_prefix='/api/contact')
app.register_blueprint(newsletter_bp, url_prefix='/api/newsletter')
app.register_blueprint(analytics_bp,  url_prefix='/api/analytics')
app.register_blueprint(settings_bp,   url_prefix='/api/settings')
app.register_blueprint(upload_bp,     url_prefix='/api/upload')
app.register_blueprint(affiliate_bp,  url_prefix='/api/affiliate')
app.register_blueprint(currency_bp,   url_prefix='/api/currency')
app.register_blueprint(i18n_bp,       url_prefix='/api/i18n')
app.register_blueprint(auth_bp,       url_prefix='/admin/auth')
app.register_blueprint(admin_bp,      url_prefix='/admin')
app.register_blueprint(pages_bp,      url_prefix='')   # must be last

@app.after_request
def add_cors(response):
    response.headers['Access-Control-Allow-Origin']      = '*'
    response.headers['Access-Control-Allow-Headers']     = 'Content-Type,Authorization'
    response.headers['Access-Control-Allow-Methods']     = 'GET,POST,PUT,DELETE,OPTIONS'
    response.headers['Access-Control-Allow-Credentials'] = 'true'
    return response

@app.route('/api/health')
def health():
    return jsonify(status='ok', time=datetime.utcnow().isoformat())

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=app.config['DEBUG'])
