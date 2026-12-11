/* Shared kit: renders the assistant, presenter tools and desktop/mobile switch into slots.
   Page supplies: #assistant-slot, #presenter-slot (optional), and wraps its layout in #app. */
(async function () {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const post = (url, body) => fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)}).then(r => { if (!r.ok) throw new Error('http ' + r.status); return r.json(); });
  const Q = new URLSearchParams(location.search);
  const EMBED = Q.has('embed');
  if (EMBED) document.body.classList.add('embed');

  await new Promise(r => { const sc = document.createElement('script'); sc.src = '/core/resize.js'; sc.onload = sc.onerror = r; document.head.appendChild(sc); });
  await new Promise(r => { const sc = document.createElement('script'); sc.src = '/core/currency.js'; sc.onload = sc.onerror = r; document.head.appendChild(sc); });
  const cur = () => (window.Money ? Money.code() : 'USD'), L = (t) => (window.Money ? Money.loc(t) : t);
  let cfg;
  try { cfg = await fetch('/api/config').then(r => r.json()); }
  catch (e) { cfg = {company: '', assistant: 'Assistant', tagline: '', greeting: 'Hello', support: '', suggested: [], versions: {'v1.0': .2}}; }
  window.Kit = {config: cfg};

  // toast + stubs
  const toastEl = document.createElement('div'); toastEl.id = 'k-toast'; toastEl.setAttribute('role', 'status'); toastEl.setAttribute('aria-live', 'polite'); document.body.appendChild(toastEl);
  let tt; const toast = (m) => { toastEl.textContent = m; toastEl.classList.add('show'); clearTimeout(tt); tt = setTimeout(() => toastEl.classList.remove('show'), 2600); };
  Kit.toast = toast;
  document.querySelectorAll('[data-stub]').forEach(b => b.addEventListener('click', e => { e.preventDefault(); toast(b.dataset.stub + " isn't available in this demo."); }));

  // greeting helpers: <span data-greeting>, <span data-today>
  const NOW = document.body.dataset.now ? new Date(document.body.dataset.now) : new Date();
  const hr = NOW.getHours();
  document.querySelectorAll('[data-greeting]').forEach(e => e.textContent = hr < 12 ? 'Good morning' : hr < 18 ? 'Good afternoon' : 'Good evening');
  document.querySelectorAll('[data-today]').forEach(e => e.textContent = NOW.toLocaleDateString('en-US', {weekday: 'long', year: 'numeric', month: 'long', day: 'numeric'}));

  // ── assistant ──
  const slot = $('assistant-slot');
  if (slot) {
    slot.innerHTML = `<div id="help-ph">${esc(cfg.assistant)} is popped out. Drag its header to move it.</div>
<section id="help" class="k-panel k-assistant" aria-labelledby="as-h">
  <div class="k-ph"><div style="flex:1;min-width:0"><h2 id="as-h">${esc(cfg.assistant)}</h2><div class="k-sub">${esc(cfg.tagline || '')}</div></div>
    <button id="clear" class="k-link" type="button" hidden>Clear</button>
    <button id="pop" class="k-popbtn" type="button" aria-pressed="false" aria-label="Pop out assistant" title="Pop out"><svg id="pop-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4h6v6M20 4l-8 8M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4"/></svg></button></div>
  <div id="chat" role="log" aria-live="polite" aria-label="Conversation with ${esc(cfg.assistant)}" tabindex="0"><div class="k-msg k-bot">${esc(cfg.greeting)}</div></div>
  <div class="k-sug"><div class="k-lab" id="sq" style="margin-bottom:10px">Suggested questions</div><div id="chips" role="group" aria-labelledby="sq"></div>
    <p>${esc(cfg.support || '').replace(/(\d-\d{3}-\d{3}-\d{4})/g, '<span style="white-space:nowrap">$1</span>')}</p></div></section>`;
    const chat = $('chat'), SESSION = 'session_ui_' + Math.random().toString(36).slice(2, 8);
    const FRIENDLY = "Sorry, I couldn't get that answer just now. Please try again.";
    const bubble = (cls, text) => { const d = document.createElement('div'); d.className = 'k-msg ' + cls; d.textContent = text; chat.appendChild(d); chat.scrollTop = chat.scrollHeight; return d; };
    const version = () => ($('k-ver') ? $('k-ver').value : 'v1.0');
    cfg.suggested.forEach(({index, question}) => {
      const b = document.createElement('button'); b.className = 'k-chip'; b.type = 'button'; b.dataset.q = question; b.textContent = L(question);
      b.onclick = async () => {
        b.disabled = true; chat.setAttribute('aria-busy', 'true'); bubble('k-usr', L(question));
        const wait = bubble('k-bot', ''); wait.innerHTML = '<span class="k-dots" role="img" aria-label="Assistant is typing"><i></i><i></i><i></i></span>';
        try { const r = await post('/api/chat', {index, session_id: SESSION, prompt_version: version(), currency: cur()}); wait.textContent = r.answer || FRIENDLY; }
        catch (e) { wait.textContent = FRIENDLY; }
        chat.removeAttribute('aria-busy'); chat.scrollTop = chat.scrollHeight; b.disabled = false; $('clear').hidden = false;
      };
      $('chips').appendChild(b);
    });
    if (window.Money) Money.listeners.push(() => document.querySelectorAll('#chips .k-chip').forEach(c => { c.textContent = L(c.dataset.q); }));
    $('clear').onclick = () => { chat.innerHTML = ''; bubble('k-bot', cfg.greeting); $('clear').hidden = true; };

    // pop-out + drag (inline panel), or floating launcher when the slot has data-mode="launcher"
    const launcher = slot.dataset.mode === 'launcher';
    if (!launcher) {
    const box = $('help'), ph = $('help-ph'), btn = $('pop'), hd = box.querySelector('.k-ph');
    const OUT = 'M14 4h6v6M20 4l-8 8M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4', IN = 'M4 14h6v6M10 14l-7 7M20 10h-6V4M14 10l7-7';
    let pos = JSON.parse(sessionStorage.getItem('k_pop') || 'null') || {x: null, y: 80};
    const place = () => { const w = box.offsetWidth, h = Math.min(box.offsetHeight, innerHeight);
      pos.x = Math.max(8, Math.min(pos.x, innerWidth - w - 8)); pos.y = Math.max(8, Math.min(pos.y, innerHeight - Math.min(h, 200) - 8));
      box.style.left = pos.x + 'px'; box.style.top = pos.y + 'px'; };
    const save = () => sessionStorage.setItem('k_pop', JSON.stringify(pos));
    function setFloat(on) {
      box.classList.toggle('float', on); ph.classList.toggle('on', on); btn.setAttribute('aria-pressed', on);
      btn.setAttribute('aria-label', on ? 'Dock assistant' : 'Pop out assistant'); btn.title = on ? 'Dock' : 'Pop out';
      $('pop-ico').firstElementChild.setAttribute('d', on ? IN : OUT);
      if (on) { hd.tabIndex = 0; hd.setAttribute('role', 'group'); hd.setAttribute('aria-label', 'Assistant window. Drag to move, or focus and use arrow keys.');
        if (pos.x == null) pos.x = innerWidth - box.offsetWidth - 32; place(); }
      else { box.style.left = box.style.top = ''; hd.removeAttribute('tabindex'); hd.removeAttribute('role'); hd.removeAttribute('aria-label'); }
      sessionStorage.setItem('k_float', on ? '1' : '');
    }
    btn.addEventListener('click', () => setFloat(!box.classList.contains('float')));
    let sx, sy, ox, oy;
    hd.addEventListener('pointerdown', e => { if (!box.classList.contains('float') || e.target.closest('button')) return;
      sx = e.clientX; sy = e.clientY; ox = pos.x; oy = pos.y; box.classList.add('drag'); hd.setPointerCapture(e.pointerId); e.preventDefault(); });
    hd.addEventListener('pointermove', e => { if (!box.classList.contains('drag')) return; pos.x = ox + e.clientX - sx; pos.y = oy + e.clientY - sy; place(); });
    const end = () => { if (box.classList.contains('drag')) { box.classList.remove('drag'); save(); } };
    hd.addEventListener('pointerup', end); hd.addEventListener('pointercancel', end);
    hd.addEventListener('keydown', e => { if (!box.classList.contains('float') || e.target !== hd) return;
      const d = e.shiftKey ? 60 : 15, m = {ArrowLeft: [-d, 0], ArrowRight: [d, 0], ArrowUp: [0, -d], ArrowDown: [0, d]}[e.key];
      if (m) { pos.x += m[0]; pos.y += m[1]; place(); save(); e.preventDefault(); } });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && box.classList.contains('float') && box.contains(document.activeElement)) { setFloat(false); btn.focus(); } });
    addEventListener('resize', () => { if (box.classList.contains('float')) { if (innerWidth <= 900) setFloat(false); else place(); } });
    box.addEventListener('panel-moved', e => { pos.x = e.detail.x; pos.y = e.detail.y; save(); });
    if (window.PanelResize) PanelResize.attach(box, {key: 'k_size'});
    if (sessionStorage.getItem('k_float') && innerWidth > 900) setFloat(true);
    } else {
      const box = $('help'), btn = $('pop'), hd = box.querySelector('.k-ph');
      box.classList.add('float', 'launcher');
      $('pop-ico').firstElementChild.setAttribute('d', 'M6 6l12 12M18 6 6 18');
      btn.setAttribute('aria-label', 'Close assistant'); btn.title = 'Close';
      const fab = document.createElement('button'); fab.id = 'k-fab'; fab.type = 'button'; fab.setAttribute('aria-expanded', 'false'); fab.setAttribute('aria-controls', 'help');
      fab.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 6.5A2.5 2.5 0 0 1 7.5 4h9A2.5 2.5 0 0 1 19 6.5v6a2.5 2.5 0 0 1-2.5 2.5H11l-4 4v-4h-.5A1.5 1.5 0 0 1 5 13.5z"/></svg><span>' + esc(slot.dataset.label || 'Ask the assistant') + '</span>';
      document.body.appendChild(fab);
      const open = (on) => { box.classList.toggle('open', on); fab.setAttribute('aria-expanded', on); };
      fab.onclick = () => open(!box.classList.contains('open'));
      btn.onclick = () => { open(false); fab.focus(); };
      document.querySelectorAll('a[href="#help"]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); open(true); }));
      document.addEventListener('keydown', e => { if (e.key === 'Escape' && box.classList.contains('open')) { open(false); fab.focus(); } });
      let sx, sy, ox, oy;
      hd.addEventListener('pointerdown', e => { if (innerWidth <= 900 || e.target.closest('button')) return;
        const r = box.getBoundingClientRect(); ox = r.left; oy = r.top; sx = e.clientX; sy = e.clientY;
        Object.assign(box.style, {left: ox + 'px', top: oy + 'px', right: 'auto', bottom: 'auto'}); box.classList.add('drag'); hd.setPointerCapture(e.pointerId); e.preventDefault(); });
      hd.addEventListener('pointermove', e => { if (!box.classList.contains('drag')) return;
        box.style.left = Math.max(8, Math.min(ox + e.clientX - sx, innerWidth - box.offsetWidth - 8)) + 'px'; box.style.top = Math.max(8, Math.min(oy + e.clientY - sy, innerHeight - 120)) + 'px'; });
      const end = () => box.classList.remove('drag'); hd.addEventListener('pointerup', end); hd.addEventListener('pointercancel', end);
      hd.style.cursor = 'grab';
      if (window.PanelResize) PanelResize.attach(box, {key: 'k_size_l'});
      if (Q.has('chat')) open(true);
    }
  }

  // ── presenter tools ──
  const pslot = $('presenter-slot');
  if (pslot) {
    const vopts = Object.entries(cfg.versions || {'v1.0': .2}).map(([v, r]) => `<option value="${v}">${v} (about ${Math.round(r * 100)}% non-answers)</option>`).join('');
    pslot.innerHTML = `<details id="traffic" class="k-tools"><summary>Presenter tools · Traffic simulator</summary><div class="body">
<p style="margin:16px 0 18px;color:var(--k-mu,#555);line-height:1.5;max-width:60ch">Sends simulated customer requests through the assistant. Every request is traced to Arize${cfg.project ? ' (project <strong>' + esc(cfg.project) + '</strong>)' : ''}.</p>
<div class="k-row">
 <label class="k-field"><span class="k-lab">Requests</span><input id="count" type="number" min="1" max="2000" value="200" aria-describedby="count-hint"></label>
 <div style="display:flex;gap:8px" role="group" aria-label="Request presets"><button class="k-btn preset" data-n="25" type="button">25</button><button class="k-btn preset" data-n="100" type="button">100</button><button class="k-btn preset" data-n="200" type="button">200</button></div>
 <label class="k-field"><span class="k-lab">Prompt version</span><select id="k-ver">${vopts}</select></label>
 <label class="k-field"><span class="k-lab">Load profile</span><select id="k-prof"><option value="steady">Steady</option><option value="ramp">Ramp up</option><option value="spike">Spike</option></select></label>
 <button id="start" class="k-btn pri" type="button">Generate traffic</button><button id="stop" class="k-btn" type="button" hidden>Stop</button></div>
<div id="count-hint" style="margin-top:8px;font-size:13px;color:var(--k-mu,#555)">1 to 2,000 requests. Switch the prompt version between runs to show a before and after.</div>
<div style="margin-top:20px"><div style="display:flex;justify-content:space-between;margin-bottom:10px"><span id="prog-text" style="font-weight:700" role="status">Idle</span><span id="prog-num" style="color:var(--k-mu,#555)">0 / 0</span></div>
<div class="k-bar" id="progbar" role="progressbar" aria-label="Traffic run progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><div id="prog"></div></div>
<div class="k-kv"><span>HTTP 200 responses</span><b id="ok200">0</b></div></div><div id="log" class="k-log"></div></div></details>`;
    if (location.hash === '#traffic' || Q.has('presenter')) $('traffic').open = true;
    document.querySelectorAll('.preset').forEach(b => b.onclick = () => { $('count').value = b.dataset.n; });
    let stopReq = false;
    $('stop').onclick = () => { stopReq = true; $('stop').disabled = true; };
    const setP = (sent, total) => { const pct = total ? Math.round(100 * sent / total) : 0; $('prog').style.width = pct + '%'; $('progbar').setAttribute('aria-valuenow', pct); $('prog-num').textContent = `${sent} / ${total}`; };
    const sleep = (ms) => new Promise(r => setTimeout(r, ms));
    const pace = (p, f) => p === 'ramp' ? Math.round(700 * (1 - f)) : p === 'spike' ? (f > .4 && f < .6 ? 0 : 450) : 0;
    $('start').onclick = async () => {
      const count = parseInt($('count').value);
      if (!(count >= 1 && count <= 2000)) { $('prog-text').textContent = 'Enter a number from 1 to 2,000.'; $('count').focus(); return; }
      stopReq = false; const lock = [$('start'), $('count'), $('k-ver'), $('k-prof'), ...document.querySelectorAll('.preset')];
      lock.forEach(e => e.disabled = true); $('stop').hidden = false; $('stop').disabled = false;
      $('log').innerHTML = ''; $('ok200').textContent = '0'; setP(0, count); $('prog-text').textContent = 'Sending requests…';
      let ok = 0, sent = 0, total = count; const prof = $('k-prof').value;
      try {
        const run = await post('/api/load/start', {count, prompt_version: $('k-ver').value, currency: cur()}); let done = false;
        while (!done && !stopReq) {
          const r = await post('/api/load/next', {run_id: run.run_id, n: 2});
          r.items.forEach(it => { if (it.status === 200) ok++; const row = document.createElement('div'); row.innerHTML = `<span class="ok">200</span><span class="q">${esc(it.question)}</span>`; $('log').prepend(row); });
          while ($('log').children.length > 40) $('log').lastChild.remove();
          sent = r.sent; total = r.total; setP(sent, total); $('ok200').textContent = ok; done = r.done;
          const w = pace(prof, sent / total); if (w && !done) await sleep(w);
        }
        $('prog-text').textContent = stopReq && sent < total ? `Stopped at ${sent} of ${total}. Traces already sent stay in Arize.` : 'Complete. All traces sent to Arize.';
      } catch (e) { $('prog-text').textContent = "Couldn't reach the app server. Check that it is still running, then try again."; }
      lock.forEach(e => e.disabled = false); $('stop').hidden = true;
    };
  }

  // ── desktop / mobile switch (phone view = this page in an iframe, so real media queries apply) ──
  if (!EMBED && $('app')) {
    const stage = document.createElement('div'); stage.id = 'k-stage';
    stage.innerHTML = '<div class="k-phone"><iframe id="k-frame" title="Mobile view" loading="lazy"></iframe></div>'; document.body.appendChild(stage);
    const sw = document.createElement('div'); sw.className = 'k-view'; sw.setAttribute('role', 'group'); sw.setAttribute('aria-label', 'Preview size');
    sw.innerHTML = '<button type="button" id="v-desk" aria-pressed="true"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/></svg><span>Desktop</span></button><button type="button" id="v-mob" aria-pressed="false"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="3" width="10" height="18" rx="2.5"/><path d="M11 18h2"/></svg><span>Mobile</span></button>';
    if (cfg.hub) { const h = document.createElement('a'); h.className = 'k-hub'; h.href = cfg.hub; h.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg>All demos'; sw.prepend(h); }
    document.body.appendChild(sw);
    const fr = $('k-frame');
    const view = (mob) => { document.body.classList.toggle('phone-mode', mob); $('v-desk').setAttribute('aria-pressed', !mob); $('v-mob').setAttribute('aria-pressed', mob);
      if (mob && !fr.getAttribute('src')) fr.src = '/?embed=1'; sessionStorage.setItem('k_view', mob ? 'mobile' : 'desktop'); };
    $('v-desk').onclick = () => view(false); $('v-mob').onclick = () => view(true);
    if (Q.get('view') === 'mobile' || sessionStorage.getItem('k_view') === 'mobile') view(true);
  }
  if (window.Money) { if (!EMBED) Money.mount(document.body, true); Money.apply(); }
  document.dispatchEvent(new Event('kit:ready'));
})();
