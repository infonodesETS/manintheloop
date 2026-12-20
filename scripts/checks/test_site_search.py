#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza browser, della ricerca per nome del sito che ignora
punteggiatura e accenti (docs/web/search-normalize.js, 2026-12-10).

Fa girare con node la funzione vera normSearch (il file del sito, caricato in un contesto vm)
e controlla:
  1. casi singoli: «rolls royce» trova «Rolls-Royce Deutschland», «d orbit» trova «D-Orbit»,
     «safran electronics defense» trova «Safran Electronics & Defense», «universite de bordeaux»
     trova «Université de Bordeaux», «cy4gate» trova «Cy4Gate»; e il contrario (scrivere col
     trattino o con l'accento trova il nome senza); spazi ripetuti, apostrofi, ø, ł, ß;
     testo vuoto, null e solo punteggiatura danno ''; nomi greci e cirillici restano lettere
     (fallirebbero con un separatore solo ASCII, come [^a-z0-9]);
  2. sui nomi veri di docs/data/database.json e docs/data/edf_orgs.json (sola lettura): per ogni
     nome e per alcuni suoi pezzi (lunghezza 3, 5, 8, a più posizioni) che contengono una
     lettera o una cifra, se il confronto di prima (solo minuscolo) trovava il nome, lo trova
     anche quello nuovo; la funzione è idempotente; un nome con lettere o cifre non diventa vuoto;
  3. collegamenti: search.html e networks.html caricano web/search-normalize.js prima del codice
     che lo usa; app.js (renderAc, renderAcB) e networks.html (renderAc) usano normSearch e
     l'ID della scheda (IN-0001) si confronta ancora col testo solo in minuscolo.
  4. categoria dell'investitore (issue #290, 2026-12-20): i testi di ogni valore di
     investor_category nelle 4 lingue di web/i18n.js e il badge in tutti i punti di app.js
     (suggerimenti, scheda, confronto).

Serve node (presente sui runner ubuntu-latest di GitHub). Senza node la prova fallisce.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_site_search.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import json, os, re, shutil, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS = os.path.join(ROOT, "docs")
NORM_JS = os.path.join(DOCS, "web", "search-normalize.js")

# Carica il file del sito in un contesto vm (come uno script classico del browser) e applica
# normSearch ai testi passati in JSON su stdin; con "pairs" restituisce anche il confronto.
HARNESS = r"""
const fs = require('fs'), vm = require('vm');
const ctx = { window: {} };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx, { filename: 'search-normalize.js' });
const normSearch = ctx.window.normSearch;
const inp = JSON.parse(fs.readFileSync(0, 'utf8'));
const out = {};
if (inp.texts) out.texts = inp.texts.map(t => normSearch(t));
if (inp.pairs) out.pairs = inp.pairs.map(([q, n]) => normSearch(n).includes(normSearch(q)));
if (inp.names) {
  // Per ogni nome: pezzi del nome; se il confronto vecchio (minuscolo) trova il nome, deve trovarlo
  // anche il nuovo. Pezzi solo di punteggiatura esclusi (il sito li confronta come prima).
  const fails = [], notIdem = [], empty = [];
  let checked = 0;
  for (const name of inp.names) {
    const nl = name.toLowerCase();
    const nn = normSearch(name);
    if (normSearch(nn) !== nn) notIdem.push(name);
    if (/[\p{L}\p{N}]/u.test(name) && !nn) empty.push(name);
    for (const len of [3, 5, 8]) {
      if (name.length < len) continue;
      const step = Math.max(1, Math.floor((name.length - len) / 4));
      for (let i = 0; i + len <= name.length; i += step) {
        const q = name.slice(i, i + len);
        if (!/[\p{L}\p{N}]/u.test(q)) continue;
        checked++;
        const oldHit = nl.includes(q.trim().toLowerCase());
        const newHit = nn.includes(normSearch(q));
        if (oldHit && !newHit) fails.push([q, name]);
      }
    }
  }
  out.names = { checked, fails: fails.slice(0, 20), nfails: fails.length, notIdem, empty };
}
process.stdout.write(JSON.stringify(out));
"""


def run_node(payload):
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node non trovato: serve per provare il codice JavaScript del sito")
    res = subprocess.run([node, "-e", HARNESS, NORM_JS], input=json.dumps(payload),
                         capture_output=True, text=True, timeout=120)
    if res.returncode != 0:
        raise RuntimeError("node è uscito con %d: %s" % (res.returncode, res.stderr[-2000:]))
    return json.loads(res.stdout)


def read(rel):
    with open(os.path.join(DOCS, rel), encoding="utf-8") as f:
        return f.read()


class NormSearchCases(unittest.TestCase):
    def test_values(self):
        cases = [
            ("Rolls-Royce Deutschland", "rolls royce deutschland"),
            ("D-Orbit", "d orbit"),
            ("Safran Electronics & Defense", "safran electronics defense"),
            ("Université de Bordeaux", "universite de bordeaux"),
            ("Cy4Gate", "cy4gate"),
            ("  Safran.AI  ", "safran ai"),
            ("L’Oréal", "l oreal"),
            ("H. Henriksen As", "h henriksen as"),
            ("Universität  der   Bundeswehr", "universitat der bundeswehr"),
            ("Kongsberg Defence & Aerospace AS", "kongsberg defence aerospace as"),
            ("Łukasiewicz – Instytut", "lukasiewicz instytut"),
            ("Ørsted", "orsted"),
            ("Straße", "strasse"),
            ("Ecole Normale Superieure Paris-Saclay", "ecole normale superieure paris saclay"),
            ("IN-1005", "in 1005"),
            # scritture non latine: lettere da tenere (un separatore solo ASCII le cancellerebbe)
            ("Ελληνική Αεροπορική Βιομηχανία", "ελληνικη αεροπορικη βιομηχανια"),
            ("АО «Укроборонпром»", "ао укроборонпром"),
            ("", ""),
            (None, ""),
            ("&", ""),
            (" - . ", ""),
        ]
        out = run_node({"texts": [c[0] for c in cases]})["texts"]
        for (inp, exp), got in zip(cases, out):
            self.assertEqual(got, exp, "normSearch(%r)" % (inp,))

    def test_matches(self):
        hit = [
            ("rolls royce", "Rolls-Royce Deutschland"),
            ("rolls-royce", "Rolls Royce Deutschland Ltd & Co KG"),
            ("d orbit", "D-Orbit"),
            ("d-orbit", "D Orbit S P A"),
            ("safran electronics defense", "Safran Electronics & Defense"),
            ("safran electronics & defense", "Safran Electronics Defense"),
            ("universite de bordeaux", "Université de Bordeaux"),
            ("université", "Universite de Bordeaux"),
            ("cy4gate", "Cy4Gate"),
            ("CY4GATE", "Cy4Gate S.p.A."),
            ("leonardo", "Leonardo S.p.A."),
            ("thales", "Thales"),
            ("paris saclay", "Ecole Normale Superieure Paris-Saclay"),
            ("αεροπορική βιομηχανία", "Ελληνική Αεροπορική-Βιομηχανία"),
            ("укроборонпром", "АО «Укроборонпром»"),
        ]
        miss = [
            ("rollsroyce", "Rolls-Royce"),      # parole unite: non cercato (non è punteggiatura)
            ("leonardo", "Thales"),
            ("укроборонпром", "Ελληνική Αεροπορική Βιομηχανία"),   # scritture diverse non si confondono
        ]
        out = run_node({"pairs": [list(p) for p in hit + miss]})["pairs"]
        for (q, n), got in zip(hit, out[:len(hit)]):
            self.assertTrue(got, "%r dovrebbe trovare %r" % (q, n))
        for (q, n), got in zip(miss, out[len(hit):]):
            self.assertFalse(got, "%r non dovrebbe trovare %r" % (q, n))


class RealNames(unittest.TestCase):
    def test_old_matches_still_found(self):
        with open(os.path.join(DOCS, "data", "database.json"), encoding="utf-8") as f:
            db = json.load(f)
        with open(os.path.join(DOCS, "data", "edf_orgs.json"), encoding="utf-8") as f:
            orgs = json.load(f)
        names = [e.get("name") or "" for e in db["entities"]]
        names += [o.get("organization_name") or "" for o in orgs.get("orgs", {}).values()]
        self.assertGreater(len(names), 1000)
        res = run_node({"names": names})["names"]
        self.assertGreater(res["checked"], 10000)
        self.assertEqual(res["nfails"], 0, "trovati prima e non più: %r" % res["fails"])
        self.assertEqual(res["notIdem"], [], "normSearch non idempotente")
        self.assertEqual(res["empty"], [], "nomi che diventano vuoti")


class Wiring(unittest.TestCase):
    def _before(self, html, first, second):
        i, j = html.find(first), html.find(second)
        self.assertNotEqual(i, -1, first)
        self.assertNotEqual(j, -1, second)
        self.assertLess(i, j, "%s deve venire prima di %s" % (first, second))

    def test_search_html(self):
        self._before(read("search.html"), '<script src="web/search-normalize.js"></script>',
                     '<script type="module" src="web/app.js"></script>')

    def test_networks_html(self):
        html = read("networks.html")
        self._before(html, '<script src="web/search-normalize.js"></script>', "function renderAc(")
        body = html[html.find("function renderAc("):]
        body = body[:body.find("\nfunction ", 1)]
        self.assertIn("normSearch(query)", body)
        self.assertIn("e.nameNorm.includes(qn)", body)
        self.assertIn("nameNorm: normSearch(e.name)", html)

    def test_app_js(self):
        js = read(os.path.join("web", "app.js"))
        for fn in ("renderAc", "renderAcB"):
            start = js.find("function %s(" % fn)
            self.assertNotEqual(start, -1, fn)
            body = js[start:js.find("\nfunction ", start + 1)]
            self.assertIn("searchForms(raw)", body, fn)
            self.assertIn("itemForms(", body, fn)
            # l'ID si confronta col testo solo in minuscolo (con la forma normalizzata
            # «in-1005» diventerebbe «in 1005» e non troverebbe più la scheda)
            self.assertIn("dbId === lower", body, fn)
            self.assertIn("dbId.startsWith(lower)", body, fn)
            self.assertNotIn("item.name.toLowerCase()", body, fn)
        self.assertIn("item._nameN    = normSearch(item.name);", js)
        self.assertIn("item._keyN     = normSearch(item._key);", js)
        self.assertTrue(re.search(r"function searchForms\(raw\)", js))


class InvestorCategory(unittest.TestCase):
    """Categoria dell'investitore nella scheda e nei suggerimenti (issue #290, PR 4 di
    reference/PIANO-CLASSIFICAZIONI.md): ogni valore ammesso ha un testo nelle 4 lingue,
    e il badge compare in tutti i punti della scheda di ricerca."""

    VALUES = ("venture_capital", "investment_fund", "bank", "company", "public_body")

    def test_translations(self):
        i18n = read(os.path.join("web", "i18n.js"))
        harness = r"""
const fs = require('fs'), vm = require('vm');
const ctx = { document: { addEventListener() {} }, localStorage: {}, location: {}, history: {} };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(0, 'utf8') + ';this.TR = TRANSLATIONS;', ctx);
process.stdout.write(JSON.stringify(ctx.TR));
"""
        node = shutil.which("node")
        self.assertTrue(node, "serve node")
        res = subprocess.run([node, "-e", harness], input=i18n, capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr[-2000:])
        tr = json.loads(res.stdout)
        for lang in ("it", "en", "fr", "es"):
            keys = ["org.inv_cat_prefix"] + ["org.inv_cat." + v for v in self.VALUES]
            for k in keys:
                self.assertTrue(tr[lang].get(k, "").strip(), "%s manca in %s" % (k, lang))
        self.assertEqual(tr["it"]["org.inv_cat.public_body"], "ente pubblico")
        self.assertEqual(tr["en"]["org.inv_cat.public_body"], "public body")
        self.assertEqual(tr["en"]["org.inv_cat.venture_capital"], "venture capital")
        self.assertEqual(tr["en"]["org.inv_cat_prefix"], "investor: ")

    def test_app_js(self):
        js = read(os.path.join("web", "app.js"))
        self.assertIn("const INVESTOR_CATEGORIES = new Set(['venture_capital', 'investment_fund', 'bank', 'company', 'public_body']);", js)
        # sulle schede IN- il prefisso «investor: », sulle IV- no
        self.assertIn("e.id?.startsWith('IV-') ? '' : tx('org.inv_cat_prefix')", js)
        for fn in ("renderAc", "renderAcB", "renderSuggestions", "buildProfileColHtml",
                   "renderProfile", "renderInvestorProfile"):
            start = js.find("function %s(" % fn)
            self.assertNotEqual(start, -1, fn)
            body = js[start:js.find("\nfunction ", start + 1)]
            self.assertIn("categoryBadge(e, ", body, fn)
        # il tipo grezzo degli investitori non si mostra più accanto alla categoria
        for fn in ("renderAc", "renderAcB", "buildProfileColHtml", "renderInvestorProfile"):
            start = js.find("function %s(" % fn)
            body = js[start:js.find("\nfunction ", start + 1)]
            self.assertIn("investorType(e, ", body, fn)
            self.assertNotIn("e?.type || 'fund'", body, fn)
            self.assertNotIn("e?.type || 'investor'", body, fn)

    def test_investor_type(self):
        # IV- con categoria: «investor»; IV- senza categoria e IN-: il tipo del database
        js = read(os.path.join("web", "app.js"))
        parti = []
        for nome in ("const INVESTOR_CATEGORIES", "function investorCategory(", "function investorType("):
            i = js.find(nome)
            self.assertNotEqual(i, -1, nome)
            parti.append(js[i:js.find("\n}\n", i) + 3] if nome.startswith("function") else js[i:js.find("\n", i) + 1])
        casi = r'''
const c = x => ({sources: {infonodes: {investor_category: x}}});
const out = [
  investorType({id: 'IV-0057', type: 'public_fund', ...c('bank')}, 'fund'),
  investorType({id: 'IV-0002', type: 'fund', ...c(undefined)}, 'fund'),
  investorType({id: 'IV-0003', type: 'public_fund', ...c(null)}, 'fund'),
  investorType({id: 'IN-0339', type: 'company', ...c('investment_fund')}, 'fund'),
  investorType({id: 'IV-0004'}, 'fund'),
];
process.stdout.write(JSON.stringify(out));
'''
        node = shutil.which("node")
        self.assertTrue(node, "serve node")
        res = subprocess.run([node, "-e", "".join(parti) + casi], capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr[-2000:])
        self.assertEqual(json.loads(res.stdout), ["investor", "fund", "public_fund", "company", "fund"])


if __name__ == "__main__":
    prog = unittest.main(exit=False, verbosity=1)
    sys.exit(0 if prog.result.wasSuccessful() else 1)
