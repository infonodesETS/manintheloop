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
// web/app.js, web/router.js e networks.html, e normSearchSpans (parte da evidenziare),
// usata da web/app.js. Prova: scripts/checks/test_site_search.py.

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

  // Tratti del testo originale che corrispondono a query dopo la normalizzazione (per
  // evidenziare nei suggerimenti i nomi trovati solo grazie a normSearch, 2026-12-21).
  // Restituisce coppie [inizio, fine) di indici nel testo originale, senza sovrapposizioni;
  // [] se la query normalizzata è vuota o non compare. normSearch non cambia: qui si rifà la
  // stessa trasformazione un carattere alla volta, tenendo da quale carattere viene ogni
  // lettera. Unica differenza voluta: «ς» (sigma finale, che toLowerCase sceglie guardando il
  // contesto) si confronta come «σ», sia nel testo sia nella query.
  var SIGMA_RE = /ς/g;
  var LN_RE = /[\p{L}\p{N}]/u;

  function normSearchSpans(text, query) {
    var q = normSearch(query).replace(SIGMA_RE, 'σ');
    if (!q || text == null) return [];
    var s = String(text);
    var out = '', from = [], to = [];
    var pendingSep = false;
    var i = 0;
    while (i < s.length) {
      var ch = String.fromCodePoint(s.codePointAt(i));
      var end = i + ch.length;
      // segni diacritici staccati: tolti senza diventare spazio, come in normSearch
      var piece = Array.from(ch.toLowerCase()
        .normalize('NFD')
        .replace(MARKS_RE, '')
        .replace(EXTRA_RE, function (c) { return EXTRA[c]; })
        .replace(SIGMA_RE, 'σ'));
      for (var j = 0; j < piece.length; j++) {
        if (LN_RE.test(piece[j])) {
          if (pendingSep && out) { out += ' '; from.push(i); to.push(i); }
          pendingSep = false;
          for (var u = 0; u < piece[j].length; u++) { out += piece[j][u]; from.push(i); to.push(end); }
        } else {
          pendingSep = true;
        }
      }
      i = end;
    }
    var spans = [];
    var k = out.indexOf(q);
    while (k !== -1) {
      var a = from[k], b = to[k + q.length - 1];
      // una lettera del testo può dare due lettere normalizzate («ß» → «ss»): due corrispondenze
      // possono cadere sullo stesso carattere, e allora si uniscono (revisione di Tassotti)
      var last = spans[spans.length - 1];
      if (last && a < last[1]) { if (b > last[1]) last[1] = b; }
      else spans.push([a, b]);
      k = out.indexOf(q, k + q.length);
    }
    return spans;
  }

  root.normSearch = normSearch;
  root.normSearchSpans = normSearchSpans;
})(typeof window !== 'undefined' ? window : globalThis);
