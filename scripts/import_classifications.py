#!/usr/bin/env python3
"""
import_classifications.py - porta nel database le classificazioni manuali dei fogli (issue #290 e #291;
reference/PIANO-CLASSIFICAZIONI.md). Dry-run di default.

Scrive solo due campi di sources.infonodes, sulle schede attive:
  investor_category  venture_capital | investment_fund | bank | company | public_fund | government_agency
                     (schede IV- e IN- con ruolo investor; public_body, «ente pubblico», è in uscita: ammesso finché
                     i 54 enti non sono riclassificati, PIANO-CLASSIFICAZIONI.md sezione 1 bis)
  defence_tech       yes | no | unclear                                                 (schede IN- di tipo company)
Campo assente = mai valutata (per un investitore: la voce generica "investor"). Cella vuota = non importata.
La categoria si legge solo dalla colonna del giudizio: nessun valore è dedotto da altre colonne.

- Riga su una scheda ritirata: il valore passa alla scheda canonica.
- Più righe con lo stesso giudizio per una scheda: evidence_url e source_ref sono della prima riga con un link valido
  (prima quella della scheda attiva); le altre righe, con i loro link, stanno nella descrizione.
- Campo già uguale: niente. Campo diverso: serve --update, che scrive due voci di history (tolto, messo).
- Righe FERME: valore non previsto, scheda assente o di tipo sbagliato, giudizi diversi per la stessa scheda, valore
  diverso senza --update, valore che è nel database ma non più nel foglio. Con una riga ferma --apply non scrive
  niente: si corregge il foglio (o si aggiunge --update) e si rifà il dry-run. Per un giudizio tolto dal foglio non
  basta: prima si toglie dal database con clear_classifications.py (UPDATE_PROTOCOL.md, Manual classifications).
- --integrazioni FILE (solo investor_category; id,name,type,source,reason): enti pubblici decisi dalla redazione con la
  regola della issue #292, non presi dal foglio; type è «Public Fund», «Government Agency» o «Public Body» (in uscita,
  per i file già importati). Hanno una descrizione propria, che finisce
  con reason (testo pubblico, in inglese); source_ref è la riga di quel file. FERMA: valore diverso, scheda ritirata,
  scheda che ha un giudizio anche nel foglio. Va passato a ogni import: senza, i suoi giudizi risultano tolti.
- --esclusi FILE (id,name,reason): righe del foglio da non importare; stanno nel rapporto con il motivo. FERMA: nel
  foglio non c'è un giudizio con quell'ID, la scheda lo riceve da un'altra riga o dalle integrazioni, o lo ha già nel
  database.
  I due file stanno nella cartella del CSV. Fermano lo script: un ID ripetuto, un reason vuoto, una riga con un campo in
  più o in meno, enti-pubblici.csv o esclusi.csv presenti nella cartella ma non indicati (solo investor_category).
Ogni campo scritto ha una voce di history e una di validation; source_ref è la riga del CSV, evidence_url il link del
foglio, solo se è un URL http(s) (un altro testo non si scrive e il rapporto lo dice).

Il rapporto contiene tutto ciò che verrà scritto (testi pubblici compresi): si legge quello, e --apply scrive solo se
il suo md5 è ancora lo stesso.

Uso (dalla radice del repo; il CSV sta in una cartella classificazioni/AAAA-MM-GG/):
  python3 scripts/import_classifications.py --campo investor_category --csv rawdata/classificazioni/DATA/investitori.csv \\
      --author "..." [--criterio "..."] [--integrazioni FILE] [--esclusi FILE] [--update] [--db COPIA] [--rapporto FILE]
  lo stesso comando con --apply --rapporto-md5 MD5
Dopo: python3 scripts/validate.py
"""
import argparse, csv, hashlib, io, json, os, re, sys
from collections import Counter
from datetime import date
from urllib.parse import urlsplit

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# campo -> (colonna del giudizio, colonna del link, issue, testo della cella -> valore). I valori sono gli stessi di
# CLASSIFICATIONS in validate.py (lo controlla scripts/checks/test_import_classifications.py)
CAMPI = {
    "investor_category": ("type", "source", "290", {"Venture Capital": "venture_capital", "Bank": "bank",
                                                    "Investment Fund": "investment_fund", "Company": "company",
                                                    "Public Fund": "public_fund", "Government Agency": "government_agency",
                                                    "Public Body": "public_body"}),   # public_body in uscita (#292)
    # "." "," e le note brevi: guardata, senza un sì né un no (NULL nella #291)
    "defence_tech": ("defence_tech", "colonna_M", "291", {"YES": "yes", ".YES": "yes", "NO": "no", ".": "unclear",
                                                         ",": "unclear", "not sure which one": "unclear",
                                                         ". cant access website": "unclear"}),
}

# --integrazioni: valori della colonna type -> testo della descrizione (in inglese). Public Body resta per i file già
# importati; i due nuovi sono le categorie di Davide del 2026-12-21 (#292, PIANO-CLASSIFICAZIONI.md sezione 1 bis)
TIPI_ENTI = {"Public Fund": "public fund", "Government Agency": "government agency", "Public Body": "public body"}


def ritirata(e):
    return any(h.get("action") == "entity_retired" for h in e["history"])


def canonica(E, i):
    """Scheda attiva di arrivo (segue le ritirate in catena); None se non c'è."""
    visti = set()
    while i in E and i not in visti:
        visti.add(i)
        r = [h for h in E[i]["history"] if h.get("action") == "entity_retired"]
        if not r:
            return i
        i = r[-1].get("canonical")
    return None


def url_valido(s):
    try:
        u = urlsplit(s)
    except ValueError:
        return False
    return u.scheme in ("http", "https") and bool(u.netloc) and not any(c.isspace() for c in s)


def valore_ora(e, campo):
    return (e["sources"].get("infonodes") or {}).get(campo)


def non_investitore(E, dest):
    return not (dest.startswith(("IV-", "IN-")) and "investor" in E[dest]["roles"])


def leggi_extra(percorso, colonne, cartella):
    """(nome del file, md5, {id: riga}) di --integrazioni o --esclusi; (None, None, {}) se il file non è indicato."""
    if not percorso:
        return None, None, {}
    nome = os.path.basename(percorso)
    if os.path.realpath(os.path.dirname(os.path.abspath(percorso))) != cartella or not re.fullmatch(r"[\w-]+\.csv", nome):
        sys.exit("ERRORE: %s deve essere un file .csv nella stessa cartella del CSV del foglio." % nome)
    with io.open(percorso, "rb") as f:
        grezzo = f.read()
    lettore = csv.DictReader(io.StringIO(grezzo.decode("utf-8"), newline=""))
    mancanti = [c for c in colonne if c not in (lettore.fieldnames or [])]
    if mancanti:
        sys.exit("ERRORE: in %s mancano le colonne %s." % (nome, mancanti))
    lette = list(lettore)
    storte = [r["id"] or "?" for r in lette if None in r or None in r.values()]
    if storte:     # una virgola senza virgolette taglierebbe reason, che è testo pubblico
        sys.exit("ERRORE: in %s il numero di campi è sbagliato (virgola senza virgolette?) per: %s." % (nome, ", ".join(storte)))
    righe = [{k: r[k].strip() for k in colonne} for r in lette]
    ripetuti = [i for i, n in Counter(r["id"] for r in righe).items() if n > 1]
    if ripetuti:
        sys.exit("ERRORE: in %s ci sono ID ripetuti: %s." % (nome, ", ".join(ripetuti)))
    vuoti = [r["id"] for r in righe if not r["reason"]]
    if vuoti:
        sys.exit("ERRORE: in %s manca reason per: %s." % (nome, ", ".join(vuoti)))
    return nome, hashlib.md5(grezzo).hexdigest(), {r["id"]: r for r in righe}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campo", required=True, choices=CAMPI)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--author", required=True, help="chi ha giudicato e chi ha approvato (testo pubblico)")
    ap.add_argument("--criterio", default="", help="frase in inglese sul criterio usato (obbligatoria per defence_tech)")
    ap.add_argument("--integrazioni", help="CSV degli enti pubblici decisi dalla redazione (solo investor_category)")
    ap.add_argument("--esclusi", help="CSV delle righe del foglio da non importare")
    ap.add_argument("--db", default=os.path.join(RADICE, "docs", "data", "database.json"))
    ap.add_argument("--rapporto", help="file in cui il dry-run scrive il rapporto (con --apply non viene riscritto)")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--rapporto-md5")
    a = ap.parse_args()
    autore, criterio = a.author.strip(), a.criterio.strip()
    if not autore:
        ap.error("--author non può essere vuoto")
    if a.campo == "defence_tech" and not criterio:
        ap.error("per defence_tech serve --criterio")
    if a.integrazioni and a.campo != "investor_category":
        ap.error("--integrazioni vale solo per investor_category")
    # il percorso finisce in source_ref, che è pubblico: solo la forma prevista
    rif = "/".join(os.path.abspath(a.csv).split(os.sep)[-3:])
    if not re.fullmatch(r"classificazioni/\d{4}-\d{2}-\d{2}/[\w-]+\.csv", rif):
        sys.exit("ERRORE: il CSV deve stare in una cartella classificazioni/AAAA-MM-GG/ (trovato %s)." % rif)
    col, col_link, issue, valori = CAMPI[a.campo]
    cartella = os.path.realpath(os.path.dirname(os.path.abspath(a.csv)))
    nome_int, md5_int, integrazioni = leggi_extra(a.integrazioni, ("id", "name", "type", "source", "reason"), cartella)
    nome_esc, md5_esc, esclusi = leggi_extra(a.esclusi, ("id", "name", "reason"), cartella)
    if a.campo == "investor_category":     # file dimenticato: le righe escluse verrebbero scritte
        for opzione, dato, atteso in (("--integrazioni", a.integrazioni, "enti-pubblici.csv"), ("--esclusi", a.esclusi, "esclusi.csv")):
            if not dato and os.path.exists(os.path.join(cartella, atteso)):
                sys.exit("ERRORE: nella cartella del CSV c'è %s, ma manca %s." % (atteso, opzione))
    with io.open(a.db, encoding="utf-8") as f:
        db = json.load(f)
    E = {e["id"]: e for e in db["entities"]}
    with io.open(a.csv, "rb") as f:
        grezzo = f.read()
    lettore = csv.DictReader(io.StringIO(grezzo.decode("utf-8"), newline=""))
    mancanti = [c for c in ("id", "name", col, col_link) if c not in (lettore.fieldnames or [])]
    if mancanti:
        sys.exit("ERRORE: nel CSV mancano le colonne %s: è il foglio giusto per %s?" % (mancanti, a.campo))
    righe = [{k: (r[k] or "").strip() for k in ("id", "name", col, col_link)} for r in lettore]

    esiti, per_scheda, ferme = [], {}, set()
    for r in righe:
        i, v = r["id"], r[col]
        dest = canonica(E, i)
        if i in esclusi:
            continue
        if not v:
            esiti.append((i, "vuota", ""))
            continue
        if v not in valori:
            motivo = "valore non previsto: %r" % v
        elif dest is None:
            motivo = "scheda assente, o ritirata senza canonica"
        elif a.campo == "investor_category" and non_investitore(E, dest):
            motivo = "%s non è una scheda IV- o IN- con ruolo investor" % dest
        elif a.campo == "defence_tech" and not (dest.startswith("IN-") and E[dest]["type"] == "company"):
            motivo = "%s non è una società IN-" % dest
        else:
            per_scheda.setdefault(dest, []).append((dest != i, i, valori[v], v, r[col_link], r["name"]))
            continue
        ferme.add(dest)
        esiti.append((i, "FERMA", motivo))
    for i, r in integrazioni.items():
        dest = canonica(E, i)
        if r["type"] not in TIPI_ENTI:
            motivo = "integrazioni: valore non ammesso %r, solo %s" % (r["type"], ", ".join(map(repr, TIPI_ENTI)))
        elif dest is None:
            motivo = "integrazioni: scheda assente, o ritirata senza canonica"
        elif dest != i:
            motivo = "integrazioni: scheda ritirata, va indicata la canonica %s" % dest
        elif non_investitore(E, dest):
            motivo = "integrazioni: %s non è una scheda IV- o IN- con ruolo investor" % dest
        elif dest in per_scheda:
            motivo = "giudizio sia nel foglio (%s) sia nelle integrazioni" % ", ".join(
                "%s=%s" % (x[1], x[2]) for x in per_scheda[dest])
        else:
            per_scheda[dest] = [(False, i, valori[r["type"]], r["type"], r["source"], r["name"])]
            continue
        per_scheda.pop(dest, None)        # un solo motivo per scheda
        ferme.add(dest)
        esiti.append((i, "FERMA", motivo))
    for i, r in esclusi.items():
        dest, celle = canonica(E, i), [x[col] for x in righe if x["id"] == i and x[col]]
        if not celle:
            motivo = "escluso, ma nel foglio non c'è un giudizio con questo ID"
        elif dest in per_scheda:
            motivo = "escluso, ma %s riceve un giudizio da un'altra riga o dalle integrazioni" % dest
        elif dest is not None and valore_ora(E[dest], a.campo) is not None:
            motivo = "escluso, ma nel database %s ha già %s: va tolto prima con clear_classifications.py" % (
                dest, valore_ora(E[dest], a.campo))
        else:
            esiti.append((i, "escluso", "%s, nel foglio %s: %s" % (r["name"], ", ".join(map(repr, celle)), r["reason"])))
            continue
        per_scheda.pop(dest, None)        # un solo motivo per scheda
        ferme.add(dest)
        esiti.append((i, "FERMA", motivo))
    # cella svuotata o riga tolta dopo un import, anche quando il valore era arrivato da una ritirata
    for i, e in E.items():
        if not ritirata(e) and valore_ora(e, a.campo) is not None and i not in per_scheda and i not in ferme:
            esiti.append((i, "FERMA", "nel database %s, nel foglio il giudizio non c'è più: --update non basta, va tolto "
                          "prima con clear_classifications.py (UPDATE_PROTOCOL.md)" % valore_ora(e, a.campo)))

    scritture, f = [], "sources.infonodes." + a.campo
    for dest, voci in sorted(per_scheda.items()):
        voci.sort()                       # prima la riga della scheda attiva
        if len({x[2] for x in voci}) > 1:
            esiti.append((dest, "FERMA", "giudizi diversi: " + ", ".join("%s=%s" % (x[1], x[2]) for x in voci)))
            continue
        ora = valore_ora(E[dest], a.campo)
        voci.sort(key=lambda x: not url_valido(x[4]))     # la prova deve stare con la sua riga: prima chi ha un URL
        _, origine, nuovo, cella, link, nome = voci[0]
        doppie = " (anche da %s)" % ", ".join(x[1] for x in voci[1:]) if voci[1:] else ""
        if ora == nuovo:
            esiti.append((dest, "uguale", nuovo + doppie))
            continue
        if ora is not None and not a.update:
            esiti.append((dest, "FERMA", "nel database %s, nel foglio %s: serve --update" % (ora, nuovo)))
            continue
        extra = integrazioni.get(dest)
        com = {"author": autore, "source_ref": "%s#%s" % (
            "/".join(rif.split("/")[:-1] + [nome_int]) if extra else rif, origine)}
        if url_valido(link):
            com["evidence_url"] = link
        testo = "Manual classification, issue #%s; value in the sheet: '%s'%s.%s" % (
            issue, cella, "" if origine == dest else " on retired card %s" % origine, " " + criterio if criterio else "")
        if extra:
            testo = ("Manual classification as a %s, editorial decision under the rule of issue #292; not taken "
                     "from the sheet of issue #290. Reason: %s" % (TIPI_ENTI[extra["type"]], extra["reason"]))
        for _, altra, _, cella2, link2, _ in voci[1:]:
            testo += " Same judgement in row %s: '%s'%s." % (altra, cella2, ", link " + link2 if url_valido(link2) else "")
        esiti.append((dest, "SCRIVE", "%s -> %s%s%s" % (ora, nuovo, "" if origine == dest else " da %s ritirata" % origine,
                                                        doppie)))
        esiti.append(("", "nome", E[dest]["name"] + ("" if nome == E[dest]["name"] else " (%s: %s)" % (
            "nelle integrazioni" if extra else "nel foglio", nome))))
        esiti.append(("", "description", testo))
        esiti.append(("", "source_ref", com["source_ref"]))
        if "evidence_url" in com:
            esiti.append(("", "evidence_url", link))
        for x in voci:
            if x[4] and not url_valido(x[4]):
                esiti.append(("", "evidence_url", "NON SCRITTO, riga %s, non è un URL: %r" % (x[1], x[4])))
        scritture.append((dest, ora, nuovo, testo, com, "292" if extra else issue))

    file_extra = "".join("%s: %s, md5 %s\n" % x for x in (("integrazioni", nome_int, md5_int), ("esclusi", nome_esc, md5_esc))
                         if x[1])
    rapporto = "campo: %s\ncsv: %s, md5 %s\n%sautore: %s\ncriterio: %s\n\n%s\n" % (
        a.campo, rif, hashlib.md5(grezzo).hexdigest(), file_extra, autore, criterio, "\n".join("\t".join(x) for x in esiti))
    md5 = hashlib.md5(rapporto.encode("utf-8")).hexdigest()
    if a.rapporto and not a.apply:
        with io.open(a.rapporto, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(rapporto)
    for x in esiti:
        if x[1] == "FERMA":
            print("  FERMA %s: %s" % (x[0], x[2]))
    conti = Counter(x[1] for x in esiti if x[1] in ("vuota", "uguale", "SCRIVE", "FERMA"))
    print("%s: %d righe; schede con giudizio %d; %s" % (a.campo, len(righe), len(per_scheda), dict(conti)))
    if file_extra:
        dalle_int = sum(i in integrazioni for i in per_scheda)
        print("schede dal foglio %d, dalle integrazioni %d; righe escluse %d" % (
            len(per_scheda) - dalle_int, dalle_int, sum(x[1] == "escluso" for x in esiti)))
    print("valori da scrivere:", dict(Counter(x[2] for x in scritture)))
    non_url = [x[2] for x in esiti if x[1] == "evidence_url" and x[2].startswith("NON SCRITTO")]
    if non_url:
        print("link non scritti perché non sono URL: %d (vedi rapporto)" % len(non_url))
    print("md5 del rapporto:", md5)
    if not a.apply:
        print("DRY-RUN: niente scritto.")
        return
    if a.rapporto_md5 != md5:
        sys.exit("ERRORE: --rapporto-md5 non corrisponde al rapporto di ora: rileggere il dry-run. Niente scritto.")
    if conti["FERMA"]:
        sys.exit("ERRORE: %d righe ferme, da risolvere prima. Niente scritto." % conti["FERMA"])
    if not scritture:
        print("Niente da scrivere.")
        return

    oggi = date.today().isoformat()
    for dest, ora, nuovo, testo, com, issue in scritture:
        e = E[dest]
        if e["sources"].get("infonodes") is None:
            e["sources"]["infonodes"] = {}
        if ora is not None:
            e["history"].append(dict({"date": oggi, "source": "manual", "field": f, "old": ora, "new": None,
                                      "description": "Previous manual classification replaced by a new one"}, **com))
            e["validation"].append(dict({"status": "infonodes_field_removed", "fields_removed": [a.campo],
                                         "description": "%s cleared before a new value" % f, "datestamp": oggi}, **com))
        e["history"].append(dict({"date": oggi, "source": "manual", "field": f, "old": None, "new": nuovo,
                                  "description": testo}, **com))
        e["validation"].append(dict({"status": "infonodes_field_set", "fields_set": [a.campo],
                                     "description": "%s set from a manual classification (issue #%s)" % (f, issue),
                                     "datestamp": oggi}, **com))
        e["sources"]["infonodes"][a.campo] = nuovo
    db["_updated"] = oggi
    with io.open(a.db, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(db, indent=2, ensure_ascii=False))
    print("Scritte %d schede in %s" % (len(scritture), a.db))


if __name__ == "__main__":
    main()
