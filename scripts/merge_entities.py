#!/usr/bin/env python3
"""
merge_entities.py - unisce un'entita duplicata (perdente) in una canonica (vincitore), senza perdere dati.

Sostituisce dedup_entities.py --merge per i casi di B3 (regole R6 di reference/S3-CLASSI-AZIONI.md).
Differenze rispetto a dedup_entities.py:
  - il perdente NON viene cancellato: diventa una SCHEDA RITIRATA (history 'entity_retired' + validation 'retired',
    con 'canonical' = vincitore), il suo contenuto originale resta intatto;
  - ogni dato del perdente che non puo entrare nel vincitore (blocchi crunchbase/edf/wikidata diversi,
    campi infonodes diversi, relazioni doppie) viene conservato in 'preserved' nella voce di history del vincitore;
  - due relazioni 'uguali' per (source, target, type, classe, role_code) con contenuto diverso FERMANO l'operazione;
  - le voci del perdente che lo dichiarano ritirato (validation 'retired', history 'entity_retired') non passano
    al vincitore come voci attive: finiscono in 'preserved' (il vincitore non eredita lo stato di scheda ritirata);
  - (2026-12-12) le voci validation 'confirmed_no_entry' del perdente (nessun elemento Wikidata) non passano al
    vincitore se dopo l'unione ha un wikidata_id: finiscono in 'preserved' e il dry-run lo segnala (riga SEGNALE);
  - (2026-12-20) le classificazioni manuali di sources.infonodes (investor_category, defence_tech) diverse tra le due
    schede, o che il vincitore non puo avere, danno nel dry-run una riga «DA DECIDERE a mano»; (2026-12-22) la stessa
    riga se il giudizio e tolto (null) su una scheda e presente sull'altra, e il valore presente resta (campo assente
    su una scheda e null sull'altra: nessuna riga, per gli strumenti si equivalgono);
  - i blocchi iShares si deduplicano per (ETF, ticker, file) e non solo per ticker;
  - docs/data/edf_orgs.json viene aggiornato (db_id del perdente -> vincitore).

Per default e un DRY-RUN: non scrive nulla. Per applicare serve --apply e --why.

Relazioni doppie con contenuto diverso: lo script si ferma, salvo che per ogni coppia sia indicato
--prefer-winner o --prefer-loser SORGENTE:DESTINAZIONE (ID del vincitore; ripetibili). Il contenuto scartato
resta in 'preserved' nella voce dedup_decision. Una coppia indicata che non e in conflitto e un errore.

Relazione del perdente verso il vincitore (diventerebbe un anello su se stessa): lo script si ferma, salvo
--drop-self-loop SORGENTE:DESTINAZIONE (ID prima dell'unione): la relazione viene tolta e conservata in 'preserved'.

Uso (dalla radice del repo):
    python3 scripts/merge_entities.py WINNER LOSER --why "motivo"            # dry-run
    python3 scripts/merge_entities.py WINNER LOSER --why "motivo" --apply    # scrive
    opzioni: --db PERCORSO  --edf-orgs PERCORSO   (per lavorare su copie)

Dopo --apply: python3 scripts/validate.py [file]
"""
import argparse, copy, json, sys
from datetime import date

AUTHOR = "merge_entities.py"
TODAY = date.today().isoformat()
CLASSIFICAZIONI = ("investor_category", "defence_tech")   # giudizi della redazione (import_classifications.py)
IGNORE_REL_KEYS = {"history", "created_at", "id"}


def is_retired(e):
    return any(h.get("action") == "entity_retired" for h in e.get("history", []))


def rel_key(r):
    return (r.get("source"), r.get("target"), r.get("type"), r.get("classe"), r.get("role_code"))


def rel_payload(r):
    return {k: v for k, v in r.items() if k not in IGNORE_REL_KEYS and k not in ("source", "target")}


NEW_REL_TYPES = {"ownership", "role", "parte_di"}


def rel_hist(r, field, old, new, description):
    """History entry of a relationship. For the new types (S5) it carries the keys validate.py requires
    (date, release, source_ref, field, old, new); the older relationship types keep the plain form."""
    e = {"date": TODAY, "author": AUTHOR, "description": description}
    if r.get("type") in NEW_REL_TYPES:
        e.update({"release": None, "source_ref": "scripts/merge_entities.py", "field": field, "old": old, "new": new})
    return e


def parte_di_cycle(rels, loser, winner, gone, replaced_current):
    """First entity found on a cycle if, after the merge, the parte_di links marked current form one
    (A part of B ... part of A); None if there is none."""
    mp = lambda x: winner if x == loser else x
    up = {}
    for r in rels:
        if r.get("type") != "parte_di" or id(r) in gone:
            continue
        if replaced_current.get(id(r), r.get("current")) is True:
            up.setdefault(mp(r["source"]), set()).add(mp(r["target"]))
    for start in up:
        stack, seen = list(up[start]), set()
        while stack:
            x = stack.pop()
            if x == start:
                return start
            if x in seen:
                continue
            seen.add(x)
            stack.extend(up.get(x, ()))
    return None


def ishares_id(x):
    return (x.get("etf_ticker"), x.get("stock_ticker"), x.get("source_file"))


def merge_block(w_src, l_src, key, preserved, absorbed):
    lb = l_src.get(key)
    if not lb:
        return
    wb = w_src.get(key)
    if not wb:
        w_src[key] = copy.deepcopy(lb)
        absorbed.append("sources.%s copiato dal perdente" % key)
    elif wb != lb:
        preserved["sources." + key] = copy.deepcopy(lb)
        absorbed.append("sources.%s: blocco del perdente diverso, conservato in history" % key)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("winner")
    ap.add_argument("loser")
    ap.add_argument("--why", default="")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--rename", default="", help="nuovo nome del vincitore (la correzione e tracciata in history)")
    ap.add_argument("--prefer-winner", action="append", default=[], metavar="SORGENTE:DESTINAZIONE",
                    help="per una relazione doppia con contenuto diverso: tiene quella del vincitore e conserva quella del perdente in history (ripetibile; ID finali, cioe del vincitore)")
    ap.add_argument("--prefer-loser", action="append", default=[], metavar="SORGENTE:DESTINAZIONE",
                    help="per una relazione doppia con contenuto diverso: sostituisce il contenuto di quella del vincitore con quello del perdente, e conserva il vecchio in history (ripetibile)")
    ap.add_argument("--drop-self-loop", action="append", default=[], metavar="SORGENTE:DESTINAZIONE",
                    help="relazione del perdente che diventerebbe un anello su se stessa: la toglie e la conserva in 'preserved' (ID prima dell'unione; ripetibile)")
    ap.add_argument("--history-letta", action="store_true",
                    help="conferma che la history di entrambe le entita e stata letta (obbligatoria con --apply)")
    ap.add_argument("--db", default="docs/data/database.json")
    ap.add_argument("--edf-orgs", default="docs/data/edf_orgs.json")
    a = ap.parse_args()

    if a.apply and not a.why.strip():
        sys.exit("ERRORE: con --apply serve --why con il motivo dell'unione (richiesto da UPDATE_PROTOCOL).")
    if a.apply and not a.history_letta:
        sys.exit("ERRORE: con --apply serve --history-letta: leggere prima la history di entrambe le entita (dry-run la stampa).")
    if a.winner == a.loser:
        sys.exit("ERRORE: vincitore e perdente coincidono.")

    db = json.load(open(a.db, encoding="utf-8"))
    ents = {e["id"]: e for e in db["entities"]}
    for i in (a.winner, a.loser):
        if i not in ents:
            sys.exit("ERRORE: %s non esiste." % i)
        if is_retired(ents[i]):
            sys.exit("ERRORE: %s e gia una scheda ritirata (entity_retired): nulla da fare." % i)
    w, l = ents[a.winner], ents[a.loser]

    wq, lq = w.get("wikidata_id"), l.get("wikidata_id")
    if wq and lq and wq != lq:
        sys.exit("ERRORE: wikidata_id diversi (%s contro %s): non sono lo stesso soggetto." % (wq, lq))

    absorbed, preserved, kept_rels = [], {}, []
    da_decidere = []   # solo a video: il valore scartato resta in 'preserved'
    if not wq and lq:
        w["wikidata_id"] = lq
        absorbed.append("wikidata_id %s adottato dal perdente (il vincitore non ne aveva)" % lq)

    # --- sources ---
    # setdefault non basta: una chiave presente con valore null resta None (es. sources.infonodes = null)
    if w.get("sources") is None:
        w["sources"] = {}
    w_src = w["sources"]
    l_src = l.get("sources") or {}
    new_is = [x for x in (l_src.get("ishares") or []) if ishares_id(x) not in {ishares_id(y) for y in (w_src.get("ishares") or [])}]
    if new_is:
        w_src["ishares"] = (w_src.get("ishares") or []) + copy.deepcopy(new_is)
        absorbed.append("sources.ishares: +%d voci (%s)" % (len(new_is), ", ".join("%s/%s" % (x.get("etf_ticker"), x.get("stock_ticker")) for x in new_is)))
    for key in l_src:
        if key in ("ishares", "infonodes"):
            continue
        wb, lb = w_src.get(key), l_src.get(key)
        # blocco EDF dello stesso PIC: e lo stesso dato aggiornato in momenti diversi, vince il piu recente
        if key == "edf" and wb and lb and wb != lb and wb.get("pic") == lb.get("pic") \
                and (lb.get("extracted_at") or "") > (wb.get("extracted_at") or ""):
            preserved["sources.edf (versione precedente del vincitore)"] = copy.deepcopy(wb)
            w_src["edf"] = copy.deepcopy(lb)
            absorbed.append("sources.edf: tenuto il blocco piu recente del perdente (%s contro %s), il precedente conservato in history"
                            % (lb.get("extracted_at"), wb.get("extracted_at")))
            continue
        if key == "crunchbase" and wb and lb and wb.get("profile_url") != lb.get("profile_url"):
            absorbed.append("ATTENZIONE crunchbase: profili diversi (%s contro %s): tenuto quello del vincitore, l'altro conservato in history; DA DECIDERE a mano"
                            % (wb.get("profile_url"), lb.get("profile_url")))
        merge_block(w_src, l_src, key, preserved, absorbed)
    if l_src.get("infonodes"):
        if w_src.get("infonodes") is None:
            w_src["infonodes"] = {}
        wi = w_src["infonodes"]
        diff = {}
        for k, v in l_src["infonodes"].items():
            # null = giudizio tolto (clear_classifications.py), campo assente = mai valutata: un giudizio tolto su una
            # scheda e presente sull'altra va visto da chi unisce; il valore resta quello di sempre (2026-12-22)
            if v is None:
                if k in CLASSIFICAZIONI and wi.get(k) is not None:
                    da_decidere.append("sources.infonodes.%s: giudizio tolto sul perdente (None), %r sul vincitore: tenuto quello del vincitore" % (k, wi[k]))
                continue
            # stesse regole di validate.py: defence_tech solo su schede IN- di tipo company, investor_category solo su
            # IV- e IN- (il ruolo investor il vincitore lo riceve dal perdente). Su un altro vincitore non si copia
            if (k == "defence_tech" and not (a.winner.startswith("IN-") and w.get("type") == "company")) \
                    or (k == "investor_category" and not a.winner.startswith(("IV-", "IN-"))):
                diff[k] = v
                da_decidere.append("sources.infonodes.%s: il perdente ha %r, ma il vincitore %s (%s) non puo avere il campo: non copiato, conservato in history" % (k, v, a.winner, w.get("type")))
            elif wi.get(k) is None:
                if k in CLASSIFICAZIONI and k in wi:
                    da_decidere.append("sources.infonodes.%s: giudizio tolto sul vincitore (None), %r sul perdente: copiato quello del perdente" % (k, v))
                wi[k] = copy.deepcopy(v)
                absorbed.append("sources.infonodes.%s copiato dal perdente" % k)
            elif wi[k] != v:
                diff[k] = v
                if k in CLASSIFICAZIONI:
                    da_decidere.append("sources.infonodes.%s: giudizi diversi (%r sul vincitore, %r sul perdente): tenuto quello del vincitore, l'altro conservato in history" % (k, wi[k], v))
        if diff:
            preserved["sources.infonodes"] = diff
            absorbed.append("sources.infonodes: %d campi diversi conservati in history (%s)" % (len(diff), ", ".join(diff)))

    rename_entry = None
    if a.rename.strip() and a.rename.strip() != w.get("name"):
        rename_entry = {"date": TODAY, "action": "field_corrected", "field": "name", "old_value": w.get("name"),
                        "new_value": a.rename.strip(), "author": AUTHOR,
                        "note": "Nome aggiornato in occasione dell'unione con %s (%s)." % (a.loser, l.get("name"))}
        absorbed.append("nome del vincitore: '%s' -> '%s'" % (w.get("name"), a.rename.strip()))

    # --- roles ---
    roles = sorted(set(w.get("roles") or []) | set(l.get("roles") or []))
    if roles != sorted(w.get("roles") or []):
        w["roles"] = roles
        absorbed.append("roles -> %s" % roles)

    # --- relazioni ---
    rels = db["relationships"]
    w_rels = {}
    for r in rels:
        if a.winner in (r["source"], r["target"]):
            w_rels.setdefault(rel_key(r), []).append(r)
    redirected, dropped, conflicts = [], [], []
    pref_w, pref_l = set(a.prefer_winner), set(a.prefer_loser)
    if pref_w & pref_l:
        sys.exit("ERRORE: la stessa coppia e indicata sia con --prefer-winner sia con --prefer-loser: %s" % sorted(pref_w & pref_l))
    used = set()
    drop_loops, loops = set(a.drop_self_loop), []
    kept_winner, replaced = [], []   # kept_winner: relazioni del perdente scartate; replaced: (relazione del vincitore, relazione del perdente)
    for r in rels:
        if a.loser not in (r["source"], r["target"]):
            continue
        new = dict(r)
        if new["source"] == a.loser:
            new["source"] = a.winner
        if new["target"] == a.loser:
            new["target"] = a.winner
        if new["source"] == new["target"]:
            if "%s:%s" % (r["source"], r["target"]) in drop_loops:
                loops.append(r)
                continue
            conflicts.append("relazione %s -> %s diventerebbe un anello su se stessa" % (r["source"], r["target"]))
            continue
        twins = w_rels.get(rel_key(new), [])
        if twins:
            if any(rel_payload(t) == rel_payload(new) for t in twins):
                dropped.append(r)
            elif "%s:%s" % (new["source"], new["target"]) in pref_w and len(twins) == 1:
                used.add("%s:%s" % (new["source"], new["target"]))
                kept_winner.append(r)
            elif "%s:%s" % (new["source"], new["target"]) in pref_l and len(twins) == 1:
                used.add("%s:%s" % (new["source"], new["target"]))
                replaced.append((twins[0], r))
            else:
                conflicts.append("relazione doppia %s -> %s (%s) con contenuto diverso: %s contro %s" % (
                    new["source"], new["target"], new["type"], rel_payload(twins[0]), rel_payload(new)))
        else:
            redirected.append(r)
    if (pref_w | pref_l) - used and not conflicts:
        sys.exit("ERRORE: coppie indicate in --prefer-winner/--prefer-loser che non sono relazioni doppie con contenuto diverso: %s" % sorted((pref_w | pref_l) - used))
    unused_loops = drop_loops - {"%s:%s" % (r["source"], r["target"]) for r in loops}
    if unused_loops and not conflicts:
        sys.exit("ERRORE: coppie indicate in --drop-self-loop che non diventerebbero un anello: %s" % sorted(unused_loops))
    if conflicts:
        print("OPERAZIONE FERMATA, conflitti da risolvere a mano:")
        for c in conflicts:
            print("  -", c)
        sys.exit(2)
    gone = {id(x) for x in dropped + kept_winner + loops} | {id(l_) for _, l_ in replaced}
    cyc = parte_di_cycle(rels, a.loser, a.winner, gone, {id(t): l_.get("current") for t, l_ in replaced})
    if cyc:
        print("OPERAZIONE FERMATA: dopo l'unione i legami parte_di correnti formerebbero un ciclo passante per %s. Risolvere a mano (chiudere uno dei legami prima dell'unione)." % cyc)
        sys.exit(2)
    if loops:
        preserved["self_loop_dropped"] = copy.deepcopy(loops)
        absorbed.append("relazioni: %d diventerebbero un anello su se stesse, tolte (--drop-self-loop) e conservate in history" % len(loops))
    if dropped:
        preserved["relationships_dropped"] = copy.deepcopy(dropped)
        absorbed.append("relazioni: %d identiche a quelle del vincitore, tolte e conservate in history" % len(dropped))
    if redirected:
        absorbed.append("relazioni: %d spostate sul vincitore" % len(redirected))
    if kept_winner:
        preserved["relationships_conflicting_dropped"] = copy.deepcopy(kept_winner)
        absorbed.append("relazioni doppie con contenuto diverso: %d tenuta quella del vincitore (--prefer-winner), quella del perdente conservata in history" % len(kept_winner))
    if replaced:
        preserved["relationships_conflicting_replaced"] = [{"source": t["source"], "target": t["target"], "winner_version_before": rel_payload(t), "loser_version_used": rel_payload(l_)} for t, l_ in replaced]
        absorbed.append("relazioni doppie con contenuto diverso: %d con il contenuto del perdente (--prefer-loser), il vecchio conservato in history" % len(replaced))

    # --- history e validation del vincitore ---
    why = a.why.strip() or "(motivo non indicato: dry-run)"
    # Le voci che dichiarano ritirato il perdente (history 'entity_retired', validation 'retired') non vanno
    # tra le voci attive del vincitore, che ne erediterebbe lo stato: restano sul perdente e, in copia,
    # in 'preserved' della dedup_decision (nessuna perdita di informazioni).
    retire_marks = [h for h in (l.get("history") or []) if h.get("action") == "entity_retired"] \
        + [v for v in (l.get("validation") or []) if v.get("status") == "retired"]
    w_hist_add = [dict(h, from_entity=a.loser) for h in (l.get("history") or []) if h.get("action") != "entity_retired"]
    # confirmed_no_entry (2026-12-12, revisione di Gambaro): "cercata su Wikidata, nessun elemento". Se dopo
    # l'unione il vincitore ha un wikidata_id (suo o adottato dal perdente), la voce del perdente copiata sul
    # vincitore sarebbe falsa: non si copia, resta sulla scheda ritirata e, in copia, in 'preserved' (come le voci
    # di ritiro). Senza QID finale si copia come prima (stessa entita, la ricerca vale anche per il vincitore).
    final_qid = w.get("wikidata_id")
    no_entry_marks = [v for v in (l.get("validation") or []) if v.get("status") == "confirmed_no_entry"] if final_qid else []
    w_statuses = {v.get("status") for v in (w.get("validation") or [])}
    w_val_add = [dict(v, from_entity=a.loser) for v in (l.get("validation") or [])
                 if v.get("status") not in w_statuses and v.get("status") != "retired"
                 and not (final_qid and v.get("status") == "confirmed_no_entry")]
    if retire_marks:
        preserved["loser_retirement_entries"] = copy.deepcopy(retire_marks)
        absorbed.append("voci che dichiarano ritirato il perdente: %d non copiate tra history/validation del vincitore, conservate in history" % len(retire_marks))
    segnali_unione = []
    if no_entry_marks:
        preserved["loser_no_entry_entries_not_copied"] = copy.deepcopy(no_entry_marks)
        absorbed.append("voci confirmed_no_entry del perdente: %d non copiate sul vincitore (che ha il wikidata_id %s), conservate in history" % (len(no_entry_marks), final_qid))
        segnali_unione.append("il perdente %s ha %d voci confirmed_no_entry (nessun elemento Wikidata) ma il vincitore ha il wikidata_id %s%s: non copiate sul vincitore, conservate in 'preserved'; spiegare nel --why"
                              % (a.loser, len(no_entry_marks), final_qid, " (adottato dal perdente)" if not wq else ""))
    if not wq and lq and any(v.get("status") == "confirmed_no_entry" for v in (w.get("validation") or [])):
        segnali_unione.append("il vincitore %s ha una voce confirmed_no_entry e riceve dal perdente il wikidata_id %s: la voce resta (validation solo in aggiunta), spiegare nel --why"
                              % (a.winner, lq))
    decision = {
        "date": TODAY, "action": "dedup_decision", "author": AUTHOR, "field": "entity",
        "old": None, "new": "merged from %s" % a.loser,
        "note": "Unita %s (%s) in questa entita. Motivo: %s" % (a.loser, l.get("name"), why),
        "absorbed": absorbed, "loser_name": l.get("name"),
    }
    if preserved:
        decision["preserved"] = preserved

    # --- edf_orgs ---
    eo, eo_hits = None, []
    try:
        eo = json.load(open(a.edf_orgs, encoding="utf-8"))
        eo_hits = [pic for pic, o in eo["orgs"].items() if o.get("db_id") == a.loser]
    except FileNotFoundError:
        pass

    # --- lettura della history (passo obbligatorio del processo, richiesta di Nelson 2026-11-12) ---
    SEGNALI = {"qid_removed", "cb_wrong_entity", "accepted_duplicate", "share_class_variant", "retired",
               "qid_nulled_duplicate", "duplicate_wikidata_id", "field_conflict", "merged_from", "confirmed_no_entry"}
    for ent in (w, l):
        print("\n  HISTORY di %s (%s): %d voci di history, %d di validation" % (ent["id"], ent.get("name"), len(ent.get("history", [])), len(ent.get("validation", []))))
        for h in ent.get("history", []):
            print("    H %s | %s | %s | %s" % (h.get("date") or h.get("datestamp"), h.get("author") or h.get("script"),
                                                 h.get("field") or h.get("action"), str(h.get("description") or h.get("note") or "")[:150]))
        for v in ent.get("validation", []):
            flag = "  <-- SEGNALE" if v.get("status") in SEGNALI else ""
            print("    V %s | %s | %s%s" % (v.get("datestamp"), v.get("status"), str(v.get("description") or v.get("note") or "")[:120], flag))
    print()

    # --- rapporto ---
    print("%s %s: %s (%s)  <-  %s (%s)" % ("APPLICA" if a.apply else "DRY-RUN", "unione", a.winner, w.get("name"), a.loser, l.get("name")))
    print("  motivo: %s" % why)
    for x in absorbed or ["nulla da assorbire"]:
        print("  -", x)
    print("  history del perdente copiate sul vincitore: %d | validation: %d" % (len(w_hist_add), len(w_val_add)))
    print("  edf_orgs.json: %d PIC da riassegnare %s" % (len(eo_hits), eo_hits))
    print("  il perdente resta nel database come SCHEDA RITIRATA (canonical = %s)" % a.winner)
    for x in da_decidere:
        print("  DA DECIDERE a mano:", x)
    for x in segnali_unione:
        print("  SEGNALE:", x)
    if not a.apply:
        print("\nDRY-RUN: nessuna modifica scritta.")
        return

    # --- applicazione ---
    for r in dropped + kept_winner + loops:
        rels.remove(r)
    for t, l_ in replaced:
        before = rel_payload(t)
        for k in list(rel_payload(t)):
            del t[k]
        t.update(rel_payload(l_))
        t.setdefault("history", []).append(rel_hist(t, "content", before, rel_payload(l_),
                                            "Content replaced with the version of %s (merge, --prefer-loser); previous content kept in history of %s" % (a.loser, a.winner)))
    for r in replaced:
        rels.remove(r[1])
    for r in redirected:
        field = "source" if r["source"] == a.loser else "target"
        if r["source"] == a.loser:
            r["source"] = a.winner
        if r["target"] == a.loser:
            r["target"] = a.winner
        r.setdefault("history", []).append(rel_hist(r, field, a.loser, a.winner,
                                            "Entity reference redirected: %s -> %s (merge)" % (a.loser, a.winner)))
    w.setdefault("history", []).extend(w_hist_add)
    if rename_entry:
        w["name"] = rename_entry["new_value"]
        w["history"].append(rename_entry)
    w["history"].append(decision)
    w.setdefault("validation", []).extend(w_val_add)
    w["validation"].append({"status": "merged_from", "description": "Entity %s (%s) merged into this one on %s and left as a retired entity." % (a.loser, l.get("name"), TODAY),
                            "author": AUTHOR, "datestamp": TODAY})
    note = "Duplicato di %s (%s). Unita il %s: relazioni e dati spostati sul vincitore, contenuto originale conservato qui. Motivo: %s" % (a.winner, w.get("name"), TODAY, why)
    l.setdefault("history", []).append({"action": "entity_retired", "note": note, "canonical": a.winner, "author": AUTHOR, "datestamp": TODAY})
    l.setdefault("validation", []).append({"status": "retired", "description": note, "canonical": a.winner, "author": AUTHOR, "datestamp": TODAY})
    db["_updated"] = TODAY
    with open(a.db, "w", encoding="utf-8") as f:
        f.write(json.dumps(db, indent=2, ensure_ascii=False))
    if eo and eo_hits:
        for pic in eo_hits:
            eo["orgs"][pic]["db_id"] = a.winner
        with open(a.edf_orgs, "w", encoding="utf-8") as f:
            f.write(json.dumps(eo, indent=2, ensure_ascii=False))
    left = [r for r in db["relationships"] if a.loser in (r["source"], r["target"])]
    print("\nScritto %s. Relazioni ancora legate al perdente: %d." % (a.db, len(left)))
    print("Ora: python3 scripts/validate.py %s" % (a.db if a.db != "docs/data/database.json" else ""))


main()
