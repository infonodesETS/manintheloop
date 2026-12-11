#!/usr/bin/env python3
"""
proponi_ruoli.py - Release 2 (B6-B11), proposta della tabella dei ruoli con il vocabolario rivisto (NON scrive nel
database).

Vocabolario a 19 codici approvato da Nelson il 2026-11-29 (reference/S7-RUOLI-E-PERSONE.md, regole 10-16;
reference/SCHEMA.md). Le regole di classificazione vengono dalla proposta di Brontolo 2
(work/agenti-2026-11-29/brontolo2/diciture.py, fuori dal repo), con le decisioni di Nelson applicate:
  - `senior_advisor` diventa `advisor`; nuovi `vice_chair`, `cfo`, `coo`, `general_counsel`, `vice_president`,
    `executive_officer`;
  - `executive_officer` per ogni riga di dirigenti.csv (l'import scrive `implied_by`), come `director` per i consiglieri;
  - ruoli in altre societa e ruoli passati (Former, Retired, Emeritus): `other`;
  - `co_ceo` resta a parte; il co-presidente del consiglio va in `chair`;
  - ruoli futuri e con decorrenza da verificare: `other` finche non sono in carica (chi esce all'assemblea resta in
    carica e tiene il codice, con la marcatura `decorrenza`);
  - titoli qualificati da una divisione o controllata nella riga del dirigente: nessun codice apicale, solo
    `executive_officer` (+ `vice_president` se c'e);
  - dicitura vuota: nessun codice oltre agli impliciti; l'import scrive role_text «(no wording in source)».

Legge consiglieri.csv, dirigenti.csv e comitati.csv della release (TUTTE le persone, non solo quelle nel database),
con lo stesso testo esatto che legge l'import, e scrive work/b5-release2/proposta-ruoli.csv: una riga per dicitura
distinta, colonne della tabella della Release 1 piu `marcatura` (vuota, oppure qualificato / ex / futuro /
decorrenza / vuota / other, piu valori separati da «, »). `revisione_nelson` resta vuota: la firma e di Nelson.
Stampa i conteggi e il confronto con le 78 diciture firmate della Release 1 (work/b5-release1/proposta-ruoli.csv).
Se la tabella esiste lo script si rifiuta di riscriverla senza `--riscrivi` (per non perdere le firme).

Uso:  python3 -I work/b5-release2/proponi_ruoli.py [--release 2026-11-21] [--out FILE] [--riscrivi]
"""
import argparse, collections, csv, pathlib, re, sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
LAV = RAIZ / "work/b5-release2"
TAB_R1 = RAIZ / "work/b5-release1/proposta-ruoli.csv"

# ordine del vocabolario (anche ordine dei codici nella tabella)
VOCAB = ["director", "chair", "executive_chair", "vice_chair", "lead_independent_director", "committee_member",
         "ceo", "co_ceo", "president", "cfo", "coo", "cto", "general_counsel", "secretary", "vice_president",
         "executive_officer", "founder", "advisor", "other"]
MARCATURE = ["vuota", "futuro", "decorrenza", "ex", "qualificato", "other"]   # ordine di stampa nella colonna

# titoli nell'ordine in cui si cercano; ogni match si toglie dal testo prima del successivo (codice «_...» = dirigente
# senza codice proprio, cioe executive_officer)
TITOLI = [
    ("_chief_of_staff", r"chief of staff[^;]*"),             # «Chief of Staff to the Chairman and CEO»: non e ceo ne chair
    ("advisor", r"\b(?:senior\s+|strategic\s+|special\s+|technology\s+|venture\s+)?advis[oe]r\s+to\s+the\s+[^;,]*"),
    ("lead_independent_director", r"(?:independent\s+)?lead\s+(?:independent\s+)?director|presiding\s+director"),
    ("vice_chair", r"(?:executive\s+)?vice[\s-]?chair(?:man|woman|person)?"),
    ("executive_chair", r"(?<!non-)(?<!non )executive\s+(?:co-?)?chair(?:man|woman|person)?"),
    ("co_ceo", r"co-?\s?ceo|co-?\s?chief\s+executive\s+officer"),
    ("ceo", r"chief\s+executive(?:\s+officer)?\b|\bceo\b|amministratore\s+delegato"),
    ("cfo", r"chief\s+financial\s+officer|\bcfo\b"),
    ("coo", r"co-?chief\s+operating\s+officer|chief\s+operating\s+officer|\bcoo\b"),
    ("cto", r"chief\s+technology\s+officer|\bcto\b"),
    ("general_counsel", r"general\s+counsel|chief\s+legal(?:\s+and\s+policy)?\s+officer|chief\s+administrative\s*&\s*legal\s+officer|\bclo\b"),
    ("chair", r"(?:non-?\s?executive\s+|independent\s+)?(?:co-?)?chair(?:man|woman|person)?(?:-elect)?\b|presidente\s+del\s+consiglio"),
    ("vice_president", r"(?:(?:senior|executive|corporate|group|global)\s+)*vice[\s-]president|\bs?e?vp\b"),
    ("president", r"\b(?:co-)?president(?:e)?\b"),
    ("founder", r"\b(?:co-?)?founder\b|fondatore"),
    ("secretary", r"\bsecretary\b|segretario"),
    ("advisor", r"\b(?:senior\s+|strategic\s+|special\s+|technology\s+|venture\s+)?advis[oe]r\b"),
    ("_managing", r"managing\s+director"),
    ("director", r"\bdirector\b|member\s+of\s+the\s+board(?:\s+of\s+directors)?(?:\s+of\s+the\s+company)?|consiglio\s+di\s+amministrazione|\bconsigliere\b"),
    ("executive_officer", r"\bchief\s+[a-z ,&]*?officer\b|\bchief\s+engineer\b|\btreasurer\b|\b(?:comp)?troller\b|executive\s+officer|general\s+manager|general\s+auditor|\bhead\s+of\b"),
]
COMITATO = re.compile(r"committee|comitato|subcommittee|financial expert|\bac\b|^(?:audit|compensation|nominating|"
                      r"nominating/governance|governance|sustainability|government security|finance|risk|"
                      r"executive|technology|cybersecurity|nominating and governance)(?:\s*\(chair\))?$")
EX = re.compile(r"^(?:former|retired|ex-)\b|\(ret\.?\)|\bemeritus\b|^former\s|\bformer\b")
ESTERNO = re.compile(r"\bprofessor\b|\bdean\b|\bpartner\b|\buniversity\b|\binstitute\b|\bstrategist\b")
FUTURO = re.compile(r"\bfuture\b|\belect\b|-elect\b|\bincoming\b")
USCENTE = re.compile(r"retiring|resigning|not standing|non ricandidat|stepping down|will not stand|leaving")
DECORRENZA = re.compile(r"\beffective\b|\bto succeed\b")
# parole che non qualificano un titolo
NEUTRE = re.compile(r"\b(?:and|of|the|board|directors?|class|[ivx]+|[abc]|one|two|three|nominee|nominated|candidato|"
                    r"term|to|ending|ends?|for|at|first|annual|meeting|non|ricandidato|all'assemblea|assemblea|\d{4}|"
                    r"since|dal|maggio|january|february|march|april|may|june|july|august|september|october|november|"
                    r"december|independent|non-executive|employee|executive|special|series|preferred|stock|elected|by|"
                    r"holders|common|company|e|del|della|dell|di|in|interim|acting|corporate|re-election|election|"
                    r"standing|not|conclusion|retiring|resigning|retirement|from|main|principal|elect|with|effect|until|"
                    r"effective|immediately|prior|date|meeting|member|nominee|candidate|re|stand|reelection|"
                    r"\(ceo\)|ceo|group|global|chief|officer|senior)\b|[\s;,.\-–—()&/'’:]")
SUFFISSI = {"inc", "corporation", "corp", "company", "co", "plc", "ltd", "holdings", "group", "the", "nv", "sa", "ag",
            "spa", "llc", "lp", "incorporated", "limited", "technologies", "international"}
TOP = {"ceo", "co_ceo", "president", "cfo", "coo", "cto", "chair", "executive_chair", "vice_chair", "general_counsel"}
# qualificazione che indica la stessa azienda della scheda (rivista a mano da Brontolo 2)
STESSA = {"GOOGL": {"alphabet", "google"}, "GOOG": {"alphabet", "google"}}


def parole(s):
    return set(re.findall(r"[a-z0-9]+", s.lower()))


def segmenti(testo):
    """divide sui «;» fuori dalle parentesi"""
    out, cur, prof = [], "", 0
    for ch in testo:
        prof += (ch == "(") - (ch == ")")
        if ch == ";" and prof <= 0:
            out.append(cur); cur = ""
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out if x.strip()]


def classifica_segmento(seg, ruolo, ticker, azienda):
    """-> (codici, marcature, motivo) di un segmento della dicitura"""
    s = " ".join(seg.lower().split())
    marc = set()
    decorrenza = bool(DECORRENZA.search(s))
    if decorrenza:
        marc.add("decorrenza")
    if (COMITATO.search(s) or re.search(r"\b[Cc]hair\w*\s+[A-Z]{2,5}$", seg.strip())) and not re.search(r"chief|vice president", s):
        return ["committee_member"], marc, "menzione di comitato nella dicitura"
    if EX.search(s) or re.search(r"\(retired\)", s):
        marc.add("ex")
        return ["other"], marc, "ruolo passato (former/retired/emeritus): non e un ruolo attuale"
    if FUTURO.search(s):
        marc.add("futuro")
        return ["other"], marc, "ruolo futuro (future/elect): non ancora in carica"
    if decorrenza and not USCENTE.search(s):    # decisione 5 di Nelson (2026-11-29)
        return ["other"], marc, "decorrenza da verificare (effective/to succeed): other finche non e in carica"
    if ESTERNO.search(s):
        return ["other"], marc, "occupazione presso un altro ente"
    testo = re.sub(r"\([^)]*\)", lambda m: " " * len(m.group(0)), s)   # parentesi: date, note, (CEO), (PEO)
    lavoro, spans = testo, []
    for c, rx in TITOLI:
        for m in re.finditer(rx, lavoro):
            spans.append((m.start(), m.end(), "executive_officer" if c.startswith("_") else c))
        lavoro = re.sub(rx, lambda m: " " * len(m.group(0)), lavoro)
    spans.sort()
    az = parole(azienda) | {ticker.lower()} | STESSA.get(ticker, set())

    def significativo(t):
        return parole(re.sub(NEUTRE, " ", t)) - SUFFISSI - az

    qual, legame = [], []
    for i, (a, b, c) in enumerate(spans):
        fine = spans[i + 1][0] if i + 1 < len(spans) else len(testo)
        coda = testo[b:fine]
        sig = significativo(coda)
        qual.append(" ".join(sorted(sig)) if sig else "")
        # titoli legati da «and» oppure solo da una virgola («Senior Vice President, Chief Financial Officer and
        # Treasurer, MSA Safety Incorporated»: la qualificazione risale anche oltre la virgola; correzione del 2026-11-29)
        legame.append(bool(re.fullmatch(r"\s*,?\s*(?:and|&|e)\s*(?:the\s+)?(?:board\s+)?|\s*,\s*", coda)))
    # una qualificazione vale anche per i titoli legati da «and» o da una virgola prima di lui: per i consiglieri sempre
    # (biografie «CEO and Founder, Altra Societa»), per i dirigenti solo se il titolo qualificato e apicale
    togli = TOP if ruolo == "dirigente" else TOP | {"founder", "vice_president", "executive_officer", "advisor", "secretary"}
    for i in range(len(spans) - 1, -1, -1):
        if qual[i] and (spans[i][2] in TOP or ruolo != "dirigente"):
            j = i - 1
            while j >= 0 and legame[j] and not qual[j]:
                qual[j] = qual[i]
                j -= 1
    cods, tolti, quali = [], [], []
    for (a, b, c), q in zip(spans, qual):
        if q and c in togli:
            tolti.append(c)
            quali.append(q)
            continue
        if c not in cods:
            cods.append(c)
    motivo = ""
    if tolti:
        marc.add("qualificato")
        cods.append("executive_officer" if ruolo == "dirigente" else "other")
        motivo = (f"titolo qualificato da «{'; '.join(dict.fromkeys(quali))[:60]}» "
                  f"({'divisione o controllata' if ruolo == 'dirigente' else 'altro ente o divisione'}): "
                  f"{'+'.join(dict.fromkeys(tolti))} non e della scheda")
    if not cods:
        sig = parole(re.sub(NEUTRE, " ", re.sub(r"\b[\w-]+-designated\b", " ", testo))) - SUFFISSI
        if not sig:
            return [], marc, ""      # solo classe, candidatura, uscita: dettaglio del director, nessun codice
        if ruolo == "dirigente":
            return ["executive_officer"], marc, f"titolo da dirigente non nel vocabolario («{s[:50]}»)"
        cods = ["other"]
        motivo = f"nessun titolo riconosciuto («{s[:50]}»)"
    return cods, marc, motivo


def proponi(ruolo, testo, ticker, azienda):
    """-> (codici in ordine di VOCAB, director_implicito, marcature, nota)"""
    if ruolo in ("membro di comitato", "presidente di comitato"):
        nota = "il presidente e un dettaglio del comitato (chair: true), non un codice a parte" if ruolo == "presidente di comitato" else ""
        return ["committee_member"], False, set(), nota
    if not testo.strip():
        cods, marc, note = [], {"vuota"}, ["dicitura vuota: l'import scrive role_text «(no wording in source)»"]
    else:
        cods, marc, note = [], set(), []
        for seg in segmenti(testo):
            c, m, nota = classifica_segmento(seg, ruolo, ticker, azienda)
            cods += [x for x in c if x not in cods]
            marc |= m
            if nota and nota not in note:
                note.append(nota)
    implicito = ruolo == "consigliere" and "director" not in cods
    if implicito:
        cods.append("director")
    if ruolo == "dirigente" and "executive_officer" not in cods:
        cods.append("executive_officer")
    if "other" in cods:
        marc.add("other")
    return sorted(set(cods), key=VOCAB.index), implicito, marc, "; ".join(note)


def leggi(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def righe_ruolo(raw):
    """(ruolo_nel_file, dettaglio, ticker) per ogni riga, con lo stesso testo esatto che usa l'import"""
    for r in leggi(raw / "dirigenti.csv"):
        yield "dirigente", r["cariche"], r["ticker"]
    for r in leggi(raw / "consiglieri.csv"):
        yield "consigliere", r["cariche"], r["ticker"]
    for r in leggi(raw / "comitati.csv"):
        yield ("presidente di comitato" if r["presidente"] == "True" else "membro di comitato"), r["comitato"], r["ticker"]


def confronta_release1(esiti):
    """Le 78 diciture firmate della Release 1 con le regole nuove. Non conta come differenza executive_officer
    (implicito per ogni dirigente, decisione 2) e il nome nuovo di senior_advisor (advisor)."""
    print("\nConfronto con le diciture firmate della Release 1 (work/b5-release1/proposta-ruoli.csv):")
    righe, diverse, assenti = leggi(TAB_R1), [], []
    for r in righe:
        k = (r["ruolo_nel_file"], r["dettaglio"])
        if k not in esiti:
            assenti.append(k)
            continue
        vecchi = {"advisor" if c == "senior_advisor" else c for c in r["codici_proposti"].split(" + ")}
        nuovi = set(esiti[k][0])
        if vecchi != nuovi - {"executive_officer"}:
            diverse.append((k, r["codici_proposti"], " + ".join(esiti[k][0])))
        elif "senior_advisor" in r["codici_proposti"]:
            print(f"  rinomina: ({k[0]}) {k[1]}: {r['codici_proposti']} -> {' + '.join(esiti[k][0])}")
        if (r["director_implicito"] == "si") != esiti[k][1]:
            diverse.append((k, f"director_implicito {r['director_implicito'] or 'no'}", f"director_implicito {'si' if esiti[k][1] else 'no'}"))
    print(f"  {len(righe)} diciture, {len(assenti)} non trovate nella release, {len(diverse)} con codici diversi "
          f"(executive_officer implicito e senior_advisor -> advisor esclusi)")
    for k, v, n in diverse:
        print(f"  diversa: ({k[0]}) {k[1]}: {v} -> {n}")
    for k in assenti:
        print(f"  assente: ({k[0]}) {k[1]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--release", default="2026-11-21")
    ap.add_argument("--out", default=str(LAV / "proposta-ruoli.csv"))
    ap.add_argument("--riscrivi", action="store_true", help="riscrive anche se la tabella esiste (perde le firme)")
    a = ap.parse_args()
    dest = pathlib.Path(a.out)
    if dest.exists() and not a.riscrivi:
        sys.exit(f"{dest} esiste: per non perdere le firme serve --riscrivi")
    raw = RAIZ / "rawdata/sec-edgar" / a.release
    nome_az = {r["ticker"]: r["azienda"] for r in leggi(raw / "aziende.csv")}
    per_dicitura = collections.OrderedDict()   # (ruolo, dettaglio) -> Counter degli esiti, che dipendono dall'azienda
    for ruolo, dett, ticker in righe_ruolo(raw):
        cods, impl, marc, nota = proponi(ruolo, dett, ticker, nome_az.get(ticker, ""))
        per_dicitura.setdefault((ruolo, dett), collections.Counter())[(tuple(cods), impl, tuple(sorted(marc)), nota)] += 1
    esiti, righe_out = {}, []
    for (ruolo, dett), var in per_dicitura.items():
        (cods, impl, marc, nota), _ = var.most_common(1)[0]
        marc = set(marc)
        if len(var) > 1:   # esito diverso secondo l'azienda: vale il piu frequente, la riga va guardata
            altri = sorted({" + ".join(c) for c, *_ in var} - {" + ".join(cods)})
            nota = (nota + "; " if nota else "") + f"esito diverso secondo l'azienda: altrove {' | '.join(altri)}"
            for _, _, m, _ in var:
                marc |= set(m)
        n = sum(var.values())
        esiti[(ruolo, dett)] = (list(cods), impl, marc, n)
        righe_out.append([ruolo, dett, n, " + ".join(cods), "si" if impl else "", nota,
                          ", ".join(x for x in MARCATURE if x in marc), ""])
    ordine = {"consigliere": 0, "dirigente": 1, "membro di comitato": 2, "presidente di comitato": 3}
    righe_out.sort(key=lambda x: (ordine[x[0]], -x[2], x[1]))
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ruolo_nel_file", "dettaglio", "n_righe", "codici_proposti", "director_implicito", "nota",
                    "marcatura", "revisione_nelson"])
        w.writerows(righe_out)
    # ---- conteggi
    n_righe = sum(x[2] for x in righe_out)
    marcate = [x for x in righe_out if x[6]]
    print(f"release {a.release}: {n_righe} righe di ruolo, {len(righe_out)} diciture distinte -> {dest}")
    for ru in ordine:
        print(f"  {ru:24s} diciture {sum(1 for x in righe_out if x[0] == ru):5d}  righe {sum(x[2] for x in righe_out if x[0] == ru):5d}")
    print(f"diciture marcate (da firmare riga per riga): {len(marcate)} ({sum(x[2] for x in marcate)} righe)")
    cm = collections.Counter(m for x in marcate for m in x[6].split(", "))
    print("  per marcatura (una dicitura puo averne piu di una): " + ", ".join(f"{m} {cm[m]}" for m in MARCATURE))
    cr, cp = collections.Counter(), collections.Counter()
    for (ruolo, dett), (cods, *_ , n) in esiti.items():
        for c in cods:
            cr[c] += n
            cp[c] += 1
    print("righe e diciture per codice: " + ", ".join(f"{c} {cr[c]}/{cp[c]}" for c in VOCAB))
    print("colonna revisione_nelson vuota: la firma e di Nelson (per regola; riga per riga sulle diciture marcate)")
    confronta_release1(esiti)
    return 0


if __name__ == "__main__":
    sys.exit(main())
