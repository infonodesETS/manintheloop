/* Man in the Loop — comportamento del layout mobile.
 *
 * Tutto quello che si vede è deciso da web/mobile.css, solo sotto i 760px.
 * Qui si aggiungono due cose, che sul desktop restano nascoste:
 *
 *  1. il pulsante del menu nella barra in alto (apre #tabnav come tendina,
 *     con il tema e le lingue);
 *  2. il pannello inferiore a scorrimento ("bottom sheet") per i pannelli
 *     laterali di mappa e reti: tre altezze (peek / half / full), si cambia
 *     trascinando la maniglia o toccando l'intestazione.
 *
 * Non tocca URL né cronologia: il routing resta quello delle pagine.
 */
(function () {
  'use strict';

  var MQ = window.matchMedia('(max-width: 760px)');

  // ── 1. Menu ────────────────────────────────────────────────────────────────
  function initMenu() {
    var top = document.getElementById('topnav');
    var tab = document.getElementById('tabnav');
    if (!top || !tab) return;

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'mnav-toggle';
    btn.setAttribute('aria-controls', 'tabnav');
    btn.setAttribute('aria-expanded', 'false');
    btn.innerHTML = '<span class="mnav-label"></span><span class="mnav-icon" aria-hidden="true"><i></i><i></i><i></i></span>';
    top.appendChild(btn);
    var label = btn.querySelector('.mnav-label');

    // Il pulsante mostra il nome della sezione attiva (letto dal menu stesso,
    // così segue la lingua scelta).
    function syncLabel() {
      var a = tab.querySelector('.tnav-btn.active');
      var txt = a ? a.textContent.trim() : '';
      label.textContent = txt;
      btn.setAttribute('aria-label', txt ? 'Menu: ' + txt : 'Menu');
    }
    syncLabel();
    new MutationObserver(syncLabel).observe(tab, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['class'] });

    function setOpen(open) {
      document.body.classList.toggle('mnav-open', open);
      btn.setAttribute('aria-expanded', String(open));
    }
    btn.addEventListener('click', function () {
      setOpen(!document.body.classList.contains('mnav-open'));
    });
    tab.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('a')) setOpen(false);
    });
    document.addEventListener('click', function (e) {
      if (!document.body.classList.contains('mnav-open')) return;
      if (top.contains(e.target) || tab.contains(e.target)) return;
      setOpen(false);
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') setOpen(false);
    });
    MQ.addEventListener('change', function () { if (!MQ.matches) setOpen(false); });
  }

  // ── 2. Pannello inferiore ──────────────────────────────────────────────────
  // opts.handle:  elemento che, toccato, cambia altezza (oltre alla maniglia)
  // opts.peekEnd: elemento il cui bordo inferiore fissa l'altezza "peek"
  // opts.watch:   elemento da osservare; quando il suo contenuto cambia si
  //               chiama opts.desired() che restituisce 'peek' o 'half'
  var STATES = ['peek', 'half', 'full'];

  function initSheet(panel, opts) {
    if (!panel) return null;
    opts = opts || {};
    var grab = document.createElement('div');
    grab.className = 'msheet-grab';
    grab.setAttribute('aria-hidden', 'true');
    panel.insertBefore(grab, panel.firstChild);
    panel.classList.add('msheet');

    var state = 'peek';
    function set(s) {
      state = s;
      STATES.forEach(function (x) { panel.classList.toggle('msheet--' + x, x === s); });
      panel.style.height = '';
      if (s === 'peek') {
        var body = panel.classList.contains('msheet-scroll') ? panel : panel.querySelector('.msheet-scroll');
        if (body) body.scrollTop = 0;
      }
    }

    function measurePeek() {
      if (!MQ.matches) return;
      var end = opts.peekEnd || opts.handle;
      var h = grab.offsetHeight;
      if (end && end.offsetParent !== null) {
        h = end.getBoundingClientRect().bottom - panel.getBoundingClientRect().top + panel.scrollTop;
        // in "peek" il pannello può essere già scorso: si misura dall'alto
      }
      panel.style.setProperty('--msheet-peek', Math.max(48, Math.round(h + 8)) + 'px');
    }

    function next() {
      set(state === 'peek' ? 'half' : state === 'half' ? 'full' : 'peek');
    }

    // Trascinamento: maniglia e intestazione.
    var handles = [grab];
    if (opts.handle) handles.push(opts.handle);
    var startY = 0, startH = 0, dragging = false, moved = false;

    function onDown(e) {
      if (!MQ.matches) return;
      if (e.target.closest && e.target.closest('button, a, input, select, label')) return;
      dragging = true; moved = false;
      startY = e.clientY;
      startH = panel.getBoundingClientRect().height;
      panel.classList.add('msheet--dragging');
      if (e.target.setPointerCapture) e.target.setPointerCapture(e.pointerId);
    }
    function onMove(e) {
      if (!dragging) return;
      var dy = e.clientY - startY;
      if (Math.abs(dy) > 6) moved = true;
      if (!moved) return;
      var max = panel.parentElement.getBoundingClientRect().height;
      panel.style.height = Math.max(40, Math.min(max, startH - dy)) + 'px';
      e.preventDefault();
    }
    function onUp() {
      if (!dragging) return;
      dragging = false;
      panel.classList.remove('msheet--dragging');
      if (!moved) { next(); return; }
      var h = panel.getBoundingClientRect().height;
      var max = panel.parentElement.getBoundingClientRect().height;
      var peek = parseFloat(getComputedStyle(panel).getPropertyValue('--msheet-peek')) || 80;
      var targets = { peek: peek, half: max * 0.5, full: max };
      var best = 'peek', bestD = Infinity;
      STATES.forEach(function (s) {
        var d = Math.abs(targets[s] - h);
        if (d < bestD) { bestD = d; best = s; }
      });
      set(best);
    }
    handles.forEach(function (h) {
      h.addEventListener('pointerdown', onDown);
      h.addEventListener('pointermove', onMove);
      h.addEventListener('pointerup', onUp);
      h.addEventListener('pointercancel', onUp);
    });

    if (opts.watch && opts.desired) {
      var last = opts.desired();
      new MutationObserver(function () {
        measurePeek();
        var want = opts.desired();
        if (want === 'half' && state === 'peek') set('half');
        else if (want === 'peek' && last === 'half') set('peek');
        last = want;
      }).observe(opts.watch, { childList: true });
    }

    set(opts.initial || 'peek');
    measurePeek();
    window.addEventListener('resize', measurePeek);
    MQ.addEventListener('change', function () { panel.style.height = ''; measurePeek(); });
    document.addEventListener('mitl-lang-change', function () { setTimeout(measurePeek, 0); });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(measurePeek);

    return { set: set, get: function () { return state; }, measure: measurePeek };
  }

  // Sulla mappa, quando si sceglie un Paese o un arco, il pannello sale a metà
  // schermo: l'inquadratura va calcolata sulla parte di mappa che resta
  // visibile sopra il pannello, non su tutta l'altezza. Si avvolge
  // fitMapToISOs (index.html) solo sotto i 760px; sul desktop chiama
  // l'originale senza cambiare niente.
  function wrapMapFit() {
    /* global mapState, computeTransformForISOs */
    var orig = window.fitMapToISOs;
    if (typeof orig !== 'function' || typeof window.computeTransformForISOs !== 'function') return;
    window.fitMapToISOs = function (isos) {
      var svg = document.getElementById('map-svg');
      var layout = document.getElementById('map-layout');
      if (!MQ.matches || !svg || !layout || typeof mapState === 'undefined' || !mapState.svg) {
        return orig.apply(this, arguments);
      }
      var r = svg.getBoundingClientRect();
      var cover = layout.getBoundingClientRect().height * 0.5;   // pannello a metà
      var visible = Math.max(120, r.height - cover);
      svg.style.flex = 'none';
      svg.style.height = visible + 'px';
      var t;
      try { t = computeTransformForISOs(isos); }
      finally { svg.style.flex = ''; svg.style.height = ''; }
      mapState.svg.transition().duration(700).call(mapState.zoom.transform, t);
    };
  }

  function initPageSheets() {
    // Mappa (index.html): #map-panel diventa il pannello inferiore.
    var mapPanel = document.getElementById('map-panel');
    if (mapPanel) {
      wrapMapFit();
      var body = document.getElementById('map-panel-body');
      if (body) body.classList.add('msheet-scroll');
      window.mitlMapSheet = initSheet(mapPanel, {
        handle: document.getElementById('map-panel-header'),
        watch: body,
        desired: function () {
          // mapState è dichiarato nello script della mappa (index.html).
          /* global mapState */
          if (typeof mapState === 'undefined') return 'peek';
          return (mapState.selectedIso || mapState.activeFilter || mapState.selectedArc) ? 'half' : 'peek';
        }
      });
    }
    // Reti (networks.html): la colonna #sidebar diventa il pannello inferiore;
    // in "peek" si vedono il titolo e la ricerca.
    var side = document.getElementById('sidebar');
    if (side && document.getElementById('graph-area')) {
      side.classList.add('msheet-scroll');
      window.mitlNetSheet = initSheet(side, {
        handle: document.getElementById('net-title'),
        peekEnd: document.getElementById('net-search-wrap')
      });
      // Quando si scrive nella ricerca il pannello sale, per far vedere i suggerimenti.
      var inp = document.getElementById('net-search');
      if (inp) inp.addEventListener('focus', function () {
        if (MQ.matches && window.mitlNetSheet.get() === 'peek') window.mitlNetSheet.set('half');
      });
    }
  }

  function init() {
    initMenu();
    initPageSheets();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
