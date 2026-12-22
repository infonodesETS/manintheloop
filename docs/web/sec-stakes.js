// ── Quote >=5% dai documenti SEC nella rete e nella mappa (issue #307) ────────
//
// Le relazioni `ownership` di docs/data/database.json sono quote di almeno il 5%
// di una classe di azioni, dai documenti depositati alla SEC. Non sono
// investimenti: la rete (networks.html) e la mappa (index.html) le disegnano con
// un colore proprio e le contano a parte, mai insieme agli investimenti
// Crunchbase (decisione di Davide, 2026-12-21, nella issue #307).
//
// Un legame per detentore e società, anche con più classi di azioni: vale la
// riga più alta (`pct`, o `pct_voti` se manca), come secLinks() in app.js.
// Le quote con current: false sono valori passati (reference/SCHEMA.md): qui
// non entrano, come nel grafo della scheda.
//
// Parametro nell'URL: `sec=0` quando l'interruttore è spento; acceso, che è il
// valore predefinito, il parametro non c'è (i link di prima restano validi).

(function (global) {
  'use strict';

  function stakes(relationships, entityMap) {
    var by = new Map();
    (relationships || []).forEach(function (r) {
      if (!r || r.type !== 'ownership' || r.current === false) return;
      if (!entityMap[r.source] || !entityMap[r.target]) return;   // schede ritirate o mancanti
      var key = r.source + '|' + r.target;
      var top = r.pct != null ? r.pct : (r.pct_voti != null ? r.pct_voti : -1);
      var seen = by.get(key);
      if (!seen) by.set(key, { source: r.source, target: r.target, top: top });
      else if (top > seen.top) seen.top = top;
    });
    return Array.from(by.values());
  }

  // Archi tra Paesi: dal Paese di chi detiene la quota a quello della società.
  // isoOf(id) dà il codice del Paese o null; le quote nello stesso Paese non fanno arco.
  function countryArcs(list, isoOf) {
    var weight = {};
    list.forEach(function (s) {
      var a = isoOf(s.source), b = isoOf(s.target);
      if (!a || !b || a === b) return;
      var key = a + '→' + b;
      weight[key] = (weight[key] || 0) + 1;
    });
    return Object.keys(weight).map(function (key) {
      var p = key.split('→').map(Number);
      return { src: p[0], tgt: p[1], weight: weight[key] };
    });
  }

  function fromURL(search) {
    return new URLSearchParams(search || '').get('sec') !== '0';
  }

  function setURL(url, on) {
    if (on) url.searchParams.delete('sec');
    else    url.searchParams.set('sec', '0');
  }

  global.MITLSec = { stakes: stakes, countryArcs: countryArcs, fromURL: fromURL, setURL: setURL };
})(this);
