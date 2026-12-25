#!/usr/bin/env python3
"""
Prova del controllo [13] di scripts/validate.py (struttura del JSON, F5.7).

Lancia validate.py sul database del repo, che deve passare, e su copie
modificate in una cartella temporanea, una modifica per copia: ognuna deve
fallire con il messaggio atteso. I casi di AVVISI invece devono passare e
mostrare (o non mostrare) un avviso: per ora quello dei paesi scritti in due
forme, che esclude le schede ritirate (decisione di Nelson, 2026-12-12), e le classificazioni manuali ammesse,
anche su una scheda ritirata (2026-12-20), comprese public_fund e government_agency e l'avviso su public_body, in
uscita (2026-12-22). Il database del repo non viene toccato.

Quando si aggiunge una chiave nelle tabelle di validate.py (TOP_KEYS,
ENTITY_KEYS, SOURCE_BLOCKS, REL_KEYS) questa prova continua a passare; se un
caso fallisce, il controllo [13] non ferma più quel tipo di errore.

Uso, dalla radice del repo: python3 scripts/checks/test_validate_struttura.py
Exit 0 se tutti i casi danno l'esito atteso, 1 altrimenti.
"""
import copy, json, pathlib, subprocess, sys, tempfile

RADICE = pathlib.Path(__file__).resolve().parents[2]
DB = RADICE / "docs/data/database.json"
VALIDATE = RADICE / "scripts/validate.py"


def scheda(db, tipo=None):
    """Prima scheda (di quel tipo) che ha i blocchi sources usati dai casi."""
    for e in db["entities"]:
        if (tipo is None or e["type"] == tipo) and isinstance(e["sources"].get("edf"), dict) \
                and isinstance(e["sources"].get("infonodes"), dict):
            return e
    sys.exit("nessuna scheda con i blocchi edf e infonodes: i casi vanno rivisti")


def con_wikidata(db):
    """Prima scheda con il blocco sources.wikidata."""
    return next(e for e in db["entities"] if isinstance(e["sources"].get("wikidata"), dict))


def ritirata(db, attiva=False):
    """Prima scheda ritirata (attiva=False) o attiva (attiva=True) con il blocco sources.infonodes,
    con lo stesso criterio di validate.py (una voce entity_retired in history)."""
    for e in db["entities"]:
        rit = any(h.get("action") == "entity_retired" for h in e.get("history", []))
        if rit != attiva and isinstance(e["sources"].get("infonodes"), dict):
            return e
    sys.exit("nessuna scheda adatta con il blocco infonodes: i casi degli avvisi vanno rivisti")


def paese(db, valore, attiva):
    """Mette 'United States' su una scheda attiva (così il gruppo ha sempre due forme possibili)
    e `valore` sul paese infonodes di una scheda ritirata o attiva."""
    attive = [e for e in db["entities"] if isinstance(e["sources"].get("infonodes"), dict)
              and not any(h.get("action") == "entity_retired" for h in e.get("history", []))]
    attive[0]["sources"]["infonodes"]["country"] = "United States"
    (attive[1] if attiva else ritirata(db))["sources"]["infonodes"]["country"] = valore


def relazione(db, tipo):
    return next(r for r in db["relationships"] if r["type"] == tipo)


def classifica(db, campo, valore, prefisso="IN-", tipo="company", ruolo="manufacturer", ritirata=False, nuovo_tipo=None):
    """Scrive una classificazione manuale sulla prima scheda senza, con quel prefisso, tipo e ruolo, attiva o ritirata."""
    e = next(e for e in db["entities"] if e["id"].startswith(prefisso) and e["type"] == tipo and e["roles"] == [ruolo]
             and any(h.get("action") == "entity_retired" for h in e["history"]) == ritirata
             and campo not in (e["sources"].get("infonodes") or {}))
    e["sources"]["infonodes"] = dict(e["sources"].get("infonodes") or {}, **{campo: valore})
    e["type"] = nuovo_tipo or tipo


# (nome, modifica della copia, testo che deve comparire nell'output di validate.py)
CASI = [
    ("chiave sconosciuta in testa al file",
     lambda db: db.update(extra=1), "file: unknown key 'extra'"),
    ("chiave obbligatoria mancante in una scheda",
     lambda db: scheda(db).pop("tags"), "missing key 'tags'"),
    ("tipo sbagliato in una scheda",
     lambda db: scheda(db).update(name=["x"]), ".name: list, expected string"),
    ("blocco sources sconosciuto",
     lambda db: scheda(db)["sources"].update(gleif={"lei": "x"}), "unknown sources block 'gleif'"),
    ("chiave scritta male in un blocco sources",
     lambda db: scheda(db)["sources"]["infonodes"].update(wikipedia_ulr=None), "unknown key 'wikipedia_ulr'"),
    ("tipo sbagliato in un blocco sources",
     lambda db: scheda(db)["sources"]["edf"].update(sme="false"), "sources.edf.sme: string, expected boolean"),
    ("blocco sources che non è un oggetto",
     lambda db: scheda(db)["sources"].update(wikidata="Q1"), "sources.wikidata: string, expected object or null"),
    ("voce di history senza data",
     lambda db: scheda(db)["history"].append({"note": "x"}), "expected an object with 'date'"),
    ("importo di progetto EDF scritto come stringa (PR #200, punto 6)",
     lambda db: next(e for e in db["entities"] if e["type"] == "edf_project")["sources"]["edf_project"]
     .update(eu_contribution="44936143.62"), "sources.edf_project.eu_contribution: string, expected number or null"),
    ("chiave sconosciuta in una relazione vecchia",
     lambda db: relazione(db, "investment").update(lead=True), "unknown key 'lead'"),
    ("chiave obbligatoria mancante in una relazione vecchia",
     lambda db: relazione(db, "edf_participation").pop("role"), "missing key 'role'"),
    ("chiave sconosciuta in una relazione nuova",
     lambda db: relazione(db, "ownership").update(nota="x"), "unknown key 'nota'"),
    ("instance_of come testo",
     lambda db: con_wikidata(db)["sources"]["wikidata"].update(instance_of="company"),
     "sources.wikidata.instance_of: string, expected list"),
    ("instance_of null",
     lambda db: con_wikidata(db)["sources"]["wikidata"].update(instance_of=None),
     "sources.wikidata.instance_of: null, expected list"),
    ("defence_tech con un valore non ammesso",
     lambda db: classifica(db, "defence_tech", "maybe"), "sources.infonodes.defence_tech: 'maybe' is not one of"),
    ("investor_category con un valore non ammesso",
     lambda db: classifica(db, "investor_category", "Bank", "IV-", "fund", "investor"),
     "sources.infonodes.investor_category: 'Bank' is not one of"),
    ("defence_tech che non è un testo",
     lambda db: classifica(db, "defence_tech", True), "sources.infonodes.defence_tech: boolean, expected string or null"),
    ("investor_category su una scheda senza ruolo investor",
     lambda db: classifica(db, "investor_category", "bank"),
     "sources.infonodes.investor_category: only on IV- and IN- entities with role investor"),
    ("investor_category su una persona con ruolo investor",
     lambda db: classifica(db, "investor_category", "company", "PER-", "person", "investor"),
     "sources.infonodes.investor_category: only on IV- and IN- entities with role investor"),
    ("defence_tech su una scheda IV-, anche se di tipo company",
     lambda db: classifica(db, "defence_tech", "yes", "IV-", "fund", "investor", nuovo_tipo="company"),
     "sources.infonodes.defence_tech: only on IN- entities of type company"),
    ("defence_tech su una scheda IN- che non è una società",
     lambda db: classifica(db, "defence_tech", "no", tipo="institution"),
     "sources.infonodes.defence_tech: only on IN- entities of type company"),
    ("defence_tech con un valore non ammesso su una ritirata",
     lambda db: classifica(db, "defence_tech", "maybe", ritirata=True), "'maybe' is not one of"),
    ("founded con un formato non ammesso",
     lambda db: classifica(db, "founded", "late 1800s"), "sources.infonodes.founded: 'late 1800s' is not YYYY"),
    ("founded con una data che non esiste",
     lambda db: classifica(db, "founded", "1990-02-30"), "sources.infonodes.founded: '1990-02-30' is not YYYY"),
    ("founded nel futuro", lambda db: classifica(db, "founded", "2999"), "sources.infonodes.founded: '2999' is not YYYY"),
    ("founded scritto come numero",
     lambda db: classifica(db, "founded", 1946), "sources.infonodes.founded: number, expected string or null"),
]


def classificazioni_ammesse(db):
    for v in ("venture_capital", "investment_fund", "bank", "company", "public_body", None):
        classifica(db, "investor_category", v, "IV-", "fund", "investor")
    for v in ("yes", "no", "unclear", None):
        classifica(db, "defence_tech", v)
    for v in ("1946", "1946-04", "1946-04-27", "unclear", None):
        classifica(db, "founded", v)
    classifica(db, "defence_tech", "no", ritirata=True)   # la lascia così un'unione: nessun errore


def categorie_di_davide(db):
    """Le due categorie del 2026-12-21 (#292) su due investitori IV- attivi."""
    for v in ("public_fund", "government_agency"):
        classifica(db, "investor_category", v, "IV-", "fund", "investor")


def ente_pubblico_in_uscita(db):
    """Toglie public_body da tutte le schede e lo mette su una sola attiva: l'avviso la conta."""
    for e in db["entities"]:
        if (e["sources"].get("infonodes") or {}).get("investor_category") == "public_body":
            e["sources"]["infonodes"]["investor_category"] = "government_agency"
    classifica(db, "investor_category", "public_body", "IV-", "fund", "investor")


def ente_pubblico_assente(db):
    for e in db["entities"]:
        if (e["sources"].get("infonodes") or {}).get("investor_category") == "public_body":
            e["sources"]["infonodes"]["investor_category"] = "public_fund"


# avvisi (non bloccanti): validate.py deve passare (exit 0) e il testo deve comparire o no
# (nome, modifica della copia, testo, deve comparire)
AVVISI = [
    ("paese in due forme su una scheda ritirata: nessun avviso",
     lambda db: paese(db, "USA", attiva=False), "'USA' (", False),
    ("paese in due forme su una scheda attiva: avviso",
     lambda db: paese(db, "USA", attiva=True),
     "sources.infonodes.country: the same country in 2 forms: 'USA' (", True),
    ("classificazioni manuali ammesse, null e scheda ritirata compresi: passa",
     classificazioni_ammesse, "VALIDATION PASSED", True),
    ("investor_category public_fund e government_agency (#292, 2026-12-21): passa",
     categorie_di_davide, "VALIDATION PASSED", True),
    ("investor_category public_body, in uscita: passa con un avviso che conta le schede attive",
     ente_pubblico_in_uscita, "sources.infonodes.investor_category: 'public_body' on 1 active entities, "
     "value being phased out: to be reclassified as public_fund or government_agency", True),
    ("nessun public_body: nessun avviso di uscita",
     ente_pubblico_assente, "being phased out", False),
]


def lancia(percorso):
    p = subprocess.run([sys.executable, str(VALIDATE), str(percorso)], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def main():
    originale = json.loads(DB.read_text(encoding="utf-8"))
    falliti = 0
    codice, out = lancia(DB)
    if codice == 0:
        print("ok    database del repo: passa")
    else:
        falliti += 1
        print("FAIL  database del repo: validate.py fallisce già senza modifiche, i casi non si possono leggere")
    with tempfile.TemporaryDirectory() as tmp:
        for n, (nome, modifica, atteso) in enumerate(CASI, 1):
            db = copy.deepcopy(originale)
            modifica(db)
            copia = pathlib.Path(tmp) / f"caso-{n}.json"
            copia.write_text(json.dumps(db, ensure_ascii=False), encoding="utf-8")
            codice, out = lancia(copia)
            if codice == 1 and atteso in out:
                print(f"ok    {nome}")
            else:
                falliti += 1
                print(f"FAIL  {nome}: exit {codice}, atteso il messaggio «{atteso}»")
        for n, (nome, modifica, testo, compare) in enumerate(AVVISI, 1):
            db = copy.deepcopy(originale)
            modifica(db)
            copia = pathlib.Path(tmp) / f"avviso-{n}.json"
            copia.write_text(json.dumps(db, ensure_ascii=False), encoding="utf-8")
            codice, out = lancia(copia)
            if codice == 0 and (testo in out) == compare:
                print(f"ok    {nome}")
            else:
                falliti += 1
                print(f"FAIL  {nome}: exit {codice} (atteso 0), «{testo}» {'assente' if compare else 'presente'}")
    totale = len(CASI) + len(AVVISI) + 1
    print(f"\n{totale - falliti} casi ok, {falliti} falliti")
    sys.exit(1 if falliti else 0)


if __name__ == "__main__":
    main()
