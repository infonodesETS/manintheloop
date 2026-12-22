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
  5. parte evidenziata nei suggerimenti (highlight di app.js e normSearchSpans, 2026-12-21):
     cercando «&», «amp», «quot» l'escape HTML resta intero; i nomi trovati solo con la forma
     normalizzata hanno la parte evidenziata («rolls royce» → «Rolls-Royce»);
  6. link vecchi (web/router.js, 2026-12-21): ID, poi nome uguale, poi nome normalizzato,
     solo se è di una scheda sola.
  7. giudizio defence tech (issue #291, PR 6 di reference/PIANO-CLASSIFICAZIONI.md, 2026-12-22):
     badge solo con yes, nell'intestazione e nel confronto; riga con quattro testi diversi nelle
     4 lingue (sì, no, non chiaro, non valutata: campo assente e null non si leggono mai «no»);
     link alla definizione e alla prova (evidence_url dell'ultima voce di history); nota in
     Numeri chiave sul perimetro largo.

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

    VALUES = ("venture_capital", "investment_fund", "bank", "company", "public_fund", "government_agency",
              "public_body")   # public_body in uscita (2026-12-22): si mostra finché le schede non sono riclassificate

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
        # categorie di Davide del 2026-12-21 (#292)
        for lang, fondo, agenzia in (("it", "fondo pubblico", "agenzia governativa"),
                                     ("en", "public fund", "government agency"),
                                     ("fr", "fonds public", "agence gouvernementale"),
                                     ("es", "fondo público", "agencia gubernamental")):
            self.assertEqual(tr[lang]["org.inv_cat.public_fund"], fondo, lang)
            self.assertEqual(tr[lang]["org.inv_cat.government_agency"], agenzia, lang)
        self.assertEqual(tr["en"]["org.inv_cat.public_body"], "public body")
        self.assertEqual(tr["en"]["org.inv_cat.venture_capital"], "venture capital")
        self.assertEqual(tr["en"]["org.inv_cat_prefix"], "investor: ")

    def test_app_js(self):
        js = read(os.path.join("web", "app.js"))
        self.assertIn("const INVESTOR_CATEGORIES = new Set(['venture_capital', 'investment_fund', 'bank', 'company', "
                      "'public_fund', 'government_agency', 'public_body']);", js)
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

    def test_investor_category_values(self):
        # badge per le sei categorie di Davide (#292) e per public_body, in uscita; un valore ignoto: nessun badge
        js = read(os.path.join("web", "app.js"))
        parti = []
        for nome in ("const INVESTOR_CATEGORIES", "function investorCategory(", "function investorType("):
            i = js.find(nome)
            self.assertNotEqual(i, -1, nome)
            parti.append(js[i:js.find("\n}\n", i) + 3] if nome.startswith("function") else js[i:js.find("\n", i) + 1])
        valori = list(self.VALUES) + ["public_entity", "Public Fund"]
        casi = """
const out = %s.map(x => [investorCategory({sources: {infonodes: {investor_category: x}}}),
                         investorType({id: 'IV-0001', type: 'public_fund', sources: {infonodes: {investor_category: x}}}, 'fund')]);
process.stdout.write(JSON.stringify(out));
""" % json.dumps(valori)
        node = shutil.which("node")
        self.assertTrue(node, "serve node")
        res = subprocess.run([node, "-e", "".join(parti) + casi], capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr[-2000:])
        self.assertEqual(json.loads(res.stdout), [[v, "investor"] for v in self.VALUES]
                         + [[None, "public_fund"], [None, "public_fund"]])


def load_translations():
    """TRANSLATIONS di docs/web/i18n.js, letto con node."""
    harness = r"""
const fs = require('fs'), vm = require('vm');
const ctx = { document: { addEventListener() {} }, localStorage: {}, location: {}, history: {} };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(0, 'utf8') + ';this.TR = TRANSLATIONS;', ctx);
process.stdout.write(JSON.stringify(ctx.TR));
"""
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node non trovato")
    res = subprocess.run([node, "-e", harness], input=read(os.path.join("web", "i18n.js")),
                         capture_output=True, text=True, timeout=60)
    if res.returncode != 0:
        raise RuntimeError(res.stderr[-2000:])
    return json.loads(res.stdout)


def fn_body(js, name):
    start = js.find("function %s(" % name)
    if start == -1:
        raise AssertionError("%s manca in app.js" % name)
    return js[start:js.find("\nfunction ", start + 1)]


class DefenceTech(unittest.TestCase):
    """Giudizio defence tech nella scheda (issue #291; PR 6 di reference/PIANO-CLASSIFICAZIONI.md, sezione 7
    riga «Quattro stati»): badge solo con yes; quattro testi diversi; assente e null = «non valutata»."""

    STATES = ("yes", "no", "unclear", "unassessed")

    def test_translations(self):
        tr = load_translations()
        keys = ["org.dtech_label", "org.dtech_badge", "org.dtech_def", "org.dtech_evidence", "kf.note_dtech"]
        keys += ["org.dtech." + v for v in self.STATES]
        for lang in ("it", "en", "fr", "es"):
            for k in keys:
                self.assertTrue(tr[lang].get(k, "").strip(), "%s manca in %s" % (k, lang))
            testi = [tr[lang]["org.dtech." + v] for v in self.STATES]
            self.assertEqual(len(set(testi)), 4, "%s: i quattro stati devono avere testi diversi" % lang)
        it = tr["it"]
        self.assertEqual([it["org.dtech." + v] for v in self.STATES],
                         ["sì", "no", "non chiaro o controllata di un'altra società", "non valutata"])
        self.assertIn("definizione operativa", it["org.dtech_def"])
        self.assertIn("info.nodes", it["org.dtech_def"])

    def code(self):
        js = read(os.path.join("web", "app.js"))
        i = js.find("const DEFENCE_TECH_VALUES")
        self.assertNotEqual(i, -1, "DEFENCE_TECH_VALUES manca in app.js")
        j = js.find("function defenceTechRowHtml(")
        self.assertNotEqual(j, -1, "defenceTechRowHtml manca in app.js")
        return js[i:js.find("\n}\n", j) + 3]

    def run_cases(self, entities):
        # tx e esc finti: tx restituisce la chiave, così si vede quale testo si mostra
        pre = ("const esc = s => String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')"
               ".replace(/\"/g,'&quot;');\nconst tx = k => '[' + k + ']';\n")
        casi = """
const inp = %s;
process.stdout.write(JSON.stringify(inp.map(e => [defenceTech(e), defenceTechBadge(e), defenceTechRowHtml(e)])));
""" % json.dumps(entities)
        node = shutil.which("node")
        self.assertTrue(node, "serve node")
        res = subprocess.run([node, "-e", pre + self.code() + casi], capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr[-2000:])
        return json.loads(res.stdout)

    def test_values(self):
        H = "sources.infonodes.defence_tech"
        def az(id_, **inf):
            return {"id": id_, "type": "company", "sources": {"infonodes": inf}}
        yes = az("IN-1318", defence_tech="yes")
        yes["history"] = [{"field": H, "new": "no", "evidence_url": "https://vecchia.example/"},
                          {"field": "name", "evidence_url": "https://altro.example/"},
                          {"field": H, "new": "yes", "evidence_url": "https://www.palantir.com/"}]
        no = az("IN-0347", defence_tech="no")
        no["history"] = [{"field": H, "new": "no", "evidence_url": "non un url"}]
        tolto = az("IN-0002", defence_tech=None)
        tolto["history"] = [{"field": H, "new": "yes", "evidence_url": "https://x.example/"},
                            {"field": H, "old": "yes", "new": None, "evidence_url": "https://x.example/"}]
        casi = [yes, no, az("IN-0464", defence_tech="unclear"), az("IN-1235"), tolto,
                az("IN-0003", defence_tech="YES"),
                {"id": "IV-0001", "type": "fund", "sources": {"infonodes": {}}},
                {"id": "IN-0010", "type": "institution", "sources": {"infonodes": {}}},
                None]
        out = self.run_cases(casi)
        self.assertEqual([o[0] for o in out],
                         ["yes", "no", "unclear", "unassessed", "unassessed", "unassessed",
                          "unassessed", "unassessed", "unassessed"])
        # badge solo sul primo
        self.assertIn("[org.dtech_badge]", out[0][1])
        self.assertTrue(all(o[1] == "" for o in out[1:]), out)
        # la riga: testo dello stato, link alla definizione (#291) sempre, prova solo se è un URL dell'ultima voce
        for o, stato in zip(out[:6], ["yes", "no", "unclear", "unassessed", "unassessed", "unassessed"]):
            self.assertIn("[org.dtech.%s]" % stato, o[2])
            self.assertIn("issues/291", o[2])
            if stato != "no":
                self.assertNotIn("[org.dtech.no]", o[2])
        self.assertIn("https://www.palantir.com/", out[0][2])
        self.assertNotIn("vecchia.example", out[0][2])
        self.assertNotIn("[org.dtech_evidence]", out[1][2])   # evidence_url non valido
        self.assertNotIn("x.example", out[4][2])              # giudizio tolto: nessuna prova
        # niente riga per investitori, enti non aziende e schede senza entità
        self.assertEqual([o[2] for o in out[6:]], ["", "", ""])

    def test_real_entities(self):
        with open(os.path.join(DOCS, "data", "database.json"), encoding="utf-8") as f:
            ents = {e["id"]: e for e in json.load(f)["entities"]}
        def primo(v):
            return next(e for k, e in sorted(ents.items())
                        if k.startswith("IN-") and (e.get("sources") or {}).get("infonodes", {}).get("defence_tech") == v)
        casi = [ents["IN-1318"], primo("no"), primo("unclear"), ents["IN-1235"]]
        out = self.run_cases(casi)
        self.assertEqual([o[0] for o in out], list(self.STATES))
        self.assertEqual([bool(o[1]) for o in out], [True, False, False, False])
        self.assertTrue(all(o[2] for o in out))

    def test_wiring(self):
        js = read(os.path.join("web", "app.js"))
        for fn in ("renderProfile", "buildProfileColHtml"):
            body = fn_body(js, fn)
            self.assertIn("defenceTechBadge(e)", body, fn)
            self.assertIn("defenceTechRowHtml(e)", body, fn)
        # le schede di investitori e progetti EDF svuotano la riga
        for fn in ("renderInvestorProfile", "renderEdfProjectProfile"):
            self.assertIn("getElementById('cs-dtech').innerHTML = ''", fn_body(js, fn), fn)
        self.assertIn('<div id="cs-dtech" hidden></div>', read("search.html"))

    def test_key_figures_note(self):
        html = read("key-figures.html")
        self.assertIn('id="kf-note-dtech" data-i18n="kf.note_dtech" hidden', html)
        i = html.find("if (isInv) {")
        self.assertNotEqual(i, -1)
        self.assertIn("getElementById('kf-note-dtech').hidden = false", html[i:html.find("\n  }\n", i)])


def highlight_code():
    """Testo di docs/web/app.js da «const esc =» alla fine di «function highlight(»: esc,
    highlight e le funzioni che usa (scritte fra le due), da far girare con node."""
    js = read(os.path.join("web", "app.js"))
    i = js.find("const esc =")
    j = js.find("function highlight(")
    if i == -1 or j == -1:
        raise AssertionError("esc o highlight mancano in app.js")
    return js[i:js.find("\n}\n", j) + 3]


def run_highlight(pairs):
    """highlight(nome, query) di app.js su ogni coppia, con search-normalize.js caricato."""
    harness = r"""
const fs = require('fs'), vm = require('vm');
const ctx = { window: {} };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
vm.runInContext('var normSearch = window.normSearch, normSearchSpans = window.normSearchSpans;', ctx);
const inp = JSON.parse(fs.readFileSync(0, 'utf8'));
vm.runInContext(inp.code + ';this.highlight = highlight; this.esc = esc;', ctx);
const out = inp.pairs.map(([n, q]) => [ctx.highlight(n, q), ctx.esc(n)]);
process.stdout.write(JSON.stringify(out));
"""
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node non trovato")
    res = subprocess.run([node, "-e", harness, NORM_JS],
                         input=json.dumps({"code": highlight_code(), "pairs": pairs}),
                         capture_output=True, text=True, timeout=300)
    if res.returncode != 0:
        raise RuntimeError("node è uscito con %d: %s" % (res.returncode, res.stderr[-2000:]))
    return json.loads(res.stdout)


def real_names():
    with open(os.path.join(DOCS, "data", "database.json"), encoding="utf-8") as f:
        db = json.load(f)
    with open(os.path.join(DOCS, "data", "edf_orgs.json"), encoding="utf-8") as f:
        orgs = json.load(f)
    names = [e.get("name") or "" for e in db["entities"]]
    names += [o.get("organization_name") or "" for o in orgs.get("orgs", {}).values()]
    return names


def unmark(html):
    return html.replace("<mark>", "").replace("</mark>", "")


ENTITY_RE = re.compile(r"&(amp|lt|gt|quot);")


def broken_pieces(html):
    """Pezzi fra i <mark> che non sono HTML sicuro da soli: un'entità tagliata da <mark>
    (per esempio «&<mark>amp</mark>;») lascia un «&» spaiato; «<», «>», «"» non escapati."""
    pieces = re.split(r"</?mark>", html)
    return [p for p in pieces if re.search(r'[&<>"]', ENTITY_RE.sub("", p))]


class HighlightEscape(unittest.TestCase):
    """Parte evidenziata nei suggerimenti (highlight di app.js): l'escape HTML non si rompe
    mai, qualunque cosa si cerchi (ROADMAP, import EDF del 2026-12-10, punto (b): cercando «&»
    i nomi mostravano «&amp;amp;»)."""

    def test_cases(self):
        safran = "Safran Electronics & Defense"
        cases = [
            (safran, "&", "Safran Electronics <mark>&amp;</mark> Defense"),
            (safran, " & ", "Safran Electronics <mark>&amp;</mark> Defense"),
            (safran, "amp", "Safran Electronics &amp; Defense"),
            (safran, "&amp", "Safran Electronics &amp; Defense"),
            (safran, "&amp;", "Safran Electronics &amp; Defense"),
            (safran, "", "Safran Electronics &amp; Defense"),
            ("A<B> Ltd", "<", "A<mark>&lt;</mark>B&gt; Ltd"),
            ("A<B> Ltd", "lt", "A&lt;B&gt; <mark>Lt</mark>d"),
            ('Say "Quote" Inc', "quot", 'Say &quot;<mark>Quot</mark>e&quot; Inc'),
            ('Say "Quote" Inc', '"', 'Say <mark>&quot;</mark>Quote<mark>&quot;</mark> Inc'),
            ("AT&T", "t&t", "A<mark>T&amp;T</mark>"),
            ("Leonardo S.p.A.", "leonardo", "<mark>Leonardo</mark> S.p.A."),
            ("Price $1 (x)", "$1 (", "Price <mark>$1 (</mark>x)"),
        ]
        out = run_highlight([[n, q] for n, q, _ in cases])
        for (n, q, exp), (got, _) in zip(cases, out):
            self.assertEqual(got, exp, "highlight(%r, %r)" % (n, q))
            self.assertEqual(broken_pieces(got), [], "highlight(%r, %r)" % (n, q))

    def test_real_names_never_broken(self):
        # su ogni nome vero e per query fatte di simboli e di pezzi del nome, togliendo <mark>
        # resta esattamente il nome con l'escape (niente «&amp;amp;», niente «&<mark>amp</mark>;»)
        names = [n for n in real_names() if n]
        pairs = []
        for n in names:
            for q in ("&", "amp", "&amp", "<", "lt", ">", "gt", "quot", '"', ";", n[:3], n[-4:]):
                pairs.append([n, q])
        out = run_highlight(pairs)
        bad = [(p, got) for p, (got, e) in zip(pairs, out) if unmark(got) != e or broken_pieces(got)]
        self.assertEqual(bad[:10], [], "%d evidenziazioni rompono l'escape" % len(bad))
        self.assertGreater(len(pairs), 10000)


class HighlightNormalized(unittest.TestCase):
    """Parte evidenziata anche per le schede trovate solo con la ricerca normalizzata
    (ROADMAP, import EDF del 2026-12-10, punto (b))."""

    def test_cases(self):
        cases = [
            ("Rolls-Royce Deutschland", "rolls royce", "<mark>Rolls-Royce</mark> Deutschland"),
            ("Université de Bordeaux", "universite", "<mark>Université</mark> de Bordeaux"),
            ("Safran Electronics & Defense", "safran electronics defense",
             "<mark>Safran Electronics &amp; Defense</mark>"),
            ("Safran Electronics & Defense", "electronics & defense",
             "Safran <mark>Electronics &amp; Defense</mark>"),
            ("Safran Electronics Defense", "electronics & defense",
             "Safran <mark>Electronics Defense</mark>"),
            ("D-Orbit", "d orbit", "<mark>D-Orbit</mark>"),
            ("Universite de Bordeaux", "université", "<mark>Universite</mark> de Bordeaux"),
            ("Ørsted A/S", "orsted", "<mark>Ørsted</mark> A/S"),
            ("Kraus Straße GmbH", "strasse", "Kraus <mark>Straße</mark> GmbH"),
            ("Kraus Straße GmbH", "stras", "Kraus <mark>Straß</mark>e GmbH"),
            # «ß» dà «ss»: due corrispondenze sullo stesso carattere, evidenziato una volta sola
            ("Gieß", "s", "Gie<mark>ß</mark>"),
            ("L’Oréal <Test>", "l oreal", "<mark>L’Oréal</mark> &lt;Test&gt;"),
            ("ΟΔΟΣ Α.Ε.", "οδος", "<mark>ΟΔΟΣ</mark> Α.Ε."),
            ("Cafe\u0301 Noir", "cafe noir", "<mark>Cafe\u0301 Noir</mark>"),
            # il testo così com'è vince: «a-» evidenzia solo «a-», non ogni «a»
            ("Alfa-Beta", "a-", "Alf<mark>a-</mark>Beta"),
            ("Thales", "rolls royce", "Thales"),
        ]
        out = run_highlight([[n, q] for n, q, _ in cases])
        for (n, q, exp), (got, _) in zip(cases, out):
            self.assertEqual(got, exp, "highlight(%r, %r)" % (n, q))
            self.assertEqual(broken_pieces(got), [], "highlight(%r, %r)" % (n, q))

    def test_real_names(self):
        # sui nomi veri: ogni pezzo del nome (scritto anche minuscolo, senza accenti e con la
        # punteggiatura come spazio) che la ricerca normalizzata trova ha una parte evidenziata;
        # l'escape resta intero
        names = [n for n in real_names() if n]
        res = run_node({"texts": names})["texts"]
        pairs = []
        for n, nn in zip(names, res):
            if not nn:
                continue
            for len_ in (3, 6, 10):
                for i in range(0, max(1, len(nn) - len_ + 1), 7):
                    q = nn[i:i + len_].strip()
                    if q:
                        pairs.append([n, q])
            pairs.append([n, nn])
        out = run_highlight(pairs)
        nomark = [p for p, (got, _) in zip(pairs, out) if "<mark>" not in got]
        bad = [(p, got) for p, (got, e) in zip(pairs, out) if unmark(got) != e or broken_pieces(got)]
        self.assertGreater(len(pairs), 10000)
        self.assertEqual(nomark[:10], [], "%d ricerche trovate senza parte evidenziata" % len(nomark))
        self.assertEqual(bad[:10], [], "%d evidenziazioni rompono l'escape" % len(bad))


class RouterOldLinks(unittest.TestCase):
    """web/router.js: un link con l'ID che non c'è più e il nome scritto in un'altra forma
    (punteggiatura, accenti, come prima delle rinomine #223 e #224) apre la scheda giusta;
    l'ordine resta ID, nome uguale, nome normalizzato; con più schede dallo stesso nome
    normalizzato nessuna (ROADMAP, import EDF del 2026-12-10, punto (b))."""

    HARNESS = r"""
const fs = require('fs'), vm = require('vm');
const ctx = { window: {}, URLSearchParams, URL, console };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
vm.runInContext('var normSearch = window.normSearch;', ctx);
const src = fs.readFileSync(process.argv[2], 'utf8').replace(/^export /gm, '');
vm.runInContext(src + ';this.resolve = resolve; this.resolveCompare = resolveCompare; this.resolveStored = resolveStored;', ctx);
const reg = [
  { name: 'Rolls-Royce Deutschland Ltd & Co KG', dbEntity: { id: 'IN-0100' } },
  { name: 'Université de Bordeaux', dbEntity: { id: 'IN-0200' } },
  { name: 'Safran Electronics & Defense', dbEntity: { id: 'IN-0300' } },
  { name: 'Safran Electronics Defense', pic: 999 },
  { name: 'Inc', dbEntity: { id: 'IV-0278' } },
  { name: 'Inc.', dbEntity: { id: 'IV-0279' } },
  { name: 'D-Orbit', pic: 123456 },
];
const who = r => r ? r.name : null;
const out = [];
for (const [q, id, name] of JSON.parse(fs.readFileSync(0, 'utf8'))) {
  ctx.window.location = { search: q, href: 'https://x/search.html' + q };
  // resolveStored: stesso ID e nome memorizzati al clic da un'altra pagina
  const store = { 'mitl-entity-pending': id, 'mitl-entity-pendingName': name };
  ctx.sessionStorage = { getItem: k => store[k] ?? null, removeItem: k => { delete store[k]; } };
  out.push([who(ctx.resolve(reg)), who(ctx.resolveCompare(reg)), who(ctx.resolveStored(reg))]);
}
process.stdout.write(JSON.stringify(out));
"""

    def run_router(self, queries):
        node = shutil.which("node")
        self.assertTrue(node, "serve node")
        res = subprocess.run([node, "-e", self.HARNESS, NORM_JS, os.path.join(DOCS, "web", "router.js")],
                             input=json.dumps(queries), capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr[-2000:])
        return json.loads(res.stdout)

    def test_resolve(self):
        from urllib.parse import urlencode

        def q(id_=None, name=None):
            p = {}
            if id_: p["organization"] = id_; p["comparewith"] = id_
            if name: p["organizationName"] = name; p["comparewithName"] = name
            return ["?" + urlencode(p), id_, name]

        rr = "Rolls-Royce Deutschland Ltd & Co KG"
        cases = [
            (q("IN-0100", "qualunque"), rr),                          # l'ID vince
            (q("123456", "Rolls Royce"), "D-Orbit"),                   # PIC
            (q("IN-9999", "rolls-royce deutschland ltd & co kg"), rr), # nome uguale (minuscolo)
            (q("IN-9999", "ROLLS ROYCE DEUTSCHLAND LTD CO KG"), rr),   # link vecchio: punteggiatura
            (q(None, "Rolls Royce Deutschland Ltd. & Co. KG"), rr),
            (q(None, "Universite de Bordeaux"), "Université de Bordeaux"),  # accenti
            # nome uguale prima del normalizzato: due schede con lo stesso nome normalizzato
            (q(None, "Safran Electronics Defense"), "Safran Electronics Defense"),
            (q(None, "Safran Electronics & Defense"), "Safran Electronics & Defense"),
            # solo normalizzato e due schede: nessuna
            (q(None, "SAFRAN ELECTRONICS - DEFENSE"), None),
            (q(None, "inc,"), None),
            (q(None, "&"), None),                                       # normalizzato vuoto
            (q(None, "Rolls"), None),                                   # solo nomi interi
            (q(None, None), None),
        ]
        out = self.run_router([c[0] for c in cases])
        for (qs, exp), (got, got_cmp, got_stored) in zip(cases, out):
            self.assertEqual(got, exp, "resolve %s" % qs[0])
            self.assertEqual(got_cmp, exp, "resolveCompare %s" % qs[0])
            self.assertEqual(got_stored, exp, "resolveStored %s" % qs[0])


if __name__ == "__main__":
    prog = unittest.main(exit=False, verbosity=1)
    sys.exit(0 if prog.result.wasSuccessful() else 1)
