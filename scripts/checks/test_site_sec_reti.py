#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza browser, delle quote SEC >=5% nella rete (docs/networks.html)
e nella mappa (docs/index.html), issue #307 (2026-12-22).

Fa girare con node il codice vero delle pagine: il file condiviso docs/web/sec-stakes.js e lo script
principale di ciascuna pagina, caricati in un contesto vm con un documento finto (nessun disegno:
la prova chiama solo le funzioni che preparano i dati e l'indirizzo). Legge docs/data/database.json
in sola lettura e controlla:
  1. rete: con l'interruttore acceso BlackRock (IV-0077) e The Vanguard Group (IV-0838) hanno i loro
     archi `sec` verso le società (tante quante le loro quote attuali); investitori, investimenti,
     progetti e partecipazioni EDF sono gli stessi a interruttore acceso e spento, e gli investimenti
     di «tutte le entità» sono quelli del database; spento, nessun arco `sec`;
  2. una quota con current: false non diventa un arco (né nella rete né nella mappa);
  3. mappa: archi tra Paesi propri (mapState.secArcData), con Stati Uniti → Francia; gli archi e i
     numeri degli investimenti sono identici a quelli di un database senza quote SEC;
  4. indirizzo: `sec=0` solo con l'interruttore spento, lettura del parametro all'apertura, pushState
     al cambio dell'interruttore (reference/CONVENZIONI-SITO.md); nella sezione EDF il parametro non c'è
     e le quote non si vedono;
  5. testi: le chiavi `sec.*` e quelle della scheda usate dalle due pagine esistono nelle 4 lingue di
     docs/web/i18n.js, con un testo diverso dalla chiave; le due pagine caricano web/sec-stakes.js
     prima del loro script;
  6. singolare con 1 (revisione di Maldini, 2026-12-22): righe dei numeri della rete e testi dell'arco
     della mappa nelle 4 lingue, con 1 e con 2;
  7. conteggi degli attori (decisione del coordinatore, 2026-12-22): «entities» e la legenda «Actors»
     (Companies, Institutions, Investor / Fund, Gov Agencies) sono gli stessi a interruttore acceso e
     spento; chi compare solo per le quote SEC si conta nella riga propria (secOnlyCount).

Serve node (presente sui runner ubuntu-latest di GitHub). Senza node la prova fallisce.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_site_sec_reti.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS = os.path.join(ROOT, "docs")
DB_PATH = os.path.join(DOCS, "data", "database.json")

# Contesto vm con un documento finto: abbastanza per caricare le pagine senza disegnare nulla.
# fetch non risponde mai, così init() delle pagine resta ferma e la prova chiama le funzioni da sé.
HARNESS = r"""
const fs = require('fs'), vm = require('vm');
const [docs, page, search, dbPath, testFile] = process.argv.slice(1);
const ctx = {};
ctx.window = ctx;
ctx.console = console;
ctx.URL = URL; ctx.URLSearchParams = URLSearchParams;
ctx.setTimeout = () => 0; ctx.clearTimeout = () => {};
ctx.fetch = () => new Promise(() => {});
const els = {};
function mkEl(id) {
  const cls = new Set();
  const e = { id, dataset: {}, children: [], textContent: '', innerHTML: '', value: '', checked: false,
    style: { setProperty(k, v) { this[k] = v; } },
    classList: { add: (...a) => a.forEach(x => cls.add(x)), remove: (...a) => a.forEach(x => cls.delete(x)),
                 toggle: (x, f) => (f ?? !cls.has(x)) ? cls.add(x) : cls.delete(x), contains: x => cls.has(x) },
    addEventListener() {}, appendChild(c) { this.children.push(c); }, setAttribute(k, v) { this[k] = v; },
    getAttribute(k) { return this[k] ?? null; }, querySelector: () => null, querySelectorAll: () => [],
    closest: () => null, getBoundingClientRect: () => ({}) };
  return e;
}
ctx.document = { getElementById: id => (els[id] ||= mkEl(id)), createElement: t => mkEl(t),
  addEventListener() {}, querySelectorAll: () => [], querySelector: () => null,
  documentElement: mkEl('html'), body: mkEl('body'), referrer: '' };
ctx.__els = els;
const loc = { href: 'http://127.0.0.1/' + page + search };
Object.defineProperty(loc, 'search', { get() { return new URL(this.href).search; } });
Object.defineProperty(loc, 'pathname', { get() { return new URL(this.href).pathname; } });
Object.defineProperty(loc, 'origin', { get() { return new URL(this.href).origin; } });
ctx.location = loc;
ctx.__history = [];
ctx.history = { state: null,
  pushState(s, _, u)    { this.state = s; loc.href = new URL(String(u), loc.href).href; ctx.__history.push(['push', loc.search]); },
  replaceState(s, _, u) { this.state = s; loc.href = new URL(String(u), loc.href).href; ctx.__history.push(['replace', loc.search]); } };
const store = () => { const m = new Map(); return { getItem: k => m.has(k) ? m.get(k) : null, setItem: (k, v) => m.set(k, String(v)), removeItem: k => m.delete(k) }; };
ctx.sessionStorage = store(); ctx.localStorage = store();
ctx.navigator = { language: 'en-US', languages: ['en-US'] };
ctx.addEventListener = () => {};
ctx.getComputedStyle = () => ({ getPropertyValue: () => '' });
ctx.matchMedia = () => ({ matches: false });
vm.createContext(ctx);
const run = (file) => vm.runInContext(fs.readFileSync(file, 'utf8'), ctx, { filename: file });
for (const f of ['web/countries.js', 'web/search-normalize.js', 'web/sec-stakes.js', 'web/i18n.js']) {
  const p = docs + '/' + f;
  if (fs.existsSync(p)) run(p);
}
// Script principale della pagina: il primo <script> senza src che contiene la funzione cercata.
const html = fs.readFileSync(docs + '/' + page, 'utf8');
const marker = page === 'networks.html' ? 'function buildElements' : 'function buildMapView';
const main = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]).find(s => s.includes(marker));
vm.runInContext(main, ctx, { filename: page });
ctx.__db = () => JSON.parse(fs.readFileSync(dbPath, 'utf8'));
ctx.__done = (out) => { process.stdout.write(JSON.stringify(out)); };
vm.runInContext(fs.readFileSync(testFile, 'utf8'), ctx, { filename: 'prova.js' });
"""

NETWORK_TEST = r"""
(async () => {
  const out = {};
  fetch = () => Promise.resolve({ json: async () => __db() });
  await loadData();
  out.hasSecStakes = typeof secStakes !== 'undefined';
  const sum = r => ({ investorCount: r.investorCount, invEdgeCount: r.invEdgeCount, projectCount: r.projectCount,
                      edfEdgeCount: r.edfEdgeCount, secEdgeCount: r.secEdgeCount || 0,
                      entityCount: r.entityCount, typeCounts: r.typeCounts || null, secOnlyCount: r.secOnlyCount || 0,
                      sec: r.elements.filter(x => x.data.etype === 'sec').length });
  const secOf = (r, id) => r.elements.filter(x => x.data.etype === 'sec' && x.data.source === id).length;
  out.views = {};
  for (const c of ['United States', 'France', 'Italy', '__all__']) {
    const off = buildElements(c, false, true, false);
    const on  = buildElements(c, false, true, true);
    const edfOn = buildElements(c, true, false, true);
    out.views[c] = { off: sum(off), on: sum(on), edfOff: sum(buildElements(c, true, false, false)), edfOn: sum(edfOn),
      blackrock: secOf(on, 'IV-0077'), vanguard: secOf(on, 'IV-0838'),
      kinds: [...new Set(on.elements.filter(x => !x.data.source && x.data.id.startsWith('PER-')).map(x => x.data.kind))] };
  }
  // quota passata: la prima di BlackRock diventa current: false (e ogni sua riga sulla stessa società)
  const db2 = __db();
  const first = db2.relationships.find(r => r.type === 'ownership' && r.source === 'IV-0077');
  db2.relationships.forEach(r => { if (r.type === 'ownership' && r.source === first.source && r.target === first.target) r.current = false; });
  fetch = () => Promise.resolve({ json: async () => db2 });
  entityMap = {};
  await loadData();
  out.pastTarget = first.target;
  const past = buildElements('__all__', false, true, true);
  out.blackrockPast = secOf(past, 'IV-0077');
  out.pastEdge = past.elements.some(x => x.data.etype === 'sec' && x.data.source === 'IV-0077' && x.data.target === first.target);
  // indirizzo
  out.section = NET_SECTION;
  out.readOn = readParams().sec;
  const chk = document.getElementById('chk-sec');
  chk.checked = false; pushURL('Italy', false, true, null, null);
  out.urlOff = location.search;
  chk.checked = true;  pushURL('Italy', false, true, null, null);
  out.urlOn = location.search;
  out.lastCall = __history[__history.length - 1][0];
  location.href = 'http://127.0.0.1/networks.html?country=Italy&edf=0&inv=1&sec=0';
  out.readOff = readParams().sec;
  // righe dei numeri con 1 e con 2, nelle 4 lingue
  out.stats = {};
  document.getElementById('chk-sec').checked = true;
  for (const lang of ['it', 'en', 'fr', 'es']) {
    _currentLang = lang;
    const row = n => { updateStats({ secEdgeCount: n, secHolderCount: n, secOnlyCount: n, typeCounts: {} });
                       return document.getElementById('net-stats').innerHTML; };
    out.stats[lang] = { one: row(1), two: row(2) };
  }
  _currentLang = 'it';
  __done(out);
})().catch(e => { process.stdout.write(JSON.stringify({ error: String(e && e.stack || e) })); });
"""

NETWORK_EDF_TEST = r"""
(async () => {
  const out = { section: NET_SECTION };
  fetch = () => Promise.resolve({ json: async () => __db() });
  await loadData();
  document.getElementById('chk-sec').checked = true;
  out.secOn = typeof secOn === 'function' ? secOn() : null;
  pushURL('France', true, false, null, null);
  out.url = location.search;
  __done(out);
})().catch(e => { process.stdout.write(JSON.stringify({ error: String(e && e.stack || e) })); });
"""

MAP_TEST = r"""
(async () => {
  const out = {};
  out.showSecAtLoad = mapState.showSec;
  const db = __db();
  buildMapView(db);
  out.arcData = mapState.arcData;
  out.liveInvCount = mapState.liveInvCount;
  out.secArcData = mapState.secArcData || null;
  out.secStakes = (mapState.secStakes || []).length;
  // stesso database senza quote SEC: archi e numeri degli investimenti devono restare uguali
  const noSec = __db();
  noSec.relationships = noSec.relationships.filter(r => r.type !== 'ownership');
  buildMapView(noSec);
  out.arcDataNoSec = mapState.arcData;
  out.liveInvCountNoSec = mapState.liveInvCount;
  // quota passata
  const past = __db();
  const us = MITL.WD_TO_ISO['United States'], fr = MITL.WD_TO_ISO['France'];
  out.us = us; out.fr = fr;
  past.relationships.forEach(r => { if (r.type === 'ownership') r.current = false; });
  buildMapView(past);
  out.secArcsAllPast = (mapState.secArcData || []).length;
  // indirizzo
  buildMapView(__db());
  mapState.showSec = false; pushMapState({ country: 840, countryname: 'United States' });
  out.urlOff = location.search;
  mapState.showSec = true;  pushMapState({ country: 840, countryname: 'United States' });
  out.urlOn = location.search;
  out.hasToggle = typeof setSecVisible === 'function';
  if (out.hasToggle) {
    setSecVisible(false);
    out.toggleCall = __history[__history.length - 1];
    out.toggleState = history.state;
    setSecVisible(true);
    out.toggleCallOn = __history[__history.length - 1];
  }
  out.arcTexts = {};
  for (const lang of ['it', 'en', 'fr', 'es']) {
    _currentLang = lang;
    out.arcTexts[lang] = typeof secArcHead === 'function' ? {
      head1: secArcHead('Australia', 'Canada', 1, 1), head2: secArcHead('Australia', 'Canada', 2, 3),
      total1: secArcTotal(1, 'Australia', 'Canada'), total2: secArcTotal(2, 'Australia', 'Canada') } : null;
  }
  _currentLang = 'it';
  mapState.mode = 'edf'; mapState.showSec = false; pushMapState({});
  out.urlEdf = location.search;
  __done(out);
})().catch(e => { process.stdout.write(JSON.stringify({ error: String(e && e.stack || e) })); });
"""

MAP_OFF_TEST = r"""
__done({ showSecAtLoad: mapState.showSec });
"""

I18N_TEST = r"""
__done({ langs: Object.fromEntries(Object.entries(TRANSLATIONS).map(([l, d]) => [l, d])) });
"""


def run_page(page, search, test_js):
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node non trovato: serve per provare il codice JavaScript del sito")
    with tempfile.TemporaryDirectory() as tmp:
        tf = os.path.join(tmp, "prova.js")
        with open(tf, "w", encoding="utf-8") as f:
            f.write(test_js)
        res = subprocess.run([node, "-e", HARNESS, DOCS, page, search, DB_PATH, tf],
                             capture_output=True, text=True, timeout=300)
    if res.returncode != 0:
        raise RuntimeError("node è uscito con %d: %s" % (res.returncode, res.stderr[-3000:]))
    if not res.stdout:
        raise RuntimeError("nessun risultato da node: %s" % res.stderr[-3000:])
    out = json.loads(res.stdout)
    if "error" in out:
        raise AssertionError("errore nel codice della pagina: " + out["error"])
    return out


def load_db():
    with open(DB_PATH, encoding="utf-8") as f:
        db = json.load(f)
    retired = {e["id"] for e in db["entities"]
               if any(h.get("action") == "entity_retired" for h in e.get("history") or [])}
    ids = {e["id"] for e in db["entities"]} - retired
    rels = [r for r in db["relationships"] if r["source"] in ids and r["target"] in ids]
    return ids, rels


def current_targets(rels, holder):
    return {r["target"] for r in rels
            if r["type"] == "ownership" and r["source"] == holder and r.get("current") is not False}


def read(rel):
    with open(os.path.join(DOCS, rel), encoding="utf-8") as f:
        return f.read()


class Rete(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = run_page("networks.html", "?edf=0&inv=1", NETWORK_TEST)
        cls.ids, cls.rels = load_db()

    def test_archi_blackrock_vanguard(self):
        tutte = self.out["views"]["__all__"]
        bk = len(current_targets(self.rels, "IV-0077"))
        vg = len(current_targets(self.rels, "IV-0838"))
        self.assertGreater(bk, 100, "BlackRock ha più di 100 quote SEC nei dati")
        self.assertGreater(vg, 50, "The Vanguard Group ha più di 50 quote SEC nei dati")
        self.assertEqual(tutte["blackrock"], bk, "tutte le entità: un arco sec per ogni società di BlackRock")
        self.assertEqual(tutte["vanguard"], vg, "tutte le entità: un arco sec per ogni società di Vanguard")
        # BlackRock ha sede negli Stati Uniti: nella vista del suo Paese ci sono tutte le sue quote (entranti e uscenti)
        self.assertEqual(self.out["views"]["United States"]["blackrock"], bk)
        self.assertGreater(self.out["views"]["United States"]["vanguard"], 0)

    def test_investimenti_invariati(self):
        n_inv = sum(1 for r in self.rels if r["type"] == "investment")
        self.assertEqual(self.out["views"]["__all__"]["on"]["invEdgeCount"], n_inv,
                         "tutte le entità: gli investimenti sono quelli del database, senza le quote SEC")
        for c, v in self.out["views"].items():
            for k in ("investorCount", "invEdgeCount", "projectCount", "edfEdgeCount"):
                self.assertEqual(v["on"][k], v["off"][k], "%s: %s cambia con le quote SEC" % (c, k))
                self.assertEqual(v["edfOn"][k], v["edfOff"][k], "%s (EDF): %s cambia con le quote SEC" % (c, k))
            self.assertEqual(v["off"]["sec"], 0, "%s: interruttore spento, nessun arco sec" % c)
            self.assertEqual(v["off"]["secEdgeCount"], 0)
            self.assertEqual(v["on"]["sec"], v["on"]["secEdgeCount"], "%s: il numero delle quote è quello degli archi" % c)
        self.assertGreater(self.out["views"]["United States"]["on"]["secEdgeCount"], 0)

    def test_attori_invariati(self):
        for c, v in self.out["views"].items():
            self.assertEqual(v["on"]["entityCount"], v["off"]["entityCount"], "%s: entities cambia con le quote SEC" % c)
            on, off = dict(v["on"]["typeCounts"]), dict(v["off"]["typeCounts"])
            on.pop("person", None); self.assertFalse(off.pop("person", 0))
            self.assertEqual(on, off, "%s: la legenda Actors cambia con le quote SEC" % c)
            self.assertEqual(v["off"]["secOnlyCount"], 0)
        self.assertGreater(self.out["views"]["__all__"]["on"]["secOnlyCount"], 0,
                           "chi compare solo per le quote SEC ha la sua riga")

    def test_singolare(self):
        attese = {
            "it": ("1</span> quota SEC ≥5%<", "1</span> detentore di quote SEC ≥5%<", "2</span> quote SEC ≥5%<", "2</span> detentori di quote SEC ≥5%<"),
            "en": ("1</span> SEC stake ≥5%<", "1</span> holder of SEC stakes ≥5%<", "2</span> SEC stakes ≥5%<", "2</span> holders of SEC stakes ≥5%<"),
            "fr": ("1</span> participation SEC ≥5 %<", "1</span> détenteur de participations", "2</span> participations SEC ≥5 %<", "2</span> détenteurs de participations"),
            "es": ("1</span> participación SEC ≥5 %<", "1</span> titular de participaciones", "2</span> participaciones SEC ≥5 %<", "2</span> titulares de participaciones"),
        }
        for lang, (l1, h1, l2, h2) in attese.items():
            one, two = self.out["stats"][lang]["one"] + "<", self.out["stats"][lang]["two"] + "<"
            for x in (l1, h1):
                self.assertIn(x, one, "%s, con 1: %s" % (lang, one))
            for x in (l2, h2):
                self.assertIn(x, two, "%s, con 2: %s" % (lang, two))
            self.assertEqual(one.count("<br>"), 2, "tre righe: quote, detentori, soggetti in più")

    def test_persone(self):
        kinds = self.out["views"]["__all__"]["kinds"]
        self.assertEqual(kinds, ["person"], "le persone (PER-) sono nodi di tipo person")

    def test_quota_passata(self):
        bk = len(current_targets(self.rels, "IV-0077"))
        self.assertEqual(self.out["blackrockPast"], bk - 1, "una quota con current: false non diventa un arco")
        self.assertFalse(self.out["pastEdge"])

    def test_indirizzo(self):
        self.assertEqual(self.out["section"], "investimenti")
        self.assertTrue(self.out["readOn"], "senza parametro l'interruttore è acceso")
        self.assertFalse(self.out["readOff"], "sec=0 spegne l'interruttore")
        self.assertIn("sec=0", self.out["urlOff"])
        self.assertNotIn("sec=", self.out["urlOn"], "acceso: nessun parametro sec")
        self.assertEqual(self.out["lastCall"], "push", "il cambio dell'interruttore usa pushState")


class ReteSezioneEdf(unittest.TestCase):
    def test_edf(self):
        out = run_page("networks.html", "?edf=1&inv=0&sec=0", NETWORK_EDF_TEST)
        self.assertEqual(out["section"], "edf")
        self.assertIs(out["secOn"], False, "nella sezione EDF le quote SEC non si vedono")
        self.assertNotIn("sec=", out["url"], "nella sezione EDF il parametro sec non c'è")


class Mappa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = run_page("index.html", "?mode=investment", MAP_TEST)

    def test_archi_sec(self):
        arcs = self.out["secArcData"]
        self.assertTrue(arcs, "la mappa ha archi propri per le quote SEC")
        pair = [a for a in arcs if a["src"] == self.out["us"] and a["tgt"] == self.out["fr"]]
        self.assertEqual(len(pair), 1, "c'è l'arco SEC Stati Uniti → Francia")
        self.assertGreaterEqual(pair[0]["weight"], 1)
        self.assertTrue(all(a["src"] != a["tgt"] for a in arcs))
        self.assertEqual(self.out["secArcsAllPast"], 0, "quote tutte passate: nessun arco SEC")

    def test_investimenti_invariati(self):
        key = lambda a: (a["src"], a["tgt"])
        self.assertEqual(sorted(self.out["arcData"], key=key), sorted(self.out["arcDataNoSec"], key=key),
                         "gli archi degli investimenti non cambiano con le quote SEC")
        self.assertEqual(self.out["liveInvCount"], self.out["liveInvCountNoSec"])

    def test_indirizzo(self):
        self.assertTrue(self.out["showSecAtLoad"], "senza parametro l'interruttore è acceso")
        self.assertIn("sec=0", self.out["urlOff"])
        self.assertNotIn("sec=", self.out["urlOn"])
        self.assertNotIn("sec=", self.out["urlEdf"], "nella sezione EDF il parametro sec non c'è")
        self.assertTrue(self.out["hasToggle"])
        self.assertEqual(self.out["toggleCall"][0], "push", "il cambio dell'interruttore usa pushState")
        self.assertIn("sec=0", self.out["toggleCall"][1])
        self.assertIs(self.out["toggleState"]["sec"], False)
        self.assertNotIn("sec=", self.out["toggleCallOn"][1])

    def test_singolare(self):
        attese = {
            "it": ("(1 detentore · 1 quota)", "(2 detentori · 3 quote)", "1 quota SEC ≥5% tra", "2 quote SEC ≥5% tra"),
            "en": ("(1 holder · 1 stake)", "(2 holders · 3 stakes)", "1 SEC stake ≥5% between", "2 SEC stakes ≥5% between"),
            "fr": ("(1 détenteur · 1 participation)", "(2 détenteurs · 3 participations)", "1 participation SEC ≥5 % entre", "2 participations SEC ≥5 % entre"),
            "es": ("(1 titular · 1 participación)", "(2 titulares · 3 participaciones)", "1 participación SEC ≥5 % entre", "2 participaciones SEC ≥5 % entre"),
        }
        for lang, (h1, h2, t1, t2) in attese.items():
            x = self.out["arcTexts"][lang]
            self.assertIsNotNone(x, "secArcHead e secArcTotal mancano")
            self.assertIn(h1, x["head1"]); self.assertIn(h2, x["head2"])
            self.assertTrue(x["total1"].startswith(t1), x["total1"]); self.assertTrue(x["total2"].startswith(t2), x["total2"])

    def test_parametro_all_apertura(self):
        out = run_page("index.html", "?country=840&sec=0", MAP_OFF_TEST)
        self.assertIs(out["showSecAtLoad"], False, "sec=0 nell'indirizzo spegne l'interruttore")


class Testi(unittest.TestCase):
    def test_chiavi_nelle_4_lingue(self):
        langs = run_page("networks.html", "?edf=0&inv=1", I18N_TEST)["langs"]
        self.assertEqual(sorted(langs), ["en", "es", "fr", "it"])
        used = set()
        for page in ("networks.html", "index.html"):
            src = read(page)
            used |= set(re.findall(r"""\bt\(\s*'((?:sec|org)\.[a-z_]+)'""", src))
            counted = set(re.findall(r"""\btCount\(\s*'((?:sec|org)\.[a-z_]+)'""", src))
            used |= counted | {k + "_one" for k in counted}
            used |= set(re.findall(r"""data-i18n="((?:sec|org)\.[a-z_]+)\"""", src))
        self.assertIn("sec.toggle", used)
        self.assertIn("sec.legend", used)
        for key in sorted(used):
            for lang, d in langs.items():
                self.assertIn(key, d, "%s manca in %s" % (key, lang))
                self.assertTrue(d[key] and d[key] != key, "%s vuota in %s" % (key, lang))

    def test_script_caricato(self):
        for page in ("networks.html", "index.html"):
            src = read(page)
            i = src.find('<script src="web/sec-stakes.js"></script>')
            self.assertGreater(i, 0, "%s non carica web/sec-stakes.js" % page)
            marker = "function buildElements" if page == "networks.html" else "function buildMapView"
            self.assertLess(i, src.find(marker), "%s: web/sec-stakes.js va caricato prima dello script" % page)


if __name__ == "__main__":
    unittest.main(verbosity=1)
