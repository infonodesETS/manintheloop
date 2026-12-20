"""Qualità dei due fogli contro il database: valori, ritirate, nomi, fonti. Sola lettura.
Uso: python3 work/classificazioni/misura_fogli.py"""
import sys, os
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dati import database, foglio, canonica, cartella_csv
db = database(); E = {e["id"]: e for e in db["entities"]}
rit = {i: canonica(e) for i, e in E.items() if canonica(e) is not None}
inv = [r for r in db["relationships"] if r["type"] == "investment" and r["source"] not in rit and r["target"] not in rit]
fonti = Counter(r["source"] for r in inv)
print("fogli:", os.path.basename(cartella_csv()), "| attive", len(E) - len(rit), "| ritirate", len(rit))
for nome, col in (("investitori", "type"), ("aziende", "defence_tech")):
    R = foglio(nome); ids = {r["id"]: r for r in R}
    print("\n==", nome, len(R), "| doppi", len(R) - len(ids), "| assenti dal database", [i for i in ids if i not in E])
    print("valori:", dict(Counter(r[col] for r in R)))
    rr = [r for r in R if r["id"] in rit]
    print("su ritirate:", len(rr), "| con valore", sum(bool(r[col]) for r in rr))
    for r in rr:
        if r[col]:
            c = rit[r["id"]]
            print("  ", r["id"], r["name"], repr(r[col]), "->", c, E[c]["name"] if c in E else None,
                  "| riga attiva:", repr(ids[c][col]) if c in ids else "non nel foglio")
    print("nomi diversi dal database:", sum(r["name"] != E[r["id"]]["name"] for r in R if r["id"] in E))
R = foglio("investitori"); ids = {r["id"] for r in R}
vuote = [r for r in R if not r["type"] and r["id"] not in rit]
print("\ninvestitori attivi senza categoria:", len(vuote), "| con 2+ partecipazioni nel database", sum(fonti[r["id"]] >= 2 for r in vuote))
print("  primi:", "; ".join("%s %d" % (E[r["id"]]["name"], fonti[r["id"]]) for r in sorted(vuote, key=lambda r: -fonti[r["id"]])[:8]))
print("IV attive:", sum(i.startswith("IV-") and i not in rit for i in E), "| fuori dal foglio", sum(i.startswith("IV-") and i not in rit and i not in ids for i in E))
print("«Bank» nel foglio e public_fund nel database:", sum(r["type"] == "Bank" and E[r["id"]]["type"] == "public_fund" for r in R))
A = foglio("aziende"); ids = {r["id"] for r in A}
nc = [r for r in A if r["defence_tech"] not in ("YES", ".YES", "NO", "")]
print("aziende guardate senza sì né no:", len(nc), "|", {g: sum(g in E[r["id"]]["name"] for r in nc) for g in ("Thales", "Safran", "Airbus", "Naval Group")})
print("cella vuota:", [(r["id"], r["colonna_J"]) for r in A if not r["defence_tech"]])
si = [r for r in A if r["defence_tech"] in ("YES", ".YES")]
print("YES", len(si), "con link", sum(bool(r["colonna_M"]) for r in si), "| NO con link", sum(r["defence_tech"] == "NO" and bool(r["colonna_M"]) for r in A))
print("company attive fuori dal foglio:", sum(e["type"] == "company" and i not in rit and i not in ids for i, e in E.items()))
