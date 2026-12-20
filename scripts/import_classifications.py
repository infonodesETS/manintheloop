#!/usr/bin/env python3
"""
import_classifications.py - porta nel database le classificazioni manuali dei fogli (issue #290 e #291;
reference/PIANO-CLASSIFICAZIONI.md). Dry-run di default.

Scrive solo due campi di sources.infonodes, sulle schede attive:
  investor_category  venture_capital | investment_fund | bank | company | public_body   (schede IV- e IN- con ruolo investor)
  defence_tech       yes | no | unclear                                                 (schede IN- di tipo company)
Campo assente = mai valutata (per un investitore: la voce generica "investor"). Cella vuota = non importata.
La categoria si legge solo dalla colonna del giudizio: nessun valore è dedotto da altre colonne.

- Riga su una scheda ritirata: il valore passa alla scheda canonica.
- Più righe con lo stesso giudizio per una scheda: evidence_url e source_ref sono della prima riga con un link valido
  (prima quella della scheda attiva); le altre righe, con i loro link, stanno nella descrizione.
- Campo già uguale: niente. Campo diverso: serve --update, che scrive due voci di history (tolto, messo).
- Righe FERME: valore non previsto, scheda assente o di tipo sbagliato, giudizi diversi per la stessa scheda, valore
  diverso senza --update, valore che è nel database ma non più nel foglio. Con una riga ferma --apply non scrive
  niente: si corregge il foglio (o si aggiunge --update) e si rifà il dry-run. Per un giudizio tolto dal foglio non
  basta: prima si toglie dal database con clear_classifications.py (UPDATE_PROTOCOL.md, Manual classifications).
Ogni campo scritto ha una voce di history e una di validation; source_ref è la riga del CSV, evidence_url il link del
foglio, solo se è un URL http(s) (un altro testo non si scrive e il rapporto lo dice).

Il rapporto contiene tutto ciò che verrà scritto (testi pubblici compresi): si legge quello, e --apply scrive solo se
il suo md5 è ancora lo stesso.

Uso (dalla radice del repo; il CSV sta in una cartella classificazioni/AAAA-MM-GG/):
  python3 scripts/import_classifications.py --campo investor_category --csv rawdata/classificazioni/DATA/investitori.csv \\
      --author "..." [--criterio "..."] [--update] [--db COPIA] [--rapporto FILE]
  lo stesso comando con --apply --rapporto-md5 MD5
Dopo: python3 scripts/validate.py
"""
import argparse, csv, hashlib, io, json, os, re, sys
from collections import Counter
from datetime import date
from urllib.parse import urlsplit

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# campo -> (colonna del giudizio, colonna del link, issue, testo della cella -> valore). I valori sono gli stessi di
# CLASSIFICATIONS in validate.py (lo controlla scripts/checks/test_import_classifications.py)
CAMPI = {
    "investor_category": ("type", "source", "290", {"Venture Capital": "venture_capital", "Bank": "bank",
                                                    "Investment Fund": "investment_fund", "Company": "company",
                                                    "Public Body": "public_body"}),
    # "." "," e le note brevi: guardata, senza un sì né un no (NULL nella #291)
    "defence_tech": ("defence_tech", "colonna_M", "291", {"YES": "yes", ".YES": "yes", "NO": "no", ".": "unclear",
                                                         ",": "unclear", "not sure which one": "unclear",
                                                         ". cant access website": "unclear"}),
}


def ritirata(e):
    return any(h.get("action") == "entity_retired" for h in e["history"])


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
    try:
        u = urlsplit(s)
    except ValueError:
        return False
    return u.scheme in ("http", "https") and bool(u.netloc) and not any(c.isspace() for c in s)


def valore_ora(e, campo):
    return (e["sources"].get("infonodes") or {}).get(campo)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campo", required=True, choices=CAMPI)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--author", required=True, help="chi ha giudicato e chi ha approvato (testo pubblico)")
    ap.add_argument("--criterio", default="", help="frase in inglese sul criterio usato (obbligatoria per defence_tech)")
    ap.add_argument("--db", default=os.path.join(RADICE, "docs", "data", "database.json"))
    ap.add_argument("--rapporto", help="file in cui il dry-run scrive il rapporto (con --apply non viene riscritto)")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--rapporto-md5")
    a = ap.parse_args()
    autore, criterio = a.author.strip(), a.criterio.strip()
    if not autore:
        ap.error("--author non può essere vuoto")
    if a.campo == "defence_tech" and not criterio:
        ap.error("per defence_tech serve --criterio")
    # il percorso finisce in source_ref, che è pubblico: solo la forma prevista
    rif = "/".join(os.path.abspath(a.csv).split(os.sep)[-3:])
    if not re.fullmatch(r"classificazioni/\d{4}-\d{2}-\d{2}/[\w-]+\.csv", rif):
        sys.exit("ERRORE: il CSV deve stare in una cartella classificazioni/AAAA-MM-GG/ (trovato %s)." % rif)
    col, col_link, issue, valori = CAMPI[a.campo]
    with io.open(a.db, encoding="utf-8") as f:
        db = json.load(f)
    E = {e["id"]: e for e in db["entities"]}
    with io.open(a.csv, "rb") as f:
        grezzo = f.read()
    lettore = csv.DictReader(io.StringIO(grezzo.decode("utf-8"), newline=""))
    mancanti = [c for c in ("id", "name", col, col_link) if c not in (lettore.fieldnames or [])]
    if mancanti:
        sys.exit("ERRORE: nel CSV mancano le colonne %s: è il foglio giusto per %s?" % (mancanti, a.campo))
    righe = [{k: (r[k] or "").strip() for k in ("id", "name", col, col_link)} for r in lettore]

    esiti, per_scheda, ferme = [], {}, set()
    for r in righe:
        i, v = r["id"], r[col]
        dest = canonica(E, i)
        if not v:
            esiti.append((i, "vuota", ""))
            continue
        if v not in valori:
            motivo = "valore non previsto: %r" % v
        elif dest is None:
            motivo = "scheda assente, o ritirata senza canonica"
        elif a.campo == "investor_category" and not (dest.startswith(("IV-", "IN-")) and "investor" in E[dest]["roles"]):
            motivo = "%s non è una scheda IV- o IN- con ruolo investor" % dest
        elif a.campo == "defence_tech" and not (dest.startswith("IN-") and E[dest]["type"] == "company"):
            motivo = "%s non è una società IN-" % dest
        else:
            per_scheda.setdefault(dest, []).append((dest != i, i, valori[v], v, r[col_link], r["name"]))
            continue
        ferme.add(dest)
        esiti.append((i, "FERMA", motivo))
    # cella svuotata o riga tolta dopo un import, anche quando il valore era arrivato da una ritirata
    for i, e in E.items():
        if not ritirata(e) and valore_ora(e, a.campo) is not None and i not in per_scheda and i not in ferme:
            esiti.append((i, "FERMA", "nel database %s, nel foglio il giudizio non c'è più: --update non basta, va tolto "
                          "prima con clear_classifications.py (UPDATE_PROTOCOL.md)" % valore_ora(e, a.campo)))

    scritture, f = [], "sources.infonodes." + a.campo
    for dest, voci in sorted(per_scheda.items()):
        voci.sort()                       # prima la riga della scheda attiva
        if len({x[2] for x in voci}) > 1:
            esiti.append((dest, "FERMA", "giudizi diversi: " + ", ".join("%s=%s" % (x[1], x[2]) for x in voci)))
            continue
        ora = valore_ora(E[dest], a.campo)
        voci.sort(key=lambda x: not url_valido(x[4]))     # la prova deve stare con la sua riga: prima chi ha un URL
        _, origine, nuovo, cella, link, nome = voci[0]
        doppie = " (anche da %s)" % ", ".join(x[1] for x in voci[1:]) if voci[1:] else ""
        if ora == nuovo:
            esiti.append((dest, "uguale", nuovo + doppie))
            continue
        if ora is not None and not a.update:
            esiti.append((dest, "FERMA", "nel database %s, nel foglio %s: serve --update" % (ora, nuovo)))
            continue
        com = {"author": autore, "source_ref": "%s#%s" % (rif, origine)}
        if url_valido(link):
            com["evidence_url"] = link
        testo = "Manual classification, issue #%s; value in the sheet: '%s'%s.%s" % (
            issue, cella, "" if origine == dest else " on retired card %s" % origine, " " + criterio if criterio else "")
        for _, altra, _, cella2, link2, _ in voci[1:]:
            testo += " Same judgement in row %s: '%s'%s." % (altra, cella2, ", link " + link2 if url_valido(link2) else "")
        esiti.append((dest, "SCRIVE", "%s -> %s%s%s" % (ora, nuovo, "" if origine == dest else " da %s ritirata" % origine,
                                                        doppie)))
        esiti.append(("", "nome", E[dest]["name"] + ("" if nome == E[dest]["name"] else " (nel foglio: %s)" % nome)))
        esiti.append(("", "description", testo))
        esiti.append(("", "source_ref", com["source_ref"]))
        if "evidence_url" in com:
            esiti.append(("", "evidence_url", link))
        for x in voci:
            if x[4] and not url_valido(x[4]):
                esiti.append(("", "evidence_url", "NON SCRITTO, riga %s, non è un URL: %r" % (x[1], x[4])))
        scritture.append((dest, ora, nuovo, testo, com))

    rapporto = "campo: %s\ncsv: %s, md5 %s\nautore: %s\ncriterio: %s\n\n%s\n" % (
        a.campo, rif, hashlib.md5(grezzo).hexdigest(), autore, criterio, "\n".join("\t".join(x) for x in esiti))
    md5 = hashlib.md5(rapporto.encode("utf-8")).hexdigest()
    if a.rapporto and not a.apply:
        with io.open(a.rapporto, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(rapporto)
    for x in esiti:
        if x[1] == "FERMA":
            print("  FERMA %s: %s" % (x[0], x[2]))
    conti = Counter(x[1] for x in esiti if x[1] in ("vuota", "uguale", "SCRIVE", "FERMA"))
    print("%s: %d righe; schede con giudizio %d; %s" % (a.campo, len(righe), len(per_scheda), dict(conti)))
    print("valori da scrivere:", dict(Counter(x[2] for x in scritture)))
    non_url = [x[2] for x in esiti if x[1] == "evidence_url" and x[2].startswith("NON SCRITTO")]
    if non_url:
        print("link non scritti perché non sono URL: %d (vedi rapporto)" % len(non_url))
    print("md5 del rapporto:", md5)
    if not a.apply:
        print("DRY-RUN: niente scritto.")
        return
    if a.rapporto_md5 != md5:
        sys.exit("ERRORE: --rapporto-md5 non corrisponde al rapporto di ora: rileggere il dry-run. Niente scritto.")
    if conti["FERMA"]:
        sys.exit("ERRORE: %d righe ferme, da risolvere prima. Niente scritto." % conti["FERMA"])
    if not scritture:
        print("Niente da scrivere.")
        return

    oggi = date.today().isoformat()
    for dest, ora, nuovo, testo, com in scritture:
        e = E[dest]
        if e["sources"].get("infonodes") is None:
            e["sources"]["infonodes"] = {}
        if ora is not None:
            e["history"].append(dict({"date": oggi, "source": "manual", "field": f, "old": ora, "new": None,
                                      "description": "Previous manual classification replaced by a new one"}, **com))
            e["validation"].append(dict({"status": "infonodes_field_removed", "fields_removed": [a.campo],
                                         "description": "%s cleared before a new value" % f, "datestamp": oggi}, **com))
        e["history"].append(dict({"date": oggi, "source": "manual", "field": f, "old": None, "new": nuovo,
                                  "description": testo}, **com))
        e["validation"].append(dict({"status": "infonodes_field_set", "fields_set": [a.campo],
                                     "description": "%s set from a manual classification (issue #%s)" % (f, issue),
                                     "datestamp": oggi}, **com))
        e["sources"]["infonodes"][a.campo] = nuovo
    db["_updated"] = oggi
    with io.open(a.db, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(db, indent=2, ensure_ascii=False))
    print("Scritte %d schede in %s" % (len(scritture), a.db))


if __name__ == "__main__":
    main()
