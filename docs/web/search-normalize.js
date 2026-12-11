// Normalizzazione unica per la ricerca per nome del sito (search.html e networks.html).
// Si applica sia al testo cercato sia ai nomi in cui si cerca, così «rolls royce» trova
// «Rolls-Royce», «safran electronics defense» trova «Safran Electronics & Defense» e
// «universite» trova «Université» (2026-12-10).
//
// Regole: minuscolo; accenti tolti (NFD e rimozione dei segni diacritici); poche lettere
// che NFD non scompone (ø, ł, đ, æ, œ, ß, ı) scritte in ASCII; ogni carattere che non è
// lettera o cifra (punteggiatura, «&», trattini, apostrofi, spazi speciali) diventa uno
// spazio; spazi ripetuti ridotti a uno; niente spazi ai lati.
//
// Script classico (non modulo): definisce la funzione globale normSearch, usata da
// web/app.js e da networks.html. Prova: scripts/checks/test_site_search.py.

(function (root) {
  var EXTRA = { 'ø': 'o', 'ł': 'l', 'đ': 'd', 'æ': 'ae', 'œ': 'oe', 'ß': 'ss', 'ı': 'i' };
  var EXTRA_RE = /[øłđæœßı]/g;
  var MARKS_RE = /\p{M}+/gu;
  var SEP_RE = /[^\p{L}\p{N}]+/gu;

  function normSearch(text) {
    if (text == null) return '';
    return String(text)
      .toLowerCase()
      .normalize('NFD')
      .replace(MARKS_RE, '')
      .replace(EXTRA_RE, function (ch) { return EXTRA[ch]; })
      .replace(SEP_RE, ' ')
      .trim();
  }

  root.normSearch = normSearch;
})(typeof window !== 'undefined' ? window : globalThis);
