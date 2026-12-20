#!/usr/bin/env python3
"""
import_classifications.py - porta nel database le classificazioni manuali dei fogli (issue #290 e #291).

BOZZA da rivedere nella PR 1 (reference/PIANO-CLASSIFICAZIONI.md), che la sposta in scripts/. Scrive solo due campi di sources.infonodes:
  investor_category  venture_capital | investment_fund | bank | company   (schede con ruolo investor)
  defence_tech       yes | no | unclear                                   (schede IN- di tipo company)
Campo assente = mai valutata. Cella vuota = non importata.

- Riga su una scheda ritirata: il valore passa alla scheda canonica. Giudizi diversi per la stessa scheda: ferma.
- Campo già uguale: niente. Campo già diverso: ferma; con --update due voci di history (tolto, messo).
- Valore non previsto, scheda assente o di tipo sbagliato, valore tolto dal foglio: ferma, con il motivo.
Ogni campo scritto ha una voce history e una validation; source_ref è la riga del CSV, evidence_url il link del
foglio, solo se è un URL http(s).

Uso (dalla radice del repo):
  python3 scripts/import_classifications.py --campo investor_category --csv rawdata/classificazioni/DATA/investitori.csv \\
      --author "..." [--db COPIA] [--rapporto FILE]                     (dry-run: stampa il rapporto e il suo md5)
  ... --apply --rapporto-md5 MD5                                        (scrive solo se il rapporto è quello letto)
"""
import argparse, csv, hashlib, io, json, os, sys
from collections import Counter
from datetime import date
from urllib.parse import urlsplit

RADICE = os.path.dirname(os.path.abspath(__file__))      # sale fino alla radice: funziona in work/ e in scripts/
while not os.path.exists(os.path.join(RADICE, "docs", "data", "database.json")):
    if RADICE == os.path.dirname(RADICE):
        sys.exit("radice del repo non trovata")
    RADICE = os.path.dirname(RADICE)
CAMPI = {
    "investor_category": ("type", "source", "290", {"Venture Capital": "venture_capital", "Bank": "bank",
                                                    "Investment Fund": "investment_fund", "Company": "company"}),
    # "." "," e le note brevi: guardata, senza un sì né un no (NULL nella #291)
    "defence_tech": ("defence_tech", "colonna_M", "291", {"YES": "yes", ".YES": "yes", "NO": "no", ".": "unclear",
                                                         ",": "unclear", "not sure which one": "unclear",
                                                         ". cant access website": "unclear"}),
}


def canonica(E, i):
    """Scheda attiva di arrivo (segue le ritirate in catena); None se non c'è."""
    visti = set()
    while i in E and i not in visti:
        visti.add(i)
        r = [h for h in E[i]["history"] if h.get("action") == "entity_retired"]
        if not r:
            return i
        i = r[-1].get("canonical")
    return None


def url_valido(s):
    u = urlsplit(s)
    return u.scheme in ("http", "https") and bool(u.netloc) and not any(c.isspace() for c in s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campo", required=True, choices=CAMPI)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--author", required=True, help="chi ha giudicato e chi ha approvato (testo pubblico)")
    ap.add_argument("--criterio", default="", help="frase in inglese sul criterio usato (obbligatoria per defence_tech)")
    ap.add_argument("--db", default=os.path.join(RADICE, "docs", "data", "database.json"))
    ap.add_argument("--rapporto")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--rapporto-md5")
    a = ap.parse_args()
    if a.campo == "defence_tech" and not a.criterio.strip():
        ap.error("per defence_tech serve --criterio")
    col, col_link, issue, valori = CAMPI[a.campo]
    db = json.load(io.open(a.db, encoding="utf-8"))
    E = {e["id"]: e for e in db["entities"]}
    rif = "/".join(os.path.abspath(a.csv).split(os.sep)[-3:])
    righe = list(csv.DictReader(io.open(a.csv, encoding="utf-8", newline="")))

    esiti, per_scheda, arrivi = [], {}, {}
    for r in righe:
        i, v = r["id"], r[col].strip()
        dest = canonica(E, i)
        if not v:
            if dest and dest == i and ((E[i]["sources"].get("infonodes") or {}).get(a.campo)):
                arrivi[i] = r      # da guardare in fondo: forse il valore viene da una ritirata
            esiti.append((i, "vuota", ""))
        elif v not in valori:
            esiti.append((i, "FERMA", "valore non previsto: %r" % v))
        elif dest is None:
            esiti.append((i, "FERMA", "scheda assente, o ritirata senza canonica"))
        elif a.campo == "investor_category" and "investor" not in E[dest]["roles"]:
            esiti.append((i, "FERMA", "%s non ha il ruolo investor" % dest))
        elif a.campo == "defence_tech" and not (dest.startswith("IN-") and E[dest]["type"] == "company"):
            esiti.append((i, "FERMA", "%s non è una società IN-" % dest))
        else:
            per_scheda.setdefault(dest, []).append((dest != i, i, valori[v], v, r[col_link].strip()))
    for i in arrivi:
        if i not in per_scheda:
            esiti.append((i, "FERMA", "il database ha un valore, nel foglio non c'è più"))

    scritture = []
    for dest, voci in sorted(per_scheda.items()):
        voci.sort()                       # prima la riga della scheda attiva
        if len({x[2] for x in voci}) > 1:
            esiti.append((dest, "FERMA", "giudizi diversi: " + ", ".join("%s=%s" % (x[1], x[2]) for x in voci)))
            continue
        ora, nuovo = (E[dest]["sources"].get("infonodes") or {}).get(a.campo), voci[0][2]
        doppie = " (anche da %s)" % ", ".join(x[1] for x in voci[1:]) if voci[1:] else ""
        if ora == nuovo:
            esiti.append((dest, "uguale", nuovo + doppie))
        elif ora is not None and not a.update:
            esiti.append((dest, "FERMA", "nel database %s, nel foglio %s: serve --update" % (ora, nuovo)))
        else:
            da = "" if voci[0][1] == dest else " da %s ritirata" % voci[0][1]
            esiti.append((dest, "SCRIVE", "%s -> %s%s%s" % (ora, nuovo, da, doppie)))
            scritture.append((dest, ora, voci[0]))

    testo = "\n".join("\t".join(x) for x in esiti) + "\nautore: %s\ncriterio: %s\n" % (a.author, a.criterio)
    md5 = hashlib.md5(testo.encode("utf-8")).hexdigest()
    if a.rapporto:
        io.open(a.rapporto, "w", encoding="utf-8").write(testo)
    for x in esiti:
        if x[1] == "FERMA":
            print("  FERMA %s: %s" % (x[0], x[2]))
    conti = Counter(x[1] for x in esiti)
    print("%s: %d righe; schede con giudizio %d; %s" % (a.campo, len(righe), len(per_scheda), dict(conti)))
    print("valori da scrivere:", dict(Counter(x[2][2] for x in scritture)))
    print("md5 del rapporto:", md5)
    if not a.apply:
        print("DRY-RUN: niente scritto.")
        return
    if a.rapporto_md5 != md5:
        sys.exit("--rapporto-md5 non corrisponde al rapporto di ora: rileggere il dry-run. Niente scritto.")
    if not scritture:
        print("Niente da scrivere.")
        return

    oggi, f = date.today().isoformat(), "sources.infonodes." + a.campo
    for dest, ora, (_, origine, nuovo, cella, link) in scritture:
        e = E[dest]
        inf = e["sources"].get("infonodes")
        if inf is None:
            inf = e["sources"]["infonodes"] = {}
        ref = "%s#%s" % (rif, origine)
        com = {"author": a.author, "source_ref": ref}
        if url_valido(link):
            com["evidence_url"] = link
        if ora is not None:
            e["history"].append(dict({"date": oggi, "source": "manual", "field": f, "old": ora, "new": None,
                                      "description": "Previous manual classification replaced by a new one"}, **com))
            e["validation"].append(dict({"status": "infonodes_field_removed", "fields_removed": [a.campo],
                                         "description": "%s cleared before a new value" % f, "datestamp": oggi}, **com))
        testo_h = "Manual classification, issue #%s; value in the sheet: '%s'%s.%s" % (
            issue, cella, "" if origine == dest else " on retired card %s" % origine,
            " " + a.criterio.strip() if a.criterio.strip() else "")
        e["history"].append(dict({"date": oggi, "source": "manual", "field": f, "old": None, "new": nuovo,
                                  "description": testo_h}, **com))
        e["validation"].append(dict({"status": "infonodes_field_set", "fields_set": [a.campo],
                                     "description": "%s set from a manual classification (issue #%s)" % (f, issue),
                                     "datestamp": oggi}, **com))
        inf[a.campo] = nuovo
    db["_updated"] = oggi
    io.open(a.db, "w", encoding="utf-8", newline="\n").write(json.dumps(db, indent=2, ensure_ascii=False))
    print("Scritte %d schede in %s" % (len(scritture), a.db))


if __name__ == "__main__":
    main()
