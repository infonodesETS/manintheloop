#!/usr/bin/env python3
"""
clear_classifications.py - toglie una classificazione manuale (investor_category o defence_tech di sources.infonodes)
da una o più schede. È il contrario di import_classifications.py: serve per annullare un import e quando un giudizio
è stato tolto dal foglio, caso che ferma ogni import successivo. Dry-run di default.

Il campo diventa null, che nello schema vuol dire «giudizio tolto»; non si cancella la chiave, perché campo assente vuol
dire «mai valutata» (reference/SCHEMA.md). Per l'import i due casi sono uguali: cella vuota non ferma, un giudizio nuovo
si scrive senza --update.

Ogni scheda riceve una voce di history (old = valore tolto, new = null) e una validation infonodes_field_removed. Le voci
esistenti, gli altri campi e le altre schede non cambiano.

- Una riga è ID oppure ID=valore; con =valore il campo deve avere proprio quel valore. In --file: una riga per scheda,
  vuote e commenti (#) ignorati.
- Righe FERME: ID scritto male, ripetuto o inesistente, scheda ritirata, campo assente, valore diverso da quello atteso.
  Con una riga ferma non si scrive niente, nemmeno le righe buone.
- Campo già null: niente da fare (il valore atteso si confronta con l'ultimo tolto, nella history).
- Tipo e ruolo della scheda non si controllano: il campo va tolto anche da una scheda che non può più averlo.

Uso (dalla radice del repo):
  python3 scripts/clear_classifications.py --campo investor_category|defence_tech ID[=valore] ... [--file ELENCO] \\
      --why "reason, in English" --author "..." [--db COPIA] [--apply]
--why e --author sono testi pubblici e non si riscrivono. Dopo: python3 scripts/validate.py
"""
import argparse, io, json, os, re, sys
from datetime import date

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAMPI = ("investor_category", "defence_tech")


def esamina(E, campo, righe):
    """(da_togliere [(id, valore)], gia_null [id], ferme [(riga, motivo)])"""
    togliere, gia, ferme, visti = [], [], [], set()
    for riga in righe:
        m = re.fullmatch(r"([A-Z]+-\d+)(?:=(\w+))?", riga)
        if not m:
            ferme.append((riga, "riga non valida: serve ID oppure ID=valore"))
            continue
        i, atteso = m.groups()
        e = E.get(i)
        if i in visti:
            ferme.append((riga, "ID ripetuto"))
            continue
        visti.add(i)
        if e is None:
            ferme.append((riga, "scheda inesistente"))
            continue
        ritiro = [h for h in e["history"] if h.get("action") == "entity_retired"]
        if ritiro:
            ferme.append((riga, "scheda ritirata (canonica: %s)" % ritiro[-1].get("canonical")))
            continue
        blocco = e["sources"].get("infonodes") or {}
        if campo not in blocco:
            ferme.append((riga, "campo assente: mai valutata, niente da togliere"))
            continue
        valore = blocco[campo]
        tolti = [h.get("old") for h in e["history"]
                 if h.get("field") == "sources.infonodes." + campo and h.get("new") is None]
        confronto = valore if valore is not None else (tolti[-1] if tolti else None)
        if atteso is not None and atteso != confronto:
            ferme.append((riga, "valore atteso %s, trovato %s%s" % (atteso, confronto, "" if valore is not None else " (già tolto)")))
        elif valore is None:
            gia.append(i)
        else:
            togliere.append((i, valore))
    return togliere, gia, ferme


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False, description="Toglie investor_category o defence_tech da una o più "
                                 "schede (il campo diventa null). Dry-run se manca --apply.")
    ap.add_argument("--campo", required=True, choices=CAMPI)
    ap.add_argument("righe", nargs="*", metavar="ID[=valore]")
    ap.add_argument("--file", help="elenco di ID o ID=valore, uno per riga")
    ap.add_argument("--why", required=True, help="motivo, in inglese (testo pubblico)")
    ap.add_argument("--author", required=True, help="chi ha deciso e chi ha approvato (testo pubblico)")
    ap.add_argument("--db", default=os.path.join(RADICE, "docs", "data", "database.json"))
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    motivo, autore = a.why.strip(), a.author.strip()
    if not motivo or not autore:
        ap.error("--why e --author non possono essere vuoti")
    righe = [r.strip() for r in a.righe]
    if a.file:
        with io.open(a.file, encoding="utf-8-sig") as f:
            righe += [r for r in (x.split("#")[0].strip() for x in f) if r]
    if not righe:
        ap.error("serve almeno un ID, come argomento o in --file")

    with io.open(a.db, encoding="utf-8") as f:
        db = json.load(f)
    E = {e["id"]: e for e in db["entities"]}
    togliere, gia, ferme = esamina(E, a.campo, righe)
    campo = "sources.infonodes." + a.campo
    print("%s, %s\nmotivo: %s\nautore: %s" % ("APPLICA" if a.apply else "DRY-RUN", campo, motivo, autore))
    for i, valore in togliere:
        print("  TOGLIE %s (%s): %s -> null" % (i, E[i]["name"], valore))
    for i in gia:
        print("  già null %s (%s)" % (i, E[i]["name"]))
    for riga, perche in ferme:
        print("  FERMA %s: %s" % (riga, perche))
    print("da togliere %d, già null %d, ferme %d" % (len(togliere), len(gia), len(ferme)))
    if ferme:
        sys.exit("ERRORE: %d righe ferme, da risolvere prima. Niente scritto." % len(ferme))
    if not togliere:
        print("Niente da fare.")
        return
    if not a.apply:
        print("DRY-RUN: niente scritto.")
        return

    oggi = date.today().isoformat()
    for i, valore in togliere:
        e = E[i]
        e["sources"]["infonodes"][a.campo] = None
        e["history"].append({"date": oggi, "source": "manual", "author": autore, "field": campo, "old": valore,
                             "new": None, "description": motivo})
        e["validation"].append({"status": "infonodes_field_removed", "fields_removed": [a.campo],
                                "description": motivo, "author": autore, "datestamp": oggi})
    db["_updated"] = oggi
    testo = json.dumps(db, indent=2, ensure_ascii=False).encode("utf-8")   # prima di aprire: un errore non svuota il file
    with io.open(a.db, "wb") as fh:
        fh.write(testo)
    print("Scritte %d schede in %s" % (len(togliere), a.db))


if __name__ == "__main__":
    main()
