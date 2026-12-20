#!/usr/bin/env python3
"""
check_b3_branch.py - controllo UNICO, in sola lettura, delle unioni/pulizie di B3 su un branch.

Confronta docs/data/database.json del working tree con quello di un riferimento git (default origin/main)
e verifica che il branch abbia fatto SOLO quello che deve:
  1. nessuna entita aggiunta o rimossa (le schede ritirate restano nel database);
  2. ogni entita cambiata e o una scheda ritirata nuova, o un suo canonico, o una con una voce qid_removed nuova,
     o una con una voce relationships_removed nuova (patch_remove_relationships.py, 2026-12-03),
     o una con una voce cb_wrong_entity nuova (patch_clear_crunchbase.py, 2026-12-04),
     o una con un QID messo (voce di history nuova wikidata_id da null a un QID, search_missing_qids.py, 2026-12-05),
     o una con una voce infonodes_field_removed / infonodes_field_set nuova (patch_clear_infonodes.py,
     patch_set_infonodes.py, 2026-12-05),
     o una rinominata (voce di history field_corrected sul nome, patch_rename_entity.py, 2026-12-13),
     o una con sources.wikidata scritto da enrich_wikidata.py su un QID invariato (2026-12-13),
     o una con una voce confirmed_no_entry nuova (add_validation.py, 2026-12-13);
     le schede attese solo per relationships_removed possono cambiare solo history e validation, quelle per qid_removed
     anche wikidata_id e sources.wikidata, quelle per cb_wrong_entity anche sources.crunchbase, che deve passare da un
     blocco a null con il blocco di prima intero nel campo old di una sola voce di history nuova e l'URL del profilo
     in cb_url_removed, oppure, se dopo c'e patch_set_crunchbase.py, al blocco nuovo della voce di history successiva
     (old null) con una voce crunchbase_enriched nuova (2c); quelle con un QID messo anche wikidata_id e sources.wikidata;
     quelle con campi di sources.infonodes tolti o messi anche sources.infonodes;
     2c vale anche per i canonici, sulle sole voci cb_wrong_entity proprie (non copiate dall'unione, from_entity);
     2d: wikidata_id cambiato solo come lo registrano le voci di history nuove (ogni QID tolto con la sua voce
     qid_removed, ogni QID messo con la sua voce da null a QID: un qid_removed non giustifica un QID nuovo);
     2e: sulle schede con un QID messo, sources.wikidata cambia solo con le voci di enrich_wikidata.py /
     patch_qid_removed.py; 2f: ogni campo di sources.infonodes cambiato ha la sua voce di history, e le voci tolte e
     messe corrispondono ai campi elencati nelle voci di validation nuove;
     2g (2026-12-13): rinomina = catena di voci field_corrected (field name, old_value = nome di quel momento,
     new_value = nome nuovo, author patch_rename_entity.py) che porta al nome di ora, ognuna con la sua voce confirmed
     "Name corrected: 'vecchio' -> 'nuovo'."; 2h: arricchimento su QID invariato = sources.wikidata da null a un
     blocco, con UNA voce di history di enrich_wikidata.py (old null, new "sources.wikidata populated (QID)") e UNA
     voce wikidata_enriched (stesso QID e label del blocco); un blocco sostituito non e accettato qui; 2i:
     confirmed_no_entry = una sola voce di validation nuova, nient'altro cambiato, scheda senza wikidata_id e non
     edf_project, testo con "Decisive evidence:" e "Weak point:";
  3. per ogni entita cambiata, la history e la validation di prima sono un PREFISSO di quelle di ora (append-only);
  4. ogni scheda ritirata nuova: contenuto originale (nome, wikidata_id, sources) invariato; canonical esistente, attivo e non scheda ritirata;
  5. nessuna relazione punta a una scheda ritirata;
  6. relazioni tolte: ognuna ha una equivalente rimasta (stessi source/target/type dopo il reindirizzamento),
     oppure e un anello su se stesso tolto con --drop-self-loop e conservato nella history del vincitore,
     oppure e conservata INTERA (identica a quella di prima) nel campo old di una voce di history nuova
     con field "relationships" di una sua estremita (source o target) che ha una voce relationships_removed nuova,
     e non e piu nel database (una copia di una relazione ancora presente e un errore);
  7. nessun wikidata_id condiviso tra entita ATTIVE che non fosse gia condiviso prima;
  8. edf_orgs.json: nessun db_id punta a una scheda ritirata;
  9. conteggi: entita totali uguali, attive calano del numero di schede ritirate nuove, relazioni calano del numero di tolte.
Exit 0 se tutto ok, 1 altrimenti. Non scrive nulla.

Uso (dalla radice): python3 -I scripts/check_b3_branch.py [--base origin/main | --base-file PERCORSO]
    [--db PERCORSO] [--edf-orgs PERCORSO]
"""
import argparse, json, re, subprocess, sys
from collections import Counter, defaultdict

DB = "docs/data/database.json"
EO = "docs/data/edf_orgs.json"


def git_json(ref, path):
    out = subprocess.run(["git", "show", "%s:%s" % (ref, path)], capture_output=True, check=True).stdout
    return json.loads(out.decode("utf-8"))


def retired(e):
    return any(h.get("action") == "entity_retired" for h in e.get("history", []))


def canonical(e):
    for h in e.get("history", []):
        if h.get("action") == "entity_retired":
            return h.get("canonical")


def own_new(e0, e1, k):
    """Voci nuove (in coda) di history o validation, senza quelle copiate da un'unione (from_entity)."""
    return [x for x in e1.get(k, [])[len(e0.get(k, [])):] if not x.get("from_entity")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--base-file", default=None,
                    help="database di base letto da un file invece che da git (per le prove; 2026-12-13)")
    ap.add_argument("--db", default=DB, help="database da controllare (per le prove su copie)")
    ap.add_argument("--edf-orgs", default=EO)
    a = ap.parse_args()
    old = json.load(open(a.base_file, encoding="utf-8")) if a.base_file else git_json(a.base, DB)
    if a.base_file:
        a.base = a.base_file
    new = json.load(open(a.db, encoding="utf-8"))
    errs, notes = [], []
    E0 = {e["id"]: e for e in old["entities"]}
    E1 = {e["id"]: e for e in new["entities"]}

    if set(E0) != set(E1):
        errs.append("entita aggiunte: %s, rimosse: %s" % (sorted(set(E1) - set(E0)), sorted(set(E0) - set(E1))))
    new_ret = sorted(i for i in E1 if i in E0 and retired(E1[i]) and not retired(E0[i]))
    winners = sorted({canonical(E1[i]) for i in new_ret})
    # voce nuova = piu voci con quello stato di prima (la validation e append-only, controllo 3): cosi conta anche
    # una seconda qid_removed su una scheda che ne aveva gia una (blocco orfano, patch_qid_removed.py --orphan-wikidata-block)
    nstat = lambda e, st: sum(1 for v in e.get("validation", []) if v.get("status") == st)
    qid_rem = sorted(i for i in E1 if i in E0 and nstat(E1[i], "qid_removed") > nstat(E0[i], "qid_removed"))
    rel_rem = sorted(i for i in E1 if i in E0 and nstat(E1[i], "relationships_removed") > nstat(E0[i], "relationships_removed"))
    cb_rem = sorted(i for i in E1 if i in E0 and nstat(E1[i], "cb_wrong_entity") > nstat(E0[i], "cb_wrong_entity"))
    # (2026-12-05) QID messo: voce di history nuova propria con field wikidata_id da null a un QID (search_missing_qids.py
    # --apply); campi di sources.infonodes tolti o messi: voce di validation nuova (patch_clear_infonodes.py,
    # patch_set_infonodes.py)
    qid_set = sorted(i for i in E1 if i in E0 and any(
        h.get("field") == "wikidata_id" and h.get("old") is None and h.get("new")
        for h in own_new(E0[i], E1[i], "history")))
    inf_rem = sorted(i for i in E1 if i in E0 and nstat(E1[i], "infonodes_field_removed") > nstat(E0[i], "infonodes_field_removed"))
    inf_set = sorted(i for i in E1 if i in E0 and nstat(E1[i], "infonodes_field_set") > nstat(E0[i], "infonodes_field_set"))
    # (2026-12-13) rinomina: voce di history nuova propria con field name (patch_rename_entity.py); arricchimento
    # Wikidata su QID invariato: voce di history nuova propria con field sources.wikidata, fuori dai casi qid_set e
    # qid_removed (che hanno il loro controllo); confirmed_no_entry: voce di validation nuova propria con quello stato
    renamed = sorted(i for i in E1 if i in E0 and any(
        h.get("field") == "name" for h in own_new(E0[i], E1[i], "history")))
    wd_enr = sorted(i for i in E1 if i in E0 and i not in qid_set and i not in qid_rem and any(
        h.get("field") == "sources.wikidata" for h in own_new(E0[i], E1[i], "history")))
    no_entry = sorted(i for i in E1 if i in E0 and any(
        v.get("status") == "confirmed_no_entry" for v in own_new(E0[i], E1[i], "validation")))
    # (2026-12-13, revisione di Antonioli) rinomina, arricchimento e confirmed_no_entry valgono solo su schede attive
    # nella base: i tre script rifiutano le schede ritirate, quindi una modifica cosi su una ritirata e fatta a mano
    for label, ids in (("rinomina", renamed), ("arricchimento Wikidata", wd_enr), ("confirmed_no_entry", no_entry)):
        for i in ids:
            if retired(E0[i]):
                errs.append("%s (%s): la scheda e ritirata nella base; gli script non toccano le schede ritirate" % (i, label))
    expected = (set(new_ret) | set(winners) | set(qid_rem) | set(rel_rem) | set(cb_rem) | set(qid_set) | set(inf_rem)
                | set(inf_set) | set(renamed) | set(wd_enr) | set(no_entry))
    changed = sorted(i for i in E1 if i in E0 and E1[i] != E0[i])
    for i in changed:
        if i not in expected:
            errs.append("%s e cambiata ma non e scheda ritirata, canonico, qid_removed, relationships_removed o cb_wrong_entity"
                        " (ne QID messo, ne infonodes_field_removed/infonodes_field_set, ne rinomina,"
                        " ne arricchimento Wikidata, ne confirmed_no_entry)" % i)
    for i in expected:
        if i in E1 and i not in changed:
            errs.append("%s e attesa cambiata ma e identica a prima" % i)
    # 2b (2026-12-03, revisione di Brontolo E1): le schede attese SOLO per relationships_removed possono cambiare
    # soltanto history e validation (le relazioni stanno nella lista globale, controllo 6); quelle attese per
    # qid_removed anche wikidata_id e sources.wikidata; quelle per cb_wrong_entity anche sources.crunchbase
    # (2026-12-04). Una scheda con piu stati nuovi somma i campi ammessi. Schede ritirate nuove e canonici: come
    # prima (controllo 4).
    for i in changed:
        if i in new_ret or i in winners or i not in expected:
            continue
        ok = {"history", "validation"}
        ok_src = set()
        if i in qid_rem:
            ok.add("wikidata_id")
            ok_src.add("wikidata")
        if i in cb_rem:
            ok_src.add("crunchbase")
        if i in qid_set:
            ok.add("wikidata_id")
            ok_src.add("wikidata")
        if i in inf_rem or i in inf_set:
            ok_src.add("infonodes")
        if i in renamed:
            ok.add("name")
        if i in wd_enr:
            ok_src.add("wikidata")
        why = "+".join(s for s, l in (("qid_removed", qid_rem), ("relationships_removed", rel_rem),
                                      ("cb_wrong_entity", cb_rem), ("qid_set", qid_set),
                                      ("infonodes_field_removed", inf_rem), ("infonodes_field_set", inf_set),
                                      ("rinomina", renamed), ("wikidata_enriched", wd_enr),
                                      ("confirmed_no_entry", no_entry)) if i in l)
        for k in sorted(set(E0[i]) | set(E1[i])):
            if k in ok or k == "sources" or E0[i].get(k) == E1[i].get(k):
                continue
            errs.append("%s (%s): campo %s cambiato, non ammesso per questo stato" % (i, why, k))
        s0, s1 = E0[i].get("sources") or {}, E1[i].get("sources") or {}
        for k in sorted(set(s0) | set(s1)):
            if k not in ok_src and s0.get(k) != s1.get(k):
                errs.append("%s (%s): campo sources.%s cambiato, non ammesso per questo stato" % (i, why, k))
    # 2c (2026-12-04): cb_wrong_entity nuova = blocco tolto con patch_clear_crunchbase.py. Prima c'era un blocco,
    # ora sources.crunchbase e null; il blocco di prima e INTERO nel campo old di UNA voce di history nuova
    # (field sources.crunchbase, new null) e l'URL del profilo e in cb_url_removed della voce di validation nuova.
    # (2026-12-05) Dopo la voce di rimozione puo esserci UNA voce di patch_set_crunchbase.py (old null, new = blocco
    # nuovo): allora sources.crunchbase e quel blocco, con una voce crunchbase_enriched nuova che ne porta l'URL in
    # cb_url, e il profilo messo non e quello tolto.
    # Canonici (2026-12-05, «2c sui canonici»): l'unione copia dal perdente le voci di validation con stati che il
    # vincitore non ha (con from_entity) e puo copiare il blocco Crunchbase del perdente; si guardano solo le voci
    # cb_wrong_entity proprie del canonico: una sola, con una sola voce di history propria sources.crunchbase new null
    # il cui old e il blocco intero del canonico o di un suo perdente di questo branch, l'URL in cb_url_removed, e il
    # profilo tolto non deve essere (di nuovo) in sources.crunchbase. Le schede ritirate nuove restano escluse.
    for i in cb_rem:
        if i in new_ret:
            continue
        b0 = (E0[i].get("sources") or {}).get("crunchbase")
        s1 = E1[i].get("sources") or {}
        hs = [h for h in own_new(E0[i], E1[i], "history") if h.get("field") == "sources.crunchbase"]
        vs = [v for v in own_new(E0[i], E1[i], "validation") if v.get("status") == "cb_wrong_entity"]
        if i in winners:
            if not vs:
                continue
            olds = [b0] + [(E0[j].get("sources") or {}).get("crunchbase") for j in new_ret if canonical(E1[j]) == i]
            olds = [b for b in olds if isinstance(b, dict) and b]
            if len(vs) != 1:
                errs.append("%s (canonico, cb_wrong_entity): piu di una voce cb_wrong_entity nuova" % i)
            cl = [h for h in hs if h.get("new") is None]
            if len(cl) != 1 or cl[0].get("old") not in olds:
                errs.append("%s (canonico, cb_wrong_entity): serve una sola voce di history nuova sources.crunchbase con "
                            "new null e old = blocco intero del canonico o di un suo perdente (trovate %d)" % (i, len(cl)))
                continue
            gone = cl[0]["old"].get("profile_url")
            if vs[0].get("cb_url_removed") != gone:
                errs.append("%s (canonico, cb_wrong_entity): cb_url_removed %r diverso dal profile_url del blocco tolto %r"
                            % (i, vs[0].get("cb_url_removed"), gone))
            b1 = s1.get("crunchbase")
            if isinstance(b1, dict) and b1.get("profile_url") == gone:
                errs.append("%s (canonico, cb_wrong_entity): il profilo tolto %r e ancora in sources.crunchbase" % (i, gone))
            continue
        if not isinstance(b0, dict) or not b0:
            errs.append("%s (cb_wrong_entity): prima non aveva un blocco sources.crunchbase da togliere" % i)
            continue
        if len(hs) == 2 and hs[1].get("old") is None and isinstance(hs[1].get("new"), dict) and hs[1]["new"]:
            blk = hs[1]["new"]
            if s1.get("crunchbase") != blk:
                errs.append("%s (cb_wrong_entity + patch_set_crunchbase): sources.crunchbase diverso dal blocco nuovo "
                            "della voce di history" % i)
            ce = [v for v in own_new(E0[i], E1[i], "validation") if v.get("status") == "crunchbase_enriched"]
            if len(ce) != 1 or ce[0].get("cb_url") != blk.get("profile_url"):
                errs.append("%s (cb_wrong_entity + patch_set_crunchbase): serve una sola voce crunchbase_enriched nuova "
                            "con cb_url = profile_url del blocco messo %r" % (i, blk.get("profile_url")))
            if blk.get("profile_url") == b0.get("profile_url"):
                errs.append("%s (cb_wrong_entity + patch_set_crunchbase): il blocco messo e dello stesso profilo tolto %r"
                            % (i, b0.get("profile_url")))
            hs = hs[:1]
        elif "crunchbase" not in s1 or s1["crunchbase"] is not None:
            errs.append("%s (cb_wrong_entity): sources.crunchbase non e null" % i)
        if nstat(E1[i], "cb_wrong_entity") - nstat(E0[i], "cb_wrong_entity") != 1:
            errs.append("%s (cb_wrong_entity): piu di una voce cb_wrong_entity nuova" % i)
        if len(hs) != 1 or hs[0].get("old") != b0 or hs[0].get("new") is not None:
            errs.append("%s (cb_wrong_entity): serve una sola voce di history nuova sources.crunchbase con old = blocco "
                        "di prima intero e new null (trovate %d)" % (i, len(hs)))
        if vs and vs[0].get("cb_url_removed") != b0.get("profile_url"):
            errs.append("%s (cb_wrong_entity): cb_url_removed %r diverso dal profile_url di prima %r"
                        % (i, vs[0].get("cb_url_removed"), b0.get("profile_url")))

    # 2d (2026-12-05): wikidata_id. Sulle schede attese (non ritirate nuove, non canonici: l'unione puo adottare il
    # QID del perdente) il valore di ora deve essere quello a cui portano, in ordine, le voci di history nuove con
    # field wikidata_id: ogni voce parte dal valore di quel momento; una rimozione (new null) ha la sua voce
    # qid_removed nuova con wikidata_id_removed uguale; un QID nuovo ha la sua voce (old null, new QID). Cosi un QID
    # cambiato senza voce, o messo dopo un qid_removed senza una sua voce, e un errore.
    for i in changed:
        if i in new_ret or i in winners or i not in expected:
            continue
        q0, q1 = E0[i].get("wikidata_id"), E1[i].get("wikidata_id")
        hq = [h for h in own_new(E0[i], E1[i], "history") if h.get("field") == "wikidata_id"]
        if q0 == q1 and not hq:
            continue
        rq = Counter(v.get("wikidata_id_removed") for v in own_new(E0[i], E1[i], "validation")
                     if v.get("status") == "qid_removed")
        cur = q0
        for h in hq:
            if h.get("old") != cur:
                errs.append("%s: voce di history wikidata_id con old %r, ma il QID in quel momento era %r" % (i, h.get("old"), cur))
            if h.get("new") is None:
                if rq[h.get("old")] < 1:
                    errs.append("%s: QID %s tolto senza una voce qid_removed nuova che lo nomini" % (i, h.get("old")))
                rq[h.get("old")] -= 1
            elif h.get("old") is not None:
                errs.append("%s: QID cambiato direttamente da %s a %s: va tolto (qid_removed) e poi messo" % (i, h.get("old"), h.get("new")))
            cur = h.get("new")
        if cur != q1:
            errs.append("%s: wikidata_id di ora %r (prima %r), ma le voci di history nuove portano a %r (QID cambiato senza "
                        "voce che lo registri; un qid_removed non giustifica un QID nuovo)" % (i, q1, q0, cur))

    # 2e (2026-12-05): sources.wikidata sulle schede con un QID messo. Le voci nuove, in ordine: patch_qid_removed.py
    # --clear-wikidata-block (voce wikidata_id con old_sources_wikidata = blocco intero) e --orphan-wikidata-block
    # (field sources.wikidata, old = blocco intero, new null) lo portano a null; enrich_wikidata.py (field
    # sources.wikidata, new "sources.wikidata populated (QID)") lo scrive per il QID di quel momento, con old null se
    # prima non c'era un blocco oppure, dal 2026-12-11 (--force), old = blocco sostituito intero; con una voce
    # wikidata_enriched nuova.
    # Senza voci il blocco resta com'e; se resta un blocco di prima su un QID nuovo, e una nota.
    for i in qid_set:
        if i in new_ret or i in winners or i not in changed:
            continue
        b0 = (E0[i].get("sources") or {}).get("wikidata")
        b1 = (E1[i].get("sources") or {}).get("wikidata")
        curb, curq, enriched = b0, E0[i].get("wikidata_id"), 0
        # dopo una voce di enrich_wikidata.py il blocco scritto non e nella history (new e un testo): una rimozione
        # successiva (revisione di Dotto 2, F1) va bene se conserva un blocco intero non vuoto
        same = lambda old, cb: old == cb if cb != "scritto" else (isinstance(old, dict) and bool(old))
        for h in own_new(E0[i], E1[i], "history"):
            f = h.get("field")
            if f == "wikidata_id":
                if "old_sources_wikidata" in h:
                    if not same(h["old_sources_wikidata"], curb):
                        errs.append("%s (qid_set): old_sources_wikidata della voce wikidata_id diverso dal blocco di quel momento" % i)
                    curb = None
                curq = h.get("new")
            elif f == "sources.wikidata" and h.get("new") is None:
                if not curb or not same(h.get("old"), curb):
                    errs.append("%s (qid_set): voce sources.wikidata -> null con old diverso dal blocco di quel momento" % i)
                curb = None
            elif f == "sources.wikidata":
                # dal 2026-12-11 enrich_wikidata.py --force conserva il blocco sostituito in old: va bene se e quello
                if curb and not same(h.get("old"), curb):
                    errs.append("%s (qid_set): sources.wikidata riscritto su un blocco esistente senza conservarlo" % i)
                if not curq or not re.search(r"\(%s\)" % re.escape(curq), str(h.get("new"))):
                    errs.append("%s (qid_set): voce sources.wikidata %r non e per il QID di quel momento %r" % (i, h.get("new"), curq))
                curb, enriched = "scritto", enriched + 1
        if curb == "scritto":
            if not isinstance(b1, dict) or not b1:
                errs.append("%s (qid_set): la history dice sources.wikidata scritto, ma il blocco e vuoto" % i)
            nv = sum(1 for v in own_new(E0[i], E1[i], "validation") if v.get("status") == "wikidata_enriched")
            if nv < enriched:
                errs.append("%s (qid_set): voci enrich_wikidata.py nella history %d, voci wikidata_enriched nuove %d" % (i, enriched, nv))
        elif curb != b1:
            errs.append("%s (qid_set): sources.wikidata cambiato senza una voce di history che lo registri" % i)
        elif isinstance(b1, dict) and b1:
            notes.append("%s: QID messo (%s) ma sources.wikidata e ancora il blocco di prima (label %r): "
                         "enrich_wikidata.py non lo riscrive senza --force" % (i, E1[i].get("wikidata_id"), b1.get("label")))

    # 2f (2026-12-05): sources.infonodes sulle schede con infonodes_field_removed / infonodes_field_set nuove (non
    # canonici: l'unione copia campi del perdente senza voce di campo). Ogni campo arriva al valore di ora con le voci
    # di history nuove "sources.infonodes.<campo>", in ordine, ciascuna dal valore di quel momento: tolta (new null,
    # patch_clear_infonodes.py) o messa su un campo vuoto (old null, patch_set_infonodes.py). Le voci tolte e messe
    # sono quelle elencate in fields_removed / fields_set delle voci di validation nuove, ne piu ne meno.
    for i in sorted(set(inf_rem) | set(inf_set)):
        if i in new_ret or i in winners or i not in changed:
            continue
        f0 = (E0[i].get("sources") or {}).get("infonodes") or {}
        f1 = (E1[i].get("sources") or {}).get("infonodes") or {}
        vrem, vset, hrem, hset = Counter(), Counter(), Counter(), Counter()
        for v in own_new(E0[i], E1[i], "validation"):
            if v.get("status") == "infonodes_field_removed":
                vrem.update(v.get("fields_removed") or [])
            elif v.get("status") == "infonodes_field_set":
                vset.update(v.get("fields_set") or [])
        cur = dict(f0)
        for h in own_new(E0[i], E1[i], "history"):
            f = h.get("field") or ""
            if not f.startswith("sources.infonodes."):
                continue
            k = f[len("sources.infonodes."):]
            if h.get("old") != cur.get(k):
                errs.append("%s: voce di history %s con old %r, ma il campo in quel momento era %r" % (i, f, h.get("old"), cur.get(k)))
            if h.get("new") is None and h.get("old") is not None:
                hrem[k] += 1
            elif h.get("old") is None and h.get("new") is not None:
                hset[k] += 1
            else:
                errs.append("%s: voce di history %s da %r a %r: va tolto (patch_clear_infonodes.py) e poi messo "
                            "(patch_set_infonodes.py)" % (i, f, h.get("old"), h.get("new")))
            cur[k] = h.get("new")
        for k in sorted(set(cur) | set(f1)):
            if cur.get(k) != f1.get(k):
                errs.append("%s: sources.infonodes.%s cambiato (%r -> %r) senza una voce di history che lo registri"
                            % (i, k, f0.get(k), f1.get(k)))
        if hrem != vrem:
            errs.append("%s: campi tolti nella history %s, in infonodes_field_removed %s" % (i, dict(hrem), dict(vrem)))
        if hset != vset:
            errs.append("%s: campi messi nella history %s, in infonodes_field_set %s" % (i, dict(hset), dict(vset)))

    # 2g (2026-12-13): rinomina con patch_rename_entity.py. Le voci di history nuove con field name, in ordine,
    # portano dal nome di prima a quello di ora: ognuna field_corrected, author patch_rename_entity.py, old_value =
    # nome di quel momento, new_value non vuoto e diverso; per ognuna una voce confirmed nuova dello stesso autore che
    # comincia con "Name corrected: 'vecchio' -> 'nuovo'." (stesso ordine). Un nome cambiato senza voce: errore (2b o
    # scheda non attesa).
    RN = "patch_rename_entity.py"
    for i in renamed:
        if i in new_ret or i in winners or i not in changed:
            continue
        hs = [h for h in own_new(E0[i], E1[i], "history") if h.get("field") == "name"]
        cur = E0[i].get("name")
        for h in hs:
            if h.get("action") != "field_corrected" or h.get("author") != RN:
                errs.append("%s (rinomina): voce di history sul nome con action %r e author %r (attesi field_corrected, %s)"
                            % (i, h.get("action"), h.get("author"), RN))
            if h.get("old_value") != cur:
                errs.append("%s (rinomina): old_value %r, ma il nome in quel momento era %r" % (i, h.get("old_value"), cur))
            nv = h.get("new_value")
            if not isinstance(nv, str) or not nv.strip() or nv == h.get("old_value"):
                errs.append("%s (rinomina): new_value %r vuoto o uguale al nome di prima" % (i, nv))
            cur = nv
        if cur != E1[i].get("name"):
            errs.append("%s (rinomina): nome di ora %r, ma le voci di history portano a %r" % (i, E1[i].get("name"), cur))
        vs = [v for v in own_new(E0[i], E1[i], "validation")
              if v.get("status") == "confirmed" and v.get("author") == RN]
        attese = ["Name corrected: '%s' -> '%s'." % (h.get("old_value"), h.get("new_value")) for h in hs]
        if len(vs) != len(hs) or any(not str(v.get("description") or "").startswith(t) for v, t in zip(vs, attese)):
            errs.append("%s (rinomina): servono %d voci confirmed nuove di %s con \"Name corrected: 'vecchio' -> "
                        "'nuovo'.\" (trovate %d)" % (i, len(hs), RN, len(vs)))

    # 2h (2026-12-13): arricchimento Wikidata su una scheda con wikidata_id invariato (enrich_wikidata.py senza
    # --force). Prima sources.wikidata era null o mancava, ora e un blocco non vuoto con retrieved_at = data della voce;
    # una sola voce di history nuova sources.wikidata (author enrich_wikidata.py, old null, new "sources.wikidata
    # populated (QID)") e una sola voce wikidata_enriched nuova (stesso autore, stesso QID, label del blocco). Un blocco
    # sostituito (--force) qui non e accettato: si legge il diff.
    EW = "enrich_wikidata.py"
    for i in wd_enr:
        if i in new_ret or i in winners or i not in changed:
            continue
        q0, q1 = E0[i].get("wikidata_id"), E1[i].get("wikidata_id")
        b0 = (E0[i].get("sources") or {}).get("wikidata")
        b1 = (E1[i].get("sources") or {}).get("wikidata")
        hs = [h for h in own_new(E0[i], E1[i], "history") if h.get("field") == "sources.wikidata"]
        vs = [v for v in own_new(E0[i], E1[i], "validation") if v.get("status") == "wikidata_enriched"]
        if not q0 or q0 != q1:
            errs.append("%s (wikidata_enriched): wikidata_id %r -> %r: l'arricchimento vale solo con un QID invariato" % (i, q0, q1))
            continue
        if b0 is not None:
            errs.append("%s (wikidata_enriched): sources.wikidata aveva gia un blocco (retrieved_at %r): un blocco "
                        "sostituito non e accettato, solo da null a un blocco" % (i, b0.get("retrieved_at") if isinstance(b0, dict) else b0))
        if not isinstance(b1, dict) or not b1:
            errs.append("%s (wikidata_enriched): sources.wikidata di ora non e un blocco" % i)
            b1 = {}
        if len(hs) != 1:
            errs.append("%s (wikidata_enriched): serve una sola voce di history nuova sources.wikidata (trovate %d)" % (i, len(hs)))
        else:
            h = hs[0]
            if h.get("author") != EW or h.get("old") is not None or h.get("new") != "sources.wikidata populated (%s)" % q1:
                errs.append("%s (wikidata_enriched): voce di history sources.wikidata non e quella di %s per %s "
                            "(author %r, old %r, new %r)" % (i, EW, q1, h.get("author"), h.get("old"), h.get("new")))
            if b1 and b1.get("retrieved_at") != h.get("date"):
                errs.append("%s (wikidata_enriched): retrieved_at del blocco %r diverso dalla data della voce %r"
                            % (i, b1.get("retrieved_at"), h.get("date")))
        if len(vs) != 1:
            errs.append("%s (wikidata_enriched): serve una sola voce wikidata_enriched nuova (trovate %d)" % (i, len(vs)))
        else:
            d = str(vs[0].get("description") or "")
            if (vs[0].get("author") != EW or not d.startswith("sources.wikidata populated from Wikidata API (%s)." % q1)
                    or not d.endswith("label=%r" % b1.get("label"))):
                errs.append("%s (wikidata_enriched): voce wikidata_enriched non e quella di %s per %s con la label del "
                            "blocco: %r" % (i, EW, q1, d[:160]))

    # 2i (2026-12-13): confirmed_no_entry (add_validation.py). Una sola voce di validation nuova, nessun altro cambio
    # (history compresa), su una scheda senza wikidata_id e non edf_project; il testo ha la prova e il punto debole.
    for i in no_entry:
        if i in new_ret or i in winners or i not in changed:
            continue
        altri = [s for s, l in (("qid_removed", qid_rem), ("relationships_removed", rel_rem), ("cb_wrong_entity", cb_rem),
                                ("qid_set", qid_set), ("infonodes_field_removed", inf_rem),
                                ("infonodes_field_set", inf_set), ("rinomina", renamed), ("wikidata_enriched", wd_enr))
                 if i in l]
        if altri:
            errs.append("%s (confirmed_no_entry): insieme ad altri cambi (%s): va in un commit a parte" % (i, "+".join(altri)))
            continue
        if E0[i].get("wikidata_id") or E1[i].get("wikidata_id"):
            errs.append("%s (confirmed_no_entry): la scheda ha un wikidata_id (%r)" % (i, E1[i].get("wikidata_id") or E0[i].get("wikidata_id")))
        if E1[i].get("type") == "edf_project":
            errs.append("%s (confirmed_no_entry): scheda di progetto EDF" % i)
        if E1[i].get("history", []) != E0[i].get("history", []):
            errs.append("%s (confirmed_no_entry): history cambiata" % i)
        nv = E1[i].get("validation", [])[len(E0[i].get("validation", [])):]
        if len(nv) != 1:
            errs.append("%s (confirmed_no_entry): %d voci di validation nuove, ne serve una sola" % (i, len(nv)))
        d = str(nv[-1].get("description") or "") if nv else ""
        if "Decisive evidence: " not in d or "Weak point: " not in d:
            errs.append("%s (confirmed_no_entry): il testo non ha \"Decisive evidence:\" e \"Weak point:\"" % i)

    for i in changed:
        for k in ("history", "validation"):
            o, n = E0[i].get(k, []), E1[i].get(k, [])
            if n[:len(o)] != o:
                errs.append("%s: %s di prima non e prefisso di quella di ora (append-only violato)" % (i, k))

    for i in new_ret:
        o, n = E0[i], E1[i]
        for k in ("name", "wikidata_id", "sources", "type", "roles"):
            if o.get(k) != n.get(k):
                errs.append("scheda ritirata %s: campo %s modificato" % (i, k))
        c = canonical(n)
        if c not in E1:
            errs.append("scheda ritirata %s: canonical %s non esiste" % (i, c))
        elif retired(E1[c]):
            errs.append("scheda ritirata %s: canonical %s e a sua volta una scheda ritirata" % (i, c))
        elif c == i:
            errs.append("scheda ritirata %s punta a se stessa" % i)

    R = lambda r: (r["source"], r["target"], r["type"], r.get("classe"), r.get("role_code"))
    ret_all = {i for i, e in E1.items() if retired(e)}
    for r in new["relationships"]:
        for end in (r["source"], r["target"]):
            if end in ret_all:
                errs.append("relazione %s -> %s punta alla scheda ritirata %s" % (r["source"], r["target"], end))
    redirect = {i: canonical(E1[i]) for i in new_ret}
    mp = lambda x: redirect.get(x, x)
    keys_new = defaultdict(int)
    for r in new["relationships"]:
        keys_new[R(r)] += 1
    keys_old = defaultdict(int)
    for r in old["relationships"]:
        k = R(r)
        keys_old[(mp(k[0]), mp(k[1])) + k[2:]] += 1
    removed = 0
    # anelli su se stessi tolti di proposito (merge_entities.py --drop-self-loop): validi solo se conservati
    # in 'preserved.self_loop_dropped' di una voce dedup_decision nuova del vincitore
    loops_ok = defaultdict(int)
    for i, e in E1.items():
        vecchie = len(E0[i].get("history", [])) if i in E0 else 0
        for h in e.get("history", [])[vecchie:]:
            for r in (h.get("preserved") or {}).get("self_loop_dropped", []):
                loops_ok[(mp(r["source"]), mp(r["target"]), r["type"], r.get("classe"), r.get("role_code"))] += 1
    # relazioni tolte senza equivalente (patch_remove_relationships.py e simili): valide solo se la copia nella
    # history nuova della scheda e identica a una relazione di prima
    old_full = defaultdict(int)
    for r in old["relationships"]:
        old_full[json.dumps(r, sort_keys=True)] += 1
    new_full = {json.dumps(r, sort_keys=True) for r in new["relationships"]}
    kept_ok = defaultdict(int)
    for i in rel_rem:
        for h in E1[i].get("history", [])[len(E0[i].get("history", [])):]:
            if h.get("field") == "relationships" and isinstance(h.get("old"), list):
                for r in h["old"]:
                    j = json.dumps(r, sort_keys=True)
                    if i not in (r.get("source"), r.get("target")):
                        errs.append("%s: la history conserva una relazione che non tocca la scheda: %s" % (i, j[:160]))
                        continue
                    if j in new_full:
                        errs.append("%s: la history registra come tolta una relazione ancora presente: %s" % (i, j[:160]))
                        continue
                    if old_full.get(j, 0) == 0:
                        errs.append("%s: relazione nella history non identica a una relazione di prima: %s" % (i, j[:160]))
                        continue
                    old_full[j] -= 1
                    kept_ok[(mp(r["source"]), mp(r["target"]), r["type"], r.get("classe"), r.get("role_code"))] += 1
    for k, n0 in keys_old.items():
        n1 = keys_new.get(k, 0)
        if n1 == 0 and loops_ok.get(k, 0) + kept_ok.get(k, 0) >= n0:
            pass
        elif n1 == 0:
            errs.append("relazione sparita senza equivalente: %s" % (k,))
        if n1 < n0:
            removed += n0 - n1
    for k, n1 in keys_new.items():
        if keys_old.get(k, 0) == 0:
            errs.append("relazione nuova non prevista: %s" % (k,))
    if len(old["relationships"]) - len(new["relationships"]) != removed:
        errs.append("conteggio relazioni non torna: tolte %d, calo %d" % (removed, len(old["relationships"]) - len(new["relationships"])))

    def shared(E):
        g = defaultdict(list)
        for i, e in E.items():
            if e.get("wikidata_id") and not retired(e):
                g[e["wikidata_id"]].append(i)
        return {q: sorted(v) for q, v in g.items() if len(v) > 1}
    s0, s1 = shared(E0), shared(E1)
    for q, v in s1.items():
        if s0.get(q) != v and not (set(v) < set(s0.get(q, v))):
            errs.append("QID %s condiviso tra attive %s (non lo era prima)" % (q, v))
    notes.append("QID ancora condivisi tra entita attive: %d (prima: %d)" % (len(s1), len(s0)))

    eo = json.load(open(a.edf_orgs, encoding="utf-8"))
    for pic, o in eo["orgs"].items():
        if o.get("db_id") in ret_all:
            errs.append("edf_orgs PIC %s punta alla scheda ritirata %s" % (pic, o["db_id"]))

    act0 = sum(1 for e in E0.values() if not retired(e))
    act1 = sum(1 for e in E1.values() if not retired(e))
    if act0 - act1 != len(new_ret):
        errs.append("attive: %d -> %d, schede ritirate nuove %d" % (act0, act1, len(new_ret)))

    print("Base: %s | entita %d -> %d | attive %d -> %d | relazioni %d -> %d"
          % (a.base, len(E0), len(E1), act0, act1, len(old["relationships"]), len(new["relationships"])))
    print("Schede ritirate nuove (%d): %s" % (len(new_ret), ", ".join("%s->%s" % (i, redirect[i]) for i in new_ret)))
    print("Canonici (%d): %s | qid_removed (%d): %s | relationships_removed (%d): %s | cb_wrong_entity (%d): %s" % (
        len(winners), ", ".join(winners), len(qid_rem), ", ".join(qid_rem), len(rel_rem), ", ".join(rel_rem),
        len(cb_rem), ", ".join(cb_rem)))
    if qid_set or inf_rem or inf_set:
        # riga solo se ci sono casi nuovi (2026-12-05): l'uscita dei casi di prima resta identica
        print("QID messi (%d): %s | infonodes_field_removed (%d): %s | infonodes_field_set (%d): %s" % (
            len(qid_set), ", ".join(qid_set), len(inf_rem), ", ".join(inf_rem), len(inf_set), ", ".join(inf_set)))
    if renamed or wd_enr or no_entry:
        # riga solo se ci sono casi nuovi (2026-12-13)
        print("Rinominate (%d): %s | wikidata_enriched (%d): %s | confirmed_no_entry (%d): %s" % (
            len(renamed), ", ".join(renamed), len(wd_enr), ", ".join(wd_enr), len(no_entry), ", ".join(no_entry)))
    print("Entita cambiate: %d (attese %d)" % (len(changed), len(expected)))
    for n in notes:
        print("Nota:", n)
    if errs:
        print("\nERRORI (%d):" % len(errs))
        for e in errs:
            print(" -", e)
        sys.exit(1)
    print("\nCONTROLLO B3 SUPERATO")


main()
