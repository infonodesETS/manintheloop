'use strict';
import * as Router from './router.js';
import * as Graph  from './graph.js';

// ── Helpers ───────────────────────────────────────────────────────────────────
const esc = s => String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');

function initials(name) {
  return name.split(/\s+/).map(w => w[0]||'').join('').slice(0,2).toUpperCase() || '?';
}
// Nome con <mark> sulla parte cercata. Si cerca nel testo originale e si fa l'escape
// di ogni pezzo dopo: cercando «&», «amp» o «quot» le entità HTML restano intere (2026-12-21).
function markSpans(text, spans) {
  let out = '', at = 0;
  for (const [a, b] of spans) {
    out += esc(text.slice(at, a)) + '<mark>' + esc(text.slice(a, b)) + '</mark>';
    at = b;
  }
  return out + esc(text.slice(at));
}
function literalSpans(text, q) {
  const re = new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'), 'gi');
  return [...text.matchAll(re)].map(m => [m.index, m.index + m[0].length]);
}
// Prima il testo cercato così com'è (senza distinguere maiuscole); se non c'è, la forma
// normalizzata (normSearchSpans in web/search-normalize.js): «rolls royce» evidenzia
// «Rolls-Royce», «universite» evidenzia «Université» (2026-12-21).
function highlight(text, q) {
  const s = String(text ?? '');
  const query = String(q ?? '').trim();
  if (!query) return esc(s);
  let spans = literalSpans(s, query);
  if (!spans.length && typeof normSearchSpans === 'function') spans = normSearchSpans(s, query);
  return markSpans(s, spans);
}
function fmtEur(val) {
  if (!val) return null;
  const n = parseFloat(val);
  if (isNaN(n) || n === 0) return null;
  if (n >= 1e6) return `€${(n/1e6).toFixed(1)}M`;
  if (n >= 1e3) return `€${(n/1e3).toFixed(0)}K`;
  return `€${n.toFixed(0)}`;
}
function fmtFunding(n) {
  if (!n) return null;
  if (n >= 1e9) return `$${(n/1e9).toFixed(1)}B`;
  if (n >= 1e6) return `$${(n/1e6).toFixed(0)}M`;
  return `$${n.toLocaleString()}`;
}
function row(lbl, val) {
  return `<div class="cs-row"><span class="cs-row-lbl">${lab(lbl)}</span><span class="cs-row-val">${val}</span></div>`;
}
// Etichetta scritta in inglese nel codice, mostrata nella lingua del sito: la chiave in web/i18n.js è «lab.» più il
// testo inglese (labKey). Un testo senza chiave (nomi propri: Wikidata, PIC, ISIN) resta com'è; un testo già tradotto
// con tx() passa invariato. Prova: scripts/checks/test_site_etichette.py.
const labKey = s => 'lab.' + String(s).toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');
function lab(text) {
  const s = String(text ?? '');
  if (s.startsWith('<span data-tx=')) return s;
  const key = labKey(s);
  return window.t(key) === key ? esc(s) : tx(key);
}
// Lo stesso per gli attributi (title), che non possono contenere HTML.
function labText(text) {
  const key = labKey(text), v = window.t(key);
  return esc(v === key ? text : v);
}
// Funzione, non costante: il modulo parte prima che la lingua sia letta dall'indirizzo.
const NA = () => `<span class="cs-na-inline">${lab('Not available in the source')}</span>`;
function na(v) {
  if (v == null || v === '' || (Array.isArray(v) && v.length === 0)) return NA();
  return null;
}
function fmtNative(obj) {
  if (!obj || typeof obj !== 'object') return NA();
  const { amount, currency } = obj;
  if (amount == null) return NA();
  const n = Number(amount);
  const fmt = isNaN(n) ? String(amount) : n.toLocaleString();
  return esc(`${currency ? currency + ' ' : ''}${fmt}`);
}

// ── Source/type badges ────────────────────────────────────────────────────────
const SECTOR_CLASS = { Defence:'defence', Mining:'mining', Tech:'tech', Startup:'startup' };
const TYPE_CLASS   = { fund:'fund', investor:'fund', public_fund:'fund', government_agency:'gov', bank:'bank', institution:'institution', company:'company', edf_project:'edf' };

function sectorBadge(s) {
  const cls = SECTOR_CLASS[s] || 'default';
  return `<span class="badge badge-${cls}">${esc(s)}</span>`;
}
function typeBadge(t) {
  const cls = TYPE_CLASS[t] || 'default';
  const label = t?.replace(/_/g,' ') || t;
  return `<span class="badge badge-${cls}">${esc(label)}</span>`;
}
// Categoria dell'investitore (sources.infonodes.investor_category, issue #290; reference/PIANO-CLASSIFICAZIONI.md).
// Campo assente o null (giudizio tolto): nessun badge, resta solo il tipo («investor»).
// Sulle schede IN- (aziende che investono anche) il badge dice «investitore: …», per non confonderlo col tipo.
// Testi in web/i18n.js (org.inv_cat.*), tradotti anche al cambio di lingua (tx).
// Le sei categorie di Davide (#292, 2026-12-21); public_body («ente pubblico») è in uscita e si mostra finché
// le sue schede non sono riclassificate in public_fund o government_agency.
const INVESTOR_CATEGORIES = new Set(['venture_capital', 'investment_fund', 'bank', 'company', 'public_fund', 'government_agency', 'public_body']);
function investorCategory(e) {
  const c = e?.sources?.infonodes?.investor_category;
  return INVESTOR_CATEGORIES.has(c) ? c : null;
}
// Tipo mostrato per un investitore IV-: con una categoria si mostra «investor», perché il tipo importato da Crunchbase
// (public_fund, fund…) può contraddirla, per esempio «public fund | banca» su Bank of America. Il campo type non cambia.
function investorType(e, fallback) {
  if (e?.id?.startsWith('IV-') && investorCategory(e)) return 'investor';
  return e?.type || fallback;
}
function categoryBadge(e, cls) {
  const c = investorCategory(e);
  if (!c) return '';
  const prefix = e.id?.startsWith('IV-') ? '' : tx('org.inv_cat_prefix');
  return `<span class="badge badge-${cls}">${prefix}${tx('org.inv_cat.' + c)}</span>`;
}
// Giudizio defence tech (sources.infonodes.defence_tech, issue #291; PR 6 di reference/PIANO-CLASSIFICAZIONI.md).
// Valori: yes, no, unclear. Campo assente (mai valutata) e null (giudizio tolto) si mostrano come «non valutata»:
// nessuno deve leggere «no» dove il giudizio manca. Badge solo con yes, nell'intestazione e nel confronto.
// La definizione è quella operativa di info.nodes (testo della #291 scelto nella #292): si rimanda al commento.
const DEFENCE_TECH_VALUES = new Set(['yes', 'no', 'unclear']);
const DEFENCE_TECH_DEF_URL = 'https://github.com/infonodesETS/manintheloop/issues/291#issuecomment-7778334310';
function defenceTech(e) {
  const v = e?.sources?.infonodes?.defence_tech;
  return DEFENCE_TECH_VALUES.has(v) ? v : 'unassessed';
}
function defenceTechBadge(e) {
  return defenceTech(e) === 'yes' ? `<span class="badge badge-defence badge-dtech">${tx('org.dtech_badge')}</span>` : '';
}
// Prova: evidence_url dell'ultima voce di history sul campo, se è un indirizzo web.
function defenceTechEvidence(e) {
  const hist = (e?.history || []).filter(h => h?.field === 'sources.infonodes.defence_tech');
  const url = hist.length ? hist[hist.length - 1].evidence_url : null;
  return typeof url === 'string' && /^https?:\/\//i.test(url) ? url : null;
}
// La riga compare sulle aziende IN- e su ogni scheda che ha il campo, anche null.
function defenceTechRowHtml(e) {
  const inf = e?.sources?.infonodes;
  const hasField = !!inf && Object.prototype.hasOwnProperty.call(inf, 'defence_tech');
  if (!hasField && !(e?.id?.startsWith('IN-') && e?.type === 'company')) return '';
  const v = defenceTech(e);
  const ev = v === 'unassessed' ? null : defenceTechEvidence(e);
  return `<div class="cs-dtech" data-dtech="${v}">`
    + `<span class="cs-dtech-lbl">${tx('org.dtech_label')}</span>`
    + `<span class="cs-dtech-val">${tx('org.dtech.' + v)}</span>`
    + `<a class="cs-dtech-link" href="${DEFENCE_TECH_DEF_URL}" target="_blank" rel="noopener">${tx('org.dtech_def')} ↗</a>`
    + (ev ? `<a class="cs-dtech-link" href="${esc(ev)}" target="_blank" rel="noopener">${tx('org.dtech_evidence')} ↗</a>` : '')
    + `</div>`;
}
function srcBadge(kind) {
  const map = {
    merged:   ['DB + EDF','merged'],
    'db-only':['DB only','db-only'],
    'edf-only':['EDF only','edf-only'],
  };
  const [label, cls] = map[kind] || ['?',''];
  return `<span class="src-badge ${cls}">${label}</span>`;
}
function matchBadge(method) {
  if (!method) return '';
  const labels = { exact_norm:'exact', subset_tokens:'subsidiary', prefix_brand:'brand', manual:'manual', auto_name:'auto' };
  return `<span class="cs-ac-match">[${labels[method] || method}]</span>`;
}

// ── Data loading ──────────────────────────────────────────────────────────────
let DB       = null;
let ORGS     = null;
let EDF      = null;
let GLOSSARY = null;

async function loadData() {
  const [dbRes, orgsRes, glossRes] = await Promise.all([
    fetch('data/database.json'),
    fetch('data/edf_orgs.json'),
    fetch('data/glossary.json'),
  ]);
  DB       = await dbRes.json();
  ORGS     = await orgsRes.json();
  GLOSSARY = await glossRes.json();
  const retiredIds = new Set(
    DB.entities.filter(e => (e.history || []).some(h => h.action === 'entity_retired')).map(e => e.id)
  );
  DB.entities      = DB.entities.filter(e => !retiredIds.has(e.id));
  DB.relationships = DB.relationships.filter(r => !retiredIds.has(r.source) && !retiredIds.has(r.target));
}

async function loadEdf() {
  if (EDF) return EDF;
  const res = await fetch('data/edf_calls.json');
  EDF = await res.json();
  return EDF;
}

// ── Source flags ─────────────────────────────────────────────────────────────
function sourceFlagsHtml(item, inline = false) {
  const e = item.dbEntity;
  const sf = GLOSSARY?.source_flags || {};
  const tip = key => sf[key] ? ` title="${esc(sf[key])}"` : '';
  const flags = [];
  if (e?.sources?.crunchbase)  flags.push(`<span class="src-flag src-flag-cb"${tip('CB')}>CB</span>`);
  if (item.edfOrg)             flags.push(`<span class="src-flag src-flag-edf"${tip('EDF')}>EDF</span>`);
  const isCount = (e?.sources?.ishares || []).length;
  if (isCount > 0)             flags.push(`<span class="src-flag src-flag-is"${tip('iShares')}>iShares${isCount > 1 ? ` ×${isCount}` : ''}</span>`);
  if (e?.sources?.wikidata)    flags.push(`<span class="src-flag src-flag-wd"${tip('WD')}>WD</span>`);
  if (e?.sources?.infonodes)   flags.push(`<span class="src-flag src-flag-inf"${tip('INF')}>INF</span>`);
  if (!flags.length) return '';
  return `<span class="src-flags${inline ? ' inline' : ''}">${flags.join('')}</span>`;
}

// ── Build unified registry ────────────────────────────────────────────────────
let REGISTRY = [];
let ENTITY_MAP = {};

function buildRegistry() {
  for (const e of DB.entities) {
    ENTITY_MAP[e.id] = e;
  }

  const edfByDbId = {};
  for (const org of Object.values(ORGS.orgs)) {
    if (org.db_id) {
      if (!edfByDbId[org.db_id]) edfByDbId[org.db_id] = [];
      edfByDbId[org.db_id].push(org);
    }
  }

  const picToDbEntity = {};
  for (const e of DB.entities) {
    const pic = e.sources?.edf?.pic;
    if (pic) picToDbEntity[pic] = e;
  }

  const seenDbIds = new Set();

  // 1. EDF orgs first
  for (const org of Object.values(ORGS.orgs)) {
    const dbEntity = (org.db_id && ENTITY_MAP[org.db_id]) || picToDbEntity[org.pic] || null;
    if (dbEntity) {
      seenDbIds.add(dbEntity.id);
      REGISTRY.push({
        id:       `EDF:${org.pic}`,
        name:     dbEntity.name,
        edfName:  org.organization_name,
        kind:     'merged',
        pic:      org.pic,
        dbEntity,
        edfOrg:   org,
        country:  org.country || dbEntity.sources?.infonodes?.country || dbEntity.sources?.wikidata?.country || '',
        _key: [
          dbEntity.name, org.organization_name,
          org.country,
          dbEntity.sources?.infonodes?.country,
          dbEntity.sources?.crunchbase?.headquarters,
          ...(dbEntity.sources?.crunchbase?.industries || []),
          ...(dbEntity.tags || []),
        ].filter(Boolean).join(' ').toLowerCase(),
      });
      continue;
    }
    REGISTRY.push({
      id:      `EDF:${org.pic}`,
      name:    org.organization_name,
      kind:    'edf-only',
      pic:     org.pic,
      dbEntity: null,
      edfOrg:  org,
      country: org.country || '',
      _key: [org.organization_name, org.country, org.activity_type].filter(Boolean).join(' ').toLowerCase(),
    });
  }

  // 2. DB-only entities — exclude IV- investors
  for (const e of DB.entities) {
    if (seenDbIds.has(e.id)) continue;
    if (e.id.startsWith('IV-') || e.id.startsWith('PER-')) continue;
    const edfProj = e.sources?.edf_project;
    REGISTRY.push({
      id:       e.id,
      name:     e.name,
      kind:     'db-only',
      pic:      null,
      dbEntity: e,
      edfOrg:   null,
      country:  e.sources?.infonodes?.country || e.sources?.wikidata?.country || '',
      _key: [
        e.name,
        edfProj?.acronym,
        edfProj?.call_id,
        edfProj?.call_title,
        e.sources?.crunchbase?.headquarters,
        e.sources?.infonodes?.country,
        e.sources?.wikidata?.country,
        ...(e.sources?.crunchbase?.industries || []),
        ...(e.tags || []),
      ].filter(Boolean).join(' ').toLowerCase(),
    });
  }

  // 3. Investor entities (IV-NNNN)
  for (const e of DB.entities) {
    if (!e.id.startsWith('IV-')) continue;
    const country = e.sources?.infonodes?.country || e.sources?.wikidata?.country || '';
    REGISTRY.push({
      id:       e.id,
      name:     e.name,
      kind:     'investor',
      pic:      null,
      dbEntity: e,
      edfOrg:   null,
      country,
      _key: [e.name, e.type, country, ...(e.tags || [])].filter(Boolean).join(' ').toLowerCase(),
    });
  }

  // Build relationship map
  REL_MAP = {};
  for (const r of (DB.relationships || [])) {
    const push = (id, role, other) => {
      if (!REL_MAP[id]) REL_MAP[id] = [];
      REL_MAP[id].push({ rel: r, role, other: ENTITY_MAP[other] });
    };
    if (r.type === 'edf_participation') {
      push(r.source, 'edf_participant', r.target);
      push(r.target, 'edf_member',      r.source);
    } else if (r.type === 'ownership') {
      // Quote >=5% (SEC): ruoli propri. Entrano nel grafo della scheda (issue #307), mai nel "Portfolio" degli investimenti
      push(r.source, 'holding',     r.target);
      push(r.target, 'shareholder', r.source);
    } else if (r.type === 'investment') {
      push(r.source, 'investor', r.target);
      push(r.target, 'target',   r.source);
    }
    // 'role' e 'parte_di': non ancora mostrati dal sito
  }

  // Testi normalizzati per la ricerca (web/search-normalize.js), calcolati una volta sola
  for (const item of REGISTRY) {
    item._nameN    = normSearch(item.name);
    item._countryN = normSearch(item.country);
    item._keyN     = normSearch(item._key);
  }

  // Build PIC lookup map
  PIC_MAP = {};
  for (const item of REGISTRY) {
    if (item.pic) PIC_MAP[String(item.pic)] = item;
  }
}

let REL_MAP = {};
let PIC_MAP = {};

// ── Search & autocomplete ─────────────────────────────────────────────────────
let activeFilter = 'all';
let searchEl, acEl;
let acList = [], acKbd = -1;

function filteredRegistry() {
  if (activeFilter === 'all')    return REGISTRY;
  if (activeFilter === 'merged') return REGISTRY.filter(r => r.kind === 'merged');
  if (activeFilter === 'db')     return REGISTRY.filter(r => r.kind === 'db-only' || r.kind === 'investor');
  if (activeFilter === 'edf')    return REGISTRY.filter(r => r.kind === 'edf-only');
  return REGISTRY;
}

function closeAc() {
  acEl.classList.remove('open');
  acEl.innerHTML = '';
  acKbd = -1;
  acList = [];
}

// Testo cercato e testi della scheda nella forma usata per il confronto.
// Nome, paese e _key si confrontano normalizzati (normSearch: minuscolo, senza accenti,
// punteggiatura e «&» come spazio). Se il testo cercato è fatto solo di punteggiatura
// (normalizzato è vuoto) si confronta come prima, solo in minuscolo.
// L'ID della scheda (IN-0001) si confronta sempre solo in minuscolo, come prima.
function searchForms(raw) {
  const lower = raw.trim().toLowerCase();
  const norm  = normSearch(raw);
  return { lower, q: norm || lower, useNorm: norm !== '' };
}
function itemForms(item, useNorm) {
  return useNorm
    ? { n: item._nameN, c: item._countryN, k: item._keyN }
    : { n: item.name.toLowerCase(), c: (item.country || '').toLowerCase(), k: item._key };
}

function renderAc(raw) {
  const { lower, q, useNorm } = searchForms(raw);
  if (!lower) { renderSuggestions(); return; }

  const pool = filteredRegistry();
  const scored = pool.map(item => {
    const { n, c, k } = itemForms(item, useNorm);
    let s = 0;
    if (n === q)               s = 200;
    else if (n.startsWith(q))  s = 100;
    else if (n.includes(q))    s = 60;
    else if (c === q)          s = 40;
    else if (c.startsWith(q))  s = 30;
    else if (c.includes(q))    s = 25;
    else if (k.includes(q))    s = 20;
    const dbId = (item.dbEntity?.id || '').toLowerCase();
    if (dbId) {
      if (dbId === lower)              s = Math.max(s, 200);
      else if (dbId.startsWith(lower)) s = Math.max(s, 150);
      else if (dbId.includes(lower))   s = Math.max(s, 50);
    }
    return { item, s };
  }).filter(x => x.s > 0).sort((a,b) => a.item.name.localeCompare(b.item.name));

  if (!scored.length) {
    acEl.innerHTML = `<div class="cs-ac-empty">${lab('No results for')} "<strong>${esc(raw)}</strong>"</div>`;
    acEl.classList.add('open');
    acList = [];
    return;
  }

  const exactCountryMatches = scored.filter(x => itemForms(x.item, useNorm).c === q).length;
  const countryMode = exactCountryMatches >= 3;
  const groupLimit  = countryMode ? Infinity : null;

  const merged    = scored.filter(x => x.item.kind === 'merged');
  const dbOnly    = scored.filter(x => x.item.kind === 'db-only');
  const edfOnly   = scored.filter(x => x.item.kind === 'edf-only');
  const investors = scored.filter(x => x.item.kind === 'investor');
  acList = [];
  let html = '';

  function renderGroup(label, items, limit) {
    if (!items.length) return;
    const slice = limit === Infinity ? items : items.slice(0, limit);
    for (const { item } of slice) {
      const e   = item.dbEntity;
      let badge = '';
      if (item.kind === 'investor') {
        badge = `<span class="badge badge-investor">${esc(investorType(e, 'investor'))}</span>`;
      } else if (e?.sector) {
        badge = sectorBadge(e.sector);
      } else if (e?.type) {
        badge = typeBadge(e.type);
      }
      badge += categoryBadge(e, 'investor');
      const portSize = item.kind === 'investor'
        ? (REL_MAP[item.id] || []).filter(r => r.role === 'investor').length
        : 0;
      html += `<div class="cs-ac-item" role="option" data-idx="${acList.length}">
        <span class="cs-ac-name">${highlight(item.name, raw)}</span>
        ${item.country ? `<span class="cs-ac-country">${esc(item.country)}</span>` : ''}
        ${item.kind === 'investor' && portSize ? `<span class="cs-ac-country">${tx('org.n_companies', { n: portSize })}</span>` : ''}
        ${item.kind !== 'investor' ? sourceFlagsHtml(item, true) : ''}
        ${badge}
      </div>`;
      acList.push(item);
    }
  }

  renderGroup('DB + EDF', merged,    groupLimit ?? 8);
  renderGroup('DB only',  dbOnly,    groupLimit ?? 8);
  renderGroup('EDF only', edfOnly,   groupLimit ?? 12);
  renderGroup('Investors', investors, groupLimit ?? 6);

  const countLabel = `<div class="cs-ac-count">${txN('org.n_results', acList.length)}</div>`;
  acEl.innerHTML = countLabel + html;
  acEl.classList.add('open');
  acEl.querySelectorAll('.cs-ac-item').forEach(el => {
    el.addEventListener('mousedown', ev => {
      ev.preventDefault();
      const item = acList[Number(el.dataset.idx)];
      if (item) selectItem(item);
    });
  });
}

function renderSuggestions() {
  const pool = filteredRegistry().filter(r => r.kind !== 'investor');
  const shuffled = [...pool].sort((a,b) => a.name.localeCompare(b.name)).slice(0, 24);
  acList = [];
  const groups = { merged: [], 'db-only': [], 'edf-only': [] };
  for (const item of shuffled) groups[item.kind]?.push(item);

  let html = '';
  function rg(label, items) {
    if (!items.length) return;
    for (const item of items.slice(0,8)) {
      const e = item.dbEntity;
      const org = item.edfOrg;
      const country = e?.sources?.infonodes?.country || org?.country || '';
      let badge = '';
      if (e?.sector) badge = sectorBadge(e.sector);
      else if (e?.type) badge = typeBadge(e.type);
      badge += categoryBadge(e, 'investor');
      html += `<div class="cs-ac-item" role="option" data-idx="${acList.length}">
        <span class="cs-ac-name">${esc(item.name)}</span>
        ${country ? `<span class="cs-ac-country">${esc(country)}</span>` : ''}
        ${sourceFlagsHtml(item, true)}
        ${badge}
      </div>`;
      acList.push(item);
    }
  }
  rg('DB + EDF', groups.merged);
  rg('DB only', groups['db-only']);
  rg('EDF only', groups['edf-only']);

  acEl.innerHTML = html;
  acEl.classList.add('open');
  acEl.querySelectorAll('.cs-ac-item').forEach(el => {
    el.addEventListener('mousedown', ev => {
      ev.preventDefault();
      const item = acList[Number(el.dataset.idx)];
      if (item) selectItem(item);
    });
  });
}

function moveAcKbd(delta) {
  const items = acEl.querySelectorAll('.cs-ac-item');
  if (!items.length) return;
  items[acKbd]?.classList.remove('kbd');
  acKbd = Math.max(-1, Math.min(items.length - 1, acKbd + delta));
  if (acKbd >= 0) {
    items[acKbd].classList.add('kbd');
    items[acKbd].scrollIntoView({ block: 'nearest' });
    if (acList[acKbd]) searchEl.value = acList[acKbd].name;
  }
}

// ── Select / clear ────────────────────────────────────────────────────────────
let currentItem = null;

// ── Compare state ─────────────────────────────────────────────────────────────
let selectedB  = null;
let acListB    = [];
let acKbdB     = -1;
let searchElB  = null;
let acElB      = null;

function selectItem(item, replaceHistory = false) {
  currentItem = item;
  closeAc();
  searchEl.value = item.name;
  document.getElementById('cs-clear').style.display = '';
  document.getElementById('cs-hero').classList.add('compact');
  document.getElementById('cs-showing').textContent = item.name;
  document.getElementById('cs-compare').classList.remove('visible');
  if (selectedB) document.getElementById('cs-cmp-btn').disabled = false;
  if (replaceHistory) Router.replace(item); else Router.push(item);
  renderProfile(item);
}

function clearSelection() {
  currentItem = null;
  Graph.destroyActive();
  destroySecGraph();
  searchEl.value = '';
  document.getElementById('cs-clear').style.display = 'none';
  document.getElementById('cs-hero').classList.remove('compact');
  document.getElementById('cs-showing').textContent = '';
  document.getElementById('cs-profile').classList.remove('visible');
  document.getElementById('cs-compare').classList.remove('visible');
  Router.clear();
  searchEl.focus();
}

// ── Compare B search ──────────────────────────────────────────────────────────

function closeAcB() {
  if (!acElB) return;
  acElB.classList.remove('open');
  acElB.innerHTML = '';
  acKbdB = -1;
  acListB = [];
}

function renderAcB(raw) {
  if (!acElB) return;
  const { lower, q, useNorm } = searchForms(raw);
  if (!lower) { closeAcB(); return; }

  const scored = REGISTRY.map(item => {
    const { n, k } = itemForms(item, useNorm);
    let s = 0;
    if (n === q)               s = 200;
    else if (n.startsWith(q))  s = 100;
    else if (n.includes(q))    s = 60;
    else if (k.includes(q))    s = 20;
    const dbId = (item.dbEntity?.id || '').toLowerCase();
    if (dbId) {
      if (dbId === lower)              s = Math.max(s, 200);
      else if (dbId.startsWith(lower)) s = Math.max(s, 150);
      else if (dbId.includes(lower))   s = Math.max(s, 50);
    }
    return { item, s };
  }).filter(x => x.s > 0).sort((a,b) => a.item.name.localeCompare(b.item.name));

  if (!scored.length) {
    acElB.innerHTML = `<div class="cs-ac-empty">${lab('No results for')} "<strong>${esc(raw)}</strong>"</div>`;
    acElB.classList.add('open');
    acListB = [];
    return;
  }

  acListB = [];
  let html = '';
  for (const { item } of scored.slice(0, 20)) {
    const e   = item.dbEntity;
    let badge = '';
    if (item.kind === 'investor') badge = `<span class="badge badge-investor">${esc(investorType(e, 'fund'))}</span>`;
    else if (e?.sector) badge = sectorBadge(e.sector);
    else if (e?.type)   badge = typeBadge(e.type);
    badge += categoryBadge(e, 'investor');
    html += `<div class="cs-ac-item" role="option" data-idx="${acListB.length}">
      <span class="cs-ac-name">${highlight(item.name, raw)}</span>
      ${item.country ? `<span class="cs-ac-country">${esc(item.country)}</span>` : ''}
      ${item.kind !== 'investor' ? sourceFlagsHtml(item, true) : ''}
      ${badge}
    </div>`;
    acListB.push(item);
  }
  acElB.innerHTML = html;
  acElB.classList.add('open');
  acElB.querySelectorAll('.cs-ac-item').forEach(el => {
    el.addEventListener('mousedown', ev => {
      ev.preventDefault();
      const item = acListB[Number(el.dataset.idx)];
      if (item) selectItemB(item);
    });
  });
}

function moveAcKbdB(delta) {
  if (!acElB) return;
  const items = acElB.querySelectorAll('.cs-ac-item');
  if (!items.length) return;
  items[acKbdB]?.classList.remove('kbd');
  acKbdB = Math.max(-1, Math.min(items.length - 1, acKbdB + delta));
  if (acKbdB >= 0) {
    items[acKbdB].classList.add('kbd');
    items[acKbdB].scrollIntoView({ block: 'nearest' });
    if (acListB[acKbdB]) searchElB.value = acListB[acKbdB].name;
  }
}

function selectItemB(item) {
  selectedB = item;
  closeAcB();
  searchElB.value = item.name;
  document.getElementById('cs-clear-b').style.display = '';
  const btn = document.getElementById('cs-cmp-btn');
  if (currentItem) btn.disabled = false;
}

function clearSelectionB() {
  selectedB = null;
  if (searchElB) searchElB.value = '';
  document.getElementById('cs-clear-b').style.display = 'none';
  document.getElementById('cs-cmp-btn').disabled = true;
  closeAcB();
}

// ── Build profile column HTML ─────────────────────────────────────────────────

function buildProfileColHtml(item, colId) {
  const e   = item.dbEntity;
  const org = item.edfOrg;
  const cb  = e?.sources?.crunchbase;
  const wd  = e?.sources?.wikidata;
  const inf = e?.sources?.infonodes || {};

  let badges = '';
  if (item.kind === 'investor') {
    badges += typeBadge(investorType(e, 'fund'));
    badges += categoryBadge(e, 'fund');
    if (e?.id) badges += `<span class="cs-hdr-id">${esc(e.id)}</span>`;
  } else {
    if (e?.sector) badges += sectorBadge(e.sector);
    if (e?.type)   badges += typeBadge(e.type);
    badges += categoryBadge(e, 'fund');
    badges += defenceTechBadge(e);
    if (item.kind !== 'db-only' && org?.pic)
      badges += `<span class="cs-hdr-id" title="PIC">PIC ${esc(org.pic)}</span>`;
    if (e?.id) badges += `<span class="cs-hdr-id">${esc(e.id)}</span>`;
  }

  let euHtml = '';
  if (item.kind !== 'investor') {
    const hasEdf = item.kind === 'merged' || item.kind === 'edf-only';
    euHtml = hasEdf
      ? `<img src="https://upload.wikimedia.org/wikipedia/commons/b/b7/Flag_of_Europe.svg" class="eu-flag"><span class="eu-status-funded">${lab('Funded by European Commission')}</span>`
      : `<img src="https://upload.wikimedia.org/wikipedia/commons/b/b7/Flag_of_Europe.svg" class="eu-flag eu-flag--inactive"><span class="eu-status-unfunded">${lab('Not funded by European Commission')}</span>`;
  }

  const srcFlagsHtml = item.kind !== 'investor' ? sourceFlagsHtml(item) : '';
  const desc = cb?.description || wd?.description || '';

  let links = '';
  if (item.kind === 'investor') {
    if (wd?.wikipedia_url)    links += `<a class="cs-ext-link cs-wd" href="${esc(wd.wikipedia_url)}" target="_blank">Wikipedia ↗</a>`;
    if (e?.wikidata_id)       links += `<a class="cs-ext-link cs-wd" href="https://www.wikidata.org/wiki/${esc(e.wikidata_id)}" target="_blank">${esc(e.wikidata_id)} ↗</a>`;
    if (wd?.official_website) links += `<a class="cs-ext-link" href="${esc(wd.official_website)}" target="_blank">${esc(wd.official_website.replace(/^https?:\/\/(www\.)?/,'').replace(/\/.*$/,''))} ↗</a>`;
  } else {
    if (cb?.profile_url) links += `<a class="cs-ext-link cs-cb" href="${esc(cb.profile_url)}" target="_blank">Crunchbase ↗</a>`;
    if (cb?.website)     links += `<a class="cs-ext-link" href="${esc(cb.website)}" target="_blank">${esc(cb.website.replace(/^https?:\/\/(www\.)?/,'').replace(/\/.*$/,''))} ↗</a>`;
    if (wd?.wikipedia_url) links += `<a class="cs-ext-link cs-wd" href="${esc(wd.wikipedia_url)}" target="_blank">Wikipedia ↗</a>`;
    if (e?.wikidata_id)  links += `<a class="cs-ext-link cs-wd" href="https://www.wikidata.org/wiki/${esc(e.wikidata_id)}" target="_blank">${esc(e.wikidata_id)} ↗</a>`;
    if (org?.web_link) {
      const url = org.web_link.startsWith('http') ? org.web_link : `https://${org.web_link}`;
      links += `<a class="cs-ext-link" href="${esc(url)}" target="_blank">${esc(org.web_link.replace(/^https?:\/\/(www\.)?/,'').replace(/\/.*$/,''))} ↗</a>`;
    }
  }

  let statsHtml = '';
  if (item.kind === 'investor') {
    const portfolio = (REL_MAP[e?.id] || []).filter(r => r.role === 'investor');
    const leads = portfolio.filter(r => r.rel.details?.lead);
    // Come la scheda singola (#318): con quote SEC due numeri separati, mai «0 Portfolio».
    const sec = secStats(e?.id);
    const stats = sec.length ? [...sec] : [{ v: portfolio.length, l: 'Portfolio' }];
    if (!sec.length || portfolio.length) stats.push({ v: leads.length, l: 'Lead rounds' });
    if (foundedYear(e, wd)) stats.push({ v: foundedYear(e, wd), l: 'Founded' });
    if (wd?.employees) stats.push({ v: Number(wd.employees).toLocaleString(), l: 'Employees' });
    if (item.country)  stats.push({ v: item.country, l: 'Country' });
    statsHtml = stats.map(s =>
      `<div class="cs-stat"><div class="cs-stat-val">${esc(String(s.v))}</div><div class="cs-stat-lbl">${lab(s.l)}</div></div>`
    ).join('');
  } else {
    const sec = secStats(e?.id);   // quote SEC separate dagli investimenti, come la scheda singola
    const stats = [...sec];
    if (cb?.total_funding_usd) stats.push({ v: fmtFunding(cb.total_funding_usd), l: 'Total Funding', cls: '' });
    const dualRolePortfolio = (REL_MAP[e?.id] || []).filter(r => r.role === 'investor').length;
    if (dualRolePortfolio && !sec.length) stats.push({ v: dualRolePortfolio, l: 'Portfolio', cls: '' });
    if (wd?.employees)         stats.push({ v: Number(wd.employees).toLocaleString(), l: 'Employees', cls: '' });
    if (foundedYear(e, wd))    stats.push({ v: foundedYear(e, wd), l: 'Founded', cls: '' });
    if (org) {
      const eu = fmtEur(org.total_eu_contribution);
      if (eu) stats.push({ v: eu, l: 'EU Contribution', cls: 'edf-stat' });
      if (org.project_count > 0) stats.push({ v: org.project_count, l: 'EDF Projects', cls: 'edf-stat' });
    }
    statsHtml = stats.map(s =>
      `<div class="cs-stat${s.cls ? ' '+s.cls : ''}"><div class="cs-stat-val">${s.v ?? '—'}</div><div class="cs-stat-lbl">${lab(s.l)}</div></div>`
    ).join('');
  }

  // Nel confronto non c'è il network: gli azionisti sono la prima carta
  const cards = shareholderCards(REL_MAP[e?.id] || []);
  if (item.kind === 'investor') {
    const portfolio = (REL_MAP[e?.id] || []).filter(r => r.role === 'investor');
    if (portfolio.length) {
      const sorted = [...portfolio].sort((a, b) => {
        const aL = a.rel.details?.lead ? 1 : 0;
        const bL = b.rel.details?.lead ? 1 : 0;
        if (bL !== aL) return bL - aL;
        return (a.other?.name || '').localeCompare(b.other?.name || '');
      });
      let h = `<ul class="cs-elist">`;
      for (const { rel, other } of sorted) {
        if (!other) continue;
        const cbi     = other.sources?.crunchbase;
        const isLead  = rel.details?.lead;
        const funding = cbi?.total_funding_usd ? fmtFunding(cbi.total_funding_usd) : null;
        const stage   = cbi?.last_funding_type || cbi?.funding_status || null;
        const country = other.sources?.infonodes?.country || other.sources?.wikidata?.country || cbi?.headquarters?.split(',').pop()?.trim() || '';
        const inds    = (cbi?.industries || []).slice(0,3).join(' · ');
        h += `<li class="cs-portfolio-item${isLead ? ' cs-portfolio-lead' : ''}">
          <div class="cs-elist-item-main">
            <button class="cs-portfolio-btn" data-id="${esc(other.id)}">${esc(other.name)}</button>
            <div class="cs-elist-meta">
              ${esc(other.id)}
              ${isLead ? `<span class="cs-lead-badge">lead</span>` : ''}
              ${stage   ? `· ${esc(stage)}` : ''}
              ${funding ? `· <strong>${esc(funding)}</strong>` : ''}
            </div>
            ${inds ? `<div class="cs-portfolio-inds">${esc(inds)}</div>` : ''}
          </div>
          ${country ? `<span class="cs-elist-country">${esc(country)}</span>` : ''}
        </li>`;
      }
      h += `</ul>`;
      cards.push(makeCard('portfolio', 'Crunchbase — Portfolio', h, portfolio.length));
    }
    if (wd) cards.push(makeCard('wd', 'Wikidata', wdCardBody(wd)));
  } else {
    if (e) cards.push(makeCard('inf', 'Infonodes', infCardBody(inf, e)));
    const isArr = e?.sources?.ishares || [];
    if (isArr.length) cards.push(makeCard('is', 'iShares', isCardBody(isArr), `${isArr.length} ETF${isArr.length !== 1 ? 's' : ''}`));
    if (wd) cards.push(makeCard('wd', 'Wikidata', wdCardBody(wd)));
    if (cb) cards.push(makeCard('cb', 'Crunchbase', cbCardBody(cb)));
    if (org) {
      const projRels = (REL_MAP[item.dbEntity?.id] || []).filter(r => r.role === 'edf_participant');
      cards.push(makeCard('edf', 'European Defence Fund', edfCardBody(item), txN('org.n_projects', projRels.length || org.project_count || 0), `card-edf-${colId}`));
    }
  }

  cards.push(...holdingCards(REL_MAP[e?.id] || []));
  const hist = e?.history;
  if (hist?.length) cards.push(makeCard('hist', 'Change History', histCardBody(hist), hist.length));
  const val = e?.validation;
  if (val?.length) cards.push(makeCard('val', 'Validation', valCardBody(val), val.length));

  return `
    <div class="cs-cmp-col-title">${tx('org.entity_col', { c: colId.toUpperCase() })}</div>
    <div class="cs-hdr-card">
      <div class="cs-hdr-main">
        <div class="cs-hdr-name">${esc(item.name)}</div>
        <div class="cs-hdr-badges">${badges}</div>
        ${srcFlagsHtml ? `<div>${srcFlagsHtml}</div>` : ''}
        ${euHtml ? `<div>${euHtml}</div>` : ''}
        ${item.kind !== 'investor' ? defenceTechRowHtml(e) : ''}
        ${desc ? `<div class="cs-hdr-desc">${esc(desc)}</div>` : ''}
        ${links ? `<div class="cs-hdr-actions"><div class="cs-ext-links">${links}</div></div>` : ''}
      </div>
    </div>
    ${statsHtml ? `<div class="cs-stats">${statsHtml}</div>` : ''}
    <div class="cs-cmp-cards">${cards.join('')}</div>`;
}

// ── Open / close compare ──────────────────────────────────────────────────────

function openCompare() {
  if (!currentItem || !selectedB) return;

  document.getElementById('cs-profile').classList.remove('visible');

  const cmpEl = document.getElementById('cs-compare');
  cmpEl.innerHTML = `<div class="cs-cmp-grid">
    <div class="cs-cmp-col" id="cs-cmp-col-a">${buildProfileColHtml(currentItem, 'a')}</div>
    <div class="cs-cmp-col" id="cs-cmp-col-b">${buildProfileColHtml(selectedB, 'b')}</div>
  </div>`;
  cmpEl.classList.add('visible');
  Router.pushCompare(currentItem, selectedB);

  cmpEl.querySelectorAll('.cs-card-hdr').forEach(hdr => {
    hdr.addEventListener('click', () => hdr.closest('.cs-card').classList.toggle('collapsed'));
  });

  cmpEl.querySelectorAll('.cs-portfolio-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const targetItem = REGISTRY.find(r => r.dbEntity?.id === btn.dataset.id);
      if (targetItem) selectItem(targetItem);
    });
  });

  wireInvestorPills(cmpEl);

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ── Render profile ────────────────────────────────────────────────────────────
function renderProfile(item) {
  if (item.kind === 'investor') { renderInvestorProfile(item); return; }
  if (item.dbEntity?.type === 'edf_project') { renderEdfProjectProfile(item); return; }

  const profile = document.getElementById('cs-profile');
  profile.classList.remove('visible');
  void profile.offsetWidth;
  profile.classList.add('visible');

  const e   = item.dbEntity;
  const org = item.edfOrg;
  const cb  = e?.sources?.crunchbase;
  const wd  = e?.sources?.wikidata;
  const inf = e?.sources?.infonodes;

  document.getElementById('cs-name').textContent = item.name;

  let badges = '';
  if (e?.sector) badges += sectorBadge(e.sector);
  if (e?.type)   badges += typeBadge(e.type);
  badges += categoryBadge(e, 'fund');
  badges += defenceTechBadge(e);
  if (item.kind !== 'db-only' && org?.pic)
    badges += `<span class="cs-hdr-id" title="${labText('EU Participant ID (PIC)')}">PIC ${esc(org.pic)}</span>`;
  if (e?.id)
    badges += `<span class="cs-hdr-id" title="${labText('Database ID')}">${esc(e.id)}</span>`;
  if (item.kind === 'merged' && org?.match_method)
    badges += `<span class="cs-hdr-id cs-hdr-id--match" title="${labText('Match method')}">${esc(org.match_method)} / ${esc(org.match_confidence)}</span>`;
  document.getElementById('cs-badges').innerHTML = badges;
  document.getElementById('cs-src-flags').innerHTML = sourceFlagsHtml(item);

  const hasEdf = item.kind === 'merged' || item.kind === 'edf-only';
  const euEl = document.getElementById('cs-eu-status');
  if (hasEdf) {
    euEl.innerHTML = `<img src="https://upload.wikimedia.org/wikipedia/commons/b/b7/Flag_of_Europe.svg" aria-hidden="true" class="eu-flag"><span class="eu-status-funded">${lab('Funded by European Commission')}</span>`;
  } else {
    euEl.innerHTML = `<img src="https://upload.wikimedia.org/wikipedia/commons/b/b7/Flag_of_Europe.svg" aria-hidden="true" class="eu-flag eu-flag--inactive"><span class="eu-status-unfunded">${lab('Not funded by European Commission')}</span>`;
  }
  const dtechEl = document.getElementById('cs-dtech');
  dtechEl.innerHTML = defenceTechRowHtml(e);
  dtechEl.hidden = !dtechEl.innerHTML;

  const desc = cb?.description || wd?.description || '';
  const descEl = document.getElementById('cs-desc');
  descEl.textContent = desc;
  descEl.style.display = desc ? '' : 'none';

  let links = '';
  if (cb?.profile_url)
    links += `<a class="cs-ext-link cs-cb" href="${esc(cb.profile_url)}" target="_blank">Crunchbase ↗</a>`;
  if (cb?.website)
    links += `<a class="cs-ext-link" href="${esc(cb.website)}" target="_blank">${esc(cb.website.replace(/^https?:\/\/(www\.)?/,'').replace(/\/.*$/,''))} ↗</a>`;
  if (wd?.wikipedia_url)
    links += `<a class="cs-ext-link cs-wd" href="${esc(wd.wikipedia_url)}" target="_blank">Wikipedia ↗</a>`;
  if (e?.wikidata_id)
    links += `<a class="cs-ext-link cs-wd" href="https://www.wikidata.org/wiki/${esc(e.wikidata_id)}" target="_blank">${esc(e.wikidata_id)} ↗</a>`;
  if (org?.web_link) {
    const url = org.web_link.startsWith('http') ? org.web_link : `https://${org.web_link}`;
    links += `<a class="cs-ext-link" href="${esc(url)}" target="_blank">${esc(org.web_link.replace(/^https?:\/\/(www\.)?/,'').replace(/\/.*$/,''))} ↗</a>`;
  }
  document.getElementById('cs-links').innerHTML = links;

  const stats = [...secStats(e?.id)];
  if (cb?.total_funding_usd)   stats.push({ v: fmtFunding(cb.total_funding_usd), l: 'Total Funding', cls: '' });
  if (wd?.employees)           stats.push({ v: Number(wd.employees).toLocaleString(),  l: 'Employees', cls: '' });
  if (foundedYear(e, wd))      stats.push({ v: foundedYear(e, wd),                     l: 'Founded', cls: '' });
  if (org) {
    const eu = fmtEur(org.total_eu_contribution);
    if (eu) stats.push({ v: eu, l: 'EU Contribution', cls: 'edf-stat' });
    if (org.project_count > 0)     stats.push({ v: org.project_count,     l: 'EDF Projects',     cls: 'edf-stat', anchor: 'card-edf' });
    if (org.call_count > 0)        stats.push({ v: org.call_count,         l: 'EDF Calls',         cls: 'edf-stat' });
    if (org.coordinator_count > 0) stats.push({ v: org.coordinator_count,  l: 'Coordinated',       cls: 'edf-stat' });
  }
  document.getElementById('cs-stats').innerHTML = stats.map(s =>
    `<div class="cs-stat${s.cls ? ' '+s.cls : ''}${s.anchor ? ' cs-stat--link' : ''}" ${s.anchor ? `data-anchor="${s.anchor}"` : ''}>
      <div class="cs-stat-val">${s.v ?? '—'}</div>
      <div class="cs-stat-lbl">${lab(s.l)}</div>
    </div>`
  ).join('');
  document.getElementById('cs-stats').querySelectorAll('.cs-stat--link').forEach(el => {
    el.addEventListener('click', () => {
      document.getElementById(el.dataset.anchor)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });

  renderCards(item);
}

// ── Investor profile ──────────────────────────────────────────────────────────
function renderInvestorProfile(item) {
  const profile = document.getElementById('cs-profile');
  profile.classList.remove('visible');
  void profile.offsetWidth;
  profile.classList.add('visible');

  const e = item.dbEntity;
  const wd = e?.sources?.wikidata;

  document.getElementById('cs-name').textContent  = item.name;
  document.getElementById('cs-desc').textContent  = wd?.description || '';
  document.getElementById('cs-desc').style.display = wd?.description ? '' : 'none';
  document.getElementById('cs-eu-status').innerHTML = '';
  document.getElementById('cs-dtech').innerHTML = '';
  document.getElementById('cs-dtech').hidden = true;

  let badges = typeBadge(investorType(e, 'fund')) + categoryBadge(e, 'fund');
  if (e?.id) badges += `<span class="cs-hdr-id">${esc(e.id)}</span>`;
  document.getElementById('cs-badges').innerHTML  = badges;
  document.getElementById('cs-src-flags').innerHTML = '';

  let links = '';
  if (wd?.wikipedia_url) links += `<a class="cs-ext-link cs-wd" href="${esc(wd.wikipedia_url)}" target="_blank">Wikipedia ↗</a>`;
  if (e?.wikidata_id)    links += `<a class="cs-ext-link cs-wd" href="https://www.wikidata.org/wiki/${esc(e.wikidata_id)}" target="_blank">${esc(e.wikidata_id)} ↗</a>`;
  if (wd?.official_website) links += `<a class="cs-ext-link" href="${esc(wd.official_website)}" target="_blank">${esc(wd.official_website.replace(/^https?:\/\/(www\.)?/,'').replace(/\/.*$/,''))} ↗</a>`;
  document.getElementById('cs-links').innerHTML = links;

  const portfolio = (REL_MAP[e?.id] || []).filter(r => r.role === 'investor');
  const leads     = portfolio.filter(r => r.rel.details?.lead);
  // Con quote SEC: due numeri separati, mai sommati. Senza: la scheda resta com'era.
  const sec = secStats(e?.id);
  const stats = sec.length ? [...sec] : [{ v: portfolio.length, l: 'Portfolio', cls: '' }];
  if (!sec.length || portfolio.length) stats.push({ v: leads.length, l: 'Lead rounds', cls: '' });
  if (foundedYear(e, wd)) stats.push({ v: foundedYear(e, wd), l: 'Founded', cls: '' });
  if (wd?.employees)  stats.push({ v: Number(wd.employees).toLocaleString(), l: 'Employees', cls: '' });
  if (item.country)   stats.push({ v: item.country, l: 'Country', cls: '' });
  document.getElementById('cs-stats').innerHTML = stats.map(s =>
    `<div class="cs-stat${s.cls ? ' '+s.cls : ''}">
      <div class="cs-stat-val">${esc(String(s.v))}</div>
      <div class="cs-stat-lbl">${lab(s.l)}</div>
    </div>`
  ).join('');

  const cards = [];

  const ivRels = (REL_MAP[e?.id] || []);
  const ivGraph = ivRels.filter(r => GRAPH_ROLES.has(r.role));
  if (ivGraph.length || secLinks(e?.id).length) cards.push(makeGraphCard(e.id, ivGraph.length));
  cards.push(...shareholderCards(ivRels), ...holdingCards(ivRels));

  if (portfolio.length) {
    let h = `<ul class="cs-elist">`;
    const sorted = [...portfolio].sort((a, b) => {
      const aLead = a.rel.details?.lead ? 1 : 0;
      const bLead = b.rel.details?.lead ? 1 : 0;
      if (bLead !== aLead) return bLead - aLead;
      return (a.other?.name || '').localeCompare(b.other?.name || '');
    });
    for (const { rel, other } of sorted) {
      if (!other) continue;
      const cb      = other.sources?.crunchbase;
      const isLead  = rel.details?.lead;
      const funding = cb?.total_funding_usd ? fmtFunding(cb.total_funding_usd) : null;
      const stage   = cb?.last_funding_type || cb?.funding_status || null;
      const country = other.sources?.infonodes?.country || other.sources?.wikidata?.country || cb?.headquarters?.split(',').pop()?.trim() || '';
      const inds    = (cb?.industries || []).slice(0,3).join(' · ');
      h += `<li class="cs-portfolio-item${isLead ? ' cs-portfolio-lead' : ''}">
        <div class="cs-elist-item-main">
          <button class="cs-portfolio-btn" data-id="${esc(other.id)}">${esc(other.name)}</button>
          <div class="cs-elist-meta">
            ${esc(other.id)}
            ${isLead ? `<span class="cs-lead-badge">lead</span>` : ''}
            ${stage  ? `· ${esc(stage)}` : ''}
            ${funding ? `· <strong>${esc(funding)}</strong>` : ''}
          </div>
          ${inds ? `<div class="cs-portfolio-inds">${esc(inds)}</div>` : ''}
        </div>
        ${country ? `<span class="cs-elist-country">${esc(country)}</span>` : ''}
      </li>`;
    }
    h += `</ul>`;
    cards.push(makeCard('portfolio', 'Crunchbase — Portfolio', h, portfolio.length));
  }

  if (wd) cards.push(makeCard('wd', 'Wikidata', wdCardBody(wd)));

  const hist = e?.history;
  if (hist?.length) cards.push(makeCard('hist', 'Change History', histCardBody(hist), hist.length));
  const val = e?.validation;
  if (val?.length)  cards.push(makeCard('val', 'Validation', valCardBody(val), val.length));

  const container = document.getElementById('cs-cards');
  container.innerHTML = cards.join('');

  wireCardToggles(container, e?.id);

  container.querySelectorAll('.cs-portfolio-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const targetItem = REGISTRY.find(r => r.dbEntity?.id === btn.dataset.id);
      if (targetItem) selectItem(targetItem);
    });
  });

  wireGraph(container, e?.id);
}

// ── Single-column cards ───────────────────────────────────────────────────────

function makeCard(cls, title, bodyHtml, count, id) {
  const countHtml = count != null ? `<span class="cs-card-count">${count}</span>` : '';
  const idAttr = id ? ` id="${id}"` : '';
  return `<div class="cs-card cs-card-${cls}"${idAttr}>
    <div class="cs-card-hdr">
      <div class="cs-card-title"><span>${lab(title)}</span>${countHtml}</div>
      <span class="cs-card-toggle">▾</span>
    </div>
    <div class="cs-card-body">${bodyHtml}</div>
  </div>`;
}

function makeGraphCard(entityId, relCount) {
  const legend = [
    { color: '#00ff41', label: 'Entity' },
    { color: '#64a0ff', label: 'EDF project' },
    { color: '#ffaa55', label: 'Investor' },
    { color: '#aaffdd', label: 'Company' },
  ].map(d => `<span class="graph-legend-item"><span class="graph-legend-dot" style="background:${d.color}"></span>${lab(d.label)}</span>`).join('');

  const links = secLinks(entityId);
  const hasPerson = links.some(l => l.other.id.startsWith('PER-'));
  const secLegend = !links.length ? '' :
    `<span class="graph-legend-item"><span class="graph-legend-dot graph-legend-dot--sec"></span>${tx('org.legend_sec')}</span>`
    + (hasPerson ? `<span class="graph-legend-item"><span class="graph-legend-dot graph-legend-dot--person"></span>${tx('org.legend_person')}</span>` : '');
  const more = links.length > SEC_TOP
    ? `<button type="button" class="graph-more-btn" aria-expanded="false">${secMoreLabel(links.length, false)}</button>` : '';
  const count = links.length ? secGraphCount(entityId, false) : txN('org.n_connections', relCount);
  const note = lab('Click a node to navigate · scroll to zoom · drag to pan');

  return `<div class="cs-card cs-card-graph" id="card-graph">
    <div class="cs-card-hdr">
      <div class="cs-card-title"><span>${lab('Network')}</span><span class="cs-card-count">${count}</span></div>
      <span class="cs-card-toggle">▾</span>
    </div>
    <div class="cs-card-body">
      <div class="ego-graph-canvas" data-entity="${esc(entityId)}"></div>
      ${more}<div class="graph-legend">${legend}${secLegend}</div>
      <div class="graph-note">${links.length ? tx('org.graph_note') : note}</div>
    </div>
  </div>`;
}

// Anno di fondazione in testata: prima il nostro (sources.infonodes.founded, con la fonte nella cronologia), poi
// Wikidata. «unclear» = guardato, senza un anno affidabile: nessun anno, neanche quello di Wikidata (2026-12-25).
function foundedYear(e, wd) {
  const own = e?.sources?.infonodes?.founded;
  if (own) return own === 'unclear' ? null : String(own).slice(0,4);
  return wd?.inception ? String(wd.inception).slice(0,4) : null;
}

function infCardBody(inf, e) {
  let h = '';
  if (e?.id)          h += row('DB ID', `<code>${esc(e.id)}</code>`);
  if (e?.type)        h += row('Type', esc(e.type));
  h += row('Sector',      e?.sector      ? esc(e.sector)      : NA());
  h += row('Wikidata ID', e?.wikidata_id ? `<code>${esc(e.wikidata_id)}</code>` : NA());
  h += row('Roles', e?.roles?.length
    ? `<span class="cs-tag-list">${e.roles.map(r => `<span class="cs-tag">${esc(r)}</span>`).join('')}</span>`
    : NA());
  h += row('Tags', e?.tags?.length
    ? `<span class="cs-tag-list">${e.tags.map(t => `<span class="cs-tag">${esc(t)}</span>`).join('')}</span>`
    : NA());
  h += row('Country',   inf.country   ? esc(inf.country)   : NA());
  if (inf.founded) h += row('Founded', inf.founded === 'unclear' ? tx('org.founded_unclear') : esc(inf.founded));
  h += row('Focus',     inf.main_focus ? esc(inf.main_focus) : NA());
  h += row('Tax ID',    inf.tax_id    ? `<code>${esc(inf.tax_id)}</code>` : NA());
  h += row('Website',   inf.website
    ? `<a class="cs-ext-link" href="${esc(inf.website)}" target="_blank">${esc(inf.website.replace(/^https?:\/\/(www\.)?/,'').replace(/\/.*$/,''))} ↗</a>`
    : NA());
  h += row('Wikipedia', inf.wikipedia_url
    ? `<a class="cs-ext-link cs-wd" href="${esc(inf.wikipedia_url)}" target="_blank">Wikipedia ↗</a>`
    : NA());
  if (inf.extracted_at) h += `<div class="cs-src-ts">${tx('org.extracted', { d: inf.extracted_at })}</div>`;
  return h || '<div class="cs-na">No Infonodes data.</div>';
}

function isCardBody(arr) {
  let h = `<table class="is-table"><thead><tr>
    <th>ETF</th><th>Ticker</th><th>${lab('Weight')}</th><th>${lab('Sector')}</th><th>${lab('Location')}</th><th>${lab('Exchange')}</th><th>${lab('Currency')}</th><th>GICS</th><th>${lab('Source file')}</th>
  </tr></thead><tbody>`;
  for (const s of arr) {
    h += `<tr>
      <td>${esc(s.etf_name || '—')}</td>
      <td>${esc(s.stock_ticker || '—')}</td>
      <td class="is-weight">${s.weight_pct != null ? s.weight_pct + '%' : '—'}</td>
      <td>${esc(s.stock_sector || '—')}</td>
      <td>${esc(s.location || '—')}</td>
      <td>${esc(s.exchange || '—')}</td>
      <td>${esc(s.currency || '—')}</td>
      <td>${esc(s.gics_code || '—')}</td>
      <td><code>${esc(s.source_file || '—')}</code></td>
    </tr>`;
  }
  h += `</tbody></table>`;
  if (arr[0]?.extracted_at) h += `<div class="cs-src-ts">${tx('org.extracted', { d: arr[0].extracted_at })}</div>`;
  return h;
}

function wdCardBody(wd) {
  let h = '';
  if (wd.label)          h += row('Label', esc(wd.label));
  if (wd.description)    h += `<div class="cs-src-desc">${esc(wd.description)}</div>`;
  h += row('Also known as', wd.aliases?.length
    ? `<span class="cs-tag-list">${wd.aliases.map(a => `<span class="cs-tag">${esc(a)}</span>`).join('')}</span>`
    : NA());
  h += row('Instance of', wd.instance_of?.length
    ? (Array.isArray(wd.instance_of) ? wd.instance_of : [wd.instance_of]).map(v => esc(v)).join(', ')
    : NA());
  h += row('Country',   wd.country    ? esc(wd.country)  : NA());
  h += row('Founded',   wd.inception  ? esc(String(wd.inception).slice(0,4)) : NA());
  h += row('HQ',        wd.headquarters ? esc(wd.headquarters) : NA());
  h += row('Employees', wd.employees  ? Number(wd.employees).toLocaleString() : NA());
  h += row('ISIN',      wd.isin       ? `<code>${esc(wd.isin)}</code>` : NA());
  h += row('Website',   wd.official_website
    ? `<a class="cs-ext-link" href="${esc(wd.official_website)}" target="_blank">${esc(wd.official_website.replace(/^https?:\/\/(www\.)?/,'').replace(/\/.*$/,''))} ↗</a>`
    : NA());
  h += row('Wikipedia', wd.wikipedia_url
    ? `<a class="cs-ext-link cs-wd" href="${esc(wd.wikipedia_url)}" target="_blank">Wikipedia ↗</a>`
    : NA());
  if (wd.retrieved_at) h += `<div class="cs-src-ts">${tx('org.retrieved', { d: wd.retrieved_at })}</div>`;
  return h || '<div class="cs-na">No Wikidata properties.</div>';
}

function cbCardBody(cb) {
  let h = '';

  h += `<div class="cb-group">${lab('Identity & Status')}</div>`;
  if (cb.description_full || cb.description)
    h += `<div class="cs-src-desc">${esc(cb.description_full || cb.description)}</div>`;
  h += row('Status',       cb.operating_status ? esc(cb.operating_status) : NA());
  h += row('Stage',        cb.stage            ? esc(cb.stage)            : NA());
  h += row('Company type', cb.company_type     ? esc(cb.company_type)     : NA());
  h += row('Founded',      cb.founded_date     ? esc(String(cb.founded_date).slice(0,10)) : NA());
  h += row('HQ',           cb.headquarters     ? esc(cb.headquarters)     : NA());
  h += row('Regions',      cb.headquarters_regions ? esc(cb.headquarters_regions) : NA());
  h += row('Revenue',      cb.revenue_range    ? esc(cb.revenue_range)    : NA());
  h += row('CB Rank',      cb.cb_rank          ? `#${cb.cb_rank}`         : NA());
  h += row('Domain',       cb.domain           ? `<code>${esc(cb.domain)}</code>` : NA());
  h += row('Website',      cb.website
    ? `<a class="cs-ext-link" href="${esc(cb.website)}" target="_blank">${esc(cb.website.replace(/^https?:\/\/(www\.)?/,'').replace(/\/.*$/,''))} ↗</a>`
    : NA());
  h += row('Profile',      cb.profile_url
    ? `<a class="cs-ext-link cs-cb" href="${esc(cb.profile_url)}" target="_blank">Crunchbase ↗</a>`
    : NA());
  h += row('Source file',  cb.source_file      ? `<code>${esc(cb.source_file)}</code>` : NA());

  h += `<div class="cb-group">${lab('Industry')}</div>`;
  h += row('Primary',      cb.primary_industry     ? esc(cb.primary_industry) : NA());
  h += row('Industry URL', cb.primary_industry_url
    ? `<a class="cs-ext-link cs-cb" href="${esc(cb.primary_industry_url)}" target="_blank">${esc(cb.primary_industry_url)}</a>`
    : NA());
  h += row('Groups',     cb.industry_groups?.length
    ? `<span class="cs-tag-list">${cb.industry_groups.map(g=>`<span class="cs-tag">${esc(g)}</span>`).join('')}</span>`
    : NA());
  h += row('Industries', cb.industries?.length
    ? `<span class="cs-tag-list">${cb.industries.map(i=>`<span class="cs-tag">${esc(i)}</span>`).join('')}</span>`
    : NA());

  h += `<div class="cb-group">${lab('Funding')}</div>`;
  h += row('Status',         cb.funding_status          ? esc(cb.funding_status) : NA());
  h += row('Total funding',  cb.total_funding_usd       ? fmtFunding(cb.total_funding_usd) : NA());
  h += row('Equity funding', cb.total_equity_funding_usd ? fmtFunding(cb.total_equity_funding_usd) : NA());
  h += row('Native amount',  fmtNative(cb.total_funding_native));
  h += row('Rounds',         cb.num_funding_rounds != null ? String(cb.num_funding_rounds) : NA());
  h += row('Last round',     cb.last_funding_date       ? esc(String(cb.last_funding_date).slice(0,10)) : NA());
  h += row('Last type',      cb.last_funding_type       ? esc(cb.last_funding_type) : NA());
  h += row('Last amount',    cb.last_funding_amount_usd ? fmtFunding(cb.last_funding_amount_usd) : NA());
  h += row('Investors',      cb.num_investors != null   ? String(cb.num_investors) : NA());
  h += row('Top investors',  cb.top_investors?.length
    ? `<span class="cs-tag-list">${cb.top_investors.map(i=>`<button class="cs-tag cs-tag-investor" data-investor-name="${esc(i)}">${esc(i)}</button>`).join('')}</span>`
    : NA());
  h += row('Inv. stage',     cb.investment_stage        ? esc(cb.investment_stage) : NA());
  h += row('Inv. type',      cb.investor_type           ? esc(cb.investor_type)    : NA());

  h += `<div class="cb-group">${lab('Team & IP')}</div>`;
  h += row('Founders', cb.founders?.length
    ? `<span class="cs-tag-list">${cb.founders.map(f=>`<span class="cs-tag">${esc(f)}</span>`).join('')}</span>`
    : NA());
  h += row('Board', cb.board?.length
    ? `<span class="cs-tag-list">${cb.board.map(b=>`<span class="cs-tag">${esc(b)}</span>`).join('')}</span>`
    : NA());
  h += row('Patents', cb.patents_granted != null ? String(cb.patents_granted) : NA());

  h += `<div class="cb-group">${lab('Acquisition')}</div>`;
  h += row('Acquired by', cb.acquired_by
    ? (cb.acquired_by_url
        ? `<a class="cs-ext-link cs-cb" href="${esc(cb.acquired_by_url)}" target="_blank">${esc(cb.acquired_by)}</a>`
        : esc(cb.acquired_by))
    : NA());

  if (cb.extracted_at) h += `<div class="cs-src-ts">${tx('org.extracted', { d: cb.extracted_at })}</div>`;
  return h || '<div class="cs-na">No Crunchbase data.</div>';
}

function edfCardBody(item) {
  const org = item.edfOrg;
  const edb = item.dbEntity?.sources?.edf || {};
  let h = `<div class="edf-identity-block">`;
  if (org.organization_name !== item.name) h += row('Legal name', esc(org.organization_name));
  h += row('PIC',          org.pic         ? `<code>${esc(String(org.pic))}</code>` : NA());
  const euUrl = edb.eu_url;
  h += row('EU portal',    euUrl
    ? `<a class="cs-ext-link" href="${esc(euUrl)}" target="_blank">${lab('EC org page')} ↗</a>`
    : NA());
  h += row('Country',      (org.country || org.city)
    ? esc(org.country || '') + (org.city ? ` — ${esc(org.city)}` : '')
    : NA());
  h += row('Country code', org.country_code  ? `<code>${esc(org.country_code)}</code>` : NA());
  h += row('Activity type',org.activity_type ? esc(org.activity_type) : NA());
  h += row('Org type',     org.type_code     ? esc(org.type_code)     : NA());
  const sme = edb.sme;
  h += row('SME',          sme != null ? lab(sme ? 'Yes' : 'No') : NA());
  const euFmt = fmtEur(org.total_eu_contribution);
  h += row('EU contribution', euFmt ? `<span class="edf-contrib">${euFmt}</span>` : NA());
  h += row('Calls',        org.call_count        != null ? String(org.call_count)        : NA());
  h += row('Coordinated',  org.coordinator_count != null ? String(org.coordinator_count) : NA());
  h += row('Match',        `${esc(org.match_method || '—')} / ${esc(org.match_confidence || '—')}`);
  const sf = edb.source_file;
  h += row('Source file',  sf ? `<code>${esc(sf)}</code>` : NA());
  const ext = edb.extracted_at;
  h += ext ? `<div class="cs-src-ts">${tx('org.extracted', { d: ext })}</div>` : '';
  h += `</div>`;

  const projRels = (REL_MAP[item.dbEntity?.id] || []).filter(r => r.role === 'edf_participant');
  if (projRels.length) {
    h += edfProjectListHtml(projRels);
  } else {
    h += `<div class="cs-na">${lab('No funded projects in this dataset.')}</div>`;
  }
  return h;
}

function edfProjectListHtml(projRels) {
  let h = `<ul class="edf-projects">`;
  projRels.forEach(({ rel, other: proj }, i) => {
    if (!proj) return;
    const ps = proj.sources?.edf_project || {};
    const eu = fmtEur(rel.eu_contribution);
    const role = rel.role || '';
    const memberRels = (REL_MAP[proj.id] || []).filter(r => r.role === 'edf_member');
    h += `<li class="edf-proj-item">
      <div class="edf-proj-title">
        ${ps.acronym ? `<strong>${esc(ps.acronym)}</strong> — ` : ''}${esc(proj.name)}
      </div>
      <div class="edf-proj-meta">
        <span>${esc(ps.call_id || '')}</span>
        ${role ? `<span class="edf-proj-role ${role}">${esc(role)}</span>` : ''}
        ${eu ? `<span>${lab('share')}: <span class="edf-contrib">${eu}</span></span>` : ''}
        ${ps.start_date ? `<span>${esc(ps.start_date)}${ps.end_date ? ' → '+esc(ps.end_date) : ''}</span>` : ''}
        ${ps.url ? `<a href="${esc(ps.url)}" target="_blank" class="edf-proj-link">${lab('EU portal')} ↗</a>` : ''}
      </div>
      ${memberRels.length ? `<button class="edf-load-btn" data-edf-proj-id="${esc(proj.id)}" data-part-idx="${i}">${txN('org.show_copart', memberRels.length)}</button>` : ''}
      <ul class="edf-participants" id="edf-parts-${i}"></ul>
    </li>`;
  });
  return h + `</ul>`;
}

// History values can be objects or lists (e.g. a whole sources.edf block in `old`).
// histBrief() turns any value into a short plain-text summary; the caller escapes it.
// In summaries "→" is kept for old → new; relationships read "source to target".
const HIST_MAX_STR = 120, HIST_MAX_ITEMS = 5, HIST_MAX_KEYS = 8, HIST_MAX_LISTDIFF = 20;
// Keys shown first when a single object is summarised (amounts, counts, profile link).
const HIST_PREF_KEYS = ['total_eu_contribution', 'project_count', 'call_count', 'coordinator_count', 'profile_url'];
const histIsObj = v => v !== null && typeof v === 'object' && !Array.isArray(v);
const histPlural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;
function histCut(s) { s = String(s); return s.length > HIST_MAX_STR ? s.slice(0, HIST_MAX_STR - 1) + '…' : s; }
function histKeyRank(k, x) {
  const p = HIST_PREF_KEYS.indexOf(k);
  if (p >= 0) return p;
  if (typeof x === 'number' || typeof x === 'boolean') return 100;
  if (typeof x === 'object' || /^(https?:\/\/|www\.)/i.test(String(x)) || String(x).length > 60) return 300;
  return 200;
}
function histBrief(v, depth = 0) {
  if (v === null || v === undefined) return '—';
  if (Array.isArray(v)) {
    if (!v.length) return '(empty list)';
    if (depth > 0) return v.every(x => x === null || typeof x !== 'object') ? histCut(v.join(', ')) : `[${histPlural(v.length, 'item')}]`;
    const shown = v.slice(0, HIST_MAX_ITEMS).map(x => histBrief(x, 1));
    const more = v.length > HIST_MAX_ITEMS ? ` (+${v.length - HIST_MAX_ITEMS} more)` : '';
    const hasObj = v.some(x => x !== null && typeof x === 'object');
    return (hasObj ? `${histPlural(v.length, 'item')}: ` : '') + shown.join(hasObj ? '; ' : ', ') + more;
  }
  if (histIsObj(v)) {
    // Relationship-like objects read best as "source to target (type)".
    if (v.source && v.target) return histCut(`${v.source} to ${v.target}${v.type ? ` (${v.type})` : ''}`);
    if (depth > 0) return `{${histPlural(Object.keys(v).length, 'field')}}`;
    // Preferred keys first, then numbers and booleans, then short texts; URLs, long texts and nested values last.
    const keys = Object.keys(v).filter(k => v[k] !== null && v[k] !== '' && !(Array.isArray(v[k]) && !v[k].length))
      .sort((a, b) => histKeyRank(a, v[a]) - histKeyRank(b, v[b]));
    if (!keys.length) return '(empty)';
    const shown = keys.slice(0, HIST_MAX_KEYS).map(k => `${k}: ${histBrief(v[k], 1)}`);
    const more = keys.length > HIST_MAX_KEYS ? ` (+${keys.length - HIST_MAX_KEYS} more fields)` : '';
    return shown.join('; ') + more;
  }
  return histCut(v);
}
function histListPart(items, cls, label) {
  if (!items.length) return '';
  const shown = items.slice(0, HIST_MAX_LISTDIFF).map(x => histBrief(x, 1)).join(items.some(x => x !== null && typeof x === 'object') ? '; ' : ', ');
  const more = items.length > HIST_MAX_LISTDIFF ? ` (+${items.length - HIST_MAX_LISTDIFF} more)` : '';
  return `<div>${label}: <span class="${cls}">${esc(shown + more)}</span></div>`;
}
function histDiffHtml(oldV, newV) {
  const isComplex = v => v !== null && typeof v === 'object';
  if (!isComplex(oldV) && !isComplex(newV)) {
    // Plain values: unchanged rendering.
    return `${oldV != null ? `<span class="hist-old">${esc(String(oldV))}</span> → ` : ''}${newV != null ? `<span class="hist-new">${esc(String(newV))}</span>` : ''}`;
  }
  if (Array.isArray(oldV) && Array.isArray(newV)) {
    // Two lists: items removed and items added.
    const key = x => JSON.stringify(x);
    const oldK = new Set(oldV.map(key)), newK = new Set(newV.map(key));
    const removed = oldV.filter(x => !newK.has(key(x))), added = newV.filter(x => !oldK.has(key(x)));
    if (!removed.length && !added.length) return 'same items, new order';
    return histListPart(removed, 'hist-old', 'removed') + histListPart(added, 'hist-new', 'added');
  }
  if (histIsObj(oldV) && histIsObj(newV)) {
    // Two objects: only the keys whose value changed, one line each.
    const keys = [...new Set([...Object.keys(oldV), ...Object.keys(newV)])]
      .filter(k => JSON.stringify(oldV[k]) !== JSON.stringify(newV[k]));
    if (!keys.length) return 'no field changes';
    const lines = keys.slice(0, HIST_MAX_KEYS * 2).map(k =>
      `<div>${esc(k)}: <span class="hist-old">${esc(histBrief(oldV[k], 1))}</span> → <span class="hist-new">${esc(histBrief(newV[k], 1))}</span></div>`);
    if (keys.length > HIST_MAX_KEYS * 2) lines.push(`<div>(+${keys.length - HIST_MAX_KEYS * 2} more changed fields)</div>`);
    return lines.join('');
  }
  return `${oldV != null ? `<span class="hist-old">${esc(histBrief(oldV))}</span> → ` : ''}${newV != null ? `<span class="hist-new">${esc(histBrief(newV))}</span>` : ''}`;
}

function histCardBody(hist) {
  const entries = [...hist].reverse();
  let h = `<ol class="hist-list">`;
  for (const e of entries) {
    h += `<li class="hist-item">
      <div class="hist-meta">
        <span class="hist-date">${esc(e.date)}</span>
        ${e.field && e.field !== '*' ? `<span class="hist-field">${esc(e.field)}</span>` : ''}
        <span class="hist-source">${esc(e.source || '')}</span>
        ${e.author ? `<span class="hist-source">${esc(e.author)}</span>` : ''}
      </div>
      <div class="hist-desc">${esc(e.description || '')}</div>
      ${(e.old != null || e.new != null) ? `<div class="hist-diff">${histDiffHtml(e.old, e.new)}</div>` : ''}
    </li>`;
  }
  return h + `</ol>`;
}

function valCardBody(val) {
  let h = '';
  const sorted = [...val].sort((a, b) => (b.datestamp || '').localeCompare(a.datestamp || ''));
  for (const v of sorted) {
    const cls = (v.status || '').replace(/[^a-z0-9_]/gi, '_');
    h += `<div class="val-item">
      <span class="val-status ${cls}">${esc(v.status || '—')}</span>
      <div class="val-desc">${esc(v.description || '')}</div>
      ${v.author || v.datestamp ? `<div class="hist-meta">${v.author ? `<span class="hist-source">${esc(v.author)}</span>` : ''}${v.datestamp ? `<span class="hist-date">${esc(v.datestamp)}</span>` : ''}</div>` : ''}
    </div>`;
  }
  return h || `<div class="cs-na">${lab('No validation entries.')}</div>`;
}

function findInvestorByName(name) {
  const q = name.trim().toLowerCase();
  return REGISTRY.find(r => r.kind === 'investor' && r.name.toLowerCase() === q)
      || REGISTRY.find(r => r.kind === 'investor' && r.name.toLowerCase().includes(q));
}

function wireInvestorPills(container) {
  container.querySelectorAll('.cs-tag-investor').forEach(btn => {
    const item = findInvestorByName(btn.dataset.investorName);
    if (item) {
      btn.classList.add('cs-tag-investor--linked');
      btn.addEventListener('click', () => selectItem(item));
    }
  });
}

// ── Quote >=5% dai documenti SEC (relazioni `ownership`) ─────────────────────
const GRAPH_ROLES = new Set(['investor', 'target', 'edf_participant', 'edf_member']);

function fmtPct(v) {
  return v == null ? null : Number(v).toLocaleString('en', { maximumFractionDigits: 2 }) + '%';
}

// righe della stessa riga del documento (`riga_documento`, SCHEMA.md): stessa quantita per classe, voti totali su tutte le classi.
// Chiave del gruppo senza `release` (l'import la aggiorna solo sulle quote cambiate, S5): le quote correnti per `riga_documento`;
// una quota con current: false solo con quelle uscite nella stessa release (voce di history current -> false).
// Stessa regola di own_group_key() in scripts/validate.py.
function ownGroupKey(r) {
  if (r.current !== false) return `current|${r.riga_documento}`;
  const h = [...(r.history || [])].reverse().find(x => x && x.field === 'current' && x.new === false);
  return `left in ${(h && h.release) || r.release}|${r.riga_documento}`;
}
let OWN_GROUPS = null;
function ownGroup(rel) {
  if (!rel.riga_documento) return [];
  if (!OWN_GROUPS) {
    OWN_GROUPS = {};
    for (const r of (DB.relationships || [])) {
      if (r.type === 'ownership' && r.riga_documento) (OWN_GROUPS[ownGroupKey(r)] ||= []).push(r);
    }
  }
  return OWN_GROUPS[ownGroupKey(rel)] || [];
}

function ownershipBody(list, side) {
  const sorted = [...list].sort((a, b) =>
    ((b.rel.pct ?? b.rel.pct_voti ?? -1) - (a.rel.pct ?? a.rel.pct_voti ?? -1)) ||
    (a.other?.name || '').localeCompare(b.other?.name || ''));
  const ORIGIN = { deposito: 'filing date', testo: 'date in the text', proxy: 'proxy date' };
  let h = `<ul class="cs-elist">`;
  for (const { rel, other } of sorted) {
    if (!other) continue;
    const parts = [];
    if (rel.classe) parts.push(esc(rel.classe));
    if (rel.pct != null)      parts.push(`<strong>${esc(fmtPct(rel.pct))}</strong> ${lab('of this class')}`);   // «Percent of class», Item 403 di Regulation S-K
    const group = ownGroup(rel);
    const multiClass = new Set(group.map(r => r.classe)).size > 1;
    if (rel.pct_voti != null) parts.push(`<strong>${esc(fmtPct(rel.pct_voti))}</strong> ${lab('of votes')}${multiClass ? ` (${lab('all classes')})` : ''}`);
    const joint = group.filter(r => r.classe === rel.classe && r.source !== rel.source).map(r => ENTITY_MAP[r.source]?.name || r.source);
    if (joint.length) parts.push(tx('org.joint', { names: joint.join(', ') }));
    if (rel.as_of) parts.push(`${lab('as of')} <span class="cs-own-date">${esc(rel.as_of)}</span>${rel.as_of_origine ? ` (${lab(ORIGIN[rel.as_of_origine] || rel.as_of_origine)})` : ''}`);
    const name = other.id.startsWith('PER-')
      ? `<span class="cs-portfolio-name">${esc(other.name)}</span>`
      : `<button class="cs-portfolio-btn" data-id="${esc(other.id)}">${esc(other.name)}</button>`;
    h += `<li class="cs-portfolio-item"><div class="cs-elist-item-main">${name}
      <div class="cs-elist-meta">${parts.join(' · ')}</div>
      <div class="cs-portfolio-inds">${lab('SEC release')} ${esc(rel.release || '')} · ${esc(rel.source_ref || '')}</div>
    </div></li>`;
  }
  return h + `</ul>`;
}

// Nella scheda le due carte stanno subito sotto il network (issue #285 e #307).
// Le righe sono una per classe di azioni: se i soggetti sono meno, l'intestazione dice entrambi i numeri.
function secCardCount(list) {
  const subjects = new Set(list.map(r => r.other?.id)).size;
  return subjects === list.length ? list.length : tx('org.card_count', { s: subjects, r: list.length });
}

function shareholderCards(rels) {
  const sh = rels.filter(r => r.role === 'shareholder');
  return sh.length ? [makeCard('own', 'Shareholders ≥5% (SEC)', ownershipBody(sh, 'shareholder'), secCardCount(sh))] : [];
}

function holdingCards(rels) {
  const hd = rels.filter(r => r.role === 'holding');
  return hd.length ? [makeCard('own', 'Holdings ≥5% (SEC)', ownershipBody(hd, 'holding'), secCardCount(hd))] : [];
}

// ── Quote SEC nel grafo della scheda (issue #307) ────────────────────────────
// Solo qui: rete, mappa e Portfolio non le usano. Le schede senza quote SEC passano ancora da
// Graph.initEgoGraph e restano come prima.
const SEC_TOP = 20;

// Testo tradotto che si aggiorna al cambio di lingua anche quando contiene numeri.
function tx(key, vars = {}) {
  return `<span data-tx="${esc(key)}" data-tx-vars="${esc(JSON.stringify(vars))}">${esc(window.t(key, vars))}</span>`;
}
// Con un numero: la chiave «<key>_one» quando il numero è 1.
function txN(key, n) {
  return tx(n === 1 ? key + '_one' : key, { n });
}
document.addEventListener('mitl-lang-change', () => {
  document.querySelectorAll('[data-tx]').forEach(el => {
    el.textContent = window.t(el.dataset.tx, JSON.parse(el.dataset.txVars));
  });
});

// Un legame per soggetto e direzione, anche con più classi di azioni, dal più alto al più basso.
// Ordine: ogni riga vale `pct` (percentuale della classe) o, se manca, `pct_voti`, come in ownershipBody();
// un soggetto con più classi vale la sua riga più alta. Le percentuali di classi diverse non si sommano:
// hanno basi diverse. A parità decide il nome.
// Le quote con current: false sono valori passati (reference/SCHEMA.md): restano nell'elenco, non nel grafo né nei numeri.
function secLinks(entityId) {
  const by = new Map();
  for (const { rel, role, other } of (REL_MAP[entityId] || [])) {
    if ((role !== 'holding' && role !== 'shareholder') || !other || rel.current === false) continue;
    const key = `${role}|${other.id}`;
    const top = rel.pct ?? rel.pct_voti ?? -1;
    const seen = by.get(key);
    if (!seen) by.set(key, { role, other, top });
    else if (top > seen.top) seen.top = top;
  }
  return [...by.values()].sort((a, b) => (b.top - a.top) || a.other.name.localeCompare(b.other.name));
}

// Numeri in alto: investimenti (Crunchbase) e quote (SEC) separati, mai sommati.
// Vuoto se il soggetto non ha quote SEC: in quel caso la scheda non cambia.
function secStats(entityId) {
  const links = secLinks(entityId);
  if (!links.length) return [];
  const rels = REL_MAP[entityId];
  return [
    ['org.st_investments', rels.filter(r => r.role === 'investor').length],
    ['org.st_investors',   rels.filter(r => r.role === 'target').length],
    ['org.st_holdings',    links.filter(l => l.role === 'holding').length],
    ['org.st_holders',     links.filter(l => l.role === 'shareholder').length],
  ].filter(([, v]) => v).map(([key, v]) => ({ v, l: tx(key), cls: '' }));
}

// Intestazione del grafo: i legami visibili, per fonte.
function secGraphCount(entityId, open) {
  const rels = REL_MAP[entityId] || [];
  const tot  = secLinks(entityId).length;
  const inv  = rels.filter(r => r.role === 'investor' || r.role === 'target').length;
  const edf  = rels.filter(r => r.role === 'edf_participant' || r.role === 'edf_member').length;
  const parts = [];
  if (inv) parts.push(tx('org.g_investments', { n: inv }));
  parts.push(open || tot <= SEC_TOP ? tx('org.g_sec', { n: tot }) : tx('org.g_sec_top', { n: SEC_TOP, tot }));
  if (edf) parts.push(tx('org.g_edf', { n: edf }));
  return parts.join(' · ');
}

function secMoreLabel(tot, open) {
  return open ? tx('org.graph_less', { n: SEC_TOP }) : tx('org.graph_more', { n: tot - SEC_TOP });
}

let secCy = null;
function destroySecGraph() {
  if (secCy) { secCy.destroy(); secCy = null; }
}

function goToEntity(id) {
  const target = REGISTRY.find(r => r.dbEntity?.id === id || r.id === id);
  if (target) selectItem(target);
}

function wireGraph(container, entityId) {
  destroySecGraph();
  const canvas = container.querySelector('.ego-graph-canvas');
  if (!canvas || !entityId) return;
  canvas.dataset.inited = '1';
  const links = secLinks(entityId);
  if (!links.length) {
    Graph.initEgoGraph(canvas, entityId, ENTITY_MAP, REL_MAP, goToEntity);
    return;
  }
  Graph.destroyActive();
  drawSecGraph(canvas, entityId, links.slice(0, SEC_TOP));

  const btn = container.querySelector('.graph-more-btn');
  btn?.addEventListener('click', () => {
    const open = btn.getAttribute('aria-expanded') !== 'true';
    btn.setAttribute('aria-expanded', String(open));
    btn.innerHTML = secMoreLabel(links.length, open);
    const card = btn.closest('.cs-card');
    card.querySelector('.cs-card-count').innerHTML = secGraphCount(entityId, open);
    drawSecGraph(canvas, entityId, open ? links : links.slice(0, SEC_TOP));
    if (!open) card.scrollIntoView({ block: 'nearest' });   // il grafo aperto è alto: chiudendolo si resta sulla carta
  });
}

function secElements(entityId, links) {
  const { elements } = Graph.buildElements(entityId, ENTITY_MAP, REL_MAP);
  const nodes = new Map(elements.filter(x => !x.data.source).map(n => [n.data.id, n]));
  const edges = elements.filter(x => x.data.source);
  for (const { role, other } of links) {
    const known = nodes.get(other.id);
    if (known) {
      // già nel grafo per un'altra fonte: si vedono entrambi i legami
      known.classes += ' sec-both';
      edges.forEach(x => { if (x.data.source === other.id || x.data.target === other.id) x.classes = 'twin'; });
    } else {
      const name = other.name.length > 20 ? other.name.slice(0, 19) + '…' : other.name;
      nodes.set(other.id, { data: { id: other.id, label: name, type: other.type },
        classes: other.id.startsWith('PER-') ? 'sec-node sec-person' : 'sec-node' });
    }
    const [source, target] = role === 'holding' ? [entityId, other.id] : [other.id, entityId];
    edges.push({ data: { id: `sec-${source}-${target}`, source, target, etype: 'sec' } });
  }
  return [...nodes.values(), ...edges];
}

const SEC_NODE_COLORS = { institution: '#ff99bb', fund: '#ffaa55', investor: '#ffaa55', public_fund: '#ffaa55',
  government_agency: '#ff5555', bank: '#cc3333', edf_project: '#64a0ff', company: '#aaffdd' };   // come in graph.js

function secStyle() {
  const css = getComputedStyle(document.getElementById('cs-profile'));
  const [sec, text, bg, inv, edf] = ['--sec-own', '--graph-label', '--graph-bg', '--graph-inv', '--graph-edf']
    .map(v => css.getPropertyValue(v).trim());
  return [
    { selector: 'node', style: {
      'background-color': n => SEC_NODE_COLORS[n.data('type')] || '#888888',
      'label': 'data(label)', 'color': text, 'font-size': 13, 'font-family': '"Barlow Condensed", sans-serif',
      'text-valign': 'bottom', 'text-halign': 'center', 'text-margin-y': 3, 'width': 14, 'height': 14,
      'text-background-color': bg, 'text-background-opacity': .75 } },
    { selector: 'node.center-node', style: { 'background-color': '#00ff41', 'width': 26, 'height': 26, 'font-weight': 'bold' } },
    { selector: 'node.sec-node',   style: { 'background-color': sec } },
    { selector: 'node.sec-person', style: { 'background-opacity': 0, 'border-width': 2, 'border-color': sec } },
    { selector: 'node.sec-both',   style: { 'border-width': 3, 'border-color': sec } },
    { selector: 'edge', style: { 'width': 1, 'line-color': '#888888', 'line-opacity': .5, 'curve-style': 'straight' } },
    { selector: 'edge[etype = "edf"]',        style: { 'line-color': edf } },
    { selector: 'edge[etype = "investment"]', style: { 'line-color': inv, 'line-style': 'dashed', 'line-dash-pattern': [4, 3] } },
    { selector: 'edge[etype = "sec"]', style: { 'line-color': sec, 'curve-style': 'bezier',
      'target-arrow-shape': 'triangle', 'target-arrow-color': sec, 'arrow-scale': .8 } },
    { selector: 'edge.twin', style: { 'curve-style': 'bezier', 'line-opacity': .9 } },
  ];
}

// Soggetto da solo nella colonna centrale, gli altri in colonne ai due lati, dalla quota più alta, per righe.
// Le etichette restano a 13px senza zoom, con 5 nodi come con 150: cresce l'altezza, non si stringe il testo.
// Colonne vicine sfalsate di mezza riga: le linee passano fra un nodo e l'altro.
function placeSecNodes(cy, width) {
  const others = cy.nodes().not('.center-node');
  const n = others.length;
  const fit  = Math.floor(width / 104) - 1;                     // 104px: etichetta di 20 caratteri; una colonna è del soggetto
  const side = Math.min(Math.max(1, Math.floor(fit / 2)), n <= 12 ? 1 : n <= 28 ? 2 : 3);
  const rows = Math.ceil(n / (side * 2));
  const stepX  = width / (side * 2 + 1);
  const stepY  = rows <= 7 ? 56 : 42;
  const height = Math.max(216, (rows + (side > 1 ? .5 : 0)) * stepY + 16);
  const top    = (height - (rows + (side > 1 ? .5 : 0)) * stepY) / 2;
  others.forEach((node, i) => {
    const c = i % (side * 2), left = c < side;
    const fromCenter = left ? side - c : c - side + 1;
    node.position({
      x: stepX * ((left ? c : c + 1) + .5),
      y: top + stepY * (Math.floor(i / (side * 2)) + (fromCenter % 2 === 0 ? .9 : .4)),
    });
  });
  cy.nodes('.center-node').position({ x: width / 2, y: height / 2 });
  return height;
}

function drawSecGraph(canvas, entityId, links) {
  destroySecGraph();
  if (!window.cytoscape) { canvas.innerHTML = '<div class="graph-placeholder">Cytoscape.js not loaded.</div>'; return; }
  // Zoom e trascinamento spenti: il testo è già a misura e la pagina scorre anche con il dito sul grafo.
  const cy = secCy = window.cytoscape({
    container: canvas, elements: secElements(entityId, links), style: secStyle(), layout: { name: 'preset' },
    userZoomingEnabled: false, userPanningEnabled: false, boxSelectionEnabled: false,
    autoungrabify: true, autounselectify: true,
  });
  let width = 0;
  const place = () => {
    if (!canvas.clientWidth || canvas.clientWidth === width) return;   // carta chiusa, o solo l'altezza è cambiata
    width = canvas.clientWidth;
    canvas.style.height = placeSecNodes(cy, width) + 'px';
    cy.resize();
    cy.viewport({ zoom: 1, pan: { x: 0, y: 0 } });
  };
  place();
  cy.on('resize', place);

  // Cytoscape ferma lo scorrimento con il dito (touchmove su window): qui il gesto resta alla pagina.
  // Non vedendo il movimento, Cytoscape prende lo scorrimento per un tocco: lo si scarta se il dito si è mosso.
  if (!canvas.dataset.touch) {
    canvas.dataset.touch = '1';
    canvas.addEventListener('touchstart', () => { canvas.dataset.moved = ''; }, { passive: true, capture: true });
    canvas.addEventListener('touchmove', e => {
      e.stopPropagation();
      canvas.dataset.moved = '1';
    }, { passive: true });
  }

  // Le persone (PER-) non hanno una scheda: il nodo non porta da nessuna parte.
  const clickable = n => n.id() !== entityId && !n.id().startsWith('PER-');
  cy.on('tap', 'node', evt => { if (clickable(evt.target) && !canvas.dataset.moved) goToEntity(evt.target.id()); });
  cy.on('mouseover', 'node', evt => { canvas.style.cursor = clickable(evt.target) ? 'pointer' : ''; });
  cy.on('mouseout', 'node', () => { canvas.style.cursor = ''; });
}

// I colori del grafo vengono dal CSS: al cambio di tema si rileggono.
new MutationObserver(() => { secCy?.style(secStyle()); })
  .observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

function renderCards(item) {
  const e   = item.dbEntity;
  const org = item.edfOrg;
  const cards = [];

  const entityId = e?.id;
  const rels = entityId ? (REL_MAP[entityId] || []) : [];
  const graphRels = rels.filter(r => GRAPH_ROLES.has(r.role));
  if (graphRels.length || secLinks(entityId).length) cards.push(makeGraphCard(entityId, graphRels.length));
  cards.push(...shareholderCards(rels), ...holdingCards(rels));

  // Portfolio card for dual-role IN-* entities that are also investment sources
  const portfolioRels = rels.filter(r => r.role === 'investor');
  if (portfolioRels.length) {
    const sorted = [...portfolioRels].sort((a, b) => {
      const aL = a.rel.details?.lead ? 1 : 0;
      const bL = b.rel.details?.lead ? 1 : 0;
      if (bL !== aL) return bL - aL;
      return (a.other?.name || '').localeCompare(b.other?.name || '');
    });
    let h = `<ul class="cs-elist">`;
    for (const { rel, other } of sorted) {
      if (!other) continue;
      const cbi     = other.sources?.crunchbase;
      const isLead  = rel.details?.lead;
      const funding = cbi?.total_funding_usd ? fmtFunding(cbi.total_funding_usd) : null;
      const stage   = cbi?.last_funding_type || cbi?.funding_status || null;
      const country = other.sources?.infonodes?.country || other.sources?.wikidata?.country || cbi?.headquarters?.split(',').pop()?.trim() || '';
      const inds    = (cbi?.industries || []).slice(0,3).join(' · ');
      h += `<li class="cs-portfolio-item${isLead ? ' cs-portfolio-lead' : ''}">
        <div class="cs-elist-item-main">
          <button class="cs-portfolio-btn" data-id="${esc(other.id)}">${esc(other.name)}</button>
          <div class="cs-elist-meta">
            ${esc(other.id)}
            ${isLead ? `<span class="cs-lead-badge">lead</span>` : ''}
            ${stage   ? `· ${esc(stage)}` : ''}
            ${funding ? `· <strong>${esc(funding)}</strong>` : ''}
          </div>
          ${inds ? `<div class="cs-portfolio-inds">${esc(inds)}</div>` : ''}
        </div>
        ${country ? `<span class="cs-elist-country">${esc(country)}</span>` : ''}
      </li>`;
    }
    h += `</ul>`;
    cards.push(makeCard('portfolio', 'Portfolio', h, portfolioRels.length));
  }

  const inf = e?.sources?.infonodes || {};
  if (e) cards.push(makeCard('inf', 'Infonodes', infCardBody(inf, e)));

  const isArr = e?.sources?.ishares || [];
  if (isArr.length) cards.push(makeCard('is', 'iShares', isCardBody(isArr), `${isArr.length} ETF${isArr.length !== 1 ? 's' : ''}`));

  const wd = e?.sources?.wikidata;
  if (wd) cards.push(makeCard('wd', 'Wikidata', wdCardBody(wd)));

  const cb = e?.sources?.crunchbase;
  if (cb) cards.push(makeCard('cb', 'Crunchbase', cbCardBody(cb)));

  if (org) cards.push(makeCard('edf', 'European Defence Fund', edfCardBody(item), txN('org.n_projects', org.project_count || 0), 'card-edf'));

  const hist = e?.history;
  if (hist?.length) cards.push(makeCard('hist', 'Change History', histCardBody(hist), hist.length));

  const val = e?.validation;
  if (val?.length) cards.push(makeCard('val', 'Validation', valCardBody(val), val.length));

  const container = document.getElementById('cs-cards');
  container.innerHTML = cards.join('');

  wireCardToggles(container, entityId);
  wireEdfParticipantBtns(container);
  wireInvestorPills(container);

  container.querySelectorAll('.cs-portfolio-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const targetItem = REGISTRY.find(r => r.dbEntity?.id === btn.dataset.id || r.id === btn.dataset.id);
      if (targetItem) selectItem(targetItem);
    });
  });

  wireGraph(container, entityId);
}

function wireCardToggles(container, entityId) {
  container.querySelectorAll('.cs-card-hdr').forEach(hdr => {
    hdr.addEventListener('click', () => {
      const card = hdr.closest('.cs-card');
      const wasCollapsed = card.classList.contains('collapsed');
      card.classList.toggle('collapsed');
      if (wasCollapsed && card.classList.contains('cs-card-graph')) {
        const canvas = card.querySelector('.ego-graph-canvas');
        if (canvas && !canvas.dataset.inited) wireGraph(card, entityId);
      }
    });
  });
}

function renderEdfProjects(pic) {
  const listEl = document.getElementById('edf-proj-list');
  if (!listEl || !EDF) return;

  const found = [];
  for (const [callId, call] of Object.entries(EDF.calls)) {
    for (const proj of (call.projects || [])) {
      const participation = (proj.participants || []).find(p => String(p.pic) === String(pic));
      if (participation) {
        found.push({ call, proj, participation });
      }
    }
  }

  if (!found.length) {
    listEl.innerHTML = `<div class="cs-na">No projects found for this PIC.</div>`;
    return;
  }

  let html = `<ul class="edf-projects">`;
  for (let i = 0; i < found.length; i++) {
    const { call, proj, participation } = found[i];
    const eu       = fmtEur(participation.eu_contribution);
    const role     = participation.role || '';
    const start    = (proj.start_date || '').slice(0,10);
    const end      = (proj.end_date   || '').slice(0,10);
    const totalEu  = fmtEur(proj.eu_contribution);
    const partCount = (proj.participants || []).length;
    html += `<li class="edf-proj-item">
      <div class="edf-proj-title">
        ${proj.acronym ? `<strong>${esc(proj.acronym)}</strong> — ` : ''}${esc(proj.title)}
      </div>
      ${proj.objective ? `<div class="edf-proj-desc">${esc(proj.objective)}</div>` : ''}
      <div class="edf-proj-meta">
        <span>${esc(call.identifier)}</span>
        ${role ? `<span class="edf-proj-role ${role}">${esc(role)}</span>` : ''}
        ${eu ? `<span>org share: <span class="edf-contrib">${eu}</span></span>` : ''}
        ${totalEu ? `<span>project total: ${esc(totalEu)}</span>` : ''}
        ${start ? `<span>${start}${end ? ' → '+end : ''}</span>` : ''}
        ${proj.url ? `<a href="${esc(proj.url)}" target="_blank" class="edf-proj-link">${lab('EU portal')} ↗</a>` : ''}
      </div>
      ${partCount > 0 ? `<button class="edf-load-btn" data-proj-idx="${i}">Load ${partCount} participant${partCount !== 1 ? 's' : ''}</button>` : ''}
      <ul class="edf-participants" id="edf-parts-${i}"></ul>
    </li>`;
  }
  html += `</ul>`;
  listEl.innerHTML = html;

  listEl.querySelectorAll('[data-proj-idx]').forEach(btn => {
    btn.addEventListener('click', () => {
      const idx = Number(btn.dataset.projIdx);
      const { proj } = found[idx];
      const partsEl = document.getElementById(`edf-parts-${idx}`);
      if (partsEl.classList.contains('open')) {
        partsEl.classList.remove('open');
        partsEl.innerHTML = '';
        btn.textContent = `Load ${(proj.participants||[]).length} participant${(proj.participants||[]).length !== 1 ? 's' : ''}`;
        return;
      }
      renderProjectParticipants(partsEl, proj.participants || []);
      partsEl.classList.add('open');
      btn.textContent = 'Hide participants';
    });
  });
}

function renderProjectParticipants(partsEl, participants) {
  let html = '';
  for (const p of participants) {
    const eu = fmtEur(p.eu_contribution);
    const role = p.role || '';
    html += `<li class="edf-participant-item">
      <button class="edf-participant-btn" data-pic="${esc(String(p.pic || ''))}">${esc(p.organization_name)}</button>
      ${role ? `<span class="edf-proj-role ${role.toLowerCase()}">${esc(role)}</span>` : ''}
      ${p.country ? `<span class="edf-participant-country">${esc(p.country)}</span>` : ''}
      ${eu ? `<span class="edf-part-contrib">${eu}</span>` : ''}
    </li>`;
  }
  partsEl.innerHTML = html;

  partsEl.querySelectorAll('.edf-participant-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const item = PIC_MAP[btn.dataset.pic];
      if (item) selectItem(item);
    });
  });
}

function wireEdfParticipantBtns(container) {
  container.querySelectorAll('[data-edf-proj-id]').forEach(btn => {
    btn.addEventListener('click', () => {
      const projId = btn.dataset.edfProjId;
      const idx    = btn.dataset.partIdx;
      const partsEl = container.querySelector(`#edf-parts-${idx}`);
      if (!partsEl) return;
      if (partsEl.classList.contains('open')) {
        partsEl.classList.remove('open');
        partsEl.innerHTML = '';
        const n = (REL_MAP[projId] || []).filter(r => r.role === 'edf_member').length;
        btn.innerHTML = txN('org.show_copart', n);
        return;
      }
      const memberRels = (REL_MAP[projId] || []).filter(r => r.role === 'edf_member');
      let html = '';
      for (const { rel, other } of memberRels) {
        if (!other) continue;
        const eu   = fmtEur(rel.eu_contribution);
        const role = rel.role || '';
        const country = other.sources?.infonodes?.country || other.sources?.wikidata?.country || other.sources?.edf?.country || '';
        html += `<li class="edf-participant-item">
          <button class="cs-portfolio-btn" data-id="${esc(other.id)}">${esc(other.name)}</button>
          ${role ? `<span class="edf-proj-role ${role}">${esc(role)}</span>` : ''}
          ${country ? `<span class="edf-participant-country">${esc(country)}</span>` : ''}
          ${eu ? `<span class="edf-part-contrib">${eu}</span>` : ''}
        </li>`;
      }
      partsEl.innerHTML = html;
      partsEl.classList.add('open');
      btn.innerHTML = tx('org.hide_copart');
      partsEl.querySelectorAll('.cs-portfolio-btn').forEach(b => {
        b.addEventListener('click', () => {
          const targetItem = REGISTRY.find(r => r.dbEntity?.id === b.dataset.id || r.id === b.dataset.id);
          if (targetItem) selectItem(targetItem);
        });
      });
    });
  });
}

// ── EDF project profile ───────────────────────────────────────────────────────
function renderEdfProjectProfile(item) {
  const profile = document.getElementById('cs-profile');
  profile.classList.remove('visible');
  void profile.offsetWidth;
  profile.classList.add('visible');

  const e  = item.dbEntity;
  const ps = e?.sources?.edf_project || {};

  document.getElementById('cs-name').textContent = e?.name || item.name;

  let badges = typeBadge('edf_project');
  if (e?.id) badges += `<span class="cs-hdr-id">${esc(e.id)}</span>`;
  document.getElementById('cs-badges').innerHTML  = badges;
  document.getElementById('cs-src-flags').innerHTML = '';
  document.getElementById('cs-dtech').innerHTML = '';
  document.getElementById('cs-dtech').hidden = true;
  document.getElementById('cs-eu-status').innerHTML =
    `<img src="https://upload.wikimedia.org/wikipedia/commons/b/b7/Flag_of_Europe.svg" aria-hidden="true" class="eu-flag"><span class="eu-status-funded">${lab('European Defence Fund project')}</span>`;

  document.getElementById('cs-desc').textContent  = ps.objective || '';
  document.getElementById('cs-desc').style.display = ps.objective ? '' : 'none';

  let links = '';
  const netUrl = `networks.html?edf=1&inv=0&selected=${encodeURIComponent(e.id)}&selectedName=${encodeURIComponent(e.name || '')}`;
  links += `<a class="cs-ext-link" href="${netUrl}">${lab('Network')} ↗</a>`;
  if (ps.url) links += `<a class="cs-ext-link" href="${esc(ps.url)}" target="_blank">${lab('EU portal')} ↗</a>`;
  document.getElementById('cs-links').innerHTML = links;

  const memberRels = (REL_MAP[e?.id] || []).filter(r => r.role === 'edf_member');
  const coordCount = memberRels.filter(r => r.rel.role === 'coordinator').length;
  const stats = [
    { v: memberRels.length, l: 'Participants', cls: 'edf-stat' },
    ...(coordCount ? [{ v: coordCount, l: 'Coordinators', cls: 'edf-stat' }] : []),
    ...(ps.eu_contribution ? [{ v: fmtEur(parseFloat(ps.eu_contribution)), l: 'EU contribution', cls: 'edf-stat' }] : []),
    ...(ps.start_date ? [{ v: ps.start_date.slice(0,4), l: 'Start', cls: '' }] : []),
    ...(ps.status     ? [{ v: ps.status, l: 'Status', cls: '' }] : []),
  ];
  document.getElementById('cs-stats').innerHTML = stats.map(s =>
    `<div class="cs-stat${s.cls ? ' '+s.cls : ''}">
      <div class="cs-stat-val">${esc(String(s.v ?? '—'))}</div>
      <div class="cs-stat-lbl">${lab(s.l)}</div>
    </div>`
  ).join('');

  const cards = [];

  // Project details card
  let dh = '';
  if (ps.acronym)         dh += row('Acronym',         esc(ps.acronym));
  if (ps.call_id)         dh += row('Call',             `<code>${esc(ps.call_id)}</code>${ps.call_title ? ` — ${esc(ps.call_title)}` : ''}`);
  if (ps.type_of_action)  dh += row('Type of action',   esc(ps.type_of_action));
  if (ps.status)          dh += row('Status',            esc(ps.status));
  if (ps.start_date)      dh += row('Period',            `${esc(ps.start_date)}${ps.end_date ? ' → '+esc(ps.end_date) : ''}`);
  if (ps.overall_budget)  dh += row('Overall budget',    fmtEur(parseFloat(ps.overall_budget)) || esc(ps.overall_budget));
  if (ps.eu_contribution) dh += row('EU contribution',   `<span class="edf-contrib">${fmtEur(parseFloat(ps.eu_contribution)) || esc(ps.eu_contribution)}</span>`);
  if (ps.project_id)      dh += row('Project ID',        `<code>${esc(ps.project_id)}</code>`);
  if (ps.url)             dh += row('EU Portal',         `<a class="cs-ext-link" href="${esc(ps.url)}" target="_blank">${lab('Open')} ↗</a>`);
  cards.push(makeCard('edf', 'Project details', dh));

  // Participants card
  if (memberRels.length) {
    const sorted = [...memberRels].sort((a, b) => {
      const aC = a.rel.role === 'coordinator' ? 0 : 1;
      const bC = b.rel.role === 'coordinator' ? 0 : 1;
      if (aC !== bC) return aC - bC;
      return (a.other?.name || '').localeCompare(b.other?.name || '');
    });
    let ph = `<ul class="edf-participants open" style="padding:0;margin:0;">`;
    for (const { rel, other } of sorted) {
      if (!other) continue;
      const eu      = fmtEur(rel.eu_contribution);
      const role    = rel.role || '';
      const country = other.sources?.infonodes?.country || other.sources?.wikidata?.country || other.sources?.edf?.country || '';
      ph += `<li class="edf-participant-item">
        <button class="cs-portfolio-btn" data-id="${esc(other.id)}">${esc(other.name)}</button>
        ${role ? `<span class="edf-proj-role ${role}">${esc(role)}</span>` : ''}
        ${country ? `<span class="edf-participant-country">${esc(country)}</span>` : ''}
        ${eu ? `<span class="edf-part-contrib">${eu}</span>` : ''}
      </li>`;
    }
    ph += `</ul>`;
    cards.push(makeCard('participants', 'Participants', ph, memberRels.length));
  }

  const hist = e?.history;
  if (hist?.length) cards.push(makeCard('hist', 'Change History', histCardBody(hist), hist.length));

  const container = document.getElementById('cs-cards');
  container.innerHTML = cards.join('');
  container.querySelectorAll('.cs-card-hdr').forEach(hdr => {
    hdr.addEventListener('click', () => hdr.closest('.cs-card').classList.toggle('collapsed'));
  });
  container.querySelectorAll('.cs-portfolio-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const targetItem = REGISTRY.find(r => r.dbEntity?.id === btn.dataset.id || r.id === btn.dataset.id);
      if (targetItem) selectItem(targetItem);
    });
  });
}

// ── Init ──────────────────────────────────────────────────────────────────────
async function init() {
  try {
    await loadData();
    buildRegistry();

    document.getElementById('cs-loading').style.display = 'none';
    document.getElementById('cs-hero').style.display = '';

    searchEl  = document.getElementById('cs-search');
    acEl      = document.getElementById('cs-ac');
    searchElB = document.getElementById('cs-search-b');
    acElB     = document.getElementById('cs-ac-b');

    // ── Compare toggle ────────────────────────────────────────────────────────
    const cmpChk    = document.getElementById('cs-cmp-chk');
    const cmpSecond = document.getElementById('cs-cmp-second');
    const cmpBtn    = document.getElementById('cs-cmp-btn');
    const clearBtnB = document.getElementById('cs-clear-b');

    cmpChk.addEventListener('change', () => {
      if (cmpChk.checked) {
        cmpSecond.classList.add('open');
        searchElB.focus();
      } else {
        cmpSecond.classList.remove('open');
        clearSelectionB();
        document.getElementById('cs-compare').classList.remove('visible');
        if (currentItem) {
          document.getElementById('cs-profile').classList.add('visible');
          Router.clearCompare();
        }
      }
    });

    searchElB.addEventListener('input', () => {
      clearBtnB.style.display = searchElB.value ? '' : 'none';
      renderAcB(searchElB.value);
    });
    searchElB.addEventListener('keydown', e => {
      if (e.key === 'ArrowDown')  { e.preventDefault(); moveAcKbdB(1); }
      if (e.key === 'ArrowUp')    { e.preventDefault(); moveAcKbdB(-1); }
      if (e.key === 'Enter') {
        if (acKbdB >= 0 && acListB[acKbdB]) selectItemB(acListB[acKbdB]);
        else closeAcB();
      }
      if (e.key === 'Escape') closeAcB();
    });
    clearBtnB.addEventListener('click', () => {
      clearSelectionB();
      searchElB.focus();
    });
    document.addEventListener('click', e => {
      if (!e.target.closest('#cs-cmp-second')) closeAcB();
    });

    cmpBtn.addEventListener('click', () => {
      if (currentItem && selectedB) openCompare();
    });

    // Clear (×) button
    const clearBtn = document.getElementById('cs-clear');
    searchEl.addEventListener('input', () => {
      clearBtn.style.display = searchEl.value ? '' : 'none';
    });
    clearBtn.addEventListener('click', () => {
      if (currentItem) {
        clearSelection();
      } else {
        searchEl.value = '';
        clearBtn.style.display = 'none';
        closeAc();
        searchEl.focus();
        renderSuggestions();
      }
    });

    searchEl.addEventListener('input', () => renderAc(searchEl.value));
    searchEl.addEventListener('focus', () => {
      if (!searchEl.value) renderSuggestions();
    });
    searchEl.addEventListener('keydown', e => {
      if (e.key === 'ArrowDown')  { e.preventDefault(); moveAcKbd(1); }
      if (e.key === 'ArrowUp')    { e.preventDefault(); moveAcKbd(-1); }
      if (e.key === 'Enter') {
        if (acKbd >= 0 && acList[acKbd]) selectItem(acList[acKbd]);
        else closeAc();
      }
      if (e.key === 'Escape') closeAc();
    });
    document.addEventListener('click', e => {
      if (!e.target.closest('.cs-search-wrap')) closeAc();
    });

    document.getElementById('cs-back').addEventListener('click', clearSelection);

    document.querySelectorAll('.filter-pill').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.filter-pill').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        activeFilter = btn.dataset.filter;
        if (searchEl.value) renderAc(searchEl.value);
        else renderSuggestions();
      });
    });

    const totalOrgs   = DB.entities.filter(e => !e.id.startsWith('PER-')).length;   // le persone non sono organizzazioni
    const totalCo     = DB.entities.filter(e => e.type === 'company').length;
    const totalInv    = DB.entities.filter(e => e.id.startsWith('IV-')).length;
    document.querySelector('.cs-hero-prompt').innerHTML =
      tx('org.hero_counts', { o: totalOrgs.toLocaleString(), c: totalCo.toLocaleString(), i: totalInv.toLocaleString() });

    // ── Routing — restore state from URL on load and on back/forward
    let initialItem      = Router.resolve(REGISTRY, ENTITY_MAP);
    if (!initialItem) {
      // Query persa dal proxy su .html → prova il valore memorizzato al clic
      initialItem = Router.resolveStored(REGISTRY);
      if (initialItem) Router.replace(initialItem);   // ripristina l'URL condivisibile
    }
    const initialCmpItem = Router.resolveCompare(REGISTRY);

    if (initialItem) {
      selectItem(initialItem, true);
      if (initialCmpItem) {
        selectedB = initialCmpItem;
        searchElB.value = initialCmpItem.name;
        document.getElementById('cs-clear-b').style.display = '';
        cmpChk.checked = true;
        cmpSecond.classList.add('open');
        Router.restore(openCompare);   // il confronto è già nell'URL: nessuna voce in più
      }
    }

    Router.onPopState(REGISTRY, ENTITY_MAP, item => {
      const cmpItem = Router.resolveCompare(REGISTRY);
      if (item && cmpItem) {
        selectItem(item);
        selectedB = cmpItem;
        searchElB.value = cmpItem.name;
        document.getElementById('cs-clear-b').style.display = '';
        cmpChk.checked = true;
        cmpSecond.classList.add('open');
        openCompare();
      } else if (item) {
        cmpChk.checked = false;
        cmpSecond.classList.remove('open');
        clearSelectionB();
        selectItem(item);
      } else {
        clearSelection();
      }
    });

  } catch (err) {
    document.getElementById('cs-loading').innerHTML =
      `<div class="cs-error">${lab('Error loading data')}: ${esc(String(err))}</div>`;
    console.error(err);
  }
}

init();
