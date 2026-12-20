#!/usr/bin/env python3
"""Converte i valori di un foglio Google in CSV per rawdata/classificazioni/<data del download>/.

Ingresso: il JSON dei valori ({"range": ..., "values": [[...], ...]}), come lo restituisce l'API dei fogli; testo
prima del JSON ammesso. Le colonne si prendono per posizione, dopo aver controllato le intestazioni note: se il foglio
è cambiato lo script si ferma. Unica modifica ai valori: dai link si tolgono i parametri di tracciamento (utm_*,
gclid, gbraid, gad_*); quanti, lo stampa.

Uso: python3 -I converti_foglio.py investitori|aziende VALORI.json USCITA.csv
"""
import csv, hashlib, io, json, re, sys
from urllib.parse import urlsplit, urlunsplit

COLONNE = {
    "investitori": (["id", "name", "country", "website", "current type in db", "n. investments", "TYPE?",
                     "IF PUBLIC, WHICH KIND?", "SOURCE (link)", "NOTES"],
                    ["id", "name", "country", "website", "type_in_db", "n_investments", "type", "public_kind",
                     "source", "notes"]),
    "aziende": (["lean", "id", "name", "country", "edf", "crunchbase_industries", "gics_sector", "reason",
                 "defence tech"],
                ["lean", "id", "name", "country", "edf", "crunchbase_industries", "gics_sector", "reason",
                 "defence_tech", "colonna_J", "colonna_K", "colonna_L", "colonna_M"]),
}
TRACCIA = re.compile(r"^(utm_[a-z]+|gclid|gbraid|gad_[a-z]+)=")


def pulisci(v):
    """Toglie i parametri di tracciamento da un link; ogni altro testo resta identico."""
    if not v.strip().startswith(("http://", "https://")) or "?" not in v:
        return v
    u = urlsplit(v.strip())
    q = "&".join(p for p in u.query.split("&") if not TRACCIA.match(p))
    return v if q == u.query else urlunsplit((u.scheme, u.netloc, u.path, q, u.fragment))


def main():
    tipo, entrata, uscita = sys.argv[1:4]
    attese, nomi = COLONNE[tipo]
    t = io.open(entrata, encoding="utf-8").read()
    righe = json.JSONDecoder().raw_decode(t[t.index('{"range"'):])[0]["values"]
    if righe[0][:len(attese)] != attese:
        sys.exit("intestazioni diverse da quelle attese: %r" % righe[0])
    lunghe = [r for r in righe[1:] if any(x.strip() for x in r[len(nomi):])]
    if lunghe:
        sys.exit("colonne nuove con valori, da guardare: %r" % lunghe[:3])
    puliti, out = 0, []
    for r in righe[1:]:
        r = (r + [""] * len(nomi))[:len(nomi)]
        p = [pulisci(x) for x in r]
        puliti += p != r
        out.append(p)
    with io.open(uscita, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(nomi)
        w.writerows(out)
    print("%s: %d righe, %d link senza parametri di tracciamento, md5 %s"
          % (tipo, len(out), puliti, hashlib.md5(io.open(uscita, "rb").read()).hexdigest()))


if __name__ == "__main__":
    main()
