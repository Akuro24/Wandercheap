/* ═══════════════════════════════════════════════════════
   WANDERCHEAP — API Integration Layer
   Connects frontend to Flask backend
   Handles: GA4, EmailJS, Kiwi flights, newsletter, contact
═══════════════════════════════════════════════════════ */

const API_BASE = window.location.hostname === 'localhost'
  ? 'http://localhost:5000/api'
  : '/api';

// ── 1. GOOGLE ANALYTICS 4 ─────────────────────────────
const GA = {
  async init() {
    try {
      const res  = await fetch(`${API_BASE}/analytics/ga-config`);
      const data = await res.json();
      if (!data.configured) return;

      // Inject GA4 script
      const s    = document.createElement('script');
      s.async    = true;
      s.src      = data.gtag_url;
      document.head.appendChild(s);

      window.dataLayer = window.dataLayer || [];
      window.gtag = function(){ dataLayer.push(arguments); };
      gtag('js', new Date());
      gtag('config', data.tracking_id, {
        page_path: window.location.pathname,
        send_page_view: true,
      });

      GA._id = data.tracking_id;
      console.log('[WC] GA4 loaded:', data.tracking_id);
    } catch(e) {
      console.warn('[WC] GA4 init failed:', e.message);
    }
  },

  event(name, params = {}) {
    if (typeof gtag === 'function') {
      gtag('event', name, params);
    }
  },

  pageView(path) {
    if (typeof gtag === 'function') {
      gtag('config', GA._id, { page_path: path });
    }
    // Also track internally
    fetch(`${API_BASE}/analytics/track`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path, referrer: document.referrer }),
    }).catch(() => {});
  },
};

// ── 2. EMAILJS CONTACT FORM ───────────────────────────
const ContactForm = {
  _loaded: false,

  async loadEmailJS() {
    if (this._loaded) return;
    try {
      const res  = await fetch(`${API_BASE}/settings/public`);
      const cfg  = await res.json();
      this._serviceId  = cfg.emailjs_service;
      this._templateId = cfg.emailjs_template;
      this._publicKey  = cfg.emailjs_public;

      if (this._publicKey && this._publicKey !== 'YOUR_EMAILJS_PUBLIC_KEY') {
        // Load EmailJS SDK
        const s   = document.createElement('script');
        s.src     = 'https://cdn.jsdelivr.net/npm/@emailjs/browser@4/dist/email.min.js';
        s.onload  = () => { emailjs.init(this._publicKey); this._loaded = true; };
        document.head.appendChild(s);
      }
    } catch(e) {
      console.warn('[WC] EmailJS config failed:', e.message);
    }
  },

  async send({ name, email, subject, message }) {
    // 1. Save to backend DB first
    let backendOk = false;
    try {
      const res  = await fetch(`${API_BASE}/contact/send`, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ name, email, subject, message }),
      });
      const data = await res.json();
      if (!res.ok) return { success: false, errors: data.errors };
      backendOk = true;
    } catch(e) {
      return { success: false, error: 'Connection error. Please try again.' };
    }

    // 2. Send email via EmailJS (optional — graceful if not configured)
    if (this._loaded && typeof emailjs !== 'undefined') {
      try {
        await emailjs.send(this._serviceId, this._templateId, {
          from_name:  name,
          from_email: email,
          subject,
          message,
          to_name:    'Brandon',
        });
      } catch(e) {
        console.warn('[WC] EmailJS send failed (message saved to DB):', e);
      }
    }

    GA.event('contact_form_submit', { event_category: 'engagement' });
    return { success: true };
  },
};

// ── 3. NEWSLETTER ─────────────────────────────────────
const Newsletter = {
  async subscribe(email, source = 'website') {
    if (!email || !email.includes('@')) {
      return { success: false, error: 'Please enter a valid email address.' };
    }
    try {
      const res  = await fetch(`${API_BASE}/newsletter/subscribe`, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ email, source }),
      });
      const data = await res.json();
      GA.event('newsletter_subscribe', { event_category: 'engagement', source });
      return data;
    } catch(e) {
      return { success: false, error: 'Connection error. Please try again.' };
    }
  },

  async loadCount() {
    try {
      const res  = await fetch(`${API_BASE}/newsletter/count`);
      const data = await res.json();
      document.querySelectorAll('[data-subscriber-count]').forEach(el => {
        el.textContent = `Join ${data.display} budget travellers`;
      });
    } catch(e) {}
  },
};

// ── 4. FLIGHT SEARCH ──────────────────────────────────
const FlightSearch = {
  _container: null,

  async search({ origin, destination, dateFrom, dateTo } = {}) {
    if (!origin || !destination) return;

    this._setLoading(true);
    GA.event('flight_search', {
      event_category: 'engagement',
      origin,
      destination,
    });

    try {
      const params = new URLSearchParams({ origin, destination });
      if (dateFrom) params.set('date_from', dateFrom);
      if (dateTo)   params.set('date_to',   dateTo);

      const res  = await fetch(`${API_BASE}/flights/search?${params}`);
      const data = await res.json();
      this._render(data);
    } catch(e) {
      this._renderError('Could not fetch flights. Please try again.');
    } finally {
      this._setLoading(false);
    }
  },

  async loadPopularRoutes(containerId) {
    try {
      const res    = await fetch(`${API_BASE}/flights/popular`);
      const data   = await res.json();
      const target = document.getElementById(containerId);
      if (!target) return;
      target.innerHTML = data.routes.map(r => `
        <button class="route-pill" onclick="FlightSearch.quickSearch('${r.from}','${r.to}')">
          <span>${r.label}</span>
          <span class="route-price">${r.typical}</span>
        </button>`).join('');
    } catch(e) {}
  },

  quickSearch(origin, destination) {
    const oEl = document.getElementById('fs-origin');
    const dEl = document.getElementById('fs-destination');
    if (oEl) oEl.value = origin;
    if (dEl) dEl.value = destination;
    this.search({ origin, destination });
    document.getElementById('flight-search-section')?.scrollIntoView({ behavior: 'smooth' });
  },

  _setLoading(on) {
    const btn = document.getElementById('fs-search-btn');
    if (btn) btn.textContent = on ? 'Searching…' : 'Search Flights';
    const results = document.getElementById('fs-results');
    if (results && on) results.innerHTML = '<div class="fs-loading">🔍 Searching cheap flights…</div>';
  },

  _render(data) {
    const el = document.getElementById('fs-results');
    if (!el) return;

    if (!data.flights || data.flights.length === 0) {
      el.innerHTML = `<div class="fs-empty">
        <p>No flights found for those dates. Try wider date ranges or check <a href="https://kiwi.tpo.lu/x91Fgm03" target="_blank">Kiwi.com directly →</a></p>
      </div>`;
      return;
    }

    const mockNote = data.is_mock
      ? `<div class="fs-mock-note">⚙️ Showing demo results — <a href="#" onclick="showPage('about')">add your Kiwi API key</a> to see live prices.</div>`
      : '';
    const cacheNote = data.cached
      ? `<span class="fs-cache-badge">⚡ Cached</span>` : '';

    el.innerHTML = mockNote + `
      <div class="fs-header">
        <span>${data.count} flights found ${cacheNote}</span>
        <a href="https://kiwi.tpo.lu/x91Fgm03" target="_blank" rel="noopener" class="btn btn-primary btn-sm">See all on Kiwi.com →</a>
      </div>
      <div class="fs-list">
        ${data.flights.map(f => this._flightCard(f)).join('')}
      </div>`;
  },

  _flightCard(f) {
    const depart = f.depart_ts
      ? new Date(f.depart_ts * 1000).toLocaleDateString('en-GB', { day:'numeric', month:'short' })
      : '—';
    const airlines = (f.airlines || []).join(' + ');
    return `
      <div class="fs-card">
        <div class="fs-route">
          <span class="fs-code">${f.from_code}</span>
          <span class="fs-arrow">→</span>
          <span class="fs-code">${f.to_code}</span>
        </div>
        <div class="fs-meta">
          <span>${airlines}</span>
          <span>·</span>
          <span>${f.duration}</span>
          <span>·</span>
          <span>${depart}</span>
        </div>
        <div class="fs-price-row">
          <span class="fs-price">$${f.price_usd}</span>
          <a href="${f.book_url}" target="_blank" rel="noopener"
             class="btn btn-primary btn-sm"
             onclick="GA.event('flight_click',{price:${f.price_usd}})">
            Book →
          </a>
        </div>
      </div>`;
  },

  _renderError(msg) {
    const el = document.getElementById('fs-results');
    if (el) el.innerHTML = `<div class="fs-error">⚠️ ${msg}</div>`;
  },
};

// ── 5. CONTACT PAGE HANDLER ───────────────────────────
function submitContactForm() {
  const btn  = document.getElementById('contact-submit-btn');
  const name = document.getElementById('cf-name')?.value.trim();
  const email= document.getElementById('cf-email')?.value.trim();
  const subj = document.getElementById('cf-subject')?.value.trim();
  const msg  = document.getElementById('cf-message')?.value.trim();

  if (!name || !email || !msg) {
    showToast('Please fill in all required fields.'); return;
  }

  if (btn) { btn.textContent = 'Sending…'; btn.disabled = true; }

  ContactForm.send({ name, email, subject: subj || 'Message from WanderCheap', message: msg })
    .then(res => {
      if (res.success) {
        showToast('Message sent! I'll get back to you within 48 hours. 🌍');
        ['cf-name','cf-email','cf-subject','cf-message'].forEach(id => {
          const el = document.getElementById(id);
          if (el) el.value = '';
        });
      } else {
        const errs = res.errors
          ? Object.values(res.errors).join(' ')
          : (res.error || 'Something went wrong.');
        showToast(errs);
      }
    })
    .finally(() => {
      if (btn) { btn.textContent = 'Send Message'; btn.disabled = false; }
    });
}

// Override the existing subscribeNewsletter to use the API
function subscribeNewsletter(source) {
  const inputs = document.querySelectorAll('.nl-form input[type="email"], .post-signup-form input[type="email"]');
  const input  = inputs[0];
  if (!input || !input.value.includes('@')) {
    showToast('Please enter a valid email address.'); return;
  }
  const email = input.value.trim();
  Newsletter.subscribe(email, source || 'website').then(res => {
    showToast(res.message || (res.success ? 'Subscribed! 🌍' : res.error));
    if (res.success) input.value = '';
  });
}

// ── 6. FLIGHT SEARCH WIDGET HTML INJECTION ────────────
function renderFlightWidget(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  el.innerHTML = `
    <div class="flight-widget" id="flight-search-section">
      <div class="fw-header">
        <h3>🔍 Search Cheap Flights</h3>
        <p>Live prices via Kiwi.com — updated every 6 hours</p>
      </div>
      <div class="fw-form">
        <div class="fw-field">
          <label>From (airport code)</label>
          <input id="fs-origin" type="text" placeholder="e.g. LHR" maxlength="3" style="text-transform:uppercase">
        </div>
        <div class="fw-field">
          <label>To (airport code)</label>
          <input id="fs-destination" type="text" placeholder="e.g. BKK" maxlength="3" style="text-transform:uppercase">
        </div>
        <div class="fw-field">
          <label>Depart from</label>
          <input id="fs-date-from" type="date">
        </div>
        <div class="fw-field">
          <label>Depart to</label>
          <input id="fs-date-to" type="date">
        </div>
      </div>
      <button id="fs-search-btn" class="btn btn-primary" onclick="FlightSearch.search({
        origin: document.getElementById('fs-origin').value.toUpperCase(),
        destination: document.getElementById('fs-destination').value.toUpperCase(),
        dateFrom: document.getElementById('fs-date-from').value,
        dateTo: document.getElementById('fs-date-to').value,
      })">Search Flights</button>
      <div class="fw-popular">
        <p class="fw-popular-label">Popular routes:</p>
        <div id="fw-popular-routes"></div>
      </div>
      <div id="fs-results"></div>
    </div>`;

  FlightSearch.loadPopularRoutes('fw-popular-routes');
}

// ── 7. CONTACT PAGE HTML INJECTION ────────────────────
function renderContactPage(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  el.innerHTML = `
    <div class="contact-form-wrap">
      <div class="cf-info">
        <h2>Get in touch</h2>
        <p>Questions about a destination, partnership enquiries, or just want to say hi — I read every message and reply within 48 hours.</p>
        <div class="cf-details">
          <div class="cf-detail-item">📧 <a href="mailto:hello@wandercheap.com">hello@wandercheap.com</a></div>
          <div class="cf-detail-item">⏱️ Typical reply: under 48 hours</div>
          <div class="cf-detail-item">🌍 Based on the road — timezone varies</div>
        </div>
      </div>
      <div class="cf-form">
        <div class="cf-row">
          <div class="cf-field">
            <label for="cf-name">Your name *</label>
            <input id="cf-name" type="text" placeholder="Alex Smith">
          </div>
          <div class="cf-field">
            <label for="cf-email">Email address *</label>
            <input id="cf-email" type="email" placeholder="you@example.com">
          </div>
        </div>
        <div class="cf-field">
          <label for="cf-subject">Subject</label>
          <input id="cf-subject" type="text" placeholder="e.g. Thailand trip question">
        </div>
        <div class="cf-field">
          <label for="cf-message">Message *</label>
          <textarea id="cf-message" rows="6" placeholder="Tell me what's on your mind…"></textarea>
        </div>
        <button id="contact-submit-btn" class="btn btn-primary" onclick="submitContactForm()">Send Message</button>
        <p class="cf-note">Your message is saved securely. Email powered by EmailJS — no spam, ever.</p>
      </div>
    </div>`;
}

// ── 8. BOOT ───────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
  await GA.init();
  GA.pageView(window.location.pathname);
  await ContactForm.loadEmailJS();
  await Newsletter.loadCount();

  // Auto-render flight widget if placeholder exists
  if (document.getElementById('flight-widget-container')) {
    renderFlightWidget('flight-widget-container');
  }

  // Auto-render contact form if placeholder exists
  if (document.getElementById('contact-form-container')) {
    renderContactPage('contact-form-container');
  }
});
