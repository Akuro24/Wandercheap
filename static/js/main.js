/* ═══════════════════════════════════════════
   WANDERCHEAP — Main JavaScript
═══════════════════════════════════════════ */

// ── Page routing ──
function showPage(id, linkEl) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  const pg = document.getElementById('page-' + id);
  if (pg) {
    pg.classList.add('active');
    pg.classList.remove('fade-in');
    void pg.offsetWidth;
    pg.classList.add('fade-in');
  }
  document.querySelectorAll('.nav-links a, .mobile-menu a').forEach(a => a.classList.remove('active'));
  if (linkEl) linkEl.classList.add('active');
  window.scrollTo({ top: 0, behavior: 'smooth' });
  // Close mobile menu
  document.getElementById('mobile-menu')?.classList.remove('open');
}

function openPost(postId) {
  postId = postId || 'thailand';
  document.querySelectorAll('.post-page').forEach(p => p.style.display = 'none');
  const target = document.getElementById('post-' + postId);
  if (target) target.style.display = 'block';
  showPage('post', null);
}

// ── Mobile menu ──
function toggleMobile() {
  document.getElementById('mobile-menu')?.classList.toggle('open');
}

// ── Destinations filter + search ──
function filterDest(btn, region) {
  document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('dest-search-input').value = '';
  applyDestFilter(region, '');
}

function searchDest(val) {
  const active = document.querySelector('.filter-btn.active');
  const regionMap = {
    'all regions': 'all', 'asia': 'asia', 'europe': 'europe',
    'americas': 'americas', 'africa': 'africa', 'caucasus': 'caucasus'
  };
  const region = regionMap[active?.textContent.trim().toLowerCase()] || 'all';
  applyDestFilter(region, val.toLowerCase());
}

function applyDestFilter(region, search) {
  let found = 0;
  document.querySelectorAll('.dest-card').forEach(c => {
    const matchRegion = region === 'all' || c.dataset.region === region;
    const matchSearch = !search || c.dataset.name.includes(search) || c.querySelector('h3').textContent.toLowerCase().includes(search);
    c.style.display = (matchRegion && matchSearch) ? '' : 'none';
    if (matchRegion && matchSearch) found++;
  });
  const empty = document.getElementById('dest-empty');
  if (empty) empty.style.display = found === 0 ? 'block' : 'none';
}

// ── Blog category filter ──
function filterBlog(btn, cat) {
  if (btn) {
    document.querySelectorAll('.blog-cat-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  }
  document.querySelectorAll('.post-item').forEach(p => {
    p.style.display = (cat === 'all' || p.dataset.cat === cat) ? 'grid' : 'none';
  });
}

// ── Gear tabs ──
function switchGear(btn, tabId) {
  document.querySelectorAll('.gtab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.gear-sec').forEach(s => s.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById(tabId)?.classList.add('active');
}

// ── Newsletter form ──
function subscribeNewsletter(formEl) {
  const input = formEl ? formEl.querySelector('input[type="email"]') : document.querySelector('.nl-form input');
  if (!input || !input.value.includes('@')) {
    showToast('Please enter a valid email address.');
    return;
  }
  showToast('You\'re in! Welcome to WanderCheap. 🌍');
  if (input) input.value = '';
}

// ── Toast notification ──
function showToast(msg) {
  let toast = document.getElementById('wc-toast');
  if (!toast) {
    toast = document.createElement('div');
    toast.id = 'wc-toast';
    toast.style.cssText = `
      position: fixed; bottom: 2rem; left: 50%; transform: translateX(-50%);
      background: #2C1810; color: #fff; padding: 12px 24px;
      border-radius: 6px; font-size: 0.88rem; z-index: 9999;
      border-left: 3px solid #D4A84B; white-space: nowrap;
      box-shadow: 0 8px 24px rgba(0,0,0,0.3);
      transition: opacity 0.3s;
    `;
    document.body.appendChild(toast);
  }
  toast.textContent = msg;
  toast.style.opacity = '1';
  clearTimeout(toast._t);
  toast._t = setTimeout(() => { toast.style.opacity = '0'; }, 3000);
}

// ── Sticky nav scroll effect ──
window.addEventListener('scroll', () => {
  const nav = document.getElementById('main-nav');
  if (!nav) return;
  nav.style.boxShadow = window.scrollY > 40
    ? '0 4px 24px rgba(0,0,0,0.4)'
    : 'none';
});

// ── Init ──
document.addEventListener('DOMContentLoaded', () => {
  // Animate cards on scroll
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        e.target.style.opacity = '1';
        e.target.style.transform = 'translateY(0)';
      }
    });
  }, { threshold: 0.1 });

  document.querySelectorAll('.card, .dest-card, .gc').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(20px)';
    el.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
    observer.observe(el);
  });
});

// ── Scroll-to-top button ──
(function() {
  const btn = document.createElement('button');
  btn.className = 'scroll-top';
  btn.innerHTML = '↑';
  btn.setAttribute('aria-label', 'Scroll to top');
  btn.title = 'Back to top';
  document.body.appendChild(btn);
  btn.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
  window.addEventListener('scroll', () => {
    btn.classList.toggle('visible', window.scrollY > 400);
  });
})();

// ── Reading progress bar (post pages) ──
(function() {
  if (!document.querySelector('.post-body')) return;
  const bar = document.createElement('div');
  bar.className = 'read-progress';
  document.body.prepend(bar);
  window.addEventListener('scroll', () => {
    const docH = document.documentElement.scrollHeight - window.innerHeight;
    bar.style.width = Math.min(100, (window.scrollY / docH) * 100) + '%';
  });
})();
