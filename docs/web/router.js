'use strict';

// ── router.js ─────────────────────────────────────────────────────────────────
// URL scheme: ?organization=IN-0461&organizationName=Airbus
//
// push(item)      — call on selectItem(); updates URL without page reload (drops compare)
// replace(item)   — use for initial load (avoids duplicate history entry)
// clear()         — call on clearSelection(); removes params from URL
// restore(fn)     — run fn without writing history (back/forward, link with compare)
// resolve(registry, entityMap) — call after buildRegistry(); returns the
//                   registry item matching current URL params, or null

const PARAM_ID       = 'organization';
const PARAM_NAME     = 'organizationName';
const PARAM_CMP_ID   = 'comparewith';
const PARAM_CMP_NAME = 'comparewithName';

// Return the canonical ID for a registry item:
// prefer dbEntity.id (IN-/IV-/PER-), fall back to EDF PIC string
function itemId(item) {
  return item.dbEntity?.id ?? (item.pic ? String(item.pic) : null);
}

// Mentre la pagina ricostruisce uno stato che è già nell'URL (Indietro/Avanti, apertura di
// un link col confronto) push, pushCompare, clear e clearCompare non scrivono la cronologia:
// la voce giusta c'è già. Prima il gestore di popstate richiamava selectItem → pushState e
// aggiungeva una voce: al secondo Indietro si restava sulla stessa scheda e Avanti non
// funzionava più (ROADMAP, residui della #307; 2026-12-22).
let restoring = false;

export function restore(fn) {
  const prev = restoring;
  restoring = true;
  try { return fn(); } finally { restoring = prev; }
}

export function push(item) {
  const id   = itemId(item);
  const name = item.name;
  if (!id || restoring) return;

  const url = new URL(window.location.href);
  url.searchParams.set(PARAM_ID,   id);
  url.searchParams.set(PARAM_NAME, name);
  // Una scheda scelta col clic chiude il confronto (selectItem lo nasconde): senza questo
  // Indietro, Avanti e la ricarica riaprivano il confronto con la B di prima (2026-12-22).
  url.searchParams.delete(PARAM_CMP_ID);
  url.searchParams.delete(PARAM_CMP_NAME);
  history.pushState({ organization: id, organizationName: name }, '', url);
}

export function replace(item) {
  const id   = itemId(item);
  const name = item.name;
  if (!id) return;

  const url = new URL(window.location.href);
  url.searchParams.set(PARAM_ID,   id);
  url.searchParams.set(PARAM_NAME, name);
  history.replaceState({ organization: id, organizationName: name }, '', url);
}

export function clear() {
  if (restoring) return;
  const url = new URL(window.location.href);
  url.searchParams.delete(PARAM_ID);
  url.searchParams.delete(PARAM_NAME);
  url.searchParams.delete(PARAM_CMP_ID);
  url.searchParams.delete(PARAM_CMP_NAME);
  history.pushState(null, '', url);
}

// Push both entities into the URL for compare mode.
export function pushCompare(itemA, itemB) {
  const idA = itemId(itemA);
  const idB = itemId(itemB);
  if (!idA || !idB || restoring) return;
  const url = new URL(window.location.href);
  url.searchParams.set(PARAM_ID,       idA);
  url.searchParams.set(PARAM_NAME,     itemA.name);
  url.searchParams.set(PARAM_CMP_ID,   idB);
  url.searchParams.set(PARAM_CMP_NAME, itemB.name);
  history.pushState(
    { organization: idA, organizationName: itemA.name,
      comparewith: idB, comparewithName: itemB.name },
    '', url
  );
}

// Remove compare params, keeping the main entity in the URL.
export function clearCompare() {
  if (restoring) return;
  const url = new URL(window.location.href);
  url.searchParams.delete(PARAM_CMP_ID);
  url.searchParams.delete(PARAM_CMP_NAME);
  history.pushState(null, '', url);
}

// Returns the compare registry item from the current URL, or null.
export function resolveCompare(registry) {
  const params = new URLSearchParams(window.location.search);
  const id   = params.get(PARAM_CMP_ID);
  const name = params.get(PARAM_CMP_NAME);
  if (!id && !name) return null;

  if (id) {
    const byEntityId = registry.find(r => r.dbEntity?.id === id);
    if (byEntityId) return byEntityId;
    const byPic = registry.find(r => r.pic && String(r.pic) === id);
    if (byPic) return byPic;
  }
  if (name) return matchName(registry, name);
  return null;
}

// Nome del link → scheda. Prima il nome uguale (solo minuscolo, come prima); poi, per i
// link vecchi scritti con un'altra punteggiatura o senza accenti (per esempio prima delle
// rinomine del 2026-12-10, #223 e #224: «Rolls Royce Deutschland Ltd Co KG» per
// «Rolls-Royce Deutschland Ltd & Co KG»), il nome normalizzato con normSearch
// (web/search-normalize.js). Se il nome normalizzato è di più schede non se ne sceglie
// nessuna: null (2026-12-21).
function matchName(registry, name) {
  const lower = name.toLowerCase();
  const byName = registry.find(r => r.name.toLowerCase() === lower);
  if (byName) return byName;

  if (typeof normSearch !== 'function') return null;
  const norm = normSearch(name);
  if (!norm) return null;
  const hits = registry.filter(r => (r._nameN ?? normSearch(r.name)) === norm);
  return hits.length === 1 ? hits[0] : null;
}

// Match a registry item by id (dbEntity.id or PIC), then by name (exact, then normalized).
function matchItem(registry, id, name) {
  if (!id && !name) return null;

  if (id) {
    const byEntityId = registry.find(r => r.dbEntity?.id === id);
    if (byEntityId) return byEntityId;
    const byPic = registry.find(r => r.pic && String(r.pic) === id);
    if (byPic) return byPic;
  }

  if (name) return matchName(registry, name);

  return null;
}

// Returns the matching registry item for the current URL params, or null.
// Tries: 1) exact id match on dbEntity.id or PIC  2) exact name match  3) normalized name
//        match, only if a single item has it (matchName)
export function resolve(registry, entityMap) {
  const params = new URLSearchParams(window.location.search);
  return matchItem(registry, params.get(PARAM_ID), params.get(PARAM_NAME));
}

// Fallback quando la query è stata persa (proxy che elimina i parametri su
// pagine .html): usa l'entità memorizzata al clic dalla pagina precedente.
// Consuma-una-volta: legge e cancella subito, così un successivo "Search"
// non riapre un profilo vecchio.
export function resolveStored(registry) {
  let id = null, name = null;
  try {
    id   = sessionStorage.getItem('mitl-entity-pending');
    name = sessionStorage.getItem('mitl-entity-pendingName');
    sessionStorage.removeItem('mitl-entity-pending');
    sessionStorage.removeItem('mitl-entity-pendingName');
  } catch (e) {}
  return matchItem(registry, id, name);
}

// Listen for browser back/forward and invoke callback(item|null)
export function onPopState(registry, entityMap, callback) {
  window.addEventListener('popstate', () => {
    const item = resolve(registry, entityMap);
    restore(() => callback(item));
  });
}
