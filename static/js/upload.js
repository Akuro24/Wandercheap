/* ═══════════════════════════════════════════════════════
   WANDERCHEAP — Drag & Drop Upload Widget
   Used in admin dashboard for posts, destinations, gear
   
   Usage:
     renderUploadZone('container-id', 'posts', callback)
     callback receives: { url, filename, type, size_kb }
═══════════════════════════════════════════════════════ */

const Uploader = {

  render(containerId, context, onSuccess) {
    const el = document.getElementById(containerId);
    if (!el) return;

    const zoneId    = `uz-${containerId}`;
    const inputId   = `uf-${containerId}`;
    const previewId = `up-${containerId}`;
    const libId     = `ul-${containerId}`;

    el.innerHTML = `
      <div class="upload-zone" id="${zoneId}"
        ondragover="Uploader._onDragOver(event)"
        ondragleave="Uploader._onDragLeave(event)"
        ondrop="Uploader._onDrop(event,'${context}','${onSuccess || ''}','${previewId}')">
        <input type="file" id="${inputId}" accept="image/*,video/mp4,video/webm"
          style="display:none"
          onchange="Uploader._onFileSelect(this,'${context}','${onSuccess || ''}','${previewId}')">
        <div class="uz-icon">📁</div>
        <p class="uz-label">Drag & drop an image or video here</p>
        <p class="uz-sub">JPG, PNG, WebP, GIF, MP4, WebM · Max 8MB</p>
        <button class="btn btn-ghost btn-sm" onclick="document.getElementById('${inputId}').click()">
          Browse files
        </button>
      </div>
      <div class="upload-preview" id="${previewId}" style="display:none">
        <div class="up-media" id="${previewId}-media"></div>
        <div class="up-info">
          <div class="up-filename" id="${previewId}-name"></div>
          <div class="up-url" id="${previewId}-url"></div>
          <div style="display:flex;gap:.5rem;margin-top:.5rem">
            <button class="btn btn-ok btn-sm" id="${previewId}-use">✔ Use this</button>
            <button class="btn btn-ghost btn-sm" onclick="Uploader._reset('${zoneId}','${previewId}')">× Remove</button>
          </div>
        </div>
      </div>
      <div class="upload-library-toggle" onclick="Uploader.toggleLibrary('${libId}','${context}','${onSuccess || ''}','${previewId}')">
        📚 Browse uploaded ${context} media
      </div>
      <div class="upload-library" id="${libId}" style="display:none"></div>`;
  },

  _onDragOver(e) {
    e.preventDefault();
    e.currentTarget.classList.add('drag-over');
  },

  _onDragLeave(e) {
    e.currentTarget.classList.remove('drag-over');
  },

  _onDrop(e, context, cbName, previewId) {
    e.preventDefault();
    e.currentTarget.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file) this._upload(file, context, cbName, previewId);
  },

  _onFileSelect(input, context, cbName, previewId) {
    const file = input.files[0];
    if (file) this._upload(file, context, cbName, previewId);
  },

  async _upload(file, context, cbName, previewId) {
    const zone = document.querySelector('.upload-zone');

    // Show uploading state
    const prevZone = zone ? zone.innerHTML : '';
    if (zone) zone.innerHTML = `<div style="padding:2rem;text-align:center;color:var(--smoke)">
      <div style="font-size:2rem;margin-bottom:.5rem">⏳</div>
      <p>Uploading ${file.name}…</p>
    </div>`;

    const fd = new FormData();
    fd.append('file', file);

    try {
      const res  = await fetch(`/api/upload/${context}`, {
        method: 'POST',
        credentials: 'include',
        body: fd,
      });
      const data = await res.json();

      if (!res.ok) {
        if (zone) zone.innerHTML = prevZone;
        showToast(data.error || 'Upload failed.', 'err');
        return;
      }

      this._showPreview(previewId, data, cbName);
      showToast(`✔ ${data.type === 'video' ? 'Video' : 'Image'} uploaded (${data.size_kb}KB)`);
    } catch(e) {
      if (zone) zone.innerHTML = prevZone;
      showToast('Upload failed — is the server running?', 'err');
    }
  },

  _showPreview(previewId, data, cbName) {
    const wrap   = document.getElementById(previewId);
    const media  = document.getElementById(`${previewId}-media`);
    const name   = document.getElementById(`${previewId}-name`);
    const urlEl  = document.getElementById(`${previewId}-url`);
    const useBtn = document.getElementById(`${previewId}-use`);

    if (!wrap) return;

    if (data.type === 'video') {
      media.innerHTML = `<video src="${data.url}" autoplay muted loop playsinline
        style="max-width:100%;max-height:180px;object-fit:cover;border-radius:8px"></video>`;
    } else {
      media.innerHTML = `<img src="${data.url}" alt="" loading="lazy"
        style="max-width:100%;max-height:180px;object-fit:cover;border-radius:8px">`;
    }

    name.textContent = data.filename;
    urlEl.textContent = data.url;
    urlEl.style.cssText = 'font-size:.72rem;color:var(--smoke);word-break:break-all;margin-top:.2rem';

    useBtn.onclick = () => {
      // Call the named callback with the data
      if (cbName && typeof window[cbName] === 'function') {
        window[cbName](data);
      }
      // Also try to fire the custom event
      document.dispatchEvent(new CustomEvent('upload:selected', { detail: data }));
      showToast('✔ Image set!');
    };

    wrap.style.display = 'flex';
    // Hide the upload zone
    const zone = wrap.previousElementSibling;
    if (zone && zone.classList.contains('upload-zone')) {
      zone.style.display = 'none';
    }
  },

  _reset(zoneId, previewId) {
    const zone    = document.getElementById(zoneId);
    const preview = document.getElementById(previewId);
    if (zone)    zone.style.display    = '';
    if (preview) preview.style.display = 'none';
  },

  async toggleLibrary(libId, context, cbName, previewId) {
    const lib = document.getElementById(libId);
    if (!lib) return;

    if (lib.style.display !== 'none') {
      lib.style.display = 'none'; return;
    }

    lib.style.display = 'block';
    lib.innerHTML = `<div style="padding:1rem;text-align:center;color:var(--smoke)">Loading media…</div>`;

    try {
      const res  = await fetch(`/api/upload/list/${context}`, { credentials: 'include' });
      const data = await res.json();

      if (!data.files || !data.files.length) {
        lib.innerHTML = `<div style="padding:1rem;text-align:center;color:var(--smoke)">
          No files uploaded yet for ${context}.</div>`;
        return;
      }

      lib.innerHTML = `
        <div class="ul-grid">
          ${data.files.map(f => `
            <div class="ul-item" onclick="Uploader._selectFromLibrary(${JSON.stringify(f).replace(/"/g,'&quot;')},'${cbName}','${previewId}','${libId}')">
              ${f.type === 'video'
                ? `<video src="${f.url}" muted class="ul-thumb"></video>`
                : `<img src="${f.url}" alt="" class="ul-thumb" loading="lazy">`}
              <p class="ul-name">${f.filename.slice(0, 20)}${f.filename.length > 20 ? '…' : ''}</p>
              <p class="ul-size">${f.size_kb}KB</p>
            </div>`).join('')}
        </div>`;
    } catch(e) {
      lib.innerHTML = `<div style="padding:1rem;color:var(--danger)">Could not load media library.</div>`;
    }
  },

  _selectFromLibrary(fileData, cbName, previewId, libId) {
    this._showPreview(previewId, fileData, cbName);
    const lib = document.getElementById(libId);
    if (lib) lib.style.display = 'none';
  },
};

// Add upload CSS dynamically
(function injectUploadCSS() {
  if (document.getElementById('upload-styles')) return;
  const style = document.createElement('style');
  style.id = 'upload-styles';
  style.textContent = `
.upload-zone {
  border: 2px dashed var(--border, #C5DFF0);
  border-radius: 12px;
  padding: 2rem;
  text-align: center;
  transition: all .2s;
  background: var(--surface-2, #E8F4FD);
  cursor: pointer;
}
.upload-zone:hover, .upload-zone.drag-over {
  border-color: var(--ocean, #0096C7);
  background: rgba(0,150,199,.05);
}
.upload-zone.drag-over { transform: scale(1.01); }
.uz-icon { font-size: 2rem; margin-bottom: .4rem; }
.uz-label { font-size: .9rem; font-weight: 600; color: var(--ink, #0A1628); margin-bottom: .2rem; }
.uz-sub { font-size: .72rem; color: var(--smoke, #6B8CAE); margin-bottom: .8rem; }
.upload-preview {
  display: flex; gap: 1rem; align-items: flex-start;
  padding: .8rem; background: var(--surface, #fff);
  border: 1.5px solid var(--border, #C5DFF0); border-radius: 12px;
}
.up-media { flex-shrink: 0; }
.up-info { flex: 1; }
.up-filename { font-size: .82rem; font-weight: 600; color: var(--ink, #0A1628); }
.upload-library-toggle {
  font-size: .75rem; color: var(--ocean, #0096C7);
  cursor: pointer; padding: .5rem 0;
  transition: color .15s;
}
.upload-library-toggle:hover { color: var(--coral, #FF4757); }
.upload-library { margin-top: .5rem; }
.ul-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(90px, 1fr));
  gap: .5rem; max-height: 240px; overflow-y: auto;
  padding: .5rem; background: var(--surface, #fff);
  border: 1px solid var(--border, #C5DFF0); border-radius: 8px;
}
.ul-item {
  cursor: pointer; border-radius: 8px; overflow: hidden;
  border: 2px solid transparent; transition: border-color .15s;
  text-align: center;
}
.ul-item:hover { border-color: var(--coral, #FF4757); }
.ul-thumb { width: 100%; height: 70px; object-fit: cover; display: block; }
.ul-name { font-size: .6rem; color: var(--smoke, #6B8CAE); padding: 2px 4px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ul-size { font-size: .58rem; color: var(--whisper, #C5DFF0); padding: 0 4px 4px; }
  `;
  document.head.appendChild(style);
})();
