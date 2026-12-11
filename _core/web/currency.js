/* Currency display for demos. Amounts in the page are written in US dollars; this rewrites them
   for the chosen currency with fixed, illustrative rates (keep in step with currency.py). */
(function () {
  const C = {USD: ['$', 1], GBP: ['£', .79], EUR: ['€', .92], AUD: ['A$', 1.52], CAD: ['C$', 1.37]};
  const KEY = 'demo_currency', RE = /\$(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?/g;
  try { const q = new URLSearchParams(location.search).get('currency'); if (q && C[q.toUpperCase()]) localStorage.setItem(KEY, q.toUpperCase()); } catch (e) {}
  const get = () => { try { const v = localStorage.getItem(KEY); return C[v] ? v : 'USD'; } catch (e) { return 'USD'; } };
  const loc = (t, code = get()) => {
    if (code === 'USD' || !C[code] || typeof t !== 'string' || t.indexOf('$') < 0) return t;
    const [sym, rate] = C[code];
    return t.replace(RE, (m, w, d) => { const v = parseFloat(w.replace(/,/g, '') + (d || '')) * rate;
      return sym + (d ? v.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2}) : Math.floor(v + .5).toLocaleString('en-US')); });
  };
  const orig = new WeakMap(), SKIP = new Set(['SCRIPT', 'STYLE', 'TEXTAREA', 'INPUT', 'SELECT']);
  function apply(root) {
    const code = get(), w = document.createTreeWalker(root || document.body, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      const p = n.parentElement; if (!p || SKIP.has(p.tagName) || p.closest('[data-no-currency]')) continue;
      if (!orig.has(n)) { if (n.nodeValue.indexOf('$') < 0) continue; orig.set(n, n.nodeValue); }
      const next = loc(orig.get(n), code); if (n.nodeValue !== next) n.nodeValue = next;
    }
  }
  const M = window.Money = {code: get, loc, apply, list: () => Object.keys(C), listeners: []};
  M.set = (code) => { if (!C[code]) return; try { localStorage.setItem(KEY, code); } catch (e) {} changed(); };
  function changed() { apply(); document.querySelectorAll('select[data-money]').forEach(s => { s.value = get(); }); M.listeners.forEach(f => f(get())); }
  addEventListener('storage', e => { if (e.key === KEY) changed(); });
  M.mount = (parent, floating) => {
    const l = document.createElement('label'); l.className = 'm-cur'; l.setAttribute('data-no-currency', '');
    l.innerHTML = '<span>Currency</span><select data-money aria-label="Display currency">' + Object.keys(C).map(c => `<option value="${c}">${c} ${C[c][0]}</option>`).join('') + '</select>';
    const s = l.querySelector('select'); s.value = get(); s.onchange = () => M.set(s.value);
    if (floating) l.classList.add('m-float');
    parent.appendChild(l); return l;
  };
  const st = document.createElement('style');
  st.textContent = '.m-cur{display:inline-flex;align-items:center;gap:8px;font:600 13px/1 system-ui,sans-serif;color:inherit}.m-cur select{font:inherit;min-height:36px;padding:0 8px;border-radius:8px;border:1px solid rgba(128,128,128,.45);background:#fff;color:#111}.m-float{position:fixed;left:16px;bottom:16px;z-index:60;background:#fff;color:#111;border:1px solid rgba(0,0,0,.2);border-radius:12px;padding:6px 8px;box-shadow:0 4px 16px rgba(0,0,0,.18)}';
  document.head.appendChild(st);
  const run = () => apply(); document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', run) : run();
})();
