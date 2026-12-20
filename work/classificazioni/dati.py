"""Percorsi e letture comuni degli script di misura. Sola lettura.
La radice del repo è la prima cartella sopra questa che contiene docs/data/database.json; i CSV sono quelli della data
più recente sotto rawdata/classificazioni/ (o della cartella in CLASSIFICAZIONI)."""
import csv, io, json, os, sys
QUI = os.path.dirname(os.path.abspath(__file__))


def sopra(rel):
    d = QUI
    while d != os.path.dirname(d):
        d = os.path.dirname(d)
        if os.path.exists(os.path.join(d, rel)):
            return d
    raise SystemExit("non trovo %s sopra %s" % (rel, QUI))


RADICE = sopra("docs/data/database.json")


def cartella_csv():
    if os.environ.get("CLASSIFICAZIONI"):
        return os.environ["CLASSIFICAZIONI"]
    base = os.path.join(sopra("rawdata/classificazioni"), "rawdata/classificazioni")
    return os.path.join(base, sorted(os.listdir(base))[-1])


def foglio(nome):
    with io.open(os.path.join(cartella_csv(), nome + ".csv"), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def database(percorso=None):
    with io.open(percorso or os.path.join(RADICE, "docs/data/database.json"), encoding="utf-8") as f:
        return json.load(f)


def canonica(e):
    """None se la scheda è attiva, altrimenti la scheda canonica (o '' se non c'è)."""
    r = [h for h in e["history"] if h.get("action") == "entity_retired"]
    return (r[-1].get("canonical") or "") if r else None


if __name__ == "__main__":      # per gli script .js
    fogli = {n: foglio(n) for n in ("investitori", "aziende") if os.path.exists(os.path.join(cartella_csv(), n + ".csv"))}
    for n in {"investitori", "aziende"} - set(fogli):      # aziende.csv entra nel repo solo con la PR 3
        print("ATTENZIONE: manca %s.csv in %s" % (n, cartella_csv()), file=sys.stderr)
    print(json.dumps({"radice": RADICE, **fogli}))
