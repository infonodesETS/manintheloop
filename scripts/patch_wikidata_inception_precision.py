#!/usr/bin/env python3
"""
patch_wikidata_inception_precision.py - riscrive SOLO sources.wikidata.inception delle schede attive che hanno
ancora AAAA-01-01, scritto da enrich_wikidata.py prima del 2026-12-22 (#338), quando la precisione di Wikidata era
ignorata (ROADMAP, «Residui del 2026-12-13», punto 2). Dry-run di default.

Per ogni scheda attiva con inception AAAA-01-01 legge P571 del suo QID dalle risposte grezze di wbgetentities
(una cartella di file JSON) e classifica:
  a  un solo P571 non deprecato, precisione 11 (o più), stessa data: 1° gennaio vero, nessun cambio;
  b  un solo P571 non deprecato, precisione 9 o 10, stesso anno: nuovo valore AAAA o AAAA-MM
     (format_time_value di enrich_wikidata.py, controllato con get_best_claim_value);
  c  tutto il resto, NON toccato: più valori P571 non deprecati, P571 assente o senza valore, anno diverso,
     precisione 8 o meno, QID mancante, reindirizzato o assente dalle risposte, e le schede con una cautela
     scritta in ROADMAP (Sirene, QID di gruppo) quando risulterebbero b.

Con --apply, per ogni scheda b: sources.wikidata.inception cambia; una voce history[]
{field: "sources.wikidata.inception", old, new, source: "wikidata", author: AUTHOR}; nessuna voce validation[]
(stesso dato scritto in un'altra forma, UPDATE_PROTOCOL «Spelling of a value»); retrieved_at e il resto del blocco
invariati; _updated = oggi. Non tocca altre schede, altri campi, relazioni. Idempotente: una seconda corsa non trova
più casi b. Senza casi b il database non viene riscritto.

Rete: nessuna per default. Con --fetch scarica prima da Wikidata (wbgetentities, lotti di 50, pausa fra i lotti) i
QID delle schede interessate e salva le risposte grezze nella cartella --raw, che deve essere vuota o non esistere.

Uso (dalla radice del repo):
    python3 scripts/patch_wikidata_inception_precision.py --raw CARTELLA [--report esiti.csv] [--apply] [--db PATH]
    python3 scripts/patch_wikidata_inception_precision.py --raw CARTELLA_NUOVA --fetch [--report esiti.csv]
Dopo --apply: python3 scripts/validate.py
"""
import argparse, csv, glob, importlib.util, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import date

AUTHOR = "patch_wikidata_inception_precision.py"
TODAY = date.today().isoformat()
HERE = os.path.dirname(os.path.abspath(__file__))
API = "https://www.wikidata.org/w/api.php"
USER_AGENT = "infonodes-refactoringDB/1.0 (https://github.com/infonodesETS/manintheloop)"

# Cautele scritte in ROADMAP.md («Wikidata, elementi creati dai dati Sirene»): non riscritte qui.
CAUTION = {
    "IN-0808": "ROADMAP: QID points to a French SAS, check before any --force",
    "IN-0694": "ROADMAP: QID of the French group, check before any --force",
    "IN-1079": "ROADMAP: QID of the French group, check before any --force",
}
for _s in ("IN-0497", "IN-0673", "IN-0697", "IN-0702", "IN-0707", "IN-0842", "IN-1134", "IN-1143"):
    CAUTION[_s] = "ROADMAP: Sirene card, P571 = French registration date to deprecate on Wikidata"

FIELDS = ["id", "qid", "nome", "valore_prima", "valore_wikidata", "precisione", "esito", "motivo", "nuovo_valore"]


def load_enrich():
    """enrich_wikidata.py caricato dal percorso (funziona anche con python3 -I)."""
    spec = importlib.util.spec_from_file_location("enrich_wikidata", os.path.join(HERE, "enrich_wikidata.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def retired(e):
    return any(h.get("action") == "entity_retired" for h in e.get("history") or [])


def targets(db):
    """Schede attive con sources.wikidata.inception = AAAA-01-01, nell'ordine del database."""
    out = []
    for e in db["entities"]:
        inc = ((e.get("sources") or {}).get("wikidata") or {}).get("inception")
        if isinstance(inc, str) and re.fullmatch(r"\d{4}-01-01", inc) and not retired(e):
            out.append(e)
    return out


def fetch(qids, raw_dir, sleep=time.sleep):
    """Scarica i QID (wbgetentities, claims|info|labels) e salva lotto-NN.json e lotto-NN.richiesta.json."""
    os.makedirs(raw_dir, exist_ok=True)
    for n, i in enumerate(range(0, len(qids), 50), 1):
        chunk = qids[i:i + 50]
        url = API + "?" + urllib.parse.urlencode({"action": "wbgetentities", "ids": "|".join(chunk),
                                                  "props": "claims|info|labels", "languages": "en",
                                                  "format": "json"})
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}),
                                    timeout=60) as r:
            body = r.read()
        with open(os.path.join(raw_dir, f"lotto-{n:02d}.json"), "wb") as f:
            f.write(body)
        with open(os.path.join(raw_dir, f"lotto-{n:02d}.richiesta.json"), "w", encoding="utf-8") as f:
            json.dump({"url": url, "qids": chunk, "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, f, indent=2)
        print(f"  lotto {n}: {len(chunk)} QID, {len(body)} byte")
        if i + 50 < len(qids):
            sleep(3)


def load_raw(raw_dir):
    """Entità delle risposte grezze ({qid: entità}) e rinvii ({da: a})."""
    ents, redirect = {}, {}
    for fn in sorted(glob.glob(os.path.join(raw_dir, "*.json"))):
        if fn.endswith(".richiesta.json"):
            continue
        with open(fn, encoding="utf-8") as f:
            data = json.load(f)
        for k, v in (data.get("entities") or {}).items():
            if "redirects" in v:
                redirect[v["redirects"]["from"]] = v["redirects"]["to"]
            ents[k] = v
    return ents, redirect


def classify(e, ents, redirect, ew):
    """Riga del rapporto per la scheda e, con esito a/b/c e il valore Wikidata letto."""
    wd = e["sources"]["wikidata"]
    old = wd["inception"]
    qid = e.get("wikidata_id")
    row = {"id": e["id"], "qid": qid or "", "nome": e.get("name"), "valore_prima": old, "valore_wikidata": "",
           "precisione": "", "esito": "c", "motivo": "", "nuovo_valore": "", "_time": None}

    def done(esito, motivo):
        row["esito"], row["motivo"] = esito, motivo
        return row

    if not qid:
        return done("c", "QID mancante")
    if qid in redirect:
        return done("c", f"QID reindirizzato a {redirect[qid]}")
    ent = ents.get(qid)
    if ent is None:
        return done("c", "QID non presente nelle risposte grezze")
    if "missing" in ent:
        return done("c", "QID inesistente su Wikidata (missing)")
    claims = ent.get("claims") or {}
    stmts = claims.get("P571", [])
    live = [s for s in stmts if s.get("rank") != "deprecated"]
    depr = len(stmts) - len(live)
    vals = []
    for s in live:
        sn = s.get("mainsnak", {})
        if sn.get("snaktype") == "value":
            v = sn["datavalue"]["value"]
            vals.append(f"{v.get('time')}|p{v.get('precision')}|{s.get('rank')}")
    row["valore_wikidata"] = "; ".join(vals)
    if not live:
        return done("c", "P571 assente" + (f" ({depr} solo deprecati)" if depr else ""))
    if len(live) > 1:
        return done("c", f"più valori P571 non deprecati ({len(live)})")
    sn = live[0].get("mainsnak", {})
    if sn.get("snaktype") != "value":
        return done("c", f"P571 senza valore ({sn.get('snaktype')})")
    v = sn["datavalue"]["value"]
    prec = v.get("precision")
    row["precisione"] = prec
    row["_time"] = v.get("time")
    new = ew.format_time_value(v)
    if ew.get_best_claim_value(claims, "P571", {}) != new:
        return done("c", "valore diverso da quello di get_best_claim_value")
    note = f"; {depr} valore deprecato ignorato" if depr else ""
    if not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", new) or new[:4] != old[:4]:
        return done("c", f"anno diverso o formato inatteso: Wikidata {new!r}{note}")
    if isinstance(prec, int) and prec >= 11:
        if new == old:
            extra = f"; scheda con cautela ({CAUTION[e['id']]}), nessun cambio comunque" if e["id"] in CAUTION else ""
            return done("a", "precisione giorno, stessa data" + note + extra)
        return done("c", f"precisione giorno ma data diversa: {new!r}{note}")
    if prec in (9, 10):
        row["nuovo_valore"] = new
        if e["id"] in CAUTION:
            return done("c", f"{CAUTION[e['id']]} (Wikidata darebbe {new!r}){note}")
        return done("b", f"precisione {prec}: {old} -> {new}{note}")
    return done("c", f"precisione {prec} non prevista{note}")


def history_entry(qid, old, new, time_value, prec):
    return {
        "date": TODAY,
        "source": "wikidata",
        "author": AUTHOR,
        "field": "sources.wikidata.inception",
        "old": old,
        "new": new,
        "description": (f"Inception rewritten by the precision of P571 on Wikidata ({qid}, time {time_value}, "
                        f"precision {prec}): the previous value had been written as YYYY-01-01 by "
                        f"enrich_wikidata.py before 2026-12-22, when the precision was ignored. Only this field "
                        f"changed; the rest of the block and its retrieved_at are unchanged. Raw Wikidata answer "
                        f"read on {TODAY}."),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="patch_wikidata_inception_precision.py", allow_abbrev=False,
        description="Rewrite only sources.wikidata.inception (YYYY-01-01 written before 2026-12-22) by the "
                    "precision of P571 on Wikidata. Dry-run unless --apply.")
    ap.add_argument("--raw", required=True, help="folder with the raw wbgetentities answers (JSON)")
    ap.add_argument("--fetch", action="store_true",
                    help="download the answers from Wikidata into --raw first (the folder must be empty or new)")
    ap.add_argument("--report", default=None, help="write the classification of every card to this CSV")
    ap.add_argument("--apply", action="store_true", help="write the database (default: dry-run)")
    ap.add_argument("--db", default=os.path.join(os.path.dirname(HERE), "docs", "data", "database.json"))
    a = ap.parse_args(argv)
    if not os.path.isfile(a.db):
        ap.error(f"--db: database file not found: {a.db}")

    ew = load_enrich()
    with open(a.db, encoding="utf-8") as f:
        db = json.load(f)
    cards = targets(db)
    print(f"Schede attive con inception AAAA-01-01: {len(cards)}")

    if a.fetch:
        if os.path.isdir(a.raw) and os.listdir(a.raw):
            ap.error(f"--fetch: la cartella {a.raw} non è vuota")
        qids = []
        for e in cards:
            if e.get("wikidata_id") and e["wikidata_id"] not in qids:
                qids.append(e["wikidata_id"])
        print(f"Scarico {len(qids)} QID da Wikidata in {a.raw}")
        fetch(qids, a.raw)
    elif not os.path.isdir(a.raw):
        ap.error(f"--raw: folder not found: {a.raw}")

    ents, redirect = load_raw(a.raw)
    rows, count = [], {"a": 0, "b": 0, "c": 0}
    for e in cards:
        row = classify(e, ents, redirect, ew)
        rows.append(row)
        count[row["esito"]] += 1
        if row["esito"] == "b":
            print(f"  b {e['id']} {row['qid']}: {row['valore_prima']} -> {row['nuovo_valore']}")
            if a.apply:
                wd = e["sources"]["wikidata"]
                e["history"].append(history_entry(row["qid"], wd["inception"], row["nuovo_valore"],
                                                  row["_time"], row["precisione"]))
                wd["inception"] = row["nuovo_valore"]
        elif row["esito"] == "c":
            print(f"  c {e['id']} {row['qid']}: {row['motivo']}")
    print(f"Esiti: a={count['a']} b={count['b']} c={count['c']}")

    if a.report:
        with open(a.report, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        print(f"Rapporto: {a.report}")

    if not a.apply:
        print("DRY RUN: nessuna scrittura. Aggiungere --apply per scrivere.")
    elif count["b"]:
        db["_updated"] = TODAY
        with open(a.db, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)
        print(f"Scritto {a.db}: {count['b']} schede. Dopo: python3 scripts/validate.py")
    else:
        print("Nessun caso b: database non scritto.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
