#!/usr/bin/env python3
"""
patch_qid_removed.py - toglie a un'entita un wikidata_id che appartiene a un'altra entita
(casa madre, filiale sorella, QID propagato per errore). Procedura `qid_removed` di
reference/UPDATE_PROTOCOL.md (tabella "Subsidiary or division with parent's QID" e sezione
"For qid_removed actions").

Cosa fa (solo sull'entita indicata):
  - wikidata_id -> null;
  - history (append-only): voce con field "wikidata_id", old = QID tolto, new = null, e nella
    descrizione: QID e sua etichetta Wikidata, perche l'entita lo aveva, cosa e davvero l'entita,
    se potrebbe esistere un QID corretto;
  - validation: voce `qid_removed` con wikidata_id_removed.
Con --clear-wikidata-block sposta anche il blocco sources.wikidata (dati della casa madre) nella voce
di history (campo "old"), cosi non si perde nulla, e lo mette a null. Senza l'opzione il blocco resta
com'e (come nei 51 casi di QID annullato del 2026-04-23).

Mette anche l'entita nel file dei candidati QID (work/qid_candidates.json) con status "rejected" e il QID
tolto, cosi search_missing_qids.py non lo ripropone e --apply non lo riapplica (rischio visto il 2026-06-18
su IN-0366). Se l'entita e gia nel file, la voce diventa "rejected" con il motivo (nulla viene cancellato:
lo stato precedente e riportato nel campo reason).

Con --orphan-wikidata-block (2026-12-03) lavora su una scheda il cui wikidata_id e GIA null (tolto prima, per
esempio dalla patch manuale del 2026-04-23) ma che porta ancora il blocco sources.wikidata scritto per quel QID
(casi KGHM International IN-1300 e TSMC Arizona IN-1338). QID da dare: quello tolto allora. Lo script controlla
che la history registri la rimozione di quel QID (action null_wikidata_id, o field wikidata_id old=QID new=null)
e che l'ultimo arricchimento del blocco sia per quel QID; poi sposta l'INTERO blocco nel campo "old" di una voce
di history (field "sources.wikidata", new null), lo mette a null e aggiunge una validation `qid_removed` che dice
quando il QID era stato tolto e di chi era il blocco (etichetta del blocco). wikidata_id resta null; non tocca
work/qid_candidates.json (il QID e gia bloccato dalla voce di rimozione nella history). Seconda esecuzione:
"Nulla da fare" (dopo il controllo del QID). Rifiuta una scheda che ha ancora un wikidata_id e un --label diverso
dall'etichetta del blocco. Non si combina con --clear-wikidata-block.

Le schede ritirate (history `entity_retired`) sono rifiutate, salvo con --retired-duplicate (2026-12-10): solo
per una ritirata il cui QID era stato tolto (history `null_wikidata_id` o field wikidata_id old=QID new=null, o
validation `qid_removed` / `qid_nulled_duplicate`) e poi rimesso (history field wikidata_id da null a QID, dopo la
rimozione), senza una validation `qid_restored` successiva, e che e lo stesso QID del canonico attivo (campo
`canonical` della voce entity_retired). Casi: IN-0287, IN-0366, IN-0401, IN-1014, IN-1253, a cui
search_missing_qids.py --apply ha rimesso il QID il 2026-06-18. Il QID di una ritirata messo dall'unione resta
(UPDATE_PROTOCOL, Merging): senza una rimozione registrata prima lo script si ferma. Scrive come il caso normale
(wikidata_id -> null, voce di history field wikidata_id, validation `qid_removed` con in piu `retired_duplicate:
true` e `qid_kept_on` = canonico, candidato "rejected"); il blocco sources.wikidata resta com'e (la lapide cambia
solo nel QID): non si combina con --clear-wikidata-block ne con --orphan-wikidata-block. Un --label
diverso dall'etichetta del blocco sources.wikidata e rifiutato (come con --orphan-wikidata-block).

Etichetta mancante (2026-12-10): un blocco sources.wikidata con label null (56 schede attive con QID sulla base di
quel giorno, es. IN-0728) mandava in errore il percorso normale e --retired-duplicate prima di scrivere. Ora: il
percorso normale non confronta --label (come prima) e stampa "senza etichetta" (label null o chiave assente); --retired-duplicate, se il blocco della
ritirata non ha etichetta (o manca), confronta --label con l'etichetta del blocco del canonico (stesso QID) e rifiuta
se e diversa o se manca anche li; --orphan-wikidata-block rifiuta come prima, con un messaggio che dice perche.

Dry-run di default. Per scrivere servono --apply e --history-letta.
Non tocca altre entita, relazioni, edf_orgs.json.

Uso (dalla radice del repo):
    python3 scripts/patch_qid_removed.py ID QID --label "etichetta Wikidata" --is "cosa e davvero" \\
        --why "perche aveva il QID" [--new-qid-note "..."] \\
        [--evidence "frase primaria riaperta"] [--weak-point "limite della prova"] [--clear-wikidata-block]
    python3 scripts/patch_qid_removed.py ID QID_TOLTO_PRIMA --orphan-wikidata-block --label "..." --is "..." \\
        --why "..." [--evidence "..."] [--weak-point "..."]
    python3 scripts/patch_qid_removed.py ID_RITIRATA QID --retired-duplicate --label "..." --is "..." \\
        --why "..." [--evidence "..."] [--weak-point "..."]
    aggiungere --history-letta --apply per scrivere
Dopo: python3 scripts/validate.py
"""
import argparse, json, re, sys
from datetime import date

AUTHOR = "patch_qid_removed.py"
TODAY = date.today().isoformat()
NOTE_DEFAULT = "A correct QID may not exist: to be searched with the QID pipeline."
NOTE_RETIRED = "No other QID is needed: the retired card points to its canonical card."


def block_label(block):
    """Etichetta del blocco sources.wikidata; None se il blocco manca o l'etichetta e null o assente (56 schede attive
    con QID hanno label null sulla base del 2026-12-10, es. IN-0728): trattate tutte come "etichetta mancante"."""
    return block.get("label") if isinstance(block, dict) else None


def why_no_label(block):
    """Perche manca l'etichetta di un blocco dict: valore null o chiave assente (revisione di Gongolo 2, N1)."""
    return "label null" if "label" in block else "chiave label assente"


def is_retired(e):
    return any(h.get("action") == "entity_retired" for h in e.get("history", []))


def check_retired_duplicate(a, e, ents):
    """--retired-duplicate: controlla che il QID della ritirata sia stato tolto, poi rimesso, e sia quello del canonico.
    Stessa idea di qid_rimessi() in validate.py e di qid_is_blocked() in search_missing_qids.py (gli script girano
    con -I e non importano i fratelli). Restituisce (canonico, nome, (data, chi) rimozione, (data, chi) rimessa)."""
    q = a.qid
    cid = [h.get("canonical") for h in e.get("history", []) if h.get("action") == "entity_retired"][-1]
    c = ents.get(cid)
    if c is None:
        sys.exit("ERRORE: %s non ha un canonico esistente (canonical %r): caso da guardare a mano." % (a.entity, cid))
    if is_retired(c):
        sys.exit("ERRORE: il canonico %s di %s e a sua volta ritirato: caso da guardare a mano." % (cid, a.entity))
    if c.get("wikidata_id") != q:
        sys.exit("ERRORE: il canonico %s ha wikidata_id %r, non %s: --retired-duplicate vale solo se il QID resta sul "
                 "canonico; caso da guardare a mano." % (cid, c.get("wikidata_id"), q))
    removed = []
    for h in e.get("history", []):
        if h.get("from_entity"):
            continue
        if (h.get("action") == "null_wikidata_id" and h.get("old") == q) or \
                (h.get("field") == "wikidata_id" and h.get("old") == q and h.get("new") is None):
            removed.append((h.get("date") or "", h.get("author") or h.get("script") or "?"))
    for v in e.get("validation", []):
        if v.get("status") in ("qid_removed", "qid_nulled_duplicate") and v.get("wikidata_id_removed") == q \
                and not v.get("from_entity"):
            removed.append((v.get("datestamp") or "", v.get("author") or "?"))
    if not removed:
        sys.exit("ERRORE: la history di %s non registra una rimozione di %s: non e un QID rimesso per errore. Il QID "
                 "che l'unione lascia sulla ritirata resta (UPDATE_PROTOCOL, Merging)." % (a.entity, q))
    rem = max(removed)
    sets = [(h.get("date") or "", h.get("author") or h.get("script") or "?") for h in e.get("history", [])
            if not h.get("from_entity") and h.get("field") == "wikidata_id" and h.get("old") is None
            and h.get("new") == q and (h.get("date") or "") >= rem[0]]
    if not sets:
        sys.exit("ERRORE: nessuna voce di history rimette %s su %s dopo la rimozione del %s: caso da guardare a mano."
                 % (q, a.entity, rem[0]))
    if any(v.get("status") == "qid_restored" and v.get("wikidata_id") == q and (v.get("datestamp") or "") >= rem[0]
           for v in e.get("validation", [])):
        sys.exit("ERRORE: una voce qid_restored dopo la rimozione conferma %s su %s: non si toglie." % (q, a.entity))
    return cid, c["name"], rem, max(sets)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entity")
    ap.add_argument("qid")
    ap.add_argument("--label", required=True, help="etichetta Wikidata del QID tolto")
    ap.add_argument("--is", dest="what", required=True, help="cosa e davvero l'entita (es. controllata, filiale)")
    ap.add_argument("--why", required=True, help="perche l'entita aveva quel QID")
    ap.add_argument("--new-qid-note", default=None,
                    help="se puo esistere un QID corretto (default: %r; con --retired-duplicate: %r)"
                    % (NOTE_DEFAULT, NOTE_RETIRED))
    ap.add_argument("--evidence", default=None,
                    help="prova decisiva (inglese): la fonte primaria riaperta e la frase che regge l'affermazione")
    ap.add_argument("--weak-point", dest="weak_point", default=None,
                    help="punto debole (inglese): cosa non e provato o viene solo da fonti secondarie")
    ap.add_argument("--clear-wikidata-block", action="store_true")
    ap.add_argument("--orphan-wikidata-block", action="store_true",
                    help="wikidata_id gia null: sposta nella history il blocco sources.wikidata rimasto (QID = quello tolto prima)")
    ap.add_argument("--retired-duplicate", action="store_true",
                    help="scheda ritirata con il QID del canonico, tolto prima e rimesso per errore (vedi docstring)")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--history-letta", action="store_true")
    ap.add_argument("--db", default="docs/data/database.json")
    ap.add_argument("--candidates", default="work/qid_candidates.json")
    a = ap.parse_args()

    if a.apply and not a.history_letta:
        sys.exit("ERRORE: con --apply serve --history-letta (leggere prima history e validation).")
    db = json.load(open(a.db, encoding="utf-8"))
    ents = {e["id"]: e for e in db["entities"]}
    if a.entity not in ents:
        sys.exit("ERRORE: %s non esiste." % a.entity)
    e = ents[a.entity]
    retired = is_retired(e)
    if retired and not a.retired_duplicate:
        sys.exit("ERRORE: %s e una scheda ritirata (solo per un QID tolto e poi rimesso per errore, uguale a quello "
                 "del canonico: --retired-duplicate)." % a.entity)
    if a.retired_duplicate and not retired:
        sys.exit("ERRORE: --retired-duplicate vale solo per una scheda ritirata; %s e attiva." % a.entity)
    if a.retired_duplicate and (a.orphan_wikidata_block or a.clear_wikidata_block):
        sys.exit("ERRORE: --retired-duplicate non si usa con --orphan-wikidata-block ne con --clear-wikidata-block "
                 "(la lapide cambia solo nel QID, il blocco sources.wikidata resta).")
    if a.orphan_wikidata_block:
        return orphan_block(a, db, e)
    if e.get("wikidata_id") != a.qid:
        sys.exit("ERRORE: %s ha wikidata_id %r, non %s." % (a.entity, e.get("wikidata_id"), a.qid))
    others = [(x["id"], x["name"]) for x in db["entities"] if x.get("wikidata_id") == a.qid and x["id"] != a.entity]

    old_block = (e.get("sources") or {}).get("wikidata")
    if a.retired_duplicate:
        cid, cname, (rdate, rwho), (sdate, swho) = check_retired_duplicate(a, e, ents)
        # rifiuto, non avviso (revisione di Gongolo, N1; come --orphan-wikidata-block, Brontolo E6): la voce e
        # append-only e direbbe che su Wikidata il QID e un'etichetta diversa da quella del blocco che resta sulla scheda
        blabel = block_label(old_block)
        if blabel is None:
            # etichetta mancante (blocco assente o label null): il confronto resta una barriera, fatto con il blocco del
            # canonico, che ha lo stesso QID; senza etichetta neanche li, rifiuto (2026-12-10, crash con label null)
            clabel = block_label((ents[cid].get("sources") or {}).get("wikidata"))
            if clabel is None:
                sys.exit("ERRORE: ne il blocco sources.wikidata di %s ne quello del canonico %s hanno un'etichetta: "
                         "--label %r non si puo confrontare; caso da guardare a mano." % (a.entity, cid, a.label))
            if clabel != a.label:
                sys.exit("ERRORE: --label %r diverso dall'etichetta del blocco sources.wikidata del canonico %s %r (il "
                         "blocco di %s non ha etichetta): usare quell'etichetta." % (a.label, cid, clabel, a.entity))
            print("  etichetta: il blocco sources.wikidata di %s non ne ha; --label uguale a quella del blocco del "
                  "canonico %s" % (a.entity, cid))
        elif blabel != a.label:
            sys.exit("ERRORE: --label %r diverso dall'etichetta del blocco sources.wikidata %r: usare l'etichetta del "
                     "blocco." % (a.label, blabel))
        print("  history (%d voci):" % len(e.get("history", [])))
        for h in e.get("history", []):
            print("    H %s | %s | %s | old %s | new %s | %s" % (
                h.get("date"), h.get("author") or h.get("script"), h.get("field") or h.get("action"),
                str(h.get("old"))[:40], str(h.get("new"))[:40], str(h.get("description") or h.get("note") or "")[:100]))
        print("  validation (%d voci):" % len(e.get("validation", [])))
        for v in e.get("validation", []):
            print("    V %s | %s | %s" % (v.get("datestamp"), v.get("status"), str(v.get("description") or v.get("note") or "")[:110]))
        desc = ("QID %s removed again from this retired card: it had been removed on %s (%s) and was set again on %s "
                "by %s. The card was later retired as a duplicate of %s (%s), which keeps the QID. On Wikidata %s is "
                "'%s'. Why the entity had it: %s. The entity is: %s. %s"
                % (a.qid, rdate, rwho, sdate, swho, cid, cname, a.qid, a.label, a.why.strip().rstrip("."),
                   a.what.strip().rstrip("."), NOTE_RETIRED if a.new_qid_note is None else a.new_qid_note))
    else:
        desc = ("QID %s removed: on Wikidata it is '%s'. Why the entity had it: %s. The entity is: %s. %s"
                % (a.qid, a.label, a.why, a.what, NOTE_DEFAULT if a.new_qid_note is None else a.new_qid_note))
    # Metodo agentico (2026-11-16): prova decisiva e punto debole stanno nella scheda, in inglese.
    for tag, val in (("Decisive evidence", a.evidence), ("Weak point", a.weak_point)):
        if val:
            desc += " %s: %s%s" % (tag, val.rstrip("."), ".")
        else:
            print("  AVVISO: manca %s (--%s): la provenienza della rimozione resta solo nei file di lavoro"
                  % (tag, "evidence" if tag.startswith("Dec") else "weak-point"))
    h = {"date": TODAY, "source": "manual", "author": AUTHOR, "field": "wikidata_id",
         "old": a.qid, "new": None, "description": desc}
    if a.clear_wikidata_block and old_block:
        h["old_sources_wikidata"] = old_block
    v = {"status": "qid_removed", "wikidata_id_removed": a.qid, "wikidata_label": a.label,
         "description": desc, "author": AUTHOR, "datestamp": TODAY}
    if a.retired_duplicate:
        v = {"status": "qid_removed", "wikidata_id_removed": a.qid, "wikidata_label": a.label,
             "retired_duplicate": True, "qid_kept_on": cid, "description": desc, "author": AUTHOR, "datestamp": TODAY}

    print("%s %s: %s (%s)" % ("APPLICA" if a.apply else "DRY-RUN", "qid_removed", a.entity, e["name"]))
    if a.retired_duplicate:
        print("  scheda ritirata (--retired-duplicate): canonico %s (%s) con lo stesso QID; tolto il %s (%s), "
              "rimesso il %s (%s)" % (cid, cname, rdate, rwho, sdate, swho))
    print("  wikidata_id: %s -> null" % a.qid)
    print("  altre entita con lo stesso QID (restano): %s" % (others or "nessuna"))
    olabel = block_label(old_block)
    print("  sources.wikidata: %s" % ("spostato nella history e messo a null" if (a.clear_wikidata_block and old_block)
                                      else "lasciato com'e (%s)" % (("label %s" % olabel if olabel is not None
                                                                     else "senza etichetta: %s" % why_no_label(old_block))
                                                                    if old_block else "assente")))
    cands = json.load(open(a.candidates, encoding="utf-8"))
    prev = next((c for c in cands["candidates"] if c["entity_id"] == a.entity), None)
    why_rej = "QID %s tolto con qid_removed il %s (%s): non riproporre ne applicare." % (a.qid, TODAY, a.what)
    if prev:
        why_rej += " Stato precedente: %s (%s, qid %s)." % (prev.get("status"), prev.get("reason"), prev.get("qid"))
    print("  %s: %s come rejected" % (a.candidates, "voce esistente aggiornata" if prev else "voce nuova"))
    print("  history: +1 voce (field wikidata_id) | validation: +1 voce (qid_removed)")
    print("  testo della voce: %s" % desc)
    if not a.apply:
        print("\nDRY-RUN: nessuna modifica scritta.")
        return
    e["wikidata_id"] = None
    if a.clear_wikidata_block and old_block:
        e["sources"]["wikidata"] = None
    e.setdefault("history", []).append(h)
    e.setdefault("validation", []).append(v)
    db["_updated"] = TODAY
    with open(a.db, "w", encoding="utf-8") as f:
        f.write(json.dumps(db, indent=2, ensure_ascii=False))
    entry = {"entity_id": a.entity, "entity_name": e["name"], "search_name": e["name"], "status": "rejected",
             "reason": why_rej, "qid": a.qid, "label": a.label, "description": None}
    if prev:
        prev.update({"status": "rejected", "reason": why_rej})
    else:
        cands["candidates"].append(entry)
        cands["_total"] = len(cands["candidates"])
    with open(a.candidates, "w", encoding="utf-8") as f:
        json.dump(cands, f, ensure_ascii=False, indent=2)
    print("\nScritto %s. Ora: python3 scripts/validate.py" % a.db)


def orphan_block(a, db, e):
    """--orphan-wikidata-block: wikidata_id gia null, blocco sources.wikidata rimasto (vedi docstring)."""
    if a.clear_wikidata_block:
        sys.exit("ERRORE: --orphan-wikidata-block e --clear-wikidata-block non si usano insieme.")
    if e.get("wikidata_id"):
        sys.exit("ERRORE: %s ha ancora wikidata_id %s: --orphan-wikidata-block vale solo con wikidata_id null "
                 "(per togliere QID e blocco: senza l'opzione, con --clear-wikidata-block)." % (a.entity, e["wikidata_id"]))
    block = (e.get("sources") or {}).get("wikidata")
    print("%s qid_removed (blocco orfano): %s (%s)" % ("APPLICA" if a.apply else "DRY-RUN", a.entity, e["name"]))
    print("  history (%d voci):" % len(e.get("history", [])))
    for h in e.get("history", []):
        print("    H %s | %s | %s | old %s | new %s | %s" % (
            h.get("date"), h.get("author") or h.get("script"), h.get("field") or h.get("action"),
            str(h.get("old"))[:40], str(h.get("new"))[:60], str(h.get("description") or h.get("note") or "")[:110]))
    print("  validation (%d voci):" % len(e.get("validation", [])))
    for v in e.get("validation", []):
        print("    V %s | %s | %s" % (v.get("datestamp"), v.get("status"), str(v.get("description") or v.get("note") or "")[:120]))
    removals = [(h.get("date") or "", h.get("author") or h.get("script") or "?") for h in e.get("history", [])
                if (h.get("action") == "null_wikidata_id" and h.get("old") == a.qid)
                or (h.get("field") == "wikidata_id" and h.get("old") == a.qid and h.get("new") is None)]
    if not removals:
        sys.exit("ERRORE: la history di %s non registra la rimozione di %s (action null_wikidata_id o field wikidata_id "
                 "old=%s new=null): QID sbagliato o caso da guardare a mano." % (a.entity, a.qid, a.qid))
    # il QID si controlla prima di dire "Nulla da fare" (revisione di Brontolo, E5)
    if not isinstance(block, dict) or not block:
        print("\nNulla da fare: %s non ha un blocco sources.wikidata." % a.entity)
        return
    when, who = max(removals)
    enrich = [h for h in e.get("history", []) if h.get("field") == "sources.wikidata"]
    last_q = enrich[-1].get("new") if enrich else None
    if not enrich or not re.search(r"\b%s\b" % re.escape(a.qid), str(last_q)):
        sys.exit("ERRORE: l'ultimo arricchimento di sources.wikidata di %s non e per %s (%r): il blocco potrebbe "
                 "venire da un altro QID; caso da guardare a mano." % (a.entity, a.qid, last_q))
    blabel = block_label(block)
    if blabel is None:
        # prima il rifiuto diceva "diverso dall'etichetta del blocco None: usare l'etichetta del blocco" (2026-12-10)
        sys.exit("ERRORE: il blocco sources.wikidata di %s non ha etichetta (%s): --label %r non si puo "
                 "confrontare; caso da guardare a mano." % (a.entity, why_no_label(block), a.label))
    if blabel != a.label:
        # rifiuto, non avviso (revisione di Brontolo, E6): la voce direbbe che il blocco descrive X e che su Wikidata
        # il QID e Y, una frase che si contraddice e resta (append-only)
        sys.exit("ERRORE: --label %r diverso dall'etichetta del blocco %r: usare l'etichetta del blocco." % (a.label, blabel))
    desc = ("Orphan sources.wikidata block removed: the wikidata_id %s had already been removed from this card on %s (%s), "
            "but the block written for that QID (last enrichment %s) stayed on the card. The block describes '%s', "
            "not this entity; on Wikidata %s is '%s'. Why the entity had it: %s. The entity is: %s. %s"
            % (a.qid, when, who, enrich[-1].get("date"), blabel, a.qid, a.label, a.why.strip().rstrip("."), a.what.strip().rstrip("."), NOTE_DEFAULT if a.new_qid_note is None else a.new_qid_note))
    for tag, val in (("Decisive evidence", a.evidence), ("Weak point", a.weak_point)):
        if val:
            desc += " %s: %s%s" % (tag, val.rstrip("."), ".")
        else:
            print("  AVVISO: manca %s (--%s): la provenienza della rimozione resta solo nei file di lavoro"
                  % (tag, "evidence" if tag.startswith("Dec") else "weak-point"))
    print("  wikidata_id: null (tolto il %s da %s: %s)" % (when, who, a.qid))
    print("  sources.wikidata: %d campi, label %r, retrieved_at %s -> spostato in history.old e messo a null"
          % (len(block), blabel, block.get("retrieved_at")))
    print("  %s: non toccato" % a.candidates)
    print("  history: +1 voce (field sources.wikidata) | validation: +1 voce (qid_removed)")
    print("  testo della voce: %s" % desc)
    if not a.apply:
        print("\nDRY-RUN: nessuna modifica scritta.")
        return
    e["sources"]["wikidata"] = None
    e.setdefault("history", []).append({"date": TODAY, "source": "manual", "author": AUTHOR, "field": "sources.wikidata",
                                        "old": block, "new": None, "wikidata_id_removed": a.qid, "description": desc})
    e.setdefault("validation", []).append({"status": "qid_removed", "wikidata_id_removed": a.qid, "wikidata_label": a.label,
                                           "orphan_block": True, "qid_removed_on": when, "description": desc,
                                           "author": AUTHOR, "datestamp": TODAY})
    db["_updated"] = TODAY
    with open(a.db, "w", encoding="utf-8") as f:
        f.write(json.dumps(db, indent=2, ensure_ascii=False))
    print("\nScritto %s. Ora: python3 scripts/validate.py" % a.db)


main()
