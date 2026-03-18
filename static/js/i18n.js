/* ═══════════════════════════════════════════════════════
   WANDERCHEAP — i18n Language System
   Supported: English (en), French (fr), Spanish (es)
   
   Usage:
     - Add data-i18n="key" to any element to auto-translate
     - Language persists in localStorage ('wc_lang')
     - Language switcher rendered by renderLangSwitcher()
═══════════════════════════════════════════════════════ */

const I18N = {
  _lang: 'en',
  _strings: {},
  _supported: ['en', 'fr', 'es'],

  // ── Load translations from API ──────────────────────
  async load(lang) {
    lang = lang || localStorage.getItem('wc_lang') || _detectBrowserLang() || 'en';
    if (!this._supported.includes(lang)) lang = 'en';
    this._lang = lang;

    try {
      const res  = await fetch(`/api/i18n/${lang}`);
      const data = await res.json();
      this._strings = data.translations || {};
    } catch(e) {
      console.warn('[i18n] Could not load translations, using keys as-is');
      this._strings = {};
    }

    this._apply();
    this._renderSwitcher();
    document.documentElement.lang = lang;
    localStorage.setItem('wc_lang', lang);
  },

  // ── Get a translated string ─────────────────────────
  t(key, fallback) {
    return this._strings[key] || fallback || key;
  },

  // ── Apply translations to [data-i18n] elements ──────
  _apply() {
    document.querySelectorAll('[data-i18n]').forEach(el => {
      const key = el.getAttribute('data-i18n');
      const val = this._strings[key];
      if (!val) return;
      // Handle placeholder vs text content
      if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
        el.placeholder = val;
      } else {
        el.textContent = val;
      }
    });

    // data-i18n-html allows HTML content
    document.querySelectorAll('[data-i18n-html]').forEach(el => {
      const key = el.getAttribute('data-i18n-html');
      const val = this._strings[key];
      if (val) el.innerHTML = val;
    });
  },

  // ── Switch language ─────────────────────────────────
  async switch(lang) {
    await this.load(lang);
    // Reload dynamic content so it uses the new language
    if (typeof loadBlogPosts === 'function')        loadBlogPosts();
    if (typeof loadDestinations === 'function')     loadDestinations();
    if (typeof loadFeaturedPosts === 'function')    loadFeaturedPosts();
    if (typeof loadTopDestinations === 'function')  loadTopDestinations();
  },

  // ── Render the language switcher buttons ────────────
  _renderSwitcher() {
    const containers = document.querySelectorAll('.lang-switcher');
    if (!containers.length) return;

    const langs = [
      { code: 'en', flag: '🇬🇧', name: 'EN' },
      { code: 'fr', flag: '🇫🇷', name: 'FR' },
      { code: 'es', flag: '🇪🇸', name: 'ES' },
    ];

    const html = langs.map(l => `
      <button
        onclick="I18N.switch('${l.code}')"
        class="lang-btn ${this._lang === l.code ? 'active' : ''}"
        title="${l.name}"
        aria-label="Switch to ${l.name}">
        ${l.flag} ${l.name}
      </button>`).join('');

    containers.forEach(c => c.innerHTML = html);
  },
};

// Detect from browser
function _detectBrowserLang() {
  const bl = (navigator.language || '').toLowerCase().slice(0, 2);
  return ['fr', 'es'].includes(bl) ? bl : 'en';
}

// Auto-boot when DOM ready
document.addEventListener('DOMContentLoaded', () => I18N.load());
