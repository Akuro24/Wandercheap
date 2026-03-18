/* ═══════════════════════════════════════════════════════
   WANDERCHEAP — Currency Converter Widget
   Injects a floating currency converter widget on all pages.
   Also handles: i18n translations, affiliate click tracking.
═══════════════════════════════════════════════════════ */

const WC = window.WC || {};

// ── Config ────────────────────────────────────────────
WC.API = window.location.origin;

// ════════════════════════════════════════════
//  1. CURRENCY CONVERTER
// ════════════════════════════════════════════
WC.Currency = {
  _rates:   null,
  _currencies: [],
  _widget:  null,

  async init() {
    await this._loadCurrencies();
    this._injectWidget();
    this._injectFloatingButton();
  },

  async _loadCurrencies() {
    try {
      const [ratesRes, currRes] = await Promise.all([
        fetch(`${WC.API}/api/currency/rates`),
        fetch(`${WC.API}/api/currency/currencies`),
      ]);
      const ratesData = await ratesRes.json();
      const currData  = await currRes.json();
      this._rates      = ratesData.rates || {};
      this._currencies = currData.currencies || [];
    } catch(e) {
      console.warn('[WC] Currency load failed:', e.message);
    }
  },

  _currencyOptions(selected) {
    return this._currencies.map(c =>
      `<option value="${c.code}" ${c.code === selected ? 'selected' : ''}>${c.code} — ${c.name}</option>`
    ).join('');
  },

  async convert() {
    const from   = document.getElementById('wc-from-cur')?.value || 'USD';
    const to     = document.getElementById('wc-to-cur')?.value   || 'THB';
    const amount = parseFloat(document.getElementById('wc-amount')?.value) || 1;
    const result = document.getElementById('wc-result');
    if (!result) return;

    result.textContent = '…';
    try {
      const res  = await fetch(`${WC.API}/api/currency/convert?from=${from}&to=${to}&amount=${amount}`);
      const data = await res.json();
      if (data.result_display) {
        result.innerHTML = `
          <span class="wc-amount-big">${amount} ${from} = <strong>${data.result_display} ${to}</strong></span>
          <span class="wc-rate-small">1 ${from} = ${data.rate} ${to} &nbsp;·&nbsp; 1 ${to} = ${data.inverse_rate} ${from}</span>`;
      } else {
        result.textContent = data.error || 'Conversion failed.';
      }
    } catch(e) {
      result.textContent = 'Could not load rates.';
    }
  },

  async loadPopular() {
    try {
      const res  = await fetch(`${WC.API}/api/currency/popular`);
      const data = await res.json();
      const el   = document.getElementById('wc-popular-pairs');
      if (!el || !data.pairs) return;
      el.innerHTML = data.pairs.map(p => `
        <div class="wc-pair" onclick="WC.Currency._quickSet('${p.from}','${p.to}')">
          <span class="wc-pair-label">${p.label}</span>
          <span class="wc-pair-rate">${p.example}</span>
        </div>`).join('');
    } catch(e) {}
  },

  _quickSet(from, to) {
    const f = document.getElementById('wc-from-cur');
    const t = document.getElementById('wc-to-cur');
    if (f) f.value = from;
    if (t) t.value = to;
    this.convert();
  },

  _injectWidget() {
    const placeholder = document.getElementById('currency-converter');
    if (!placeholder) return;
    placeholder.innerHTML = this._widgetHTML();
    this.loadPopular();
    this.convert();
  },

  _widgetHTML() {
    const fromOpts = this._currencyOptions('USD');
    const toOpts   = this._currencyOptions('THB');
    return `
      <div class="wc-converter">
        <div class="wc-conv-head">
          <span>💱</span>
          <h3>Currency Converter</h3>
          <span class="wc-conv-note">Live rates, updated every 6 hours</span>
        </div>
        <div class="wc-conv-form">
          <div class="wc-conv-field">
            <label>Amount</label>
            <input id="wc-amount" type="number" value="100" min="0" step="any" oninput="WC.Currency.convert()">
          </div>
          <div class="wc-conv-field">
            <label>From</label>
            <select id="wc-from-cur" onchange="WC.Currency.convert()">${fromOpts}</select>
          </div>
          <button class="wc-swap-btn" onclick="WC.Currency._swapCurrencies()" title="Swap currencies">⇄</button>
          <div class="wc-conv-field">
            <label>To</label>
            <select id="wc-to-cur" onchange="WC.Currency.convert()">${toOpts}</select>
          </div>
        </div>
        <div class="wc-result" id="wc-result">Select currencies above</div>
        <div class="wc-popular-wrap">
          <p class="wc-popular-label">Popular travel pairs:</p>
          <div id="wc-popular-pairs"></div>
        </div>
      </div>`;
  },

  _swapCurrencies() {
    const f = document.getElementById('wc-from-cur');
    const t = document.getElementById('wc-to-cur');
    if (!f || !t) return;
    [f.value, t.value] = [t.value, f.value];
    this.convert();
  },

  // Floating button version
  _injectFloatingButton() {
    if (document.getElementById('wc-currency-btn')) return;

    const btn = document.createElement('div');
    btn.id = 'wc-currency-btn';
    btn.innerHTML = '💱';
    btn.title = 'Currency Converter';
    btn.setAttribute('aria-label', 'Open currency converter');
    document.body.appendChild(btn);

    // Build popup
    const popup = document.createElement('div');
    popup.id = 'wc-currency-popup';
    popup.style.display = 'none';
    popup.innerHTML = `
      <div class="wc-popup-head">
        <span>💱 Currency Converter</span>
        <button onclick="document.getElementById('wc-currency-popup').style.display='none'">✕</button>
      </div>
      <div class="wc-conv-form">
        <div class="wc-conv-field">
          <label>Amount</label>
          <input id="wc-fl-amount" type="number" value="100" min="0" step="any" oninput="WC.Currency._floatConvert()">
        </div>
        <div class="wc-conv-field">
          <label>From</label>
          <select id="wc-fl-from" onchange="WC.Currency._floatConvert()">${this._currencyOptions('USD')}</select>
        </div>
        <button class="wc-swap-btn" onclick="WC.Currency._floatSwap()">⇄</button>
        <div class="wc-conv-field">
          <label>To</label>
          <select id="wc-fl-to" onchange="WC.Currency._floatConvert()">${this._currencyOptions('THB')}</select>
        </div>
      </div>
      <div class="wc-result" id="wc-fl-result">…</div>`;
    document.body.appendChild(popup);

    btn.addEventListener('click', () => {
      const isOpen = popup.style.display !== 'none';
      popup.style.display = isOpen ? 'none' : 'block';
      if (!isOpen) this._floatConvert();
    });
    document.addEventListener('click', e => {
      if (!btn.contains(e.target) && !popup.contains(e.target))
        popup.style.display = 'none';
    });
  },

  async _floatConvert() {
    const from   = document.getElementById('wc-fl-from')?.value || 'USD';
    const to     = document.getElementById('wc-fl-to')?.value   || 'THB';
    const amount = parseFloat(document.getElementById('wc-fl-amount')?.value) || 1;
    const result = document.getElementById('wc-fl-result');
    if (!result) return;
    result.textContent = '…';
    try {
      const res  = await fetch(`${WC.API}/api/currency/convert?from=${from}&to=${to}&amount=${amount}`);
      const data = await res.json();
      result.innerHTML = data.result_display
        ? `<span class="wc-amount-big">${amount} ${from} = <strong>${data.result_display} ${to}</strong></span><span class="wc-rate-small">Rate: 1 ${from} = ${data.rate} ${to}</span>`
        : (data.error || 'Error');
    } catch(e) { result.textContent = 'Offline'; }
  },

  _floatSwap() {
    const f = document.getElementById('wc-fl-from');
    const t = document.getElementById('wc-fl-to');
    if (f && t) { [f.value, t.value] = [t.value, f.value]; this._floatConvert(); }
  },
};


// ════════════════════════════════════════════
//  2. I18N LANGUAGE SWITCHER
// ════════════════════════════════════════════
WC.I18n = {
  _t:    {},
  _lang: 'en',

  async init() {
    this._lang = localStorage.getItem('wc_lang') || this._detectBrowserLang();
    await this._loadTranslations(this._lang);
    this._apply();
    this._injectSwitcher();
  },

  _detectBrowserLang() {
    const bl = (navigator.language || 'en').substring(0, 2).toLowerCase();
    return ['en', 'fr', 'es'].includes(bl) ? bl : 'en';
  },

  async _loadTranslations(lang) {
    try {
      const res  = await fetch(`${WC.API}/api/i18n/${lang}`);
      const data = await res.json();
      this._t    = data.translations || {};
      this._lang = data.lang || lang;
    } catch(e) {}
  },

  t(key) { return this._t[key] || key; },

  _apply() {
    document.querySelectorAll('[data-i18n]').forEach(el => {
      const key = el.getAttribute('data-i18n');
      const val = this.t(key);
      if (val && val !== key) {
        if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
          el.placeholder = val;
        } else {
          el.textContent = val;
        }
      }
    });
    document.documentElement.lang = this._lang;
  },

  async switchTo(lang) {
    localStorage.setItem('wc_lang', lang);
    await this._loadTranslations(lang);
    this._apply();
    this._updateSwitcherUI(lang);
  },

  _injectSwitcher() {
    const existing = document.getElementById('wc-lang-switcher');
    if (existing) { this._updateSwitcherUI(this._lang); return; }

    const el = document.createElement('div');
    el.id = 'wc-lang-switcher';
    el.innerHTML = `
      <button class="wc-lang-active" onclick="document.getElementById('wc-lang-dropdown').classList.toggle('open')">
        <span id="wc-lang-flag">${this._langFlag(this._lang)}</span>
        <span id="wc-lang-code">${this._lang.toUpperCase()}</span>
        <span>▾</span>
      </button>
      <div class="wc-lang-dropdown" id="wc-lang-dropdown">
        <div class="wc-lang-opt" onclick="WC.I18n.switchTo('en')">🇬🇧 English</div>
        <div class="wc-lang-opt" onclick="WC.I18n.switchTo('fr')">🇫🇷 Français</div>
        <div class="wc-lang-opt" onclick="WC.I18n.switchTo('es')">🇪🇸 Español</div>
      </div>`;

    // Inject into nav
    const nav = document.querySelector('nav');
    if (nav) nav.appendChild(el);

    document.addEventListener('click', e => {
      if (!el.contains(e.target))
        document.getElementById('wc-lang-dropdown')?.classList.remove('open');
    });
  },

  _langFlag(lang) {
    return { en: '🇬🇧', fr: '🇫🇷', es: '🇪🇸' }[lang] || '🌐';
  },

  _updateSwitcherUI(lang) {
    const f = document.getElementById('wc-lang-flag');
    const c = document.getElementById('wc-lang-code');
    if (f) f.textContent = this._langFlag(lang);
    if (c) c.textContent = lang.toUpperCase();
  },
};


// ════════════════════════════════════════════
//  3. AFFILIATE CLICK TRACKING
// ════════════════════════════════════════════
WC.Affiliate = {
  /**
   * Wrap all affiliate links on the page with the tracking redirect.
   * Call once on DOMContentLoaded.
   */
  init() {
    const AFFILIATE_DOMAINS = [
      'kiwi.tpo.lu', 'trip.com/t/', 'airalo.tpo.lu',
      'klook.tpo.lu', 'nordvpn.tpo.lu', 'airhelp.tpo.lu',
      'safetywing.com',
    ];

    document.querySelectorAll('a[href]').forEach(link => {
      const href = link.getAttribute('href') || '';
      const isAffiliate = AFFILIATE_DOMAINS.some(d => href.includes(d));
      if (!isAffiliate) return;
      if (href.includes('/api/affiliate/click')) return; // already wrapped

      const partner  = this._detectPartner(href);
      const postSlug = this._currentPostSlug();
      const encoded  = encodeURIComponent(href);
      const trackUrl = `${WC.API}/api/affiliate/click?url=${encoded}&partner=${partner}&post=${postSlug}&page=${encodeURIComponent(window.location.pathname)}`;

      link.setAttribute('href', trackUrl);
    });
  },

  _detectPartner(url) {
    if (url.includes('kiwi'))     return 'kiwi';
    if (url.includes('trip.com')) return 'trip';
    if (url.includes('airalo'))   return 'airalo';
    if (url.includes('klook'))    return 'klook';
    if (url.includes('nordvpn'))  return 'nordvpn';
    if (url.includes('airhelp'))  return 'airhelp';
    if (url.includes('safetywing')) return 'safetywing';
    return 'other';
  },

  _currentPostSlug() {
    const m = window.location.pathname.match(/\/post\/([^/]+)/);
    return m ? m[1] : '';
  },
};


// ════════════════════════════════════════════
//  4. DRAG & DROP IMAGE UPLOAD
// ════════════════════════════════════════════
WC.Uploader = {
  /**
   * Turn any element into a drag & drop upload zone.
   * @param {string} containerId  - element to make droppable
   * @param {string} context      - 'posts' | 'destinations' | 'gear'
   * @param {function} onSuccess  - called with { url, type } on success
   */
  init(containerId, context, onSuccess) {
    const el = document.getElementById(containerId);
    if (!el) return;

    el.innerHTML = this._zoneHTML(containerId);

    const zone  = el.querySelector('.wc-drop-zone');
    const input = el.querySelector('.wc-file-input');

    ['dragenter','dragover'].forEach(evt =>
      zone.addEventListener(evt, e => { e.preventDefault(); zone.classList.add('drag-over'); })
    );
    ['dragleave','drop'].forEach(evt =>
      zone.addEventListener(evt, e => { e.preventDefault(); zone.classList.remove('drag-over'); })
    );
    zone.addEventListener('drop', e => {
      const files = e.dataTransfer?.files;
      if (files?.length) this._upload(files[0], context, el, onSuccess);
    });
    zone.addEventListener('click', () => input.click());
    input.addEventListener('change', () => {
      if (input.files?.length) this._upload(input.files[0], context, el, onSuccess);
    });
  },

  _zoneHTML(id) {
    return `
      <div class="wc-drop-zone" role="button" tabindex="0" aria-label="Upload image or video">
        <div class="wc-drop-icon">📁</div>
        <p class="wc-drop-text">Drag & drop or <span class="wc-drop-link">click to browse</span></p>
        <p class="wc-drop-hint">JPG, PNG, WebP, MP4, WebM · Max 8MB</p>
        <div class="wc-upload-preview" id="${id}-preview" style="display:none"></div>
        <div class="wc-upload-status" id="${id}-status"></div>
      </div>
      <input class="wc-file-input" type="file" accept="image/*,video/mp4,video/webm" style="display:none">`;
  },

  async _upload(file, context, container, onSuccess) {
    const statusEl  = container.querySelector('.wc-upload-status');
    const previewEl = container.querySelector('.wc-upload-preview');
    const zoneEl    = container.querySelector('.wc-drop-zone');

    statusEl.textContent = '⏳ Uploading…';
    zoneEl.classList.add('uploading');

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res  = await fetch(`${WC.API}/api/upload/${context}`, {
        method: 'POST',
        credentials: 'include',
        body: formData,
      });
      const data = await res.json();

      if (!res.ok || !data.success) {
        statusEl.innerHTML = `<span style="color:var(--danger)">❌ ${data.error || 'Upload failed'}</span>`;
        zoneEl.classList.remove('uploading');
        return;
      }

      // Show preview
      previewEl.style.display = 'block';
      if (data.type === 'video') {
        previewEl.innerHTML = `<video src="${data.url}" autoplay muted loop playsinline></video>`;
      } else {
        previewEl.innerHTML = `<img src="${data.url}" alt="Upload preview">`;
      }

      statusEl.innerHTML = `<span style="color:var(--ok)">✅ Uploaded (${data.size_kb}KB)</span>
        <button class="wc-use-btn" onclick="WC.Uploader._copyUrl('${data.url}')">Copy URL</button>`;

      zoneEl.classList.remove('uploading');
      if (onSuccess) onSuccess(data);

    } catch(e) {
      statusEl.innerHTML = `<span style="color:var(--danger)">❌ Network error. Is the server running?</span>`;
      zoneEl.classList.remove('uploading');
    }
  },

  _copyUrl(url) {
    navigator.clipboard?.writeText(url).then(() => {
      WC._toast('URL copied to clipboard! ✅');
    }).catch(() => {
      prompt('Copy this URL:', url);
    });
  },
};


// ════════════════════════════════════════════
//  5. SHARED TOAST
// ════════════════════════════════════════════
WC._toast = function(msg, type = 'ok') {
  let el = document.getElementById('wc-toast');
  if (!el) {
    el = document.createElement('div');
    el.id = 'wc-toast';
    document.body.appendChild(el);
  }
  el.textContent = msg;
  el.style.borderLeftColor = type === 'ok' ? 'var(--lagoon, #48CAE4)' : 'var(--coral, #FF4757)';
  el.classList.add('show');
  clearTimeout(el._t);
  el._t = setTimeout(() => el.classList.remove('show'), 3200);
};


// ════════════════════════════════════════════
//  CSS — injected once
// ════════════════════════════════════════════
(function injectCSS() {
  if (document.getElementById('wc-widgets-css')) return;
  const style = document.createElement('style');
  style.id = 'wc-widgets-css';
  style.textContent = `
/* ── Currency converter ── */
.wc-converter{background:var(--surface,#fff);border:1.5px solid var(--border,#C5DFF0);border-radius:14px;padding:1.8rem;margin:2rem 0}
.wc-conv-head{display:flex;align-items:center;gap:.6rem;margin-bottom:1.2rem}
.wc-conv-head h3{font-family:'Fraunces',serif;font-size:1.2rem;font-weight:700;color:var(--ink,#0A1628)}
.wc-conv-note{font-size:.72rem;color:var(--smoke,#6B8CAE);margin-left:auto}
.wc-conv-form{display:flex;align-items:flex-end;gap:.8rem;flex-wrap:wrap;margin-bottom:1.2rem}
.wc-conv-field{display:flex;flex-direction:column;gap:.3rem;flex:1;min-width:120px}
.wc-conv-field label{font-size:.7rem;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:var(--smoke)}
.wc-conv-field input,.wc-conv-field select{padding:10px 12px;border:1.5px solid var(--border,#C5DFF0);border-radius:8px;font-size:.9rem;color:var(--ink);background:var(--surface-2,#E8F4FD);transition:border-color .2s;font-family:inherit}
.wc-conv-field input:focus,.wc-conv-field select:focus{outline:none;border-color:var(--ocean,#0096C7)}
.wc-swap-btn{width:36px;height:36px;border-radius:50%;background:var(--surface-2);border:1.5px solid var(--border);cursor:pointer;font-size:1rem;display:flex;align-items:center;justify-content:center;transition:all .2s;flex-shrink:0;margin-bottom:2px}
.wc-swap-btn:hover{background:var(--coral,#FF4757);color:#fff;border-color:var(--coral)}
.wc-result{background:var(--surface-2,#E8F4FD);border-radius:10px;padding:1rem 1.3rem;font-size:.88rem;color:var(--smoke);display:flex;flex-direction:column;gap:.3rem;min-height:56px;align-items:flex-start;justify-content:center}
.wc-amount-big{font-size:1rem;color:var(--ink);font-weight:500}
.wc-amount-big strong{color:var(--ocean,#0096C7);font-size:1.2rem}
.wc-rate-small{font-size:.72rem;color:var(--smoke)}
.wc-popular-wrap{margin-top:1.2rem}
.wc-popular-label{font-size:.7rem;text-transform:uppercase;letter-spacing:.1em;color:var(--smoke);margin-bottom:.6rem;font-weight:600}
.wc-pair{display:flex;justify-content:space-between;padding:7px 10px;border-radius:6px;cursor:pointer;transition:background .15s;font-size:.8rem}
.wc-pair:hover{background:var(--surface-2)}
.wc-pair-label{color:var(--text,#1E3A5F)}
.wc-pair-rate{color:var(--ocean);font-weight:600}

/* ── Floating button ── */
#wc-currency-btn{position:fixed;bottom:5rem;right:2rem;width:48px;height:48px;background:linear-gradient(135deg,var(--ocean,#0096C7),var(--lagoon,#48CAE4));border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:1.3rem;cursor:pointer;z-index:390;box-shadow:0 4px 18px rgba(0,150,199,.4);transition:transform .2s,box-shadow .2s;user-select:none}
#wc-currency-btn:hover{transform:translateY(-2px) scale(1.08);box-shadow:0 8px 24px rgba(0,150,199,.5)}
#wc-currency-popup{position:fixed;bottom:9.5rem;right:1.5rem;width:320px;background:var(--surface,#fff);border:1.5px solid var(--border);border-radius:14px;padding:1.2rem;z-index:395;box-shadow:0 12px 40px rgba(10,22,40,.2);max-height:80vh;overflow-y:auto}
.wc-popup-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:1rem;font-weight:600;font-size:.88rem;color:var(--ink)}
.wc-popup-head button{background:none;border:none;cursor:pointer;font-size:1.1rem;color:var(--smoke);padding:2px 6px;border-radius:4px}
.wc-popup-head button:hover{background:var(--surface-2)}

/* ── Language switcher ── */
#wc-lang-switcher{position:relative;margin-left:.5rem}
.wc-lang-active{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.15);color:rgba(255,255,255,.8);border-radius:6px;padding:6px 10px;cursor:pointer;font-size:.78rem;font-family:inherit;display:flex;align-items:center;gap:.35rem;transition:all .2s}
.wc-lang-active:hover{background:rgba(255,255,255,.14);color:#fff}
.wc-lang-dropdown{position:absolute;top:calc(100% + 4px);right:0;background:var(--nav-2,#013A63);border:1px solid rgba(255,255,255,.1);border-radius:8px;overflow:hidden;min-width:130px;z-index:600;display:none;box-shadow:0 8px 24px rgba(0,0,0,.3)}
.wc-lang-dropdown.open{display:block}
.wc-lang-opt{padding:9px 14px;font-size:.82rem;color:rgba(255,255,255,.75);cursor:pointer;transition:background .15s}
.wc-lang-opt:hover{background:rgba(255,255,255,.08);color:#fff}

/* ── Drag & drop uploader ── */
.wc-drop-zone{border:2px dashed var(--border,#C5DFF0);border-radius:12px;padding:1.8rem;text-align:center;cursor:pointer;transition:all .2s;background:var(--surface-2,#E8F4FD)}
.wc-drop-zone:hover,.wc-drop-zone.drag-over{border-color:var(--ocean,#0096C7);background:rgba(0,150,199,.04)}
.wc-drop-zone.uploading{opacity:.7;pointer-events:none}
.wc-drop-icon{font-size:2rem;margin-bottom:.5rem}
.wc-drop-text{font-size:.88rem;color:var(--slate,#1E3A5F);margin-bottom:.2rem}
.wc-drop-link{color:var(--ocean);text-decoration:underline;font-weight:500}
.wc-drop-hint{font-size:.72rem;color:var(--smoke)}
.wc-upload-preview{margin-top:.8rem;border-radius:8px;overflow:hidden}
.wc-upload-preview img,.wc-upload-preview video{max-width:100%;max-height:200px;object-fit:cover;display:block;border-radius:8px}
.wc-upload-status{font-size:.78rem;margin-top:.5rem;display:flex;align-items:center;gap:.6rem;flex-wrap:wrap}
.wc-use-btn{padding:4px 10px;background:var(--ocean);color:#fff;border:none;border-radius:4px;font-size:.72rem;cursor:pointer;font-family:inherit}
.wc-use-btn:hover{background:#007FAD}

@media(max-width:600px){
  #wc-currency-popup{right:.5rem;left:.5rem;width:auto;bottom:8rem}
  .wc-conv-form{flex-direction:column}
  .wc-swap-btn{transform:rotate(90deg)}
}`;
  document.head.appendChild(style);
})();


// ════════════════════════════════════════════
//  BOOT — run when DOM is ready
// ════════════════════════════════════════════
document.addEventListener('DOMContentLoaded', async () => {
  // Init i18n first (fastest, affects visible text)
  await WC.I18n.init();

  // Init currency converter
  await WC.Currency.init();

  // Init affiliate tracking (wraps links)
  WC.Affiliate.init();
});

window.WC = WC;
