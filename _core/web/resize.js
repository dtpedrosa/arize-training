/* Resizable floating assistant. PanelResize.attach(box, {key}) adds grips to the bottom-right and
   top-left corners of a panel that has the class "float" (popped out, or the launcher chat).
   Drag a grip, or focus it and use the arrow keys (Shift = bigger steps). Double-click resets.
   The size is remembered for the tab. Docked panels are not resizable. */
(function () {
  const MINW = 320, MINH = 360, M = 8;
  const css = document.createElement('style');
  css.textContent = `
.k-grip{position:absolute;width:22px;height:22px;z-index:4;display:none;touch-action:none;opacity:.55;border-radius:4px}
.k-grip:hover,.k-grip:focus-visible,.k-grip.on{opacity:1;background:rgba(128,128,128,.18)}
.k-grip:focus-visible{outline:2px solid currentColor;outline-offset:-2px}
.k-grip.br{right:2px;bottom:2px;cursor:nwse-resize;background-image:linear-gradient(135deg,transparent 0 55%,currentColor 55% 62%,transparent 62% 76%,currentColor 76% 83%,transparent 83%)}
.k-grip.tl{left:2px;top:2px;cursor:nwse-resize;background-image:linear-gradient(315deg,transparent 0 55%,currentColor 55% 62%,transparent 62% 76%,currentColor 76% 83%,transparent 83%)}
.float>.k-grip{display:block}
.float.sized{display:flex;flex-direction:column}
.float.sized #chat{flex:1 1 auto;min-height:0;max-height:none}
.float.sized{max-height:calc(100vh - 16px);overflow:hidden}
.float.resizing{user-select:none}
@media (max-width:900px){.launcher>.k-grip{display:none}}`;
  document.head.appendChild(css);

  function attach(box, opts = {}) {
    const KEY = opts.key || 'k_size';
    const clampSize = (w, h) => [Math.max(MINW, Math.min(w, innerWidth - 2 * M)), Math.max(MINH, Math.min(h, innerHeight - 2 * M))];
    function apply(l, t, w, h) {
      [w, h] = clampSize(w, h);
      l = Math.max(M, Math.min(l, innerWidth - w - M)); t = Math.max(M, Math.min(t, innerHeight - h - M));
      Object.assign(box.style, {left: l + 'px', top: t + 'px', right: 'auto', bottom: 'auto', width: w + 'px', height: h + 'px', maxWidth: 'none'});
      box.classList.add('sized');
      box.dispatchEvent(new CustomEvent('panel-moved', {detail: {x: l, y: t}}));
      return {l, t, w, h};
    }
    const save = () => { try { sessionStorage.setItem(KEY, JSON.stringify({w: box.offsetWidth, h: box.offsetHeight})); } catch (e) {} };
    function clearInline() { ['width', 'height', 'maxWidth'].forEach(p => box.style[p] = ''); box.classList.remove('sized'); }
    function reset() { clearInline(); try { sessionStorage.removeItem(KEY); } catch (e) {} }
    function mk(cls, label) {
      const g = document.createElement('div'); g.className = 'k-grip ' + cls; g.tabIndex = 0; g.setAttribute('role', 'separator');
      g.setAttribute('aria-label', label + ' Drag, or use arrow keys. Double-click to reset.'); box.appendChild(g);
      let st = null;
      g.addEventListener('pointerdown', e => {
        const r = box.getBoundingClientRect(); st = {x: e.clientX, y: e.clientY, l: r.left, t: r.top, w: r.width, h: r.height};
        g.setPointerCapture(e.pointerId); g.classList.add('on'); box.classList.add('resizing'); apply(r.left, r.top, r.width, r.height); e.preventDefault(); e.stopPropagation();
      });
      g.addEventListener('pointermove', e => {
        if (!st) return; const dx = e.clientX - st.x, dy = e.clientY - st.y;
        if (cls === 'br') apply(st.l, st.t, st.w + dx, st.h + dy);
        else { const [w, h] = clampSize(st.w - dx, st.h - dy); apply(st.l + st.w - w, st.t + st.h - h, w, h); }
      });
      const end = () => { if (!st) return; st = null; g.classList.remove('on'); box.classList.remove('resizing'); save(); };
      g.addEventListener('pointerup', end); g.addEventListener('pointercancel', end);
      g.addEventListener('dblclick', e => { e.stopPropagation(); reset(); });
      g.addEventListener('keydown', e => {
        const k = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[e.key]; if (!k) return;
        const s = e.shiftKey ? 80 : 20, r = box.getBoundingClientRect();
        if (cls === 'br') apply(r.left, r.top, r.width + k[0] * s, r.height + k[1] * s);
        else { const [w, h] = clampSize(r.width - k[0] * s, r.height - k[1] * s); apply(r.left + r.width - w, r.top + r.height - h, w, h); }
        save(); e.preventDefault(); e.stopPropagation();
      });
    }
    mk('br', 'Resize assistant from the bottom right corner.'); mk('tl', 'Resize assistant from the top left corner.');
    // docking drops the inline size (the saved size stays); popping out or opening the launcher restores it
    const restore = () => { let s = null; try { s = JSON.parse(sessionStorage.getItem(KEY) || 'null'); } catch (e) {}
      if (s && s.w && innerWidth > 900 && box.offsetWidth) { const r = box.getBoundingClientRect(); apply(r.left, r.top, s.w, s.h); } };
    let wasFloat = box.classList.contains('float');
    new MutationObserver(() => {
      const f = box.classList.contains('float');
      if (wasFloat && !f) clearInline();
      if (f && !box.classList.contains('sized') && box.offsetWidth) requestAnimationFrame(restore);
      wasFloat = f;
    }).observe(box, {attributes: true, attributeFilter: ['class']});
    addEventListener('resize', () => { if (box.classList.contains('sized')) { const r = box.getBoundingClientRect(); apply(r.left, r.top, r.width, r.height); } });
    if (wasFloat) requestAnimationFrame(restore);
  }
  window.PanelResize = {attach};
})();
