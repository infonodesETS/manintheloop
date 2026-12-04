#!/usr/bin/env python3
"""
list_retired.py - elenco delle schede ritirate, letto dal database (sola lettura).

Una scheda e ritirata se la sua `history[]` ha una voce con `action: "entity_retired"`
(la scrive merge_entities.py sul perdente di un'unione, insieme alla validation
`status: "retired"`; la voce porta `canonical` = ID del vincitore, `null` se non ce n'e uno).
E la stessa regola di scripts/checks/check_index.py e di merge_entities.py.

NON conta come ritiro la vecchia voce `action: "retire"` di aprile 2026 (patch_country_quality.py):
una scheda che ha solo quella e attiva per il sito e per gli script, e qui non compare.

Una riga per scheda ritirata, ordinate per data della voce `entity_retired` e poi per ID:
  ID ritirato, ID vincitore, nome ritirato, nome del vincitore oggi, data, autore della voce
  (lo script che l'ha scritta). Se il vincitore e a sua volta ritirato, dopo il nome c'e
  [retired -> ID]. Il numero di schede ritirate va su stderr.

Sostituisce la tabella «Retired IDs» di reference/UPDATE_PROTOCOL.md (non corrispondeva ai dati).

Uso (dalla radice del repo):
    python3 -I scripts/list_retired.py [--markdown] [--db PERCORSO]
Exit code: 0; 2 se il database non si legge.
"""
import argparse
import json
import sys

DB = "docs/data/database.json"


def voce_ritiro(e):
    """Ultima voce `entity_retired` della scheda, o None."""
    hs = [h for h in (e.get("history") or []) if h.get("action") == "entity_retired"]
    return hs[-1] if hs else None


def vincitore(e, h):
    """ID del vincitore: `canonical` della voce di history, altrimenti della validation `retired`."""
    can = h.get("canonical")
    if not can:
        for v in e.get("validation") or []:
            if v.get("status") == "retired" and v.get("canonical"):
                can = v["canonical"]
    return can


def main():
    ap = argparse.ArgumentParser(
        description="Stampa le schede ritirate del database (sola lettura). Una scheda e ritirata "
                    "solo se la sua history ha una voce action: \"entity_retired\"; la vecchia voce "
                    "action: \"retire\" di aprile 2026 non conta e quelle schede non compaiono.")
    ap.add_argument("--markdown", action="store_true", help="stampa una tabella markdown (in inglese)")
    ap.add_argument("--db", default=DB, help="percorso del database (default: %(default)s)")
    a = ap.parse_args()

    try:
        with open(a.db, encoding="utf-8") as f:
            db = json.load(f)
    except (OSError, ValueError) as ex:
        print("errore: non riesco a leggere %s: %s" % (a.db, ex), file=sys.stderr)
        sys.exit(2)

    ents = {e.get("id"): e for e in db.get("entities") or []}
    righe = []
    for e in db.get("entities") or []:
        h = voce_ritiro(e)
        if h is None:
            continue
        can = vincitore(e, h)
        if can is None:
            nome_v = ""
        elif can not in ents:
            nome_v = "(not in database)"
        else:
            w = ents[can]
            nome_v = w.get("name") or ""
            hw = voce_ritiro(w)
            if hw is not None:
                nome_v += " [retired -> %s]" % (vincitore(w, hw) or "none")
        righe.append((h.get("datestamp") or h.get("date") or "", e.get("id"), can or "none",
                      e.get("name") or "", nome_v, h.get("author") or h.get("script") or ""))
    righe.sort(key=lambda r: (r[0], r[1]))

    if a.markdown:
        print("| Retired ID | Merged into | Retired name | Winner name (today) | Date | Written by |")
        print("|---|---|---|---|---|---|")
        for d, i, can, n, nv, au in righe:
            cel = [x.replace("|", "/") for x in (i, can if can != "none" else "none (no winner)", n, nv, d)]
            print("| %s | %s | %s | %s | %s | %s |" % (*cel, "`%s`" % au if au else ""))
    else:
        print("\t".join(("retired_id", "winner_id", "retired_name", "winner_name_today", "date", "author")))
        for d, i, can, n, nv, au in righe:
            print("\t".join((i, can, n, nv, d, au)))
    print("schede ritirate (entity_retired): %d" % len(righe), file=sys.stderr)
    sys.exit(0)


if __name__ == "__main__":
    main()
