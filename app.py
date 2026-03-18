"""
WanderCheap — Flask Application
Run dev  : python app.py
Run prod : gunicorn app:app
"""
import os
from datetime import datetime
from flask import Flask, jsonify

# ── App factory ───────────────────────────────────────
app = Flask(__name__, static_folder='static', template_folder='templates')

app.config.update(
    SECRET_KEY    = os.environ.get('SECRET_KEY', 'wc-dev-secret-change-in-prod'),
    DATABASE      = os.path.join(os.path.dirname(__file__), 'database', 'wandercheap.db'),
    DEBUG         = os.environ.get('FLASK_DEBUG', 'true').lower() == 'true',
    JSON_SORT_KEYS = False,
)

@app.teardown_appcontext
def close_db(error):
    from flask import g
    db = g.pop('db', None)
    if db:
        db.close()

# ── Blueprints (imported AFTER app is created) ────────
from api.posts        import posts_bp
from api.destinations import dest_bp
from api.flights      import flights_bp
from api.contact      import contact_bp
from api.newsletter   import newsletter_bp
from api.analytics    import analytics_bp
from api.settings     import settings_bp
from api.pages        import pages_bp

app.register_blueprint(posts_bp,      url_prefix='/api/posts')
app.register_blueprint(dest_bp,       url_prefix='/api/destinations')
app.register_blueprint(flights_bp,    url_prefix='/api/flights')
app.register_blueprint(contact_bp,    url_prefix='/api/contact')
app.register_blueprint(newsletter_bp, url_prefix='/api/newsletter')
app.register_blueprint(analytics_bp,  url_prefix='/api/analytics')
app.register_blueprint(settings_bp,   url_prefix='/api/settings')
app.register_blueprint(pages_bp,      url_prefix='')

@app.after_request
def add_cors(response):
    response.headers['Access-Control-Allow-Origin']  = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET,POST,PUT,DELETE,OPTIONS'
    return response

@app.route('/api/health')
def health():
    return jsonify(status='ok', time=datetime.utcnow().isoformat())

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=app.config['DEBUG'])
