#!/usr/bin/env python3
"""Report sulla issue #288: rigenera tutti i numeri e i due CSV. Sola lettura sul repo, niente rete.

Uso (da qualunque cartella del repo in cui si trova lo script):
  python3 -I analisi.py [--database FILE] > numeri.txt
Senza --database legge docs/data/database.json del repo. I CSV vengono scritti accanto allo script.
Prima dell'import = primo genitore del merge della PR #221 (a08a0c9).

Conteggio: l'import ha creato 519 schede di partecipanti. Una, Avalor AI (IN-1746), e' stata poi unita a Intelic (IN-1236),
che c'era gia': qui le schede ritirate non contano fra le nuove, e Intelic conta fra i partecipanti gia' presenti.
"""
import argparse, csv, difflib, hashlib, io, json, re, subprocess, unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote_plus

QUI = Path(__file__).resolve().parent
REPO = Path(subprocess.run(["git", "-C", str(QUI), "rev-parse", "--show-toplevel"], check=True, capture_output=True, text=True).stdout.strip())
ap = argparse.ArgumentParser(description="Report sulla issue #288")
ap.add_argument("--database", type=Path, default=REPO / "docs/data/database.json", help="database da descrivere (predefinito: quello del repo)")
DB = ap.parse_args().database
MERGE = "a08a0c9"

# Collegamenti scheda nuova -> scheda gia' presente. Scelti a mano leggendo nomi, siti e note delle schede.
# "nota": il gruppo e' scritto in una nota validation della scheda nuova. "nome"/"sito": IPOTESI da verificare.
COLLEGATE = {
 "IN-1768": ("IN-1262", "nota"), "IN-1847": ("IN-1274", "nota"), "IN-1940": ("IN-1301", "nota"), "IN-2099": ("IN-1330", "nota"),
 "IN-1717": ("IN-1482", "sito"), "IN-1723": ("IN-0461", "nome e sito"), "IN-1724": ("IN-0461", "nome"),
 "IN-1728": ("IN-1489", "nome"), "IN-1748": ("IN-0702", "sito"), "IN-1753": ("IN-0527", "nome e sito"),
 "IN-1831": ("IN-1401", "nome"), "IN-1837": ("IN-0675", "nome"), "IN-1861": ("IN-1359", "nome"),
 "IN-1863": ("IN-1359", "sito"), "IN-1870": ("IN-1163", "nome e sito"), "IN-1873": ("IN-0707", "nome"),
 "IN-1874": ("IN-0707", "nome"), "IN-1881": ("IN-0713", "nome"), "IN-1883": ("IN-0148", "nome e sito"),
 "IN-1890": ("IN-1289", "nome"), "IN-1907": ("IN-0753", "nome"), "IN-1908": ("IN-0753", "nome"),
 "IN-1934": ("IN-0808", "nome"), "IN-1935": ("IN-0808", "nome e sito"), "IN-1941": ("IN-1301", "nome"),
 "IN-1942": ("IN-1301", "nome"), "IN-1945": ("IN-0826", "nome"), "IN-1949": ("IN-0835", "nome e sito"),
 "IN-1977": ("IN-0861", "nome e sito"), "IN-1991": ("IN-0875", "nome e sito"), "IN-2002": ("IN-0890", "nome"),
 "IN-2003": ("IN-0892", "nome e sito"), "IN-2005": ("IN-1612", "nome e sito"), "IN-2013": ("IN-1312", "nome"),
 "IN-2031": ("IN-0263", "nome"), "IN-2033": ("IN-1317", "nome"), "IN-2035": ("IN-0269", "nome"),
 "IN-2038": ("IN-0935", "nome"), "IN-2058": ("IN-0963", "nome"), "IN-2093": ("IN-1329", "nome e sito"),
 "IN-2094": ("IN-1329", "nome e sito"), "IN-2097": ("IN-1330", "nome"), "IN-2098": ("IN-1330", "nome"),
 "IN-2109": ("IN-1047", "nome e sito"), "IN-2132": ("IV-0525", "nome e sito"), "IN-2143": ("IN-1104", "nome"),
 "IN-2156": ("IN-1241", "nome"), "IN-2157": ("IN-0369", "nome e sito"), "IN-2161": ("IN-1133", "nome e sito"),
 "IN-2162": ("IN-1133", "nome e sito"), "IN-2163": ("IN-1132", "nome"), "IN-2171": ("IN-1157", "nome e sito"),
 "IN-2075": ("IN-1163", "sito"),
}
DEBOLI = {"IN-1945", "IN-2002", "IN-2038", "IN-2143"}  # collegamenti deboli 
# Profili trovati negli export Crunchbase del repo per societa' nuove: slug, certezza che sia quella societa'. Scelti a mano fra i candidati stampati sotto.
PROFILI = {
 "IN-1831": ("exail", "alta"), "IN-1949": ("lambda-x", "media-alta"), "IN-1870": ("ubitech-5705", "media-alta"),
 "IN-1934": ("john-cockerill-hydrogen", "media"), "IN-2171": ("txt-e-solutions", "media"),
}
# Gruppo indicato da una verifica interna del 12 dicembre 2026 (non nella scheda), senza fonte sulla proprieta'.
APPUNTI = {"IN-2029": "Rheinmetall AG", "IN-1824": "Eurenco"}
# Schede nuove la cui nota di identita' (validation) nomina proprietario, gruppo o controllante; frase cercata nel testo.
NOTE_GRUPPO = {
 "IN-1768": "owned by Chemring Group", "IN-1731": "listed Alzchem Group AG", "IN-1847": "parent organisation on the item: Czechoslovak Group",
 "IN-1940": "company of the KNDS group", "IN-2099": "with Safran Q1886126 as parent organisation",
 "IN-2166": "public company of Navarre", "IN-2167": "public company of the Government of Navarre",
}
# Note che nominano un gruppo senza dire chi possiede la societa'.
NOTE_ALTRE = {
 "IN-2091": "is the parent of the Rohde & Schwarz group", "IN-1825": "not the Eurenco group item",
}

def git(*a):
    return subprocess.run(["git", "-C", str(REPO), *a], check=True, capture_output=True).stdout
def eur(x, d=1): return f"{x/1e6:,.{d}f}".replace(",", "§").replace(".", ",").replace("§", ".")
def pct(a, b): return f"{100*a/b:.1f}".replace(".", ",") + "%"
def link(i, n): return f"[{n}](https://mitl.infonodes.org/search.html?lang=en&organization={i}&organizationName={quote_plus(n)})"
def titolo(t): print(f"\n## {t}\n")
def tab(testa, righe):
    print("| " + " | ".join(testa) + " |"); print("|" + "---|" * len(testa))
    for r in righe: print("| " + " | ".join(str(x) for x in r) + " |")
    print()

prima = json.loads(git("show", f"{MERGE}^1:docs/data/database.json"))
dopo = json.loads(git("show", f"{MERGE}:docs/data/database.json"))
raw_db = DB.read_bytes()
oggi = json.loads(raw_db)
Pre = {e["id"] for e in prima["entities"]}; N = {e["id"]: e for e in oggi["entities"]}
nuovi_ids = {e["id"] for e in dopo["entities"]} - Pre
ritirata = lambda e: any(h.get("action") == "entity_retired" for h in e["history"])

titolo("Base")
print("database.json di oggi: _updated", oggi["_updated"], "md5", hashlib.md5(raw_db).hexdigest())
print("schede create dall'import", len(nuovi_ids), "| ancora presenti", len(nuovi_ids & set(N)), "| ritirate", sum(ritirata(N[i]) for i in nuovi_ids))
rit = [e for e in N.values() if e["id"] in nuovi_ids and ritirata(e)]
for e in rit: print("creata dall'import e poi unita:", e["id"], e["name"], "->", [h["canonical"] for h in e["history"] + e["validation"] if h.get("canonical")])
print("schede di partecipanti create dall'import:", sum(N[i]["type"] != "edf_project" for i in nuovi_ids), Counter(N[i]["type"] for i in nuovi_ids if N[i]["type"] != "edf_project"))
print("schede create dopo l'import", len(set(N) - Pre - nuovi_ids))

PR = [e for e in oggi["entities"] if e["type"] == "edf_project"]
NP = [e for e in PR if e["id"] in nuovi_ids]; np_ids = {e["id"] for e in NP}
NE = [e for e in oggi["entities"] if e["id"] in nuovi_ids and e["type"] != "edf_project" and not ritirata(e)]; ne_ids = {e["id"] for e in NE}
CO = [e for e in NE if e["type"] == "company"]; IS = [e for e in NE if e["type"] != "company"]
part = [r for r in oggi["relationships"] if r["type"] == "edf_participation"]
kpre = {(r["source"], r["target"]) for r in prima["relationships"] if r["type"] == "edf_participation"}
NR = [r for r in part if (r["source"], r["target"]) not in kpre]
p = lambda e: e["sources"]["edf_project"]
def anno(e):
    m = re.match(r"EDF-(ASAP|EDIRPA)?-?(20\d\d)", p(e)["call_id"]); return (m[1] + " " if m[1] else "") + m[2]

# ---------- progetti
titolo("1. Progetti nuovi")
print("progetti: prima", sum(i.startswith("EDF-") for i in Pre), "oggi", len(PR), "nuovi", len(NP))
calls = json.loads((REPO / "rawdata/edf_calls.json").read_text())["calls"]
RAW = {x["project_id"]: x for c in calls.values() for x in c["projects"] or []}
vecchi = []
for blob, nome in [(f"{MERGE}^1:rawdata/edf_calls.json", "grezzi usati prima dell'import"), ("d5b4bc9:refactoring/data/edf_calls.json", "grezzi in git dal 2026-03-22"),
                   ("5e9b411:old_version/refactoring/data/edf_calls.json", "estratti a fine marzo"), ("2d4ddd9:refactoringDB/rawdata/edf_calls.json", "dal 2026-04-15"), ("b286776:refactoringDB/rawdata/edf_calls.json", "dal 2026-06-03"),
                   ("f35a33b:rawdata/edf_calls_2026-06-17.json", "2026-06-17")]:
    j = json.loads(git("show", blob)); ids = {x["project_id"] for c in j["calls"].values() for x in c["projects"] or []}
    print(f"{nome}: estratti il {j['_generated_at'][:10]}, progetti {len(ids)}, dei nuovi ce ne sono {sum(p(e)['project_id'] in ids for e in NP)}")
    if not vecchi: vecchi = [j["calls"], j["_generated_at"][:10]]
oc, data_prima = vecchi
print("dei nuovi, call gia' elencata nei grezzi di prima:", sum(p(e)["call_id"] in oc for e in NP), "| di queste senza progetti:", sum(p(e)["call_id"] in oc and not oc[p(e)["call_id"]]["projects"] for e in NP))
gia = [e for e in NP if p(e)["start_date"] <= data_prima]
print(f"inizio non successivo al {data_prima}: {len(gia)} | successivo: {len(NP)-len(gia)}")
print("inizio entro il 2026-12-20:", sum(p(e)["start_date"] <= "2026-12-20" for e in NP))
print("senza importo UE:", sum(p(e)["eu_contribution"] is None for e in NP), "| a zero:", sum(p(e)["eu_contribution"] == 0 for e in NP), "| senza costo totale:", sum(p(e)["overall_budget"] is None for e in NP))
print("senza importo UE fra tutti i", len(PR), ":", [(e["id"], e["name"]) for e in PR if p(e)["eu_contribution"] is None])
tot = sum(p(e)["eu_contribution"] for e in NP); totT = sum(p(e)["eu_contribution"] or 0 for e in PR)
print("contributo UE nuovi", eur(tot), "M | tutti", eur(totT), "M | quota", pct(tot, totT), "| costo totale nuovi", eur(sum(p(e)["overall_budget"] for e in NP)))
stati = ["Ended", "Ongoing", "Forthcoming"]; g = defaultdict(list)
for e in NP: g[anno(e)].append(e)
vecchi_anno = Counter(anno(e) for e in PR if e["id"] not in np_ids)
righe = [[a, len(g[a]), *[sum(p(e)["status"] == s for e in g[a]) for s in stati], eur(sum(p(e)["eu_contribution"] for e in g[a])), vecchi_anno[a]] for a in sorted(g)]
righe.append(["Totale", len(NP), *[sum(p(e)["status"] == s for e in NP) for s in stati], eur(tot), sum(vecchi_anno[a] for a in g)])
tab(["Bando", "Progetti nuovi", "Conclusi", "In corso", "Non ancora iniziati", "Contributo UE (M€)", "Progetti già nel database"], righe)
print("gli altri progetti gia' presenti:", {a: n for a, n in vecchi_anno.items() if a not in g})
print("bandi 2025:", len(g["2025"]), "| altri:", len(NP) - len(g["2025"]), "| contributo altri", eur(tot - sum(p(e)["eu_contribution"] for e in g["2025"])))
fc = [e for e in NP if p(e)["status"] == "Forthcoming"]; print("Forthcoming", len(fc), "| con inizio entro il 2026-12-10 (data dell'estrazione):", sum(p(e)["start_date"] <= "2026-12-10" for e in fc))
print("tipo:", Counter(p(e)["type_of_action"] for e in NP))
coord = {r["target"]: r["source"] for r in part if r["role"] == "coordinator"}
top = sorted(NP, key=lambda e: -p(e)["eu_contribution"])
tab(["Progetto", "Bando", "Stato", "Contributo UE (M€)", "Coordinatore"], [[f"{p(e)['acronym']} (`{e['id']}`)", anno(e), p(e)["status"], eur(p(e)["eu_contribution"]), link(coord[e["id"]], N[coord[e["id"]]]["name"])] for e in top[:10]])
print("primi 10:", eur(sum(p(e)["eu_contribution"] for e in top[:10])), pct(sum(p(e)["eu_contribution"] for e in top[:10]), tot))
tab(["2025", "Inizio", "Stato", "M"], [[f"{p(e)['acronym']} {e['id']}", p(e)["start_date"], p(e)["status"], eur(p(e)["eu_contribution"])] for e in top if anno(e) == "2025"])
somma = defaultdict(float)
for r in part: somma[r["target"]] += r["eu_contribution"]
print("progetti nuovi con somma delle quote diversa dal contributo di oltre 1 euro:", sum(abs(somma[e["id"]] - p(e)["eu_contribution"]) > 1 for e in NP))

# ---------- partecipanti
titolo("2. Partecipanti")
print("relazioni nuove", len(NR), "| verso progetti nuovi", sum(r["target"] in np_ids for r in NR), "| verso progetti gia' presenti", sum(r["target"] not in np_ids for r in NR))
print("relazioni nuove a importo zero:", sum(r["eu_contribution"] == 0 for r in NR), "| di queste in EDF-0051:", sum(r["eu_contribution"] == 0 and r["target"] == "EDF-0051" for r in NR))
print("righe 'Terminated' nei grezzi dei progetti nuovi:", sum(x["status"] == "Terminated" for e in NP for x in RAW[p(e)["project_id"]]["participants"]), "su", sum(len(RAW[p(e)["project_id"]]["participants"]) for e in NP))
quota = defaultdict(float); qnuovi = defaultdict(float); prog = defaultdict(set); coo = Counter()
for r in part: quota[r["source"]] += r["eu_contribution"]; prog[r["source"]].add(r["target"]); coo[r["source"]] += r["role"] == "coordinator"
for r in part:
    if r["target"] in np_ids: qnuovi[r["source"]] += r["eu_contribution"]
in_np = {r["source"] for r in part if r["target"] in np_ids}; GIA = in_np - ne_ids
print("schede nuove", len(NE), Counter(e["type"] for e in NE), "| PMI dichiarate fra le societa'", sum(e["sources"]["edf"]["sme"] for e in CO))
solo = [e for e in NE if e["id"] not in in_np]
print("schede nuove che stanno solo in progetti gia' presenti:", len(solo), Counter(e["type"] for e in solo), [e["id"] for e in solo])
print("partecipanti distinti dei progetti nuovi:", len(in_np), "| nuovi", len(in_np & ne_ids), "| gia' presenti", len(GIA), Counter(N[i]["type"] for i in GIA))
pic2id = {e["sources"]["edf"]["pic"]: e["id"] for e in N.values() if e["sources"].get("edf") and not ritirata(e)}
prid = {p(e)["project_id"]: e["id"] for e in PR}; righe_raw = defaultdict(list)
for k, x in RAW.items():
    for y in x["participants"]: righe_raw[(pic2id.get(y["pic"]), prid[k])].append(y["status"])
uscite = defaultdict(set)
for (i, k), st in righe_raw.items():
    if all(t == "Terminated" for t in st): uscite[i].add(k)
qr = {(r["source"], r["target"]): r["eu_contribution"] for r in part}
print("relazioni dei progetti nuovi con solo righe Terminated:", sum(k in np_ids for i in uscite for k in uscite[i]), "| coppie con piu' righe:", [(N[i]["name"], k, st) for (i, k), st in righe_raw.items() if len(st) > 1 and k in np_ids])
fuori = [e for e in NE if uscite[e["id"]] and uscite[e["id"]] == prog[e["id"]]]
print("schede nuove uscite da tutti i loro progetti:", len(fuori), Counter(e["type"] for e in fuori), eur(sum(quota[e["id"]] for e in fuori)), "M | a quota zero", sum(quota[e["id"]] == 0 for e in fuori), [(e["id"], e["name"], round(quota[e["id"]], 2)) for e in fuori])
for e in NE:
    if uscite[e["id"]] and e not in fuori: print("  uscita da una parte:", e["id"], e["name"], len(uscite[e["id"]]), "progetti su", len(prog[e["id"]]), eur(sum(qr[e["id"], k] for k in uscite[e["id"]]), 2), "M su", eur(quota[e["id"]], 2), pct(sum(qr[e["id"], k] for k in uscite[e["id"]]), quota[e["id"]]))
print("quota zero:", [(e["id"], e["name"], e["type"], "uscita" if e in fuori else "RESILIENCE" if prog[e["id"]] == {"EDF-0051"} else {r["role"] for r in part if r["source"] == e["id"]}) for e in NE if quota[e["id"]] == 0])
print("RESILIENCE:", p(N["EDF-0051"])["type_of_action"], p(N["EDF-0051"])["eu_contribution"], p(N["EDF-0051"])["overall_budget"])
qt = lambda L: sum(quota[e["id"]] for e in L)
qn = sum(qnuovi.values())
for n, ids in (("societa' nuove", {e["id"] for e in CO}), ("istituzioni ed enti nuovi", {e["id"] for e in IS}), ("gia' presenti", GIA)):
    q = sum(qnuovi[i] for i in ids); print(f"quota nei progetti nuovi, {n}: {eur(q)} M, {pct(q, qn)}")
print("quota di tutte le partecipazioni: societa' nuove", eur(qt(CO)), "| istituzioni ed enti nuovi", eur(qt(IS)), "| quota zero", sum(quota[e["id"]] == 0 for e in CO), sum(quota[e["id"]] == 0 for e in IS))
print("differenza con total_eu_contribution della scheda oltre 1 euro:", sum(abs(quota[e["id"]] - e["sources"]["edf"]["total_eu_contribution"]) > 1 for e in NE))
cc = Counter(e["sources"]["edf"]["country"] for e in CO); ci = Counter(e["sources"]["edf"]["country"] for e in IS); qc = defaultdict(float); qi = defaultdict(float)
for e in CO: qc[e["sources"]["edf"]["country"]] += quota[e["id"]]
for e in IS: qi[e["sources"]["edf"]["country"]] += quota[e["id"]]
paesi = sorted(set(cc) | set(ci), key=lambda c: (-cc[c], -qc[c]))
print("paesi societa'", len(cc), "| istituzioni", len(ci), "| insieme", len(paesi))
tab(["Paese", "Società nuove", "Quota UE (M€)", "Istituzioni ed enti nuovi", "Quota UE (M€)"], [[c, cc[c], eur(qc[c]), ci[c], eur(qi[c])] for c in paesi])
c4 = paesi[:4]; print("primi quattro paesi", c4, sum(cc[c] for c in c4), pct(sum(cc[c] for c in c4), len(CO)))
nprog = Counter(len(prog[e["id"]]) for e in CO); print("societa' nuove per numero di progetti", sorted(nprog.items()), "| in piu' di uno", sum(v for k, v in nprog.items() if k > 1))
nprogi = Counter(len(prog[e["id"]]) for e in IS); print("istituzioni per numero di progetti", sorted(nprogi.items()), "| in piu' di uno", sum(v for k, v in nprogi.items() if k > 1))
multi = sorted([e for e in CO if len(prog[e["id"]]) >= 4], key=lambda e: (-len(prog[e["id"]]), -quota[e["id"]]))
tab(["Società", "Progetti", "Quota UE (M€)"], [[link(e["id"], e["name"]), len(prog[e["id"]]), eur(quota[e["id"]])] for e in multi])
multi3 = sorted([e for e in CO if len(prog[e["id"]]) == 3], key=lambda e: -quota[e["id"]]); print("con 3 progetti:", len(multi3), [e["name"] for e in multi3])
tab(["Istituzione", "Progetti", "Quota"], [[link(e["id"], e["name"]), len(prog[e["id"]]), eur(quota[e["id"]])] for e in sorted(IS, key=lambda e: -quota[e["id"]])[:6]])
print("coordinatori dei progetti nuovi: societa' nuove", sum(coord[i] in {e["id"] for e in CO} for i in np_ids), "| istituzioni nuove", sum(coord[i] in {e["id"] for e in IS} for i in np_ids), "| gia' presenti", sum(coord[i] in GIA for i in np_ids))
tab(["Già presente", "Progetti nuovi", "Quota nei progetti nuovi (M€)"], [[link(i, N[i]["name"]), len(prog[i] & np_ids), eur(qnuovi[i])] for i in sorted(GIA, key=lambda i: -qnuovi[i])[:10]])

# ---------- azionisti
titolo("3. Azionisti e investitori")
ent = defaultdict(list); altre = Counter()
for r in oggi["relationships"]:
    if r["type"] in ("investment", "ownership", "parte_di") and r.get("current", True): ent[r["target"]].append(r)
    if r["type"] != "edf_participation": 
        for k in ("source", "target"):
            if r[k] in ne_ids: altre[r["type"]] += 1
print("relazioni diverse da edf_participation che toccano le schede nuove:", dict(altre))
B = lambda e, k: bool(e["sources"].get(k))
for n, L in (("societa'", CO), ("istituzioni ed enti", IS)):
    print(n, len(L), "| azionisti o investitori", sum(bool(ent[e["id"]]) for e in L), "| Crunchbase", sum(B(e, "crunchbase") for e in L), "| infonodes", sum(B(e, "infonodes") for e in L), "| iShares", sum(B(e, "ishares") for e in L), "| SEC", sum(B(e, "sec") for e in L), "| QID", sum(bool(e["wikidata_id"]) for e in L), "| blocco Wikidata", sum(B(e, "wikidata") for e in L))
cbd = Counter(str(e["sources"]["crunchbase"].get("extracted_at")) for e in N.values() if B(e, "crunchbase")); print("date dei blocchi Crunchbase nel database:", dict(cbd))
print("campi del blocco Wikidata:", sorted({k for e in N.values() if B(e, "wikidata") for k in e["sources"]["wikidata"]}))
vecchie_co = [e for e in N.values() if e["id"] in Pre and e["type"] == "company" and not ritirata(e)]
print("confronto, societa' gia' presenti e non ritirate:", len(vecchie_co), "| con azionisti o investitori", sum(bool(ent[e["id"]]) for e in vecchie_co), "| con Crunchbase", sum(B(e, "crunchbase") for e in vecchie_co))
giaco = [N[i] for i in GIA if N[i]["type"] == "company"]
print("societa' gia' presenti nei progetti nuovi:", len(giaco), "| con azionisti o investitori", sum(bool(ent[e["id"]]) for e in giaco), "| con Crunchbase", sum(B(e, "crunchbase") for e in giaco), "| con almeno una delle due", sum(bool(ent[e["id"]]) or B(e, "crunchbase") for e in giaco))
fonte = lambda r: "SEC" if r["type"] == "ownership" else {"crunchbase_top_investors": "Crunchbase", "legacy_db_migration": "vecchio database"}.get(r.get("source_ref"), "fonte primaria")
print("  fonti:", Counter(fonte(r) for e in giaco for r in ent[e["id"]]))
for i, f in {**NOTE_GRUPPO, **NOTE_ALTRE}.items():
    assert i in ne_ids and any(f in v["description"] for v in N[i]["validation"]), (i, f)
tab(["Società con QID", "QID", "Cosa dice del gruppo la nota", "Quota"], [[link(e["id"], e["name"]), e["wikidata_id"], {**NOTE_GRUPPO, **NOTE_ALTRE}.get(e["id"], ""), eur(quota[e["id"]])] for e in sorted(CO, key=lambda e: -quota[e["id"]]) if e["wikidata_id"]])
print("note che indicano un proprietario:", len(NOTE_GRUPPO), eur(qt([N[i] for i in NOTE_GRUPPO])), "M", pct(qt([N[i] for i in NOTE_GRUPPO]), qt(CO)), "| note che nominano un gruppo e basta:", len(NOTE_ALTRE), "| instance_of statale:", [(e["id"], e["sources"]["wikidata"]["instance_of"]) for e in CO if B(e, "wikidata") and any("state" in x for x in e["sources"]["wikidata"]["instance_of"])])
co_ids = {e["id"] for e in CO}
for a, (b, _) in COLLEGATE.items(): assert a in co_ids and b in N and b in Pre and not ritirata(N[b]), (a, b)
coll = [(a, b, c) for a, (b, c) in COLLEGATE.items()]
conaz = [(a, b, c) for a, b, c in coll if ent[b]]
print("collegamenti deboli", len(DEBOLI), DEBOLI <= set(COLLEGATE))
print("societa' nuove collegate a una scheda gia' presente:", len(coll), eur(sum(quota[a] for a, _, _ in coll)), "M |", Counter(c for _, _, c in coll), "| con la scheda collegata che ha azionisti o investitori:", len(conaz), "su", len({b for _, b, _ in conaz}), "schede", "| con Crunchbase sulla collegata", sum(B(N[b], "crunchbase") for _, b, _ in coll))
def nomi(b): return "; ".join(N[r["source"]]["name"] + (f" ({str(r['pct']).replace('.', ',')}%)" if r.get("pct") else "") for r in ent[b])
tab(["Nuova", "Collegata", "Indizio", "Azionisti o investitori della collegata", "Fonte"], [[link(a, N[a]["name"]), link(b, N[b]["name"]), c, nomi(b), ", ".join(sorted({fonte(r) for r in ent[b]}))] for a, b, c in sorted(conaz, key=lambda x: N[x[1]]["name"])])
kk = lambda r: (r["source"], r["target"], r["type"], r.get("classe"))
oggi_k = {kk(r) for r in oggi["relationships"]}
via = [r for r in dopo["relationships"] if r["type"] == "investment" and kk(r) not in oggi_k and not ritirata(N[r["source"]]) and not ritirata(N[r["target"]])]
print("legami investment presenti subito dopo l'import e oggi tolti:", len(via), "|", {N[t]["name"] + " " + t: n for t, n in Counter(r["target"] for r in via).most_common()})
print("Indra Sistemas, tolti:", sorted(N[r["source"]]["name"] for r in via if r["target"] == "IN-0753"), "| restano:", nomi("IN-0753"))
print("partecipanti dei progetti nuovi che hanno perso investitori:", sorted({N[r["target"]]["name"] for r in via if r["target"] in GIA}))
grp = defaultdict(list)
for a, b, c in conaz: grp[b].append((a, c))
tab(["Scheda già presente", "Società nuove collegate", "Azionisti o investitori registrati", "Fonte"], [[link(b, N[b]["name"]), "; ".join(f"{link(a, N[a]['name'])} ({c})" for a, c in grp[b]), nomi(b), ", ".join(sorted({fonte(r) for r in ent[b]}))] for b in sorted(grp, key=lambda b: -sum(quota[a] for a, _ in grp[b]))])
print("collegate per indizio, con azionisti:", Counter(c for _, _, c in conaz))
def ascii_(t): return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
LEG = set("sa spa srl gmbh ag as ab oy oyj bv nv ltd doo sl slu sau sro kft zrt ou aps sas ae sp zoo epe ike lda inc llc".split())
nz = lambda t: " ".join(x for x in re.sub(r"[^a-z0-9]+", " ", ascii_(t)).split() if x not in LEG)
def dom(u):
    h = re.sub(r"^https?://", "", ascii_(u).strip()).split("/")[0].split("."); return ".".join(h[-3:] if h[-2:-1] == ["com"] else h[-2:]) if len(h) > 1 else None
profili = {}
def carica(nome, testo):
    for r in csv.DictReader(io.StringIO(testo)):
        if r.get("Organization Name URL"): profili.setdefault(r["Organization Name URL"].split("/")[-1], []).append((nome, r))
for f in ("work/crunchbase/crunchbase-export-matches-csv-4-13-2026.csv", "work/crunchbase/companies-no-cb-2026-04-24-csv-4-24-2026-matches.csv", "rawdata/mintl-update-companies-20260618-foglio1-csv6-18-2026.csv"): carica(f.split("/")[-1], (REPO / f).read_text(encoding="utf-8-sig"))
for b in ("033f04f^:crunchbase_scraping/test_startup/startup-csv-2-24-2026.csv", "6b0237c^:old_version/crunchbase_full/database-man-in-the-loop-aziende-siti-web-csv-3-6-2026.csv"): carica(b.split("/")[-1] + " (solo in git)", git("show", b).decode("utf-8-sig"))
su = defaultdict(list)
for e in N.values():
    u = (e["sources"].get("crunchbase") or {}).get("profile_url")
    if u and not ritirata(e): su[u.split("/")[-1]].append(e["id"])
print("\nprofili distinti negli export Crunchbase:", len(profili))
cand = []
for e in CO:
    n, d = nz(e["name"]), dom(e["sources"]["edf"]["web_link"])
    for sl, v in profili.items():
        x = v[0][1]; m = nz(x["Organization Name"]); why = [w for w, ok in (("nome", m == n or sl.replace("-", "") == n.replace(" ", "")), ("nome parziale", m != n and len(m) > 3 and (n.startswith(m + " ") or m.startswith(n + " "))), ("sito", d and any(dom(y["Website"]) == d for _, y in v)), ("nome simile", m != n and difflib.SequenceMatcher(None, m, n).ratio() >= .9)) if ok]
        if why: cand.append((e["id"], sl, why)); print("  candidato", e["id"], e["name"], "|", e["sources"]["edf"]["city"], "=>", sl, "|", x["Headquarters Location"], "|", "+".join(why), "| certezza", PROFILI[e["id"]][1] if PROFILI.get(e["id"], ("",))[0] == sl else "altra societa' o gruppo")
for i, (sl, _) in PROFILI.items(): assert any(c[0] == i and c[1] == sl for c in cand), i
print("societa' con almeno un candidato", len({c[0] for c in cand}), "| accettati", len(PROFILI))
inv_file = {i: sorted({x["Top 5 Investors"] for _, x in profili[sl] if x["Top 5 Investors"]}) for i, (sl, _) in PROFILI.items()}
tab(["Società nuova", "Sede del profilo", "Certezza", "Investitori", "Scheda attuale", "File", "Sito profilo/EDF", "Fondata"], [[link(i, N[i]["name"]), profili[sl][0][1]["Headquarters Location"], c, inv_file[i], [(j, N[j]["name"]) for j in su[sl]], [f for f, _ in profili[sl]], (profili[sl][0][1]["Website"], N[i]["sources"]["edf"]["web_link"]), profili[sl][0][1].get("Founded Date")] for i, (sl, c) in PROFILI.items()])
print("Intelic:", {k: N["IN-1236"]["sources"]["edf"][k] for k in ("pic", "project_count", "total_eu_contribution")}, N["IN-1236"]["sources"]["infonodes"]["tax_id"], N["IN-1236"]["sources"]["crunchbase"]["profile_url"], "| nome nel portale:", {(y["organization_name"], y["street"]) for x in RAW.values() for y in x["participants"] if y["pic"] == N["IN-1236"]["sources"]["edf"]["pic"]})
for sl in ("airbus-defense-space", "airbus-group"): print(sl, [(f, x["Organization Name"], x["Headquarters Location"], x["Top 5 Investors"]) for f, x in profili[sl]])
primi = [i for i in GIA if not any(k[0] == i for k in kpre)]
tab(["Società al primo progetto EDF", "Quota UE (M€)", "Investitori nel database", "Fonte", "Profilo Crunchbase"], [[link(i, N[i]["name"]), eur(quota[i], 2), nomi(i), ", ".join(sorted({fonte(r) for r in ent[i]})), "sì" if B(N[i], "crunchbase") else "no"] for i in sorted(primi, key=lambda i: -quota[i])])

# ---------- da cercare
titolo("4. Da dove partire")
SOGLIA = 3e6
conosc = lambda i: i in NOTE_GRUPPO or i in NOTE_ALTRE or i in APPUNTI or (i in COLLEGATE and i not in DEBOLI)
L = sorted([e for e in CO if quota[e["id"]] >= SOGLIA], key=lambda e: -quota[e["id"]])
con, senza = [e for e in L if conosc(e["id"])], [e for e in L if not conosc(e["id"])]
print("soglia", SOGLIA, "->", len(L), "societa',", eur(qt(L)), "M,", pct(qt(L), qt(CO)), "| con un indizio sul gruppo", len(con), eur(qt(con)), pct(qt(con), qt(CO)), "| senza", len(senza), eur(qt(senza)), pct(qt(senza), qt(CO)))
for t, M in (("Con indizio", con), ("Senza indizio", senza)):
    tab([t, "Paese", "Quota UE (M€)", "Progetti", "PMI", "Indizio"], [[link(e["id"], e["name"]), e["sources"]["edf"]["country"], eur(quota[e["id"]]), len(prog[e["id"]]), "sì" if e["sources"]["edf"]["sme"] else "no", NOTE_GRUPPO.get(e["id"]) or NOTE_ALTRE.get(e["id"]) or APPUNTI.get(e["id"]) or (N[COLLEGATE[e["id"]][0]]["name"] if e["id"] in COLLEGATE else "")] for e in M])
APP = {"IN-1836": "315700LJQ1LIMF231Q81", "IN-2030": "428770820", "IN-1952": "850181918", "IN-1874": "54930018HU7FOO60Y607", "IN-1825": "449207414", "IN-1940": "439570417", "IN-1768": "991191984"}
for i, k in APP.items(): assert any(k in v["description"] for v in N[i]["validation"]), i
print("codici di registro gia' nelle note:", APP)
lista_ids = {e["id"] for e in L}
reg = ["France", "Germany", "Italy", "Spain", "Netherlands", "Greece", "Belgium", "Finland", "Poland", "Austria", "Sweden", "Norway", "Portugal"]
print("paesi della tabella dei registri:", len(reg), "societa'", sum(cc[c] for c in reg), pct(sum(cc[c] for c in reg), len(CO)), "quota", eur(sum(qc[c] for c in reg)), pct(sum(qc[c] for c in reg), qt(CO)), {c: cc[c] for c in reg})
print("sito web dichiarato sulla scheda EDF:", sum(bool(e["sources"]["edf"]["web_link"]) for e in CO), "su", len(CO))

# ---------- CSV
with open(QUI / "progetti.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow("id,project_id,acronimo,titolo,call_id,bando,stato,inizio,fine,tipo_azione,contributo_ue_eur,costo_totale_eur,iniziato_prima_dei_grezzi_precedenti,coordinatore_id,coordinatore,partecipanti,partecipanti_nuovi,url".split(","))
    for e in sorted(NP, key=lambda e: e["id"]):
        x = p(e); q = {r["source"] for r in part if r["target"] == e["id"]}; c = coord[e["id"]]
        w.writerow([e["id"], x["project_id"], x["acronym"], e["name"], x["call_id"], anno(e), x["status"], x["start_date"], x["end_date"], x["type_of_action"], x["eu_contribution"], x["overall_budget"], "si" if x["start_date"] <= data_prima else "no", c, N[c]["name"], len(q), len(q & ne_ids), x["url"]])
with open(QUI / "partecipanti.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow("id,nome,nuovo_nel_database,primo_progetto_edf,tipo,paese,citta,pic,pmi,sito,quota_ue_totale_eur,quota_ue_progetti_nuovi_eur,progetti_totali,progetti_nuovi,coordinatore_di,id_progetti,qid,blocco_crunchbase,azionisti_o_investitori,fonte_azionisti,nota_sul_gruppo,scheda_collegata,nome_scheda_collegata,indizio_collegamento,collegamento_debole,profilo_crunchbase_nei_file,certezza_profilo,investitori_nel_file,progetti_da_cui_e_uscito,lista_da_cercare".split(","))
    for i in sorted(ne_ids | GIA):
        e = N[i]; s = e["sources"].get("edf") or {}; b, c = COLLEGATE.get(i, ("", ""))
        w.writerow([i, e["name"], "si" if i in ne_ids else "no", "si" if i in ne_ids or i in primi else "no", e["type"], s.get("country"), s.get("city"), s.get("pic"), {True: "si", False: "no"}.get(s.get("sme"), ""), s.get("web_link"), round(quota[i], 2), round(qnuovi[i], 2), len(prog[i]), len(prog[i] & np_ids), coo[i], " ".join(sorted(prog[i])), e["wikidata_id"], "si" if B(e, "crunchbase") else "no", nomi(i), ", ".join(sorted({fonte(r) for r in ent[i]})), NOTE_GRUPPO.get(i) or NOTE_ALTRE.get(i, ""), b, N[b]["name"] if b else "", c, "si" if i in DEBOLI else "", PROFILI.get(i, ("", ""))[0], PROFILI.get(i, ("", ""))[1], "; ".join(inv_file.get(i, [])), " ".join(sorted(uscite[i] & prog[i])), "si" if i in lista_ids else ""])
print("CSV: progetti", len(NP), "righe; partecipanti", len(ne_ids | GIA), "righe")
