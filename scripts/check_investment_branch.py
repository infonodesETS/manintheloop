#!/usr/bin/env python3
"""
check_investment_branch.py - controllo, in sola lettura, di un branch che aggiunge relazioni `investment`.

Gemello di check_parte_di_branch.py (che conosce solo i legami `parte_di`) e di check_b3_branch.py (unioni e
pulizie di B3): tutti e due segnalano come errore una relazione `investment` aggiunta. Confronta
docs/data/database.json del working tree con quello di un riferimento git (default: `git merge-base origin/main
HEAD`, il punto da cui parte il branch, cosi le PR fuse su main nel frattempo non risultano come modifiche del
branch; fare prima `git fetch`) e verifica che
il branch abbia fatto SOLO quello che fa scripts/add_investment.py (reference/UPDATE_PROTOCOL.md, sezione
"Adding an investment relationship"):
  1. stesse entita, nello stesso ordine (nessuna aggiunta, tolta o spostata);
  2. le relazioni di prima sono invariate e nello stesso ordine; le nuove stanno solo in coda;
  3. ogni relazione nuova e `investment`, senza `id` e senza `details` (quindi senza `details.lead`), con soli
     i campi source, target, type, source_ref (URL http(s)), created_at (data vera, non futura), as_of
     (facoltativo: data vera, non futura) e history (una voce {date, author, description});
  4. la coppia (source, target, investment) non esisteva prima e non e ripetuta tra le nuove;
  5. il source e una scheda IV- o IN- con ruolo investor, il target una scheda IN-, diverse, nessuna ritirata
     (entity_retired nella history);
  6. le sole entita cambiate sono i target delle relazioni nuove; su ciascuna cambiano solo `history` e
     `validation`, in sola aggiunta in coda; per ogni relazione nuova di quel target, nell'ordine, una voce di
     history (field "relationships", old null, new uguale alla relazione, stesso source_ref) e una voce di
     validation `confirmed` con lo stesso source_ref;
  7. contenuto delle voci nuove, come lo scrive add_investment.py: solo le chiavi che lo script scrive (voce di
     history del target {date, source, author, field, old, new, source_ref, description} con source "manual";
     validation {status, description, author, source_ref, datestamp}); stesso autore nelle tre voci (history della
     relazione, history e validation del target), con l'approvazione ("approved"); stessa data in created_at, nella
     history della relazione, nella voce di history (date) e di validation (datestamp) del target, data vera e non
     futura; descrizioni non vuote; source_ref senza spazi o a capo;
  8. nessun cambio nei top-level a parte `_updated`, che e una data vera, non futura, non precedente a quella della
     base ne al created_at delle relazioni nuove.
Avvisi (non fanno fallire, come in add_investment.py): nessuna rimozione precedente della coppia nella history
del target (nuovo collegamento: secondo UPDATE_PROTOCOL va prima a Nelson); relazione inversa gia presente.
Le regole sui campi le controlla anche scripts/validate.py (da lanciare prima).
Il testo di --why (nelle descrizioni) va comunque letto nel diff: lo script controlla solo che non sia vuoto.
Exit 0 se tutto ok (anche con avvisi), 1 se trova errori, 2 se non riesce a leggere il riferimento git o i file.
Non scrive nulla.

Uso (dalla radice): python3 -I scripts/check_investment_branch.py [--base REF] [--db PERCORSO]
                    [--base-file PERCORSO]  (database di riferimento letto da file invece che da git, per le prove)
"""
import argparse, json, re, subprocess, sys
from collections import defaultdict
from datetime import date

DB = "docs/data/database.json"
URL_RE = re.compile(r"https?://\S+")  # con fullmatch: niente spazi o a capo ai lati
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SRC_RE = re.compile(r"^(IV|IN)-\d{4,}$")
TGT_RE = re.compile(r"^IN-\d{4,}$")
CAMPI_REL = {"source", "target", "type", "source_ref", "created_at", "as_of", "history"}
CAMPI_STORIA = {"date", "author", "description"}
CAMPI_HIST_TARGET = {"date", "source", "author", "field", "old", "new", "source_ref", "description"}
CAMPI_VAL_TARGET = {"status", "description", "author", "source_ref", "datestamp"}


def git_out(args):
    try:
        p = subprocess.run(["git"] + args, capture_output=True)
    except OSError as e:
        sys.stderr.write("ERRORE: git non si lancia: %s\n" % e)
        sys.exit(2)
    if p.returncode != 0:
        sys.stderr.write("ERRORE: git %s non riesce: %s\n" % (" ".join(args), p.stderr.decode("utf-8", "replace").strip()))
        sys.exit(2)
    return p.stdout


def git_json(ref, path):
    try:
        return json.loads(git_out(["show", "%s:%s" % (ref, path)]).decode("utf-8"))
    except ValueError as e:
        sys.stderr.write("ERRORE: %s in %s non e JSON valido: %s\n" % (path, ref, e))
        sys.exit(2)


def leggi(percorso):
    try:
        with open(percorso, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        sys.stderr.write("ERRORE: non riesco a leggere %s: %s\n" % (percorso, e))
        sys.exit(2)


def testo(v):
    return isinstance(v, str) and v.strip() != ""


def retired(e):
    return any(h.get("action") == "entity_retired" for h in e.get("history", []))


def data_vera(s):
    """Data AAAA-MM-GG esistente e non nel futuro."""
    if not isinstance(s, str) or not DATE_RE.match(s):
        return False
    try:
        return date.fromisoformat(s) <= date.today()
    except ValueError:
        return False


def coppia(r):
    return (r.get("source"), r.get("target"), r.get("type"))


def main():
    ap = argparse.ArgumentParser(
        description="Controlla in sola lettura che il branch abbia solo aggiunto relazioni investment come "
                    "add_investment.py. Exit 0 ok, 1 errori, 2 riferimento git o file illeggibile.")
    ap.add_argument("--base", default=None,
                    help="riferimento git del database di prima (default: git merge-base origin/main HEAD, "
                         "il punto da cui parte il branch; fare prima git fetch)")
    ap.add_argument("--db", default=DB, help="database da controllare (per le prove su copie)")
    ap.add_argument("--base-file", default=None, help="database di riferimento da file invece che da --base (per le prove)")
    a = ap.parse_args()
    if a.base_file:
        old = leggi(a.base_file)
        base_nome = a.base_file
    else:
        if a.base is None:
            ref = git_out(["merge-base", "origin/main", "HEAD"]).decode("utf-8").strip()
            base_nome = "merge-base origin/main HEAD = %s" % ref[:7]
        else:
            ref = base_nome = a.base
        old = git_json(ref, DB)
    new = leggi(a.db)
    errs, avvisi = [], []
    E0 = {e["id"]: e for e in old["entities"]}
    E1 = {e["id"]: e for e in new["entities"]}
    ids0, ids1 = [e["id"] for e in old["entities"]], [e["id"] for e in new["entities"]]
    if ids0 != ids1:
        if set(ids0) != set(ids1) or len(ids0) != len(ids1):
            errs.append("entita aggiunte: %s, rimosse: %s" % (sorted(set(E1) - set(E0)), sorted(set(E0) - set(E1))))
        else:
            errs.append("le entita sono le stesse ma in un altro ordine")

    # 2. relazioni di prima invariate, nuove in coda
    r0, r1 = old["relationships"], new["relationships"]
    if len(r1) < len(r0) or r1[:len(r0)] != r0:
        errs.append("le relazioni di prima non sono invariate e nello stesso ordine (le nuove vanno solo in coda)")
    added = r1[len(r0):]
    coppie0 = {coppia(r) for r in r0}
    viste = set()
    per_target = defaultdict(list)
    for r in added:
        nome = "%s -> %s" % (r.get("source"), r.get("target"))
        # 3. forma della relazione
        if r.get("type") != "investment":
            errs.append("relazione nuova non investment: %s (%s)" % (nome, r.get("type")))
        if "id" in r:
            errs.append("relazione nuova %s ha un id (%s): le investment non ne hanno" % (nome, r.get("id")))
        if isinstance(r.get("details"), dict) and "lead" in r["details"]:
            errs.append("relazione nuova %s ha details.lead: add_investment.py non lo scrive" % nome)
        extra = sorted(set(r) - CAMPI_REL)
        if extra:
            errs.append("relazione nuova %s ha campi non previsti: %s" % (nome, extra))
        if not (isinstance(r.get("source_ref"), str) and URL_RE.fullmatch(r["source_ref"])):
            errs.append("relazione nuova %s: source_ref non e un URL http(s) senza spazi o a capo (%r)" % (nome, r.get("source_ref")))
        if not data_vera(r.get("created_at")):
            errs.append("relazione nuova %s: created_at non e una data vera AAAA-MM-GG non futura (%s)" % (nome, r.get("created_at")))
        if "as_of" in r and not data_vera(r.get("as_of")):
            errs.append("relazione nuova %s: as_of non e una data vera AAAA-MM-GG non futura (%s)" % (nome, r.get("as_of")))
        h = r.get("history")
        if not (isinstance(h, list) and len(h) == 1 and isinstance(h[0], dict) and set(h[0]) == CAMPI_STORIA
                and all(isinstance(h[0][k], str) and h[0][k].strip() for k in CAMPI_STORIA)):
            errs.append("relazione nuova %s: history deve essere una sola voce {date, author, description} non vuota" % nome)
        else:
            if "approved" not in h[0]["author"]:
                errs.append("relazione nuova %s: l'autore della history non riporta l'approvazione (%r)" % (nome, h[0]["author"]))
            if h[0]["date"] != r.get("created_at"):
                errs.append("relazione nuova %s: la data della history (%s) non e created_at (%s)" % (nome, h[0]["date"], r.get("created_at")))
        # 4. coppia nuova
        if coppia(r) in coppie0:
            errs.append("relazione nuova %s: la coppia (source, target, %s) esisteva gia" % (nome, r.get("type")))
        if coppia(r) in viste:
            errs.append("relazione nuova %s: la coppia e ripetuta tra le relazioni nuove" % nome)
        viste.add(coppia(r))
        # 5. estremi
        s, t = r.get("source"), r.get("target")
        if not SRC_RE.match(str(s)):
            errs.append("relazione nuova %s: il source deve essere una scheda IV- o IN-" % nome)
        if not TGT_RE.match(str(t)):
            errs.append("relazione nuova %s: il target deve essere una scheda IN-" % nome)
        if s == t:
            errs.append("relazione nuova %s: source e target coincidono" % nome)
        for end, eid in (("source", s), ("target", t)):
            e = E1.get(eid)
            if e is None or eid not in E0:
                errs.append("relazione nuova %s: %s %s non esiste" % (nome, end, eid))
            elif retired(e) or retired(E0[eid]):
                errs.append("relazione nuova %s: %s %s e una scheda ritirata" % (nome, end, eid))
        if s in E1 and "investor" not in (E1[s].get("roles") or []):
            errs.append("relazione nuova %s: il source %s non ha il ruolo investor (roles: %s)" % (nome, s, E1[s].get("roles")))
        per_target[t].append(r)
        # avvisi, come add_investment.py (sulla history di PRIMA del target)
        if t in E0 and s in E0:
            nome_inv = str(E0[s].get("name"))
            prima = [x for x in E0[t].get("history", []) if x.get("field") == "relationships" and x.get("new") is None
                     and (s in json.dumps(x.get("old"), ensure_ascii=False) or nome_inv in str(x.get("description") or ""))]
            if not prima:
                avvisi.append("nuovo collegamento: nella history di %s non c'e una rimozione precedente della coppia %s. "
                              "Secondo UPDATE_PROTOCOL (Adding an investment relationship) va prima a Nelson." % (t, nome))
        if any(x.get("type") == "investment" and x.get("source") == t and x.get("target") == s for x in r1):
            avvisi.append("esiste la relazione inversa %s -> %s: partecipazione incrociata?" % (t, s))

    # 6. entita cambiate
    changed = sorted(i for i in E1 if i in E0 and E1[i] != E0[i])
    for i in changed:
        if i not in per_target:
            errs.append("%s e cambiata ma non e il target di una relazione nuova" % i)
            continue
        o, n = E0[i], E1[i]
        if {k: v for k, v in o.items() if k not in ("history", "validation")} != \
           {k: v for k, v in n.items() if k not in ("history", "validation")}:
            errs.append("%s: cambia qualcosa oltre a history e validation" % i)
        rels = per_target[i]
        ho, hn = o.get("history", []), n.get("history", [])
        vo, vn = o.get("validation", []), n.get("validation", [])
        if hn[:len(ho)] != ho:
            errs.append("%s: la history di prima non e prefisso di quella di ora (append-only violato)" % i)
        if vn[:len(vo)] != vo:
            errs.append("%s: la validation di prima non e prefisso di quella di ora (append-only violato)" % i)
        hnuove, vnuove = hn[len(ho):], vn[len(vo):]
        if len(hnuove) != len(rels):
            errs.append("%s: attese %d voci di history nuove (una per relazione nuova), trovate %d" % (i, len(rels), len(hnuove)))
        if len(vnuove) != len(rels):
            errs.append("%s: attese %d voci di validation nuove (una per relazione nuova), trovate %d" % (i, len(rels), len(vnuove)))
        for k, r in enumerate(rels):
            nome = "%s -> %s" % (r.get("source"), r.get("target"))
            rh = r.get("history") if isinstance(r.get("history"), list) and r.get("history") else [{}]
            autore = rh[0].get("author") if isinstance(rh[0], dict) else None
            if k < len(hnuove):
                h = hnuove[k]
                if not (h.get("field") == "relationships" and "old" in h and h.get("old") is None
                        and h.get("new") == r and h.get("source_ref") == r.get("source_ref")):
                    errs.append("%s: la voce di history nuova n. %d non registra la relazione %s "
                                "(field relationships, old null, new = relazione, stesso source_ref)" % (i, k + 1, nome))
                if set(h) != CAMPI_HIST_TARGET:
                    errs.append("%s: la voce di history nuova n. %d ha chiavi diverse da quelle di add_investment.py "
                                "(in piu: %s, mancanti: %s)" % (i, k + 1, sorted(set(h) - CAMPI_HIST_TARGET), sorted(CAMPI_HIST_TARGET - set(h))))
                if h.get("source") != "manual":
                    errs.append("%s: la voce di history nuova n. %d ha source %r invece di \"manual\"" % (i, k + 1, h.get("source")))
                if h.get("author") != autore:
                    errs.append("%s: la voce di history nuova n. %d ha un autore diverso da quello della relazione %s" % (i, k + 1, nome))
                if h.get("date") != r.get("created_at"):
                    errs.append("%s: la voce di history nuova n. %d ha date %s, diversa da created_at %s" % (i, k + 1, h.get("date"), r.get("created_at")))
                if not testo(h.get("description")):
                    errs.append("%s: la voce di history nuova n. %d ha la descrizione vuota" % (i, k + 1))
            if k < len(vnuove):
                v = vnuove[k]
                if v.get("status") != "confirmed":
                    errs.append("%s: la voce di validation nuova n. %d per %s non e `confirmed` (status %s)"
                                % (i, k + 1, nome, v.get("status")))
                if v.get("source_ref") != r.get("source_ref"):
                    errs.append("%s: la voce di validation nuova n. %d non ha il source_ref di %s (%r)"
                                % (i, k + 1, nome, v.get("source_ref")))
                if set(v) != CAMPI_VAL_TARGET:
                    errs.append("%s: la voce di validation nuova n. %d ha chiavi diverse da quelle di add_investment.py "
                                "(in piu: %s, mancanti: %s)" % (i, k + 1, sorted(set(v) - CAMPI_VAL_TARGET), sorted(CAMPI_VAL_TARGET - set(v))))
                if v.get("author") != autore:
                    errs.append("%s: la voce di validation nuova n. %d ha un autore diverso da quello della relazione %s" % (i, k + 1, nome))
                if v.get("datestamp") != r.get("created_at"):
                    errs.append("%s: la voce di validation nuova n. %d ha datestamp %s, diverso da created_at %s"
                                % (i, k + 1, v.get("datestamp"), r.get("created_at")))
                if not testo(v.get("description")):
                    errs.append("%s: la voce di validation nuova n. %d ha la descrizione vuota" % (i, k + 1))
    for t in per_target:
        if t in E0 and t not in changed:
            errs.append("%s e target di una relazione nuova ma la scheda non e cambiata (mancano history e validation)" % t)

    # 7. top-level
    top0 = {k: v for k, v in old.items() if k not in ("entities", "relationships", "_updated")}
    top1 = {k: v for k, v in new.items() if k not in ("entities", "relationships", "_updated")}
    if top0 != top1:
        errs.append("cambiano campi di primo livello oltre a _updated")
    if new != old:
        u0, u1 = old.get("_updated"), new.get("_updated")
        if not data_vera(u1):
            errs.append("_updated non e una data vera AAAA-MM-GG non futura (%r)" % u1)
        else:
            if data_vera(u0) and u1 < u0:
                errs.append("_updated (%s) e precedente a quello della base (%s)" % (u1, u0))
            tardi = sorted({r.get("created_at") for r in added if data_vera(r.get("created_at")) and r.get("created_at") > u1})
            if tardi:
                errs.append("_updated (%s) e precedente al created_at di relazioni nuove (%s)" % (u1, ", ".join(tardi)))

    print("Base: %s | entita %d -> %d | relazioni %d -> %d (nuove: %d) | entita cambiate: %d"
          % (base_nome, len(E0), len(E1), len(r0), len(r1), len(added), len(changed)))
    for r in added:
        print("  %s %s -> %s source_ref=%s created_at=%s as_of=%s" % (
            r.get("type"), r.get("source"), r.get("target"), r.get("source_ref"), r.get("created_at"), r.get("as_of")))
    if avvisi:
        print("\nAVVISI (%d, non fanno fallire):" % len(avvisi))
        for m in avvisi:
            print(" -", m)
    if errs:
        print("\nERRORI (%d):" % len(errs))
        for e in errs:
            print(" -", e)
        sys.exit(1)
    print("\nCONTROLLO INVESTMENT SUPERATO")


if __name__ == "__main__":
    main()
