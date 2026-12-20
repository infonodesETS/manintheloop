/* Dati comuni agli esperimenti di lab/: database di Man in the Loop letto dal vivo, dallo stesso sito.
   URL_DB parte dalla pagina, quindi vale per ogni docs/lab/<nome>/index.html. */
(function () {
  const URL_DB = '../../data/database.json';
  const NOMI = { 'IN-0660': 'ESG', 'IN-0723': 'Helsing', 'IN-0876': 'Milrem Robotics', 'IN-1241': 'Tekever', 'IN-1318': 'Palantir', 'IV-0078': 'Blackstone', 'IV-0354': 'Lightspeed', 'IV-0195': 'Banca europea per gli investimenti', 'IV-0567': 'Dipartimento della Difesa USA', 'IV-0672': 'Advent', 'IV-0738': 'Plural' };
  const PAESI = { USA: 'United States', UK: 'United Kingdom' };
  const idee = [];
  function indicizza(D, live) {
    const byId = new Map(D.entities.map(e => [e.id, e])), verso = new Map(), da = new Map();
    const push = (m, k, r) => { if (!m.has(k)) m.set(k, []); m.get(k).push(r); };
    D.relationships.forEach(r => { push(verso, r.target, r); push(da, r.source, r); });
    const unici = a => [...new Set(a)].filter(i => byId.has(i));
    const db = {
      live, aggiornato: D._updated, byId, entita: D.entities, relazioni: D.relationships,
      nome: id => NOMI[id] || (byId.get(id) || {}).name || id,
      investitoriDi: id => unici((verso.get(id) || []).filter(r => r.type === 'investment').map(r => r.source)),
      investimentiDi: id => unici((da.get(id) || []).filter(r => r.type === 'investment').map(r => r.target)),
      azionistiDi: id => (verso.get(id) || []).filter(r => r.type === 'ownership'),
      edfDi: id => (da.get(id) || []).filter(r => r.type === 'edf_participation'),
      edfEuro: id => db.edfDi(id).reduce((s, r) => s + (r.eu_contribution || 0), 0),
      paese: id => {
        const e = byId.get(id); if (!e) return null; const s = e.sources || {};
        const cb = s.crunchbase && s.crunchbase.headquarters;
        const p = (s.infonodes && s.infonodes.country) || (s.edf && s.edf.country) || (cb && cb.split(',').pop().trim()) || (s.wikidata && s.wikidata.country) || null;
        return PAESI[p] || p;
      },
      scheda: id => 'https://mitl.infonodes.org/search.html?lang=it&organization=' + encodeURIComponent(id)
    };
    return db;
  }
  async function carica() {
    const r = await fetch(URL_DB); if (!r.ok) throw new Error('HTTP ' + r.status);
    return indicizza(await r.json(), true);
  }
  let p; window.MITL = {
    dati: () => (p = p || carica()), idee, idea: o => idee.push(o),
    esc: s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))
  };
})();
