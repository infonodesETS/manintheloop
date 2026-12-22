#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza browser, di due difetti di docs/search.html (2026-12-22,
ROADMAP «Residui della #307»):

  1. Indietro e Avanti (docs/web/router.js): il gestore di popstate ricostruisce la scheda
     chiamando le stesse funzioni dei clic (selectItem → Router.push, openCompare →
     Router.pushCompare, clearSelection → Router.clear). Prima scrivevano una voce nuova
     nella cronologia: al secondo Indietro si restava sulla stessa scheda e Avanti non
     funzionava più. La prova carica il router.js vero con node, con una cronologia finta
     che si comporta come quella del browser (pushState tronca le voci in avanti, back e
     forward lanciano popstate), e ripete A → B → C, Indietro ×2, Avanti ×2, anche col
     confronto e con la pagina vuota; poi l'apertura di un link col confronto
     (Router.restore all'avvio: nessuna voce in più). Controlla anche che app.js passi
     dal router e non scriva la cronologia da solo.
  2. Confronto tra due schede (buildProfileColHtml in docs/web/app.js): un gestore con sole
     quote SEC (The Vanguard Group, IV-0838) mostrava «0 Portfolio». Ora i numeri in alto
     passano da secStats, come l'intestazione della scheda singola (#318). La prova
     controlla nei dati (sola lettura) che il caso esista ancora e nel codice che il
     confronto usi secStats nei due rami e non metta più «Portfolio» se ci sono quote SEC.

Serve node (presente sui runner ubuntu-latest di GitHub). Senza node la prova fallisce.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_site_history.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import json, os, re, shutil, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS = os.path.join(ROOT, "docs")
ROUTER_JS = os.path.join(DOCS, "web", "router.js")
APP_JS = os.path.join(DOCS, "web", "app.js")

# Cronologia finta come quella del browser e un «app» che reagisce a popstate come
# l'init() di app.js: scheda → push, scheda + confronto → push + pushCompare, niente → clear.
HARNESS = r"""
const fs = require('fs'), vm = require('vm');
const entries = [{ state: null, url: 'https://x/search.html' }];
let idx = 0;
const listeners = [];
const history = {
  pushState(state, _t, url) { entries.splice(idx + 1); entries.push({ state, url: String(url) }); idx++; },
  replaceState(state, _t, url) { entries[idx] = { state, url: String(url) }; },
  go(n) {
    const to = idx + n;
    if (to < 0 || to >= entries.length) return;
    idx = to;
    listeners.forEach(f => f({ state: entries[idx].state }));
  },
  back() { this.go(-1); }, forward() { this.go(1); },
  get length() { return entries.length; },
};
const window = {
  get location() { const u = new URL(entries[idx].url); return { href: u.href, search: u.search }; },
  addEventListener(ev, f) { if (ev === 'popstate') listeners.push(f); },
};
const ctx = { window, history, URL, URLSearchParams, console, sessionStorage: { getItem: () => null, removeItem() {} } };
vm.createContext(ctx);
const src = fs.readFileSync(process.argv[1], 'utf8').replace(/^export /gm, '');
vm.runInContext(src + ';this.R = { push, replace, clear, pushCompare, clearCompare, resolve, resolveCompare, onPopState, restore: typeof restore === "function" ? restore : (f => f()) };', ctx);
const R = ctx.R;

const reg = ['A', 'B', 'C', 'D'].map((n, i) => ({ name: 'Scheda ' + n, dbEntity: { id: 'IV-000' + (i + 1) } }));
const byName = n => reg.find(r => r.name === 'Scheda ' + n);
R.onPopState(reg, null, item => {
  const cmp = R.resolveCompare(reg);
  if (item && cmp) { R.push(item); R.pushCompare(item, cmp); }
  else if (item) R.push(item);
  else R.clear();
});
const where = () => {
  const p = new URLSearchParams(window.location.search);
  return (p.get('organization') || '-') + (p.get('comparewith') ? '+' + p.get('comparewith') : '');
};
const out = {};
const steps = JSON.parse(fs.readFileSync(0, 'utf8'));
for (const [name, seq] of Object.entries(steps)) {
  // ogni scenario riparte da una cronologia nuova
  entries.splice(0, entries.length, { state: null, url: 'https://x/search.html' }); idx = 0;
  const log = [];
  for (const s of seq) {
    if (s === 'back') history.back();
    else if (s === 'fwd') history.forward();
    else if (s === 'clear') R.clear();
    else if (s.startsWith('load:')) {          // apertura di un link: replace, poi il confronto
      const [a, b] = s.slice(5).split('+');
      const u = new URL('https://x/search.html');
      u.searchParams.set('organization', byName(a).dbEntity.id);
      if (b) u.searchParams.set('comparewith', byName(b).dbEntity.id);
      entries[idx].url = u.href;               // l'URL del link è già quello giusto
      R.replace(byName(a));
      if (b) R.restore(() => R.pushCompare(byName(a), byName(b)));
    }
    // tasto Compare con A già aperta: openCompare → solo pushCompare
    else if (s.includes('+')) { const [a, b] = s.split('+'); R.pushCompare(byName(a), byName(b)); }
    else R.push(byName(s));
    log.push(where());
  }
  out[name] = { log, length: history.length };
}
process.stdout.write(JSON.stringify(out));
"""


def run_history(steps):
    node = shutil.which("node")
    if not node:
        raise AssertionError("serve node")
    res = subprocess.run([node, "-e", HARNESS, ROUTER_JS], input=json.dumps(steps),
                         capture_output=True, text=True, timeout=60)
    if res.returncode != 0:
        raise AssertionError(res.stderr[-2000:])
    return json.loads(res.stdout)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def function_body(js, name):
    """Testo di «function name(» fino alla prossima funzione di primo livello."""
    m = re.search(r"^function %s\(.*?(?=^function |^async function |^// ──)" % re.escape(name), js, re.S | re.M)
    if not m:
        raise AssertionError("%s manca in app.js" % name)
    return m.group(0)


class BackForward(unittest.TestCase):
    def test_tre_schede(self):
        out = run_history({"s": ["A", "B", "C", "back", "back", "fwd", "fwd", "back"]})["s"]
        self.assertEqual(out["log"], ["IV-0001", "IV-0002", "IV-0003",
                                      "IV-0002", "IV-0001", "IV-0002", "IV-0003", "IV-0002"])
        self.assertEqual(out["length"], 4, "Indietro e Avanti non devono aggiungere voci")

    def test_confronto(self):
        out = run_history({"s": ["A", "A+B", "C", "back", "back", "fwd", "fwd"]})["s"]
        self.assertEqual(out["log"], ["IV-0001", "IV-0001+IV-0002", "IV-0003",
                                      "IV-0001+IV-0002", "IV-0001", "IV-0001+IV-0002", "IV-0003"])
        self.assertEqual(out["length"], 4)

    def test_pagina_vuota(self):
        out = run_history({"s": ["A", "clear", "B", "back", "back", "back", "fwd", "fwd", "fwd"]})["s"]
        self.assertEqual(out["log"], ["IV-0001", "-", "IV-0002", "-", "IV-0001", "-",
                                      "IV-0001", "-", "IV-0002"])
        self.assertEqual(out["length"], 4)

    def test_clic_dopo_indietro(self):
        # un clic nuovo dopo Indietro scrive ancora una voce e tronca quelle in avanti
        out = run_history({"s": ["A", "B", "back", "D", "back", "fwd"]})["s"]
        self.assertEqual(out["log"], ["IV-0001", "IV-0002", "IV-0001", "IV-0004", "IV-0001", "IV-0004"])
        self.assertEqual(out["length"], 3)

    def test_link_col_confronto(self):
        # apertura di ?organization=A&comparewith=B: una sola voce; Indietro esce dalla pagina
        out = run_history({"s": ["load:A+B", "C", "back"]})["s"]
        self.assertEqual(out["log"], ["IV-0001+IV-0002", "IV-0003", "IV-0001+IV-0002"])
        self.assertEqual(out["length"], 2, "l'avvio col confronto non deve aggiungere una voce")


class AppWiring(unittest.TestCase):
    def test_app_passa_dal_router(self):
        js = read(APP_JS)
        self.assertNotIn("history.pushState", js, "app.js scrive la cronologia solo con router.js")
        self.assertNotIn("history.replaceState", js)
        self.assertIn("Router.onPopState(", js)
        # all'avvio il confronto già nell'URL si apre senza voce nuova
        self.assertRegex(js, r"Router\.restore\(openCompare\)")

    def test_router_popstate_in_restore(self):
        js = read(ROUTER_JS)
        m = re.search(r"export function onPopState\(.*?\n\}", js, re.S)
        self.assertTrue(m)
        self.assertIn("restore(", m.group(0))


class CompareSec(unittest.TestCase):
    def test_caso_nei_dati(self):
        db = json.load(open(os.path.join(DOCS, "data", "database.json"), encoding="utf-8"))
        ids = {e["id"]: e["name"] for e in db["entities"]}
        self.assertEqual(ids.get("IV-0838"), "The Vanguard Group")
        rels = db["relationships"]
        inv = [r for r in rels if r.get("source") == "IV-0838" and r.get("type") == "investment"]
        own = [r for r in rels if r.get("source") == "IV-0838" and r.get("type") == "ownership"]
        self.assertEqual(inv, [], "Vanguard non ha investimenti Crunchbase: il caso «0 Portfolio»")
        self.assertGreater(len(own), 0, "Vanguard ha quote SEC")

    def test_confronto_usa_secStats(self):
        body = function_body(read(APP_JS), "buildProfileColHtml")
        stats = body[body.index("let statsHtml"):body.index("const cards")]
        inv, comp = stats.split("} else {", 1)
        self.assertIn("secStats(e?.id)", inv, "ramo investitore del confronto senza quote SEC")
        self.assertIn("secStats(e?.id)", comp, "ramo società del confronto senza quote SEC")
        # «Portfolio» solo se non ci sono quote SEC, come nella scheda singola
        self.assertNotRegex(inv, r"const stats = \[\s*\{ v: portfolio\.length, l: 'Portfolio' \}")
        self.assertRegex(inv, r"sec\.length \? \[\.\.\.sec\] : \[\{ v: portfolio\.length, l: 'Portfolio' \}\]")
        self.assertRegex(comp, r"dualRolePortfolio && !sec\.length")


if __name__ == "__main__":
    sys.exit(0 if unittest.main(exit=False).result.wasSuccessful() else 1)
