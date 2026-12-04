#!/usr/bin/env python3
"""
check_b3_branch.py - controllo UNICO, in sola lettura, delle unioni/pulizie di B3 su un branch.

Confronta docs/data/database.json del working tree con quello di un riferimento git (default origin/main)
e verifica che il branch abbia fatto SOLO quello che deve:
  1. nessuna entita aggiunta o rimossa (le schede ritirate restano nel database);
  2. ogni entita cambiata e o una scheda ritirata nuova, o un suo canonico, o una con una voce qid_removed nuova,
     o una con una voce relationships_removed nuova (patch_remove_relationships.py, 2026-12-03),
     o una con una voce cb_wrong_entity nuova (patch_clear_crunchbase.py, 2026-12-04);
     le schede attese solo per relationships_removed possono cambiare solo history e validation, quelle per qid_removed
     anche wikidata_id e sources.wikidata, quelle per cb_wrong_entity anche sources.crunchbase, che deve passare da un
     blocco a null con il blocco di prima intero nel campo old di una sola voce di history nuova e l'URL del profilo
     in cb_url_removed;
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

Uso (dalla radice): python3 -I scripts/check_b3_branch.py [--base origin/main]
"""
import argparse, json, subprocess, sys
from collections import defaultdict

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--db", default=DB, help="database da controllare (per le prove su copie)")
    ap.add_argument("--edf-orgs", default=EO)
    a = ap.parse_args()
    old = git_json(a.base, DB)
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
    expected = set(new_ret) | set(winners) | set(qid_rem) | set(rel_rem) | set(cb_rem)
    changed = sorted(i for i in E1 if i in E0 and E1[i] != E0[i])
    for i in changed:
        if i not in expected:
            errs.append("%s e cambiata ma non e scheda ritirata, canonico, qid_removed, relationships_removed o cb_wrong_entity" % i)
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
        why = "+".join(s for s, l in (("qid_removed", qid_rem), ("relationships_removed", rel_rem),
                                      ("cb_wrong_entity", cb_rem)) if i in l)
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
    # Canonici e schede ritirate nuove sono esclusi: il loro blocco puo essere cambiato con l'unione.
    for i in cb_rem:
        if i in new_ret or i in winners:
            continue
        b0 = (E0[i].get("sources") or {}).get("crunchbase")
        s1 = E1[i].get("sources") or {}
        if not isinstance(b0, dict) or not b0:
            errs.append("%s (cb_wrong_entity): prima non aveva un blocco sources.crunchbase da togliere" % i)
            continue
        if "crunchbase" not in s1 or s1["crunchbase"] is not None:
            errs.append("%s (cb_wrong_entity): sources.crunchbase non e null" % i)
        if nstat(E1[i], "cb_wrong_entity") - nstat(E0[i], "cb_wrong_entity") != 1:
            errs.append("%s (cb_wrong_entity): piu di una voce cb_wrong_entity nuova" % i)
        hs = [h for h in E1[i].get("history", [])[len(E0[i].get("history", [])):] if h.get("field") == "sources.crunchbase"]
        if len(hs) != 1 or hs[0].get("old") != b0 or hs[0].get("new") is not None:
            errs.append("%s (cb_wrong_entity): serve una sola voce di history nuova sources.crunchbase con old = blocco "
                        "di prima intero e new null (trovate %d)" % (i, len(hs)))
        vs = [v for v in E1[i].get("validation", [])[len(E0[i].get("validation", [])):] if v.get("status") == "cb_wrong_entity"]
        if vs and vs[0].get("cb_url_removed") != b0.get("profile_url"):
            errs.append("%s (cb_wrong_entity): cb_url_removed %r diverso dal profile_url di prima %r"
                        % (i, vs[0].get("cb_url_removed"), b0.get("profile_url")))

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
