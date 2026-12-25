#!/usr/bin/env python3
"""
patch_set_infonodes.py - scrive un valore in un campo VUOTO di sources.infonodes di UN'entita, con fonte
primaria. Gemello di patch_clear_infonodes.py (che svuota). Dry-run di default.

Campi ammessi: tax_id, country, founded, website (website dal 2026-12-06: casi IN-1232, IN-1242, sito aziendale finito in
wikipedia_url). Per website il valore e la fonte devono essere URL http(s) (la fonte puo essere la pagina stessa del
sito, per esempio la pagina contatti o legal). Il campo deve essere vuoto (null o assente): se ha gia un valore, prima lo si
svuota con patch_clear_infonodes.py (che conserva il vecchio valore nella history). Rifiuta se un'altra scheda
ATTIVA ha gia lo stesso valore (segno di duplicato o di scheda di gruppo: da guardare a mano, non da forzare).
country (dal 2026-12-20): la fonte deve essere un URL http(s); il valore deve essere un nome di Paese gia usato dalle
schede attive, non una forma corretta da patch_normalize_infonodes_country.py; il controllo di unicita non vale.
Dal 2026-12-23 sono ammessi anche i Paesi di COUNTRIES_ADDED (Singapore, Cayman Islands, British Virgin Islands),
che nessuna scheda usava ancora.
founded (dal 2026-12-25): anno o data di fondazione secondo l'origine dichiarata dall'organizzazione (criterio di
Nelson), quando Wikidata o Crunchbase danno altro. Valore AAAA, AAAA-MM, AAAA-MM-GG (data vera, non futura) oppure
unclear (guardato, nessun anno affidabile); la fonte deve essere un URL http(s); il controllo di unicita non vale.
Solo per country (dal 2026-12-23): se sources.infonodes e null esplicito (gestori IV- nati dall'import SEC; non le EDF-, che non hanno la chiave) il blocco nasce con
il solo campo country, come fa import_classifications.py; per tax_id e website una scheda senza blocco resta rifiutata.

Scrive: history (append-only) {field: "sources.infonodes.<campo>", old: null, new: valore, source_ref, ...} e una sola
validation `infonodes_field_set` con la fonte. Non tocca altri campi, altre entita, relazioni.

La fonte (--source) e un riferimento primario: registro, deposito, GLEIF; non un aggregatore.

Uso (dalla radice del repo):
    python3 scripts/patch_set_infonodes.py ID tax_id VALORE --source "URL o riferimento" --why "text in English" \\
        [--history-letta --apply]
    python3 scripts/patch_set_infonodes.py ID website https://... --source-ref https://... --why "text in English" \\
        [--history-letta --apply]
(--source-ref e un alias di --source.)
Dopo: python3 scripts/validate.py
"""
import argparse, json, re, sys
from datetime import date
from urllib.parse import urlsplit

AUTHOR = "patch_set_infonodes.py"
TODAY = date.today().isoformat()
ALLOWED = {"tax_id", "website", "country", "founded"}
URL_FIELDS = {"website"}  # valore e fonte: URL http(s)
COUNTRY_VARIANTS = {"USA", "Russian Federation", "The Netherlands", "Czech Republic"}  # patch_normalize_infonodes_country.py
# Paesi ammessi anche se nessuna scheda attiva li usa ancora (2026-12-23, gestori con quote SEC: domicilio
# dichiarato nelle Schedule 13G). Ognuno deve essere in WD_TO_ISO di docs/web/countries.js (lo controlla la prova).
COUNTRIES_ADDED = {"Singapore", "Cayman Islands", "British Virgin Islands"}


def is_http_url(s):
    u = urlsplit(s)
    return u.scheme in ("http", "https") and bool(u.netloc) and not any(c.isspace() for c in s)


def founded_ok(s):  # stessa regola di founded_ok in validate.py (lo controlla la prova)
    if s == "unclear":
        return True
    if not re.fullmatch(r"[0-9]{4}(-[0-9]{2}(-[0-9]{2})?)?", s):
        return False
    try:
        return date.fromisoformat(s + "-01-01"[len(s) - 4:] if len(s) < 10 else s) <= date.today()
    except ValueError:
        return False


def sito_norm(s):
    u = urlsplit(str(s or "").strip().lower())
    host = u.netloc[4:] if u.netloc.startswith("www.") else u.netloc
    return host + u.path.rstrip("/")


def retired(e):
    return any(h.get("action") == "entity_retired" for h in e.get("history", []))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entity")
    ap.add_argument("field")
    ap.add_argument("value")
    ap.add_argument("--source", "--source-ref", dest="source", required=True,
                    help="fonte primaria (URL o riferimento; per website un URL http(s))")
    ap.add_argument("--why", required=True, help="motivo, in inglese")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--history-letta", action="store_true")
    ap.add_argument("--db", default="docs/data/database.json")
    a = ap.parse_args()
    if a.field not in ALLOWED:
        sys.exit("ERRORE: campo non ammesso %r (ammessi: %s)" % (a.field, sorted(ALLOWED)))
    value = a.value.strip()
    if not value or not a.source.strip() or not a.why.strip():
        sys.exit("ERRORE: valore, --source e --why non possono essere vuoti.")
    if a.field in URL_FIELDS:
        if not is_http_url(value):
            sys.exit("ERRORE: %s deve essere un URL http(s) (ricevuto %r)." % (a.field, value))
        if not is_http_url(a.source.strip()):
            sys.exit("ERRORE: per %s --source deve essere un URL http(s) da riaprire (ricevuto %r)." % (a.field, a.source))
    if a.apply and not a.history_letta:
        sys.exit("ERRORE: con --apply serve --history-letta (leggere prima history e validation).")
    db = json.load(open(a.db, encoding="utf-8"))
    e = next((x for x in db["entities"] if x["id"] == a.entity), None)
    if not e:
        sys.exit("ERRORE: %s non esiste." % a.entity)
    if retired(e):
        sys.exit("ERRORE: %s e una scheda ritirata." % a.entity)
    inf = (e.get("sources") or {}).get("infonodes")
    nuovo_blocco = (a.field == "country" and isinstance(e.get("sources"), dict)
                    and "infonodes" in e["sources"] and inf is None)  # null esplicito: non le EDF-, che non hanno la chiave
    if nuovo_blocco:  # 2026-12-23: gestori IV- dell'import SEC, nati con sources.infonodes null
        inf = {}
    if not isinstance(inf, dict):
        sys.exit("ERRORE: %s non ha sources.infonodes." % a.entity)
    if inf.get(a.field) is not None:
        sys.exit("ERRORE: %s.%s ha gia un valore (%r): svuotarlo prima con patch_clear_infonodes.py." % (a.entity, a.field, inf[a.field]))
    # website: stesso sito anche con/senza www, http/https e / finale (sito_norm)
    norm = sito_norm if a.field in URL_FIELDS else (lambda v: str(v or "").strip().lower())
    others = [x["id"] for x in db["entities"] if x["id"] != a.entity and not retired(x)
              and (((x.get("sources") or {}).get("infonodes") or {}).get(a.field) or "") != ""
              and norm(((x.get("sources") or {}).get("infonodes") or {}).get(a.field)) == norm(value)]
    if a.field == "country":  # un Paese e di molte schede: al posto dell'unicita si controllano fonte e grafia
        if not is_http_url(a.source.strip()):
            sys.exit("ERRORE: per country --source deve essere un URL http(s) da riaprire (ricevuto %r)." % a.source)
        used = {((x.get("sources") or {}).get(b) or {}).get("country") for x in db["entities"] if not retired(x)
                for b in ("infonodes", "edf")}
        if value in COUNTRY_VARIANTS or (value not in used and value not in COUNTRIES_ADDED):
            sys.exit("ERRORE: %r non e un nome di Paese gia usato dalle schede attive: controllare la grafia." % value)
        others = []
    if a.field == "founded":  # molte schede hanno lo stesso anno: si controllano fonte e formato
        if not is_http_url(a.source.strip()):
            sys.exit("ERRORE: per founded --source deve essere un URL http(s) da riaprire (ricevuto %r)." % a.source)
        if not founded_ok(value):
            sys.exit("ERRORE: founded deve essere AAAA, AAAA-MM, AAAA-MM-GG (data vera, non futura) o unclear (ricevuto %r)." % value)
        others = []
    if others:
        sys.exit("ERRORE: lo stesso %s e gia su schede attive %s: guardare a mano (duplicato o gruppo), non forzare." % (a.field, others))

    print("%s patch_set_infonodes: %s (%s)" % ("APPLICA" if a.apply else "DRY-RUN", a.entity, e["name"]))
    print("  sources.infonodes.%s: null -> %r%s" % (a.field, value,
                                                     "  (sources.infonodes era null: nasce con il solo country)" if nuovo_blocco else ""))
    print("  fonte: %s" % a.source)
    print("  motivo: %s" % a.why)
    if not a.apply:
        print("\nDRY-RUN: nessuna modifica scritta.")
        return
    inf[a.field] = value
    if nuovo_blocco:
        e["sources"]["infonodes"] = inf
    e.setdefault("history", []).append({"date": TODAY, "source": "manual", "author": AUTHOR,
                                        "field": "sources.infonodes." + a.field, "old": None, "new": value,
                                        "source_ref": a.source.strip(),
                                        "description": "%s Source: %s" % (a.why.strip(), a.source.strip())})
    e.setdefault("validation", []).append({"status": "infonodes_field_set", "fields_set": [a.field],
                                           "description": a.why.strip(), "source_ref": a.source.strip(),
                                           "author": AUTHOR, "datestamp": TODAY})
    db["_updated"] = TODAY
    with open(a.db, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(db, indent=2, ensure_ascii=False))
    print("\nScritto %s. Ora: python3 scripts/validate.py" % a.db)


main()
