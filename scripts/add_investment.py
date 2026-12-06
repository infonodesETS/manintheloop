#!/usr/bin/env python3
"""
add_investment.py - aggiunge UNA relazione `investment` (investitore -> societa) tra due schede gia presenti,
con una fonte primaria (URL) in `source_ref`.

Dry-run di default. Non tocca altre schede, altre relazioni, history esistenti. Regola e procedura:
reference/UPDATE_PROTOCOL.md, sezione "Adding an investment relationship" (decisione di Nelson del 2026-12-05);
campi: reference/SCHEMA.md, sezione Relationships.

Scrive:
  - la relazione, con i campi delle `investment` di oggi: source, target, type, source_ref (qui l'URL della fonte
    primaria), created_at; in piu `as_of` (solo se dato: data della fonte) e `history` con una voce
    {date, author, description} (breve, rimanda alla scheda target), la stessa forma delle 49 relazioni
    `investment` che hanno gia una history.
    Nessun `id`: le relazioni `investment` non ne hanno (SCHEMA.md); la chiave e (source, target, type).
    Nessun `details`: `lead` non si scrive qui;
  - sulla scheda TARGET una voce di `history` (field "relationships", old null, new = la relazione intera,
    source_ref) e una voce di `validation` con status `confirmed` (testo da --why, in inglese);
  - `_updated` a oggi.

Controlli (exit 1 se falliscono): le due schede esistono e non sono ritirate (entity_retired nella history);
l'investitore e una scheda IV- o IN- con "investor" in roles (cosi e per 1127 delle 1128 investment del 2026-12-06;
l'eccezione IN-0053 e un dato vecchio, non un modello); il target e una scheda IN-; investitore e target non
coincidono; nessuna relazione `investment` con la stessa coppia (qualunque source_ref: questo script non modifica
relazioni esistenti); --source-ref e un URL http(s); --as-of una data vera AAAA-MM-GG, non nel futuro.
Avvisi (non bloccano, stampati in evidenza nel dry-run e ripetuti dopo --apply): nessuna rimozione precedente della
stessa coppia nella history del target (nuovo collegamento: secondo UPDATE_PROTOCOL va prima a Nelson); esiste gia
la relazione inversa target -> investitore.

Autore: --author e obbligatorio e porta l'approvazione di chi decide, nella forma gia usata nel database:
"nelsonmau (proposed by Claude, approved AAAA-MM-GG)". Lo script non puo sapere se c'e stata: non la inventa.

Il dry-run stampa history e validation di entrambe le schede e le voci della history del target che parlano di
relazioni tolte con questo investitore: vanno lette prima di --apply (--history-letta e obbligatorio con --apply).

Uso (dalla radice del repo):
    python3 -I scripts/add_investment.py INVESTITORE TARGET --source-ref "https://..." --why "text in English" \\
        --author "nelsonmau (proposed by Claude, approved AAAA-MM-GG)" [--as-of AAAA-MM-GG] [--history-letta --apply]
Dopo: python3 scripts/validate.py (check_b3_branch.py e check_parte_di_branch.py non riconoscono una relazione
aggiunta: non si lanciano su questo commit).
"""
import argparse, json, re, sys
from datetime import date

TODAY = date.today().isoformat()
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
URL_RE = re.compile(r"^https?://\S+$")
AUTHOR = "add_investment.py"


def retired(e):
    return any(h.get("action") == "entity_retired" for h in e.get("history", []))


def main():
    ap = argparse.ArgumentParser(
        description="Aggiunge una relazione investment (INVESTITORE -> TARGET) con una fonte primaria. "
                    "Dry-run di default; scrive solo con --history-letta --apply.")
    ap.add_argument("investitore", help="scheda IV- o IN- con ruolo investor (source della relazione)")
    ap.add_argument("target", help="scheda IN- in cui si investe (target della relazione)")
    ap.add_argument("--source-ref", required=True, help="URL della fonte primaria riaperta che nomina le due parti")
    ap.add_argument("--why", required=True, help="testo della voce di validation e di history (in inglese)")
    ap.add_argument("--author", required=True, help='chi ha approvato, es. "nelsonmau (proposed by Claude, approved AAAA-MM-GG)"')
    ap.add_argument("--as-of", default=None, help="data della fonte primaria (AAAA-MM-GG); facoltativa")
    ap.add_argument("--apply", action="store_true", help="scrive il database (serve anche --history-letta)")
    ap.add_argument("--history-letta", action="store_true", help="dichiara di aver letto history e validation stampate dal dry-run")
    ap.add_argument("--db", default="docs/data/database.json", help="database da modificare (default docs/data/database.json)")
    a = ap.parse_args()
    if a.apply and not a.history_letta:
        sys.exit("ERRORE: con --apply serve --history-letta (leggere prima history e validation delle due schede, che il dry-run stampa).")
    if a.as_of:  # data vera (non 2025-13-45) e non nel futuro (revisione di Eolo, P1)
        try:
            ok = bool(DATE_RE.match(a.as_of)) and date.fromisoformat(a.as_of) <= date.today()
        except ValueError:
            ok = False
        if not ok:
            sys.exit("ERRORE: --as-of deve essere una data vera AAAA-MM-GG, non nel futuro.")
    src_ref, why, author = a.source_ref.strip(), a.why.strip(), a.author.strip()
    if not src_ref or not why or not author:
        sys.exit("ERRORE: --source-ref, --why e --author non possono essere vuoti.")
    if not URL_RE.match(src_ref):
        sys.exit("ERRORE: --source-ref deve essere l'URL (http/https) della fonte primaria, non un'etichetta come crunchbase_top_investors.")
    if "approved" not in author:
        sys.exit('ERRORE: --author deve riportare l\'approvazione, es. "nelsonmau (proposed by Claude, approved AAAA-MM-GG)".')

    db = json.load(open(a.db, encoding="utf-8"))
    E = {e["id"]: e for e in db["entities"]}
    errs = []
    inv, tgt = E.get(a.investitore), E.get(a.target)
    if not inv:
        errs.append("investitore %s non esiste" % a.investitore)
    else:
        if not re.match(r"^(IV|IN)-\d{4,}$", a.investitore):
            errs.append("investitore %s: serve una scheda IV- o IN-" % a.investitore)
        if "investor" not in (inv.get("roles") or []):
            errs.append("investitore %s (%s) non ha il ruolo investor (roles: %s)" % (a.investitore, inv.get("name"), inv.get("roles")))
        if retired(inv):
            errs.append("investitore %s e una scheda ritirata" % a.investitore)
    if not tgt:
        errs.append("target %s non esiste" % a.target)
    else:
        if not re.match(r"^IN-\d{4,}$", a.target):
            errs.append("target %s: serve una scheda IN-" % a.target)
        if retired(tgt):
            errs.append("target %s e una scheda ritirata" % a.target)
    if a.investitore == a.target:
        errs.append("investitore e target coincidono")
    for r in db["relationships"]:
        if r.get("type") == "investment" and r.get("source") == a.investitore and r.get("target") == a.target:
            errs.append("la relazione investment %s -> %s esiste gia (source_ref %s): questo script non modifica relazioni esistenti"
                        % (a.investitore, a.target, r.get("source_ref")))
    if errs:
        for m in errs:
            print("ERRORE:", m)
        sys.exit(1)
    # relazione inversa (target -> investitore): non blocca, ma va vista (revisione di Eolo, P3)
    inversa = [r for r in db["relationships"] if r.get("type") == "investment"
               and r.get("source") == a.target and r.get("target") == a.investitore]

    for eid in (a.investitore, a.target):
        e = E[eid]
        print("\n  %s (%s): %d voci di history, %d di validation" % (eid, e.get("name"), len(e.get("history", [])), len(e.get("validation", []))))
        for h in e.get("history", []):
            print("    H %s | %s | %s | %s" % (h.get("date") or h.get("datestamp"), h.get("author") or h.get("script"),
                                                 h.get("field") or h.get("action"), str(h.get("description") or h.get("note") or "")[:140]))
        for v in e.get("validation", []):
            print("    V %s | %s | %s" % (v.get("datestamp"), v.get("status"), str(v.get("description") or v.get("note") or "")[:130]))
    # rimozioni precedenti della stessa coppia nella history del target (da citare in --why)
    prima = []
    for h in tgt.get("history", []):
        if h.get("field") != "relationships":
            continue
        old = h.get("old")
        nomina = (a.investitore in json.dumps(old, ensure_ascii=False) or str(inv.get("name")) in str(h.get("description") or ""))
        if h.get("new") is None and nomina:
            prima.append(h)
    print("\n  Voci della history di %s su relazioni tolte con %s: %d" % (a.target, a.investitore, len(prima)))
    for h in prima:
        print("    %s | %s | %s" % (h.get("date"), h.get("author"), str(h.get("description") or "")[:200]))
    n_inv = sum(1 for r in db["relationships"] if r.get("type") == "investment" and r.get("target") == a.target)
    n_por = sum(1 for r in db["relationships"] if r.get("type") == "investment" and r.get("source") == a.investitore)
    print("  Oggi: %s ha %d investitori; %s ha %d societa in portafoglio." % (a.target, n_inv, a.investitore, n_por))
    avvisi = []
    if not prima:  # revisione di Eolo, P2: non blocca, ma si vede
        avvisi.append("nuovo collegamento: nella history di %s non c'e una rimozione precedente della coppia %s -> %s. "
                      "Secondo UPDATE_PROTOCOL (Adding an investment relationship) va prima a Nelson."
                      % (a.target, a.investitore, a.target))
    if inversa:
        avvisi.append("esiste gia la relazione inversa %s -> %s (source_ref %s): partecipazione incrociata?"
                      % (a.target, a.investitore, inversa[0].get("source_ref")))
    for m in avvisi:
        print("\n" + "!" * 78 + "\n  AVVISO: " + m + "\n" + "!" * 78)

    rel = {"source": a.investitore, "target": a.target, "type": "investment", "source_ref": src_ref, "created_at": TODAY}
    if a.as_of:
        rel["as_of"] = a.as_of
    rel["history"] = [{"date": TODAY, "author": author,
                       "description": "Investment added by %s from a primary source (%s); the reason is in the history "
                                      "and validation of %s, same date." % (AUTHOR, src_ref, a.target)}]
    hist = {"date": TODAY, "source": "manual", "author": author, "field": "relationships", "old": None,
            "new": json.loads(json.dumps(rel)),  # copia, non lo stesso oggetto della lista relationships
            "source_ref": src_ref,
            "description": "Investment relationship added: %s %s -> %s (%s). %s" % (a.investitore, inv.get("name"), a.target, AUTHOR, why)}
    voce = {"status": "confirmed", "description": "Investment from %s %s confirmed by a primary source. %s" % (a.investitore, inv.get("name"), why),
            "author": author, "source_ref": src_ref, "datestamp": TODAY}
    print("\n%s: nuova relazione, una voce di history e una di validation su %s" % ("APPLICA" if a.apply else "DRY-RUN", a.target))
    print("  REL ", json.dumps(rel, ensure_ascii=False))
    print("  HIST", json.dumps({k: v for k, v in hist.items() if k != "new"}, ensure_ascii=False), "(new = la relazione)")
    print("  VAL ", json.dumps(voce, ensure_ascii=False))
    if not a.apply:
        print("\nDRY-RUN: nessuna modifica scritta.")
        return
    db["relationships"].append(rel)
    tgt.setdefault("history", []).append(hist)
    tgt.setdefault("validation", []).append(voce)
    db["_updated"] = TODAY
    with open(a.db, "w", encoding="utf-8") as f:
        f.write(json.dumps(db, indent=2, ensure_ascii=False))
    for m in avvisi:
        print("AVVISO (scritto comunque): " + m)
    print("\nScritto %s. Ora: python3 scripts/validate.py %s" % (a.db, a.db))


if __name__ == "__main__":
    main()
