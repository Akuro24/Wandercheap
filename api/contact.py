"""
/api/contact — Contact form handler
POST /api/contact/send   saves message to DB

EmailJS handles the actual email delivery entirely from the frontend
(no SMTP credentials needed on the server).
This endpoint just validates + stores the message in SQLite.

Frontend integration:
  1. Create free account at https://emailjs.com
  2. Add your Email Service (Gmail, Outlook, etc.)
  3. Create a template with variables: {{from_name}}, {{from_email}},
     {{subject}}, {{message}}
  4. Update wandercheap.js  emailjs.send() call with your IDs
  5. Update settings table with your EmailJS keys
"""
import re
from flask import Blueprint, request, jsonify
from database.db import query, mutate

contact_bp = Blueprint('contact', __name__)


def _valid_email(email: str) -> bool:
    return bool(re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email))


@contact_bp.route('/send', methods=['POST', 'OPTIONS'])
def send_contact():
    if request.method == 'OPTIONS':
        return '', 204

    data    = request.get_json(silent=True) or {}
    name    = data.get('name', '').strip()
    email   = data.get('email', '').strip().lower()
    subject = data.get('subject', 'Message from WanderCheap').strip()
    message = data.get('message', '').strip()

    # ── Validation ─────────────────────────────────────
    errors = {}
    if not name:          errors['name']    = 'Name is required.'
    if not _valid_email(email): errors['email'] = 'Valid email required.'
    if len(message) < 10: errors['message'] = 'Message must be at least 10 characters.'
    if len(message) > 5000: errors['message'] = 'Message too long (max 5000 chars).'

    if errors:
        return jsonify(success=False, errors=errors), 422

    # ── Store in database ──────────────────────────────
    ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    row_id = mutate(
        """INSERT INTO contact_messages (name, email, subject, message, ip_address)
           VALUES (?,?,?,?,?)""",
        (name, email, subject, message, ip)
    )

    # ── Return EmailJS config for frontend to send ─────
    settings = {
        r['key']: r['value']
        for r in query("SELECT key, value FROM settings WHERE key LIKE 'emailjs_%'")
    }

    return jsonify(
        success    = True,
        message_id = row_id,
        emailjs    = {
            'service_id':  settings.get('emailjs_service',  'YOUR_SERVICE_ID'),
            'template_id': settings.get('emailjs_template', 'YOUR_TEMPLATE_ID'),
            'public_key':  settings.get('emailjs_public',   'YOUR_PUBLIC_KEY'),
        },
        note = 'Message saved. Frontend should now call EmailJS with the provided config.'
    )


@contact_bp.route('/messages', methods=['GET'])
def list_messages():
    """Admin: list all contact messages (unread first)."""
    messages = query(
        """SELECT id, name, email, subject, message, read, created_at
           FROM contact_messages
           ORDER BY read ASC, created_at DESC
           LIMIT 50"""
    )
    unread = query(
        "SELECT COUNT(*) as n FROM contact_messages WHERE read = 0", one=True
    )
    return jsonify(
        unread   = unread['n'] if unread else 0,
        messages = messages
    )


@contact_bp.route('/messages/<int:msg_id>/read', methods=['POST'])
def mark_read(msg_id):
    mutate("UPDATE contact_messages SET read = 1 WHERE id = ?", (msg_id,))
    return jsonify(success=True)
