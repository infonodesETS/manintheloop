#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza browser, del Paese di una scheda (docs/web/countries.js):
ordine delle fonti e blocco iShares come ultima scelta (2026-12-23).

Fa girare con node il file vero del sito, caricato in un contesto vm, e controlla:
  1. casi singoli: infonodes, edf, wikidata e, con useHeadquarters, la sede Crunchbase hanno la
     precedenza su iShares; iShares vale solo se le altre fonti non danno un Paese; voci iShares con
     Paesi diversi danno null, con grafie diverse dello stesso Paese danno quel Paese; voci vuote,
     lista vuota e blocco assente non danno errore;
  2. sui dati veri di docs/data/database.json (sola lettura): ogni `location` iShares è riconosciuta
     da normalizeCountry e ha un codice in WD_TO_ISO; il blocco iShares non cambia mai il Paese delle
     schede che lo hanno da un'altra fonte; chi ha solo iShares, con voci concordi, ha un Paese.

Serve node (presente sui runner ubuntu-latest di GitHub). Senza node la prova fallisce.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_site_paese.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import json, os, shutil, subprocess, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COUNTRIES_JS = os.path.join(ROOT, "docs", "web", "countries.js")
DB_PATH = os.path.join(ROOT, "docs", "data", "database.json")

HARNESS = r"""
const fs = require('fs'), vm = require('vm');
const ctx = {};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx, { filename: 'countries.js' });
const M = ctx.MITL, inp = JSON.parse(fs.readFileSync(0, 'utf8'));
const both = s => [M.entityCountry({ sources: s }), M.entityCountry({ sources: s }, { useHeadquarters: true })];
process.stdout.write(JSON.stringify({
  countries: inp.sources.map(both),
  locations: inp.locations.map(l => { const c = M.normalizeCountry(l); return [c, M.WD_TO_ISO[c] || null]; }),
}));
"""


def run(sources, locations=()):
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node non trovato: serve per provare il codice JavaScript del sito")
    res = subprocess.run([node, "-e", HARNESS, COUNTRIES_JS], capture_output=True, text=True, timeout=120,
                         input=json.dumps({"sources": list(sources), "locations": list(locations)}))
    if res.returncode != 0:
        raise RuntimeError("node è uscito con %d: %s" % (res.returncode, res.stderr[-3000:]))
    return json.loads(res.stdout)


def ish(*locations):
    return [{"etf_ticker": "T%d" % i, "location": l} for i, l in enumerate(locations)]


class Casi(unittest.TestCase):
    # (descrizione, sources, Paese senza useHeadquarters, Paese con useHeadquarters)
    CASI = [
        ("solo iShares", {"ishares": ish("United States")}, "United States", "United States"),
        ("altre fonti presenti ma senza Paese",
         {"infonodes": None, "edf": None, "wikidata": {"country": None}, "crunchbase": {"headquarters": None},
          "ishares": ish("Japan")}, "Japan", "Japan"),
        ("infonodes prima di iShares", {"infonodes": {"country": "Italy"}, "ishares": ish("Japan")}, "Italy", "Italy"),
        ("edf prima di iShares", {"edf": {"country": "France"}, "ishares": ish("Japan")}, "France", "France"),
        ("wikidata prima di iShares", {"wikidata": {"country": "Canada"}, "ishares": ish("Japan")}, "Canada", "Canada"),
        ("la sede Crunchbase, se letta, prima di iShares",
         {"crunchbase": {"headquarters": "Toronto, Ontario, Canada"}, "ishares": ish("Japan")}, "Japan", "Canada"),
        ("infonodes prima di edf, wikidata e sede Crunchbase",
         {"infonodes": {"country": "Italy"}, "edf": {"country": "France"}, "wikidata": {"country": "Spain"},
          "crunchbase": {"headquarters": "Toronto, Ontario, Canada"}}, "Italy", "Italy"),
        ("edf prima di wikidata e sede Crunchbase",
         {"edf": {"country": "France"}, "wikidata": {"country": "Spain"},
          "crunchbase": {"headquarters": "Toronto, Ontario, Canada"}}, "France", "France"),
        ("wikidata prima della sede Crunchbase",
         {"wikidata": {"country": "Spain"}, "crunchbase": {"headquarters": "Toronto, Ontario, Canada"}}, "Spain", "Spain"),
        ("più voci concordi", {"ishares": ish("China", "China")}, "China", "China"),
        ("grafie diverse dello stesso Paese",
         {"ishares": ish("Korea (South)", "South Korea")}, "South Korea", "South Korea"),
        ("voci discordi", {"ishares": ish("United States", "Canada")}, None, None),
        ("voci discordi, la prima ripetuta", {"ishares": ish("Canada", "Japan", "Canada")}, None, None),
        ("una voce senza location", {"ishares": ish(None, "Qatar", "")}, "Qatar", "Qatar"),
        ("lista vuota", {"ishares": []}, None, None),
        ("blocco null", {"ishares": None}, None, None),
        ("nessuna fonte", {}, None, None),
    ]

    def test_ordine_delle_fonti(self):
        got = run([c[1] for c in self.CASI])["countries"]
        for (desc, _, senza, con), (g_senza, g_con) in zip(self.CASI, got):
            with self.subTest(desc):
                self.assertEqual(g_senza, senza, "senza useHeadquarters")
                self.assertEqual(g_con, con, "con useHeadquarters")


class Codici(unittest.TestCase):
    def test_codici_iso(self):
        got = run([], ["Qatar", "Korea (South)", "People's Republic of China"])["locations"]
        self.assertEqual(got, [["Qatar", 634], ["South Korea", 410], ["China", 156]])


class DatiVeri(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(DB_PATH, encoding="utf-8") as f:
            entities = json.load(f)["entities"]
        cls.cards = [e for e in entities if (e.get("sources") or {}).get("ishares")]
        cls.locations = sorted({b["location"] for e in cls.cards for b in e["sources"]["ishares"] if b.get("location")})
        full = [e["sources"] for e in cls.cards]
        senza = [{k: v for k, v in s.items() if k != "ishares"} for s in full]
        solo = [{"ishares": s["ishares"]} for s in full]
        out = run(full + senza + solo, cls.locations)
        n = len(full)
        cls.full, cls.senza, cls.solo = (out["countries"][i * n:(i + 1) * n] for i in range(3))
        cls.recognised = out["locations"]

    def test_location_riconosciute(self):
        self.assertTrue(self.locations)
        for loc, (country, iso) in zip(self.locations, self.recognised):
            self.assertTrue(country, "location iShares non riconosciuta: %r" % loc)
            self.assertTrue(iso, "location iShares senza codice in WD_TO_ISO: %r (%s)" % (loc, country))

    def test_ishares_solo_se_manca_altro(self):
        usate = 0
        for e, full, senza, solo in zip(self.cards, self.full, self.senza, self.solo):
            for i, vista in enumerate(("senza useHeadquarters", "con useHeadquarters")):
                self.assertEqual(full[i], senza[i] or solo[i], "%s, %s" % (e["id"], vista))
            paesi = {b.get("location") for b in e["sources"]["ishares"]} - {None, ""}
            if len(paesi) == 1:
                self.assertTrue(full[0], "%s: ha solo %s ma nessun Paese" % (e["id"], paesi))
                usate += not senza[0]
        self.assertGreater(usate, 0, "nessuna scheda prende il Paese da iShares: la prova non prova niente")


if __name__ == "__main__":
    unittest.main(verbosity=1)
