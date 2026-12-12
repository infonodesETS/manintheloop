#!/usr/bin/env python3
"""
Prova automatica, senza rete, dei gruppi di `riga_documento` delle `ownership` SEC fra due release (difetti D3, D4 e
D6 della revisione di Antonioli, 2026-12-12): scripts/import_sec_ownership.py, il controllo dei gruppi in
scripts/validate.py e il raggruppamento del sito (ownGroupKey/ownGroup in docs/web/app.js, eseguito con node).

Usa la radice finta di test_import_sec_note.py (copia dello script, release e tabelle finte in una cartella
temporanea). Non legge né scrive docs/data/database.json, rawdata/ o work/ del repo.

Casi:
  1. D4 (caso 3 di Antonioli, Karp in Palantir): un titolare con tre classi sulla stessa riga del documento; nella
     release dopo cambia solo la Class F. L'import aggiorna `release` solo sulla F (S5, regole 2 e 4), ma il sito
     tiene le tre classi nello stesso gruppo («(all classes)» resta) e validate.py le confronta ancora: una
     `pct_voti` diversa messa a mano sulla F viene rifiutata;
  2. D3 (caso 1 di Antonioli, FOX): una classe del gruppo scende sotto il 5% ed esce (current: false). Tiene
     `riga_documento` (da dove veniva), ma non sta più nel gruppo delle correnti, né per il sito né per validate.py;
     validate.py passa, e rifiuta invece una quota corrente rimasta sola nel suo gruppo;
  2b-2d. D3 sulle quote uscite: F esce e nella stessa release cambiano i voti di A e B (validate passa, la F non si
     confronta con loro); A e F escono insieme con `release` diverse (stesso gruppo nel sito e in validate.py, che
     rifiuta una `pct_voti` diversa fra le due); F esce, rientra ed esce di nuovo con A (conta l'ultima uscita);
  3. D6: il report non stampa i conteggi di S4 della release 2026-10-17 (546 e 25) per un'altra release; per una
     release che si chiama 2026-10-17 li confronta con quelli trovati.

Serve node (presente sui runner ubuntu-latest di GitHub). Senza node la prova fallisce.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_import_sec_gruppi.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import importlib.util, json, pathlib, re, shutil, subprocess, tempfile, unittest

QUI = pathlib.Path(__file__).resolve().parent
ROOT = QUI.parents[1]
APP_JS = ROOT / "docs" / "web" / "app.js"

_spec = importlib.util.spec_from_file_location("test_import_sec_note", QUI / "test_import_sec_note.py")
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)

# Il pezzo di app.js che raggruppa le quote: dal commento sopra il gruppo alla fine di ownGroup()
_src = APP_JS.read_text(encoding="utf-8")
_m = re.search(r"// righe della stessa riga del documento.*?\nfunction ownGroup\(rel\) \{.*?\n\}\n", _src, re.S)
GRUPPI_JS = _m.group(0) if _m else ""

HARNESS = r"""
const fs = require('fs'), vm = require('vm');
const DB = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const ctx = { DB };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[2], 'utf8') + '\nthis.ownGroup = ownGroup;', ctx);
const out = {};
for (const r of DB.relationships) if (r.type === 'ownership') out[r.id] = ctx.ownGroup(r).map(x => x.id).sort();
process.stdout.write(JSON.stringify(out));
"""

RD = "INTC-oltre5-2"
KARP = {  # classe -> (azioni, percentuale): i numeri della riga 406-408 di PLTR, su un'azienda finta
    "Class A Common Stock": ("6432258", ""),
    "Class B Common Stock": ("86907993", "64.0"),
    "Class F Common Stock": ("335000", "33.3"),
}


def righe_karp(**cambia):
    """Tre righe della stessa riga del documento (titolare BlackRock finto, voti 11,4); cambia={classe: (azioni, pct, voti)}."""
    out = []
    for cl, (az, pct) in KARP.items():
        az, pct, voti = cambia.get(cl, (az, pct, "11.4"))
        out.append(base.riga("INTC", "BlackRock", "E0002", cl, az, pct, voti=voti, rd=RD))
    return out


def per_classe(db):
    return {r["classe"]: r for r in db["relationships"] if r["type"] == "ownership"}


class ProvaGruppi(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not GRUPPI_JS:
            raise AssertionError("non trovo il raggruppamento delle quote (ownGroup) in docs/web/app.js")
        if not shutil.which("node"):
            raise AssertionError("serve node per provare il raggruppamento del sito")

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.r = base.Radice(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def apply_ok(self, nome):
        p = self.r.lancia(nome)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p

    def gruppi_sito(self, db):
        d = pathlib.Path(self._tmp.name)
        (d / "gruppi.js").write_text(GRUPPI_JS, encoding="utf-8")
        (d / "harness.js").write_text(HARNESS, encoding="utf-8")
        (d / "sito.json").write_text(json.dumps(db, ensure_ascii=False), encoding="utf-8")
        p = subprocess.run(["node", str(d / "harness.js"), str(d / "gruppi.js"), str(d / "sito.json")],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def valida_db(self, db):
        p = pathlib.Path(self._tmp.name) / "caso.json"
        p.write_text(json.dumps(db, ensure_ascii=False), encoding="utf-8")
        return base.valida(p)

    # 1
    def test_d4_cambia_una_classe_sola(self):
        self.r.release("2027-01-01", righe_karp(), con_nota=False)
        self.apply_ok("2027-01-01")
        self.r.release("2027-02-01", righe_karp(**{"Class F Common Stock": ("999999", "33.3", "11.4")}), con_nota=False)
        p = self.apply_ok("2027-02-01")
        self.assertIn("1 cambiate", p.stdout)
        db = self.r.leggi()
        q = per_classe(db)
        a, b, f = (q[c] for c in KARP)
        # l'import non cambia: `release` nuova solo sulla quota cambiata (S5, regole 2 e 4)
        self.assertEqual(f["release"], "2027-02-01")
        self.assertEqual((a["release"], b["release"]), ("2027-01-01", "2027-01-01"))
        self.assertEqual({a["riga_documento"], b["riga_documento"], f["riga_documento"]}, {RD})
        # il sito tiene le tre classi insieme: la F ha ancora «(all classes)»
        g = self.gruppi_sito(db)
        tutti = sorted([a["id"], b["id"], f["id"]])
        self.assertEqual(g[f["id"]], tutti)
        self.assertEqual(g[a["id"]], tutti)
        codice, out = base.valida(self.r.db)
        self.assertEqual(codice, 0, out)
        # validate.py confronta ancora la F con la A e la B
        f["pct_voti"] = 12.0
        codice, out = self.valida_db(db)
        self.assertEqual(codice, 1, out)
        self.assertIn(f"riga_documento {RD} (current): pct_voti differs inside the group", out)

    # 2
    def test_d3_quota_uscita_tiene_il_campo(self):
        self.r.release("2027-01-01", righe_karp(), con_nota=False)
        self.apply_ok("2027-01-01")
        self.r.release("2027-02-01", righe_karp(**{"Class F Common Stock": ("335000", "1.0", "")}), con_nota=False)
        p = self.apply_ok("2027-02-01")
        self.assertIn("0 cambiate, 1 scomparse", p.stdout)
        db = self.r.leggi()
        q = per_classe(db)
        a, b, f = (q[c] for c in KARP)
        self.assertIs(f["current"], False)
        self.assertEqual(f["riga_documento"], RD)            # tiene il campo: da dove veniva (S5, regola 3)
        self.assertEqual(f["history"][-1]["field"], "current")
        self.assertEqual((a["release"], b["release"], f["release"]), ("2027-01-01",) * 3)
        g = self.gruppi_sito(db)
        self.assertEqual(g[a["id"]], sorted([a["id"], b["id"]]))   # la storica non sta con le correnti
        self.assertEqual(g[f["id"]], [f["id"]])
        codice, out = base.valida(self.r.db)
        self.assertEqual(codice, 0, out)
        # una quota corrente sola nel suo gruppo è un errore (il campo si mette solo su gruppi di due o più righe)
        b["riga_documento"] = "INTC-oltre5-9"
        codice, out = self.valida_db(db)
        self.assertEqual(codice, 1, out)
        self.assertIn("riga_documento INTC-oltre5-9 (current): the only current row of its group", out)

    def assert_stesso_gruppo(self, db, quote, etichetta):
        """Le quote stanno nello stesso gruppo per il sito e per validate.py (una pct_voti diversa messa a mano su una
        sola fa fallire validate con l'etichetta del gruppo)."""
        ids = sorted(x["id"] for x in quote)
        g = self.gruppi_sito(db)
        for x in quote:
            self.assertEqual(g[x["id"]], ids)
        quote[0]["pct_voti"] = 99.0
        codice, out = self.valida_db(db)
        self.assertEqual(codice, 1, out)
        self.assertIn(f"riga_documento {RD} ({etichetta}): pct_voti differs inside the group", out)

    # 2b: F esce e nella stessa release cambiano i voti delle correnti: la storica non si confronta con loro
    def test_d3_uscita_con_voti_cambiati(self):
        self.r.release("2027-01-01", righe_karp(), con_nota=False)
        self.apply_ok("2027-01-01")
        self.r.release("2027-02-01", righe_karp(**{"Class A Common Stock": ("6432258", "", "10.0"),
                                                   "Class B Common Stock": ("86907993", "64.0", "10.0"),
                                                   "Class F Common Stock": ("335000", "1.0", "")}), con_nota=False)
        p = self.apply_ok("2027-02-01")
        self.assertIn("2 cambiate, 1 scomparse", p.stdout)
        q = per_classe(self.r.leggi())
        a, b, f = (q[c] for c in KARP)
        self.assertEqual((a["pct_voti"], b["pct_voti"], f["pct_voti"], f["current"]), (10.0, 10.0, 11.4, False))
        codice, out = base.valida(self.r.db)
        self.assertEqual(codice, 0, out)
        g = self.gruppi_sito(self.r.leggi())
        self.assertEqual(g[a["id"]], sorted([a["id"], b["id"]]))
        self.assertEqual(g[f["id"]], [f["id"]])

    # 2c: due quote escono insieme con `release` diverse (la F era cambiata prima): stesso gruppo
    def test_d3_uscita_insieme_con_release_diverse(self):
        self.r.release("2027-01-01", righe_karp(), con_nota=False)
        self.apply_ok("2027-01-01")
        self.r.release("2027-02-01", righe_karp(**{"Class F Common Stock": ("999999", "33.3", "11.4")}), con_nota=False)
        self.apply_ok("2027-02-01")
        sotto = ("1", "1.0", "")
        self.r.release("2027-03-01", righe_karp(**{"Class A Common Stock": sotto, "Class F Common Stock": sotto}), con_nota=False)
        p = self.apply_ok("2027-03-01")
        self.assertIn("1 cambiate, 2 scomparse", p.stdout)   # B resta sola e perde il campo
        db = self.r.leggi()
        q = per_classe(db)
        a, b, f = (q[c] for c in KARP)
        self.assertEqual((a["current"], f["current"], b["current"]), (False, False, True))
        self.assertEqual((a["release"], f["release"]), ("2027-01-01", "2027-02-01"))
        self.assertNotIn("riga_documento", b)
        codice, out = base.valida(self.r.db)
        self.assertEqual(codice, 0, out)
        self.assert_stesso_gruppo(db, [a, f], "left in 2027-03-01")

    # 2d: la F esce, rientra ed esce di nuovo insieme alla A: conta l'ultima uscita, non la prima
    def test_d3_uscita_dopo_rientro(self):
        sotto = ("1", "1.0", "")
        self.r.release("2027-01-01", righe_karp(), con_nota=False)
        self.apply_ok("2027-01-01")
        self.r.release("2027-02-01", righe_karp(**{"Class F Common Stock": sotto}), con_nota=False)
        self.assertIn("0 cambiate, 1 scomparse", self.apply_ok("2027-02-01").stdout)
        self.r.release("2027-03-01", righe_karp(), con_nota=False)
        self.assertIn("1 cambiate, 0 scomparse", self.apply_ok("2027-03-01").stdout)   # la F rientra
        self.r.release("2027-04-01", righe_karp(**{"Class A Common Stock": sotto, "Class F Common Stock": sotto}), con_nota=False)
        self.assertIn("1 cambiate, 2 scomparse", self.apply_ok("2027-04-01").stdout)
        db = self.r.leggi()
        q = per_classe(db)
        a, b, f = (q[c] for c in KARP)
        uscite_f = [h["release"] for h in f["history"] if h["field"] == "current" and h["new"] is False]
        self.assertEqual(uscite_f, ["2027-02-01", "2027-04-01"])
        self.assertEqual((a["current"], f["current"]), (False, False))
        codice, out = base.valida(self.r.db)
        self.assertEqual(codice, 0, out)
        self.assert_stesso_gruppo(db, [a, f], "left in 2027-04-01")

    # 3
    def test_d6_conteggi_s4(self):
        self.r.release("2027-01-01", righe_karp() + [base.SOTTO()], con_nota=False)
        p = self.r.lancia("2027-01-01", apply=False)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertNotIn("546", p.stdout)
        self.assertIn("Soglia S4 sulla release 2027-01-01: 3 importate", p.stdout)
        self.assertIn("e 1 scartate", p.stdout)
        self.r.release("2026-10-17", righe_karp(), con_nota=False)
        p = self.r.lancia("2026-10-17", apply=False)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Attese da S4 per la release 2026-10-17: 546 importate", p.stdout)
        self.assertIn("trovate: 3 e 0 -> DIVERSE", p.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
