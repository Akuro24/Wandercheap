/* ═══════════════════════════════════════════════════════════
   WANDERCHEAP — Currency Converter
   Renders into any element with id="currency-widget"
   Usage: CurrencyConverter.init('currency-widget')
═══════════════════════════════════════════════════════════ */

const CurrencyConverter = (() => {

  let _currencies = [];
  let _containerId = '';

  const POPULAR = [
    { from:'USD', to:'THB',  label:'USD → THB' },
    { from:'USD', to:'EUR',  label:'USD → EUR' },
    { from:'USD', to:'VND',  label:'USD → VND' },
    { from:'GBP', to:'EUR',  label:'GBP → EUR' },
    { from:'EUR', to:'TRY',  label:'EUR → TRY' },
    { from:'USD', to:'COP',  label:'USD → COP' },
    { from:'USD', to:'GEL',  label:'USD → GEL' },
    { from:'EUR', to:'MAD',  label:'EUR → MAD' },
    { from:'USD', to:'IDR',  label:'USD → IDR' },
    { from:'USD', to:'JPY',  label:'USD → JPY' },
  ];

  function injectCSS() {
    if (document.getElementById('wc-currency-css')) return;
    const s = document.createElement('style');
    s.id = 'wc-currency-css';
    s.textContent = `
.wc-currency{font-family:'DM Sans',system-ui,sans-serif;max-width:700px}
.wc-top{background:var(--ink,#0A1628);border-radius:16px;padding:2rem;margin-bottom:.75rem}
.wc-form{display:grid;grid-template-columns:1fr 44px 1fr;gap:.75rem;align-items:end;margin-bottom:1.5rem}
.wc-lbl{display:block;font-size:.62rem;text-transform:uppercase;letter-spacing:.15em;color:rgba(255,255,255,.3);font-weight:600;margin-bottom:.35rem}
.wc-input,.wc-select{
  width:100%;padding:11px 14px;border:1.5px solid rgba(255,255,255,.1);
  border-radius:10px;background:rgba(255,255,255,.06);
  color:#fff;font-size:.92rem;font-family:'DM Sans',sans-serif;
  outline:none;transition:border-color .2s;-webkit-appearance:none;
}
.wc-select{
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath d='M1 1l5 5 5-5' stroke='rgba(255,255,255,.35)' stroke-width='1.5' fill='none' stroke-linecap='round'/%3E%3C/svg%3E");
  background-repeat:no-repeat;background-position:right 11px center;padding-right:30px;
}
.wc-input:focus,.wc-select:focus{border-color:rgba(0,150,199,.7)}
.wc-select option{background:#1a2535;color:#fff}
.wc-swap{
  width:44px;height:44px;border-radius:50%;
  border:1.5px solid rgba(255,255,255,.12);background:rgba(255,255,255,.05);
  color:rgba(255,255,255,.5);font-size:1.05rem;cursor:pointer;
  display:flex;align-items:center;justify-content:center;
  transition:all .2s;align-self:end;
}
.wc-swap:hover{border-color:rgba(0,150,199,.6);color:#fff;background:rgba(0,150,199,.12)}
.wc-selects{display:grid;grid-template-columns:1fr 1fr;gap:.4rem}
.wc-result-box{text-align:center;min-height:72px;display:flex;align-items:center;justify-content:center}
.wc-amount-big{font-family:'Fraunces',serif;font-size:2.8rem;font-weight:900;color:#fff;letter-spacing:-.04em;line-height:1}
.wc-amount-code{font-size:1rem;color:rgba(255,255,255,.35);margin-left:.4rem;font-weight:400}
.wc-rate-small{font-size:.72rem;color:rgba(255,255,255,.25);margin-top:.45rem}
.wc-placeholder{color:rgba(255,255,255,.2);font-size:.85rem}
.wc-pills{display:flex;flex-wrap:wrap;gap:.35rem;margin-top:1.1rem;padding-top:1.1rem;border-top:1px solid rgba(255,255,255,.07)}
.wc-pill{
  padding:4px 11px;border-radius:20px;border:1px solid rgba(255,255,255,.09);
  background:transparent;color:rgba(255,255,255,.4);font-size:.72rem;
  cursor:pointer;transition:all .15s;font-family:'DM Sans',sans-serif;
}
.wc-pill:hover{border-color:rgba(0,150,199,.5);color:rgba(255,255,255,.75)}
.wc-pill.on{border-color:rgba(0,150,199,.7);color:#60C2E8;background:rgba(0,150,199,.1)}
.wc-foot{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:.4rem}
.wc-note{font-size:.68rem;color:var(--smoke,#6B8CAE)}
.wc-note a{color:inherit}
.wc-all{font-size:.72rem;color:var(--ocean,#0096C7);background:none;border:none;cursor:pointer;padding:0;font-family:inherit}
.wc-all:hover{text-decoration:underline}
/* Modal */
.wc-overlay{position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:300;display:flex;align-items:center;justify-content:center;padding:1rem}
.wc-modal-box{background:#fff;border-radius:14px;padding:1.5rem;max-width:500px;width:100%;max-height:82vh;overflow-y:auto;box-shadow:0 24px 64px rgba(0,0,0,.2)}
.wc-modal-top{display:flex;justify-content:space-between;align-items:center;margin-bottom:.9rem}
.wc-modal-top h3{font-size:.95rem;font-weight:700;color:#111}
.wc-modal-x{width:28px;height:28px;border:none;background:#f3f4f6;border-radius:50%;cursor:pointer;font-size:.85rem;display:flex;align-items:center;justify-content:center}
.wc-search-input{width:100%;padding:8px 11px;border:1.5px solid #e5e7eb;border-radius:8px;font-size:.82rem;margin-bottom:.7rem;outline:none;font-family:'DM Sans',sans-serif}
.wc-search-input:focus{border-color:#0096C7}
.wc-ccy-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:.35rem}
.wc-ccy-item{padding:6px 9px;border-radius:7px;border:1px solid #e5e7eb;cursor:pointer;font-size:.72rem;transition:all .12s;text-align:left;background:#fff}
.wc-ccy-item:hover{border-color:#0096C7;background:#EFF6FF}
.wc-ccy-item strong{display:block;font-size:.76rem;color:#111}
.wc-ccy-item span{color:#6b7280;font-size:.65rem}
@media(max-width:520px){
  .wc-form{grid-template-columns:1fr;gap:.6rem}
  .wc-swap{width:100%;height:36px;border-radius:8px}
  .wc-amount-big{font-size:2.2rem}
}`;
    document.head.appendChild(s);
  }

  function opts(sel) {
    return _currencies.map(c =>
      `<option value="${c.code}" ${c.code===sel?'selected':''}>${c.code} — ${c.name}</option>`
    ).join('');
  }

  function fmt(n, code) {
    const noFrac = ['JPY','KRW','IDR','VND','KHR','LAK','UGX','RWF','PYG','UZS'];
    if (noFrac.includes(code)) return Math.round(n).toLocaleString();
    if (n >= 1000) return n.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2});
    if (n >= 1)    return n.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:4});
    return n.toPrecision(4);
  }

  function render() {
    const el = document.getElementById(_containerId);
    if (!el) return;
    el.innerHTML = `
<div class="wc-currency">
  <div class="wc-top">
    <div class="wc-form">
      <div>
        <span class="wc-lbl">Amount</span>
        <input class="wc-input" id="wc-amount" type="number" value="100" min="0" step="any" placeholder="100">
      </div>
      <div>
        <button class="wc-swap" onclick="CurrencyConverter.swap()" title="Swap">&#8644;</button>
      </div>
      <div>
        <span class="wc-lbl">From → To</span>
        <div class="wc-selects">
          <select class="wc-select" id="wc-from">${opts('USD')}</select>
          <select class="wc-select" id="wc-to">${opts('THB')}</select>
        </div>
      </div>
    </div>
    <div class="wc-result-box" id="wc-result">
      <span class="wc-placeholder">Enter an amount above</span>
    </div>
    <div class="wc-pills" id="wc-pills">
      ${POPULAR.map((p,i)=>`<button class="wc-pill${i===0?' on':''}" onclick="CurrencyConverter.quick('${p.from}','${p.to}',this)">${p.label}</button>`).join('')}
    </div>
  </div>
  <div class="wc-foot">
    <span class="wc-note" id="wc-src">Offline rates · <a href="https://www.exchangerate-api.com" target="_blank" rel="noopener">Add API key for live rates</a></span>
    <button class="wc-all" onclick="CurrencyConverter.showAll()">All currencies &rarr;</button>
  </div>
</div>`;

    document.getElementById('wc-amount').addEventListener('input', doConvert);
    document.getElementById('wc-from').addEventListener('change', doConvert);
    document.getElementById('wc-to').addEventListener('change', doConvert);
    doConvert();
  }

  async function doConvert() {
    const n    = parseFloat(document.getElementById('wc-amount')?.value);
    const from = document.getElementById('wc-from')?.value;
    const to   = document.getElementById('wc-to')?.value;
    const box  = document.getElementById('wc-result');
    if (!box) return;
    if (!n || isNaN(n)) {
      box.innerHTML = '<span class="wc-placeholder">Enter an amount above</span>';
      return;
    }
    box.innerHTML = '<span class="wc-placeholder">Converting…</span>';
    try {
      const res  = await fetch(`/api/currency/convert?from=${from}&to=${to}&amount=${n}`);
      const data = await res.json();
      if (data.error) { box.innerHTML = `<span class="wc-placeholder">${data.error}</span>`; return; }
      box.innerHTML = `
        <div>
          <div>
            <span class="wc-amount-big">${fmt(data.result, to)}</span>
            <span class="wc-amount-code">${to}</span>
          </div>
          <div class="wc-rate-small">
            1 ${from} = ${(+data.rate.toPrecision(6)).toLocaleString()} ${to}
            &nbsp;&middot;&nbsp;
            1 ${to} = ${(+data.inverse_rate.toPrecision(6)).toLocaleString()} ${from}
          </div>
        </div>`;
      if (data.source === 'live') {
        const src = document.getElementById('wc-src');
        if (src) { src.textContent = 'Live rates · Updated every 6 hours'; src.style.color='#059669'; }
      }
    } catch(e) {
      box.innerHTML = '<span class="wc-placeholder">Rate unavailable</span>';
    }
  }

  function quick(from, to, btn) {
    const f = document.getElementById('wc-from'), t = document.getElementById('wc-to');
    if (f) f.value = from;
    if (t) t.value = to;
    document.querySelectorAll('.wc-pill').forEach(b => b.classList.remove('on'));
    if (btn) btn.classList.add('on');
    doConvert();
  }

  function swap() {
    const f = document.getElementById('wc-from'), t = document.getElementById('wc-to');
    if (!f||!t) return;
    [f.value, t.value] = [t.value, f.value];
    document.querySelectorAll('.wc-pill').forEach(b => b.classList.remove('on'));
    doConvert();
  }

  function showAll() {
    document.getElementById('wc-modal-all')?.remove();
    const ov = document.createElement('div');
    ov.id = 'wc-modal-all'; ov.className = 'wc-overlay';
    ov.innerHTML = `
      <div class="wc-modal-box">
        <div class="wc-modal-top">
          <h3>All Currencies</h3>
          <button class="wc-modal-x" onclick="document.getElementById('wc-modal-all').remove()">&#x2715;</button>
        </div>
        <input class="wc-search-input" placeholder="Search code or name…"
          oninput="document.querySelectorAll('.wc-ccy-item').forEach(el=>{el.style.display=this.value&&!el.textContent.toLowerCase().includes(this.value.toLowerCase())?'none':''})">
        <div class="wc-ccy-grid">
          ${_currencies.map(c=>`
            <button class="wc-ccy-item" onclick="CurrencyConverter.quick('USD','${c.code}',null);document.getElementById('wc-modal-all').remove()">
              <strong>${c.code}</strong><span>${c.name}</span>
            </button>`).join('')}
        </div>
      </div>`;
    ov.addEventListener('click', e => { if (e.target===ov) ov.remove(); });
    document.body.appendChild(ov);
  }

  async function init(containerId) {
    _containerId = containerId || 'currency-widget';
    injectCSS();
    const el = document.getElementById(_containerId);
    if (!el) return;
    el.innerHTML = '<div style="padding:1.5rem;text-align:center;color:var(--smoke);font-size:.85rem">Loading rates…</div>';
    try {
      const r = await fetch('/api/currency/currencies');
      const d = await r.json();
      _currencies = d.currencies || [];
      render();
    } catch(e) {
      el.innerHTML = '<div style="padding:1.5rem;text-align:center;color:var(--smoke);font-size:.82rem">Currency converter unavailable.</div>';
    }
  }

  return { init, swap, quick, showAll };
})();
