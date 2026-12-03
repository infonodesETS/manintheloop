#!/usr/bin/env python3
"""
patch_remove_relationships.py - toglie da una scheda le relazioni `investment` nate da un profilo Crunchbase
sbagliato (o gia tolto), senza spostarle su un'altra scheda. Nasce dalla revisione di Eolo del 2026-12-02:
patch_clear_crunchbase.py toglie il blocco ma non le relazioni che ne erano nate (es. IV-0113 -> IN-1163, creata
dal profilo cinese `ubitech-ecb1` tolto il 2026-04-24). Per spostarle su un'altra scheda c'e
patch_move_relationships.py; per le copie EDF patch_remove_edf_duplicates.py.

Cosa toglie: SOLO le relazioni con type == "investment", target == ID e source_ref uguale a --source-ref
(con --only, solo quelle con quei source). Non tocca relazioni di altri tipi (ownership, role, edf_participation,
parte_di, board_membership), ne quelle in cui la scheda e il source (la scheda come investitore).
Niente va perso (principi 2 e 5 di UPDATE_PROTOCOL): ogni relazione tolta e copiata per intero nel campo `old`
di una voce di history della scheda (append-only, action/stato `relationships_removed`), e una voce di
validation `relationships_removed` riporta i source tolti e il motivo.

Dry-run di default: stampa history e validation della scheda (da leggere), le relazioni che toglierebbe e quelle
che restano. Per scrivere servono --why (sempre), --history-letta e --apply. Rifiuta ID inesistenti e schede
ritirate (history action entity_retired). Seconda esecuzione: "Nulla da fare." (exit 0). Un ID che non e target di
nessuna relazione con quel source_ref ma ne e il source (es. l'ID dell'investitore): errore, exit 1.

Uso (dalla radice del repo):
    python3 scripts/patch_remove_relationships.py ID --source-ref crunchbase_top_investors \\
        [--only IV-0001 IV-0002 ...] --why "motivo, in inglese" [--history-letta --apply] [--db PATH]
Dopo: python3 scripts/validate.py
"""
import argparse, json, sys
from datetime import date

AUTHOR = "patch_remove_relationships.py"
TODAY = date.today().isoformat()
REL_TYPE = "investment"


def retired(e):
    return any(h.get("action") == "entity_retired" for h in e.get("history", []))


def short(x, n=110):
    s = str(x if x is not None else "")
    return s if len(s) <= n else s[:n - 3] + "..."


def main():
    ap = argparse.ArgumentParser(description="Toglie relazioni investment (target = ID, source_ref dato) "
                                             "conservandole per intero nella history della scheda. Dry-run di default.")
    ap.add_argument("entity", help="ID della scheda target delle relazioni (IN-NNNN)")
    ap.add_argument("--source-ref", required=True, help="source_ref delle relazioni da togliere, es. crunchbase_top_investors")
    ap.add_argument("--only", nargs="+", default=None, metavar="SOURCE_ID",
                    help="togli solo le relazioni con questi source (ognuno deve esistere tra le candidate)")
    ap.add_argument("--why", required=True, help="motivo, in inglese: da quale profilo nascono e perche sono sbagliate")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--history-letta", action="store_true")
    ap.add_argument("--db", default="docs/data/database.json")
    a = ap.parse_args()

    if a.apply and not a.history_letta:
        sys.exit("ERRORE: con --apply serve --history-letta (leggere prima history e validation).")
    if not a.why.strip():
        sys.exit("ERRORE: --why vuoto.")
    db = json.load(open(a.db, encoding="utf-8"))
    by = {e["id"]: e for e in db["entities"]}
    if a.entity not in by:
        sys.exit("ERRORE: %s non esiste." % a.entity)
    e = by[a.entity]
    if retired(e):
        sys.exit("ERRORE: %s e una scheda ritirata." % a.entity)

    rels = db["relationships"]
    cand = [r for r in rels if r.get("type") == REL_TYPE and r.get("target") == a.entity
            and r.get("source_ref") == a.source_ref]
    # relazioni gia tolte da questo script in un'esecuzione precedente (per la seconda esecuzione con --only)
    done_before = {}
    for h in e.get("history", []):
        if h.get("author") == AUTHOR and h.get("field") == "relationships" and isinstance(h.get("old"), list):
            for r in h["old"]:
                if (r.get("type") == REL_TYPE and r.get("target") == a.entity
                        and r.get("source_ref") == a.source_ref):
                    done_before[r.get("source")] = h.get("date")
    if a.only:
        if len(set(a.only)) != len(a.only):
            sys.exit("ERRORE: --only contiene ID ripetuti.")
        for s in a.only:
            n = sum(1 for r in cand if r["source"] == s)
            if n == 0 and s in done_before:
                print("  --only %s: relazione gia tolta il %s (copia nella history), salto." % (s, done_before[s]))
            elif n != 1:
                sys.exit("ERRORE: --only %s: attesa 1 relazione %s %s -> %s con source_ref %s, trovate %d."
                         % (s, REL_TYPE, s, a.entity, a.source_ref, n))
        remove = [r for r in cand if r["source"] in a.only]
    else:
        remove = cand
    gone = {id(r) for r in remove}
    stay = [r for r in rels if id(r) not in gone and (r.get("target") == a.entity or r.get("source") == a.entity)]

    print("%s patch_remove_relationships: %s (%s)" % ("APPLICA" if a.apply else "DRY-RUN", a.entity, e["name"]))
    print("  history (%d voci):" % len(e.get("history", [])))
    for h in e.get("history", []):
        print("    H %s | %s | %s | %s" % (h.get("date"), h.get("author") or h.get("script"),
                                          h.get("field") or h.get("action"), short(h.get("description") or h.get("note"))))
    print("  validation (%d voci):" % len(e.get("validation", [])))
    for v in e.get("validation", []):
        print("    V %s | %s | %s" % (v.get("datestamp"), v.get("status"), short(v.get("description") or v.get("note"))))
    print("  relazioni da togliere (%d; tipo %s, target %s, source_ref %s%s):" % (
        len(remove), REL_TYPE, a.entity, a.source_ref, ", solo " + " ".join(a.only) if a.only else ""))
    for r in remove:
        src = by.get(r["source"], {})
        others = sum(1 for o in rels if id(o) not in gone and (o["source"] == r["source"] or o["target"] == r["source"]))
        print("    - %s (%s) -> %s  %s%s" % (r["source"], src.get("name", "?"), r["target"],
              json.dumps({k: v for k, v in r.items() if k not in ("source", "target", "type")}, ensure_ascii=False),
              "  [dopo: %s senza altre relazioni]" % r["source"] if others == 0 else ""))
    print("  relazioni della scheda che restano (%d):" % len(stay))
    for r in stay:
        print("    = %s -> %s  %s  %s" % (r["source"], r["target"], r["type"], r.get("source_ref") or r.get("role") or ""))
    print("  relazioni totali prima/dopo: %d / %d" % (len(rels), len(rels) - len(remove)))
    print("  motivo: %s" % a.why)
    if not remove:
        # ID sbagliato (revisione di Brontolo, E4): la scheda non e target di nessuna relazione con quel source_ref,
        # non ne ha tolte prima con questo script, ma ne e il source (es. l'ID dell'investitore)
        as_src = [r["target"] for r in rels if r.get("source") == a.entity and r.get("source_ref") == a.source_ref]
        if not cand and not done_before and as_src:
            sys.exit("ERRORE: %s non e target di nessuna relazione %s con source_ref %s: ne e il source (%d, verso %s). "
                     "Dare l'ID della scheda target (l'azienda), non quello dell'investitore."
                     % (a.entity, REL_TYPE, a.source_ref, len(as_src), ", ".join(as_src[:5])))
        print("\nNulla da fare.")
        return
    if not a.apply:
        print("\nDRY-RUN: nessuna modifica scritta.")
        return

    srcs = [r["source"] for r in remove]
    db["relationships"] = [r for r in rels if id(r) not in gone]
    e.setdefault("history", []).append({
        "date": TODAY, "source": "manual", "author": AUTHOR, "action": "relationships_removed",
        "field": "relationships", "old": remove, "new": None, "source_ref": a.source_ref,
        "description": "%d %s relationship(s) with source_ref %s removed from this card, not moved to another card "
                       "(full copies in old): %s. %s" % (len(remove), REL_TYPE, a.source_ref, ", ".join(srcs), a.why)})
    e.setdefault("validation", []).append({
        "status": "relationships_removed", "relationship_sources": srcs, "source_ref": a.source_ref,
        "description": "%s relationships removed (full copies in history): %s. %s" % (REL_TYPE, ", ".join(srcs), a.why),
        "author": AUTHOR, "datestamp": TODAY})
    db["_updated"] = TODAY
    with open(a.db, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(db, indent=2, ensure_ascii=False))
    print("\nScritto %s. Ora: python3 scripts/validate.py" % a.db)


if __name__ == "__main__":
    main()
