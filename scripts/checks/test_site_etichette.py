#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza browser, delle etichette della scheda di ricerca nelle 4 lingue
(docs/web/app.js, lab() e txN(); docs/web/i18n.js; 2026-12-24).

Le etichette sono scritte in inglese nel codice; la chiave è «lab.» più il testo (labKey). Controlla che:
  1. ogni etichetta di row(), makeCard(), lab(), labText() e dei numeri in alto (l: '…') abbia la sua chiave,
     salvo i nomi propri elencati in PROPRI;
  2. ogni chiave lab.* e org.* ci sia in it, en, fr, es, non vuota e con gli stessi segnaposto {…};
  3. ogni chiave org.* usata da app.js e search.html esista; txN() abbia anche la forma «_one»;
  4. lab() e NA() veri, presi da app.js, diano il testo della lingua scelta e lascino intatti i nomi propri,
     i testi già tradotti e l'escape HTML;
  5. nella mappa (docs/index.html) la data di fondazione di Wikidata sia ridotta all'anno, e in testata e mappa
     sources.infonodes.founded venga prima delle altre fonti (2026-12-25);
  6. ogni chiave map.* e lab.* usata dalla mappa ci sia nelle 4 lingue, con «_one» dove si conta (tCount), e nel
     pannello non resti testo inglese scritto direttamente nel codice (2026-12-24).

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_site_etichette.py
(exit 0 se tutto passa, 1 altrimenti; serve node)
"""
import json, os, re, shutil, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LINGUE = ("it", "en", "fr", "es")
PROPRI = {"PIC", "ISIN", "Wikipedia", "Wikidata", "Crunchbase", "iShares", "Infonodes"}


def read(*p):
    with open(os.path.join(ROOT, "docs", *p), encoding="utf-8") as f:
        return f.read()


APP, I18N, SEARCH, INDEX = read("web", "app.js"), read("web", "i18n.js"), read("search.html"), read("index.html")


def node(code, data=None):
    exe = shutil.which("node")
    if not exe:
        raise AssertionError("node non trovato")
    r = subprocess.run([exe, "-e", code], input=json.dumps(data), capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


def lab_key(s):
    return "lab." + re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


TR = node("const s=JSON.parse(require('fs').readFileSync(0,'utf8'));"
          "process.stdout.write(JSON.stringify(new Function(s.slice(0,s.indexOf('// ── State'))"
          "+';return TRANSLATIONS')()))", I18N)


def etichette(js):
    out = set()
    for pat in (r"\brow\('([^']+)'", r"makeCard\('[^']+', '([^']+)'", r"\blab(?:Text)?\('([^']+)'\)", r"\bl: '([^']+)'",
                r"label: '([^']+)'"):
        out |= set(re.findall(pat, js))
    out |= set(re.findall(r"'([^']+)'", re.search(r"const ORIGIN = \{([^}]*)\}", js).group(1)))
    out |= {x for m in re.findall(r"lab\(\w+ \? '([^']+)' : '([^']+)'\)", js) for x in m}
    return out


class Etichette(unittest.TestCase):
    def test_ogni_etichetta_ha_la_chiave(self):
        lista = etichette(APP)
        self.assertGreater(len(lista), 80, "poche etichette trovate: è cambiato il modo di scriverle?")
        self.assertEqual(sorted(x for x in lista - PROPRI if lab_key(x) not in TR["it"]), [])

    def test_controllo_si_accorge_di_una_mancanza(self):
        self.assertIn("Etichetta nuova", etichette(APP + "\nh += row('Etichetta nuova', NA());"))
        self.assertNotIn(lab_key("Etichetta nuova"), TR["it"])

    def test_quattro_lingue(self):
        chiavi = {k for l in LINGUE for k in TR[l] if k.startswith(("lab.", "org.", "map."))}
        for k in sorted(chiavi):
            segni = set()
            for l in LINGUE:
                self.assertTrue(TR[l].get(k, "").strip(), "%s manca in %s" % (k, l))
                segni.add(tuple(sorted(set(re.findall(r"\{\w+\}", TR[l][k])))))
            if not k.endswith("_one"):
                self.assertEqual(len(segni), 1, "segnaposto diversi in %s" % k)

    def test_chiavi_usate(self):
        usate = set(re.findall(r"\btx\('(org\.[a-z_]+)'", APP))
        usate |= set(re.findall(r"(?:data-i18n=\"|[a-z]:|\bt\(')(org\.[a-z_]+)", SEARCH))
        contate = set(re.findall(r"\btxN\('(org\.[a-z_]+)'", APP))
        self.assertGreaterEqual(len(contate), 4)
        usate |= contate | {k + "_one" for k in contate}
        self.assertEqual(sorted(k for k in usate if k not in TR["it"] and not k.endswith(("org.inv_cat", "org.dtech"))), [])

    def test_funzioni_vere(self):
        esc = re.search(r"^const esc = .*$", APP, re.M).group(0)
        a, b = APP.index("const labKey ="), APP.index("function na(v)")
        tx = re.search(r"^function tx\(.*?^\}", APP, re.M | re.S).group(0)
        code = ("const inp=JSON.parse(require('fs').readFileSync(0,'utf8'));let L='it';"
                "const window={t:(k,v)=>inp[L][k]??inp.it[k]??k};"
                + esc + APP[a:b] + tx +
                ";const out={};for(L of ['it','en','fr','es'])out[L]=[NA(),lab('Founded'),lab('ISIN'),lab('A<b'),lab(lab('Founded')),labText('Database ID')];"
                "process.stdout.write(JSON.stringify(out))")
        r = node(code, TR)
        for l in LINGUE:
            na, f, isin, html, due, attr = r[l]
            self.assertIn(TR[l]["lab.not_available_in_the_source"], na)
            self.assertIn(">" + TR[l]["lab.founded"] + "<", f)
            self.assertEqual((isin, html, due), ("ISIN", "A&lt;b", f))
            self.assertNotIn("<", attr)
        self.assertEqual(len({r[l][0] for l in LINGUE}), 4, "NA() deve seguire la lingua")

    def test_mappa_chiavi(self):
        usate = set(re.findall(r"\bt\('((?:map|lab)\.[a-z_]+)'", INDEX))
        usate |= set(re.findall(r"(?:data-i18n=\"|[a-z]:)(map\.[a-z_]+)", INDEX))
        contate = set(re.findall(r"\btCount\('(map\.[a-z_]+)'", INDEX))
        self.assertGreater(len(contate), 8)
        usate |= contate | {k + "_one" for k in contate}
        self.assertEqual(sorted(k for k in usate if k not in TR["it"]), [])

    def test_mappa_senza_inglese_nel_codice(self):
        a = INDEX.index("function setDefaultPanelContent()")
        js = "\n".join(r for r in INDEX[a:INDEX.index("function drawArcs(")].splitlines() if not r.strip().startswith("//"))
        for parola in ("Investor$", "Portfolio Compan", "total funding", "headquartered", "Capital Flowing", "Open profile",
                       "← Back", "No investments", "est. $", "more</div>", "Organizations", ">From<", ">To<", "Totale<"):
            self.assertNotIn(parola, js)

    def test_mappa_solo_anno(self):
        riga = next(x for x in INDEX.splitlines() if "const founded =" in x)
        self.assertIn("String(wd.inception).slice(0,4)", riga)

    def test_fondazione_prima_la_nostra(self):
        fn = re.search(r"^function foundedYear\(.*?^\}", APP, re.M | re.S).group(0)
        righe = [x.strip() for x in INDEX.splitlines() if re.match(r"\s+const (own|founded) +=", x)]
        self.assertEqual(len(righe), 2)
        code = (fn + ";const mappa=(ent,cb,wd)=>{" + "\n".join(righe) + "\nreturn founded};"
                "const c=[['1946-04-27','1988','1981-01-01'],['unclear','1808','1981-01-01'],[null,'1988','1981-01-01'],"
                "[undefined,'1988',null],[undefined,null,null]];"
                "process.stdout.write(JSON.stringify(c.map(([f,w,b])=>{const e={sources:{infonodes:{founded:f}}},wd={inception:w};"
                "return [foundedYear(e,wd),mappa(e,{founded_date:b},wd)]})))")
        # [testata, mappa]: il nostro anno viene prima; «unclear» non mostra nulla; senza, resta tutto come prima
        self.assertEqual(node(code), [["1946", "1946"], [None, None], ["1988", "1981"], ["1988", "1988"], [None, None]])
        # i quattro numeri in alto (scheda e confronto, aziende e investitori) e la riga del riquadro Infonodes
        self.assertEqual(len(re.findall(r"if \(foundedYear\(e, wd\)\) +stats\.push\(\{ v: foundedYear\(e, wd\), +l: 'Founded'", APP)), 4)
        inf = re.search(r"^function infCardBody\(.*?^\}", APP, re.M | re.S).group(0)
        self.assertIn("inf.founded === 'unclear' ? tx('org.founded_unclear') : esc(inf.founded)", inf)
        self.assertNotIn("l: 'Founded'", "\n".join(r for r in APP.splitlines() if "wd.inception" in r))


if __name__ == "__main__":
    unittest.main(verbosity=2)
