"""
/api/upload  — File upload handler
POST /api/upload/<context>   context = posts | destinations | gear
Returns: { url: "/static/uploads/posts/filename.jpg" }

Accepts: jpg, jpeg, png, webp, gif, mp4, webm
Max size: 8MB
Requires admin session.
"""
import os
import uuid
import hashlib
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from api.auth import login_required

upload_bp = Blueprint('upload', __name__)

ALLOWED_IMAGES = {'jpg', 'jpeg', 'png', 'webp', 'gif'}
ALLOWED_VIDEO  = {'mp4', 'webm', 'mov'}
ALLOWED_ALL    = ALLOWED_IMAGES | ALLOWED_VIDEO
MAX_SIZE_BYTES = 8 * 1024 * 1024   # 8 MB

CONTEXTS = {'posts', 'destinations', 'gear'}


def _ext(filename: str) -> str:
    return filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''


def _safe_filename(original: str) -> str:
    ext  = _ext(original)
    uid  = uuid.uuid4().hex[:12]
    ts   = datetime.utcnow().strftime('%Y%m%d')
    return f"{ts}_{uid}.{ext}"


@upload_bp.route('/<context>', methods=['POST', 'OPTIONS'])
@login_required
def upload_file(context):
    if request.method == 'OPTIONS':
        return '', 204

    if context not in CONTEXTS:
        return jsonify(error=f'Invalid context. Use: {", ".join(CONTEXTS)}'), 400

    if 'file' not in request.files:
        return jsonify(error='No file field in request.'), 400

    f = request.files['file']
    if not f or not f.filename:
        return jsonify(error='No file selected.'), 400

    ext = _ext(f.filename)
    if ext not in ALLOWED_ALL:
        return jsonify(
            error=f'File type .{ext} not allowed. Accepted: {", ".join(sorted(ALLOWED_ALL))}'
        ), 415

    # Read and check size
    data = f.read()
    if len(data) > MAX_SIZE_BYTES:
        mb = len(data) / 1024 / 1024
        return jsonify(error=f'File too large ({mb:.1f} MB). Max is 8 MB.'), 413

    # Save to static/uploads/<context>/
    upload_dir = os.path.join(
        current_app.static_folder, 'uploads', context
    )
    os.makedirs(upload_dir, exist_ok=True)

    safe_name = _safe_filename(f.filename)
    dest_path = os.path.join(upload_dir, safe_name)

    with open(dest_path, 'wb') as out:
        out.write(data)

    # Return public URL
    public_url = f'/static/uploads/{context}/{safe_name}'
    file_type  = 'video' if ext in ALLOWED_VIDEO else 'image'
    size_kb    = len(data) // 1024

    return jsonify(
        success    = True,
        url        = public_url,
        filename   = safe_name,
        type       = file_type,
        size_kb    = size_kb,
        context    = context,
    ), 201


@upload_bp.route('/list/<context>', methods=['GET'])
@login_required
def list_uploads(context):
    """List uploaded files for a given context."""
    if context not in CONTEXTS:
        return jsonify(error='Invalid context'), 400

    upload_dir = os.path.join(
        current_app.static_folder, 'uploads', context
    )
    if not os.path.exists(upload_dir):
        return jsonify(files=[], total=0)

    files = []
    for fname in sorted(os.listdir(upload_dir), reverse=True):
        if _ext(fname) in ALLOWED_ALL:
            fpath   = os.path.join(upload_dir, fname)
            size_kb = os.path.getsize(fpath) // 1024
            ftype   = 'video' if _ext(fname) in ALLOWED_VIDEO else 'image'
            files.append({
                'filename': fname,
                'url':      f'/static/uploads/{context}/{fname}',
                'type':     ftype,
                'size_kb':  size_kb,
            })

    return jsonify(files=files, total=len(files))


@upload_bp.route('/delete', methods=['POST'])
@login_required
def delete_upload():
    """Delete an uploaded file by its public URL."""
    data = request.get_json(silent=True) or {}
    url  = data.get('url', '').strip()

    # Safety: only allow deleting from /static/uploads/
    if not url.startswith('/static/uploads/'):
        return jsonify(error='Invalid URL — can only delete uploads.'), 400

    rel_path  = url.replace('/static/uploads/', '', 1)
    parts     = rel_path.split('/')
    if len(parts) != 2 or parts[0] not in CONTEXTS:
        return jsonify(error='Invalid path structure.'), 400

    full_path = os.path.join(
        current_app.static_folder, 'uploads', parts[0], parts[1]
    )

    if not os.path.exists(full_path):
        return jsonify(error='File not found.'), 404

    os.remove(full_path)
    return jsonify(success=True, deleted=url)
