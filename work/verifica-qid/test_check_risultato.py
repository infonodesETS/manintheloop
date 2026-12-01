#!/usr/bin/env python3
"""Prove del controllo (senza rete): casi giusti passano, errori piantati falliscono (test del test).
Uso, dalla radice: python3 -I work/verifica-qid/test_check_risultato.py"""
import copy, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_risultato as C

ENT = {"IN-0599": {"id": "IN-0599", "name": "Damen Naval", "wikidata_id": "Q950580"},
       "IN-0865": {"id": "IN-0865", "name": "Mbda Italia", "wikidata_id": "Q131887361"}}
PAGES = {"u1": "Foo. De Onderneming Damen Naval B.V., geregistreerd bij de Kamer van Koophandel (KvK)\n onder nummer 89106253, is gevestigd.",
         "u2": "Damen Naval is the dedicated naval shipbuilding division of the Damen Shipyards Group."}
LABELS = {"Q950580": "Damen Group", "Q131887361": "MBDA Italia SpA"}
lab = lambda q: LABELS[q]
txt = lambda u: PAGES[u]

BASE = {"entity_id": "IN-0599", "entity_name": "Damen Naval", "qid": "Q950580", "wikidata_label": "Damen Group",
        "verdict": "remove_qid", "verdict_reason": "x", "identifiers": [{"type": "KvK", "value": "89106253", "source_url": "u1"}],
        "evidence": [{"claim": "c", "url": "u1", "phrase": "geregistreerd bij de Kamer van Koophandel (KvK) onder nummer 89106253", "source_kind": "secondary"},
                     {"claim": "c2", "url": "u2", "phrase": "dedicated naval shipbuilding division", "source_kind": "primary"}],
        "notes": ""}

def run(mut=None, ents=ENT):
    r = copy.deepcopy(BASE)
    if mut: mut(r)
    return C.check(r, ents, lab, txt)

def drop(k):
    return lambda r: r.pop(k)

CASI = [
 ("giusto: remove_qid con prove verificate", None, "PASS"),
 ("campo mancante (notes)", drop("notes"), "FAIL"),
 ("verdict non ammesso", lambda r: r.update(verdict="forse"), "FAIL"),
 ("QID diverso da quello della scheda", lambda r: r.update(qid="Q131887361", wikidata_label="MBDA Italia SpA"), "FAIL"),
 ("etichetta Wikidata inventata", lambda r: r.update(wikidata_label="Damen Naval B.V."), "FAIL"),
 ("frase non presente nella pagina", lambda r: r["evidence"][0].update(phrase="questa frase non esiste"), "FAIL"),
 ("source_kind non ammesso", lambda r: r["evidence"][1].update(source_kind="wikipedia"), "FAIL"),
 ("remove_qid ma l'etichetta e il nome della scheda", lambda r: r.update(wikidata_label="Damen Naval"), "FAIL"),
 ("remove_qid senza identificativi ne prove", lambda r: r.update(identifiers=[], evidence=[]), "FAIL"),
 ("remove_qid con identificativi ma senza frasi verificate", lambda r: r.update(evidence=[]), "NEEDS_HUMAN"),
 ("unclear va a una persona", lambda r: r.update(verdict="unclear"), "NEEDS_HUMAN"),
 ("nome scheda sbagliato", lambda r: r.update(entity_name="Altra"), "FAIL"),
 ("scheda inesistente", lambda r: r.update(entity_id="IN-9999"), "FAIL"),
 ("keep_qid con nome diverso dall'etichetta: persona", lambda r: r.update(verdict="keep_qid"), "NEEDS_HUMAN"),
 ("frase troppo corta e non identificativo", lambda r: r["evidence"][1].update(phrase="Damen Naval"), "FAIL"),
 ("frase corta ma e l'identificativo dichiarato", lambda r: (r["evidence"][0].update(phrase="89106253"),
        r["identifiers"][0].update(value="KvK 89106253")), "PASS"),
 ("remove_qid con sole prove secondarie", lambda r: r["evidence"][1].update(source_kind="secondary"), "NEEDS_HUMAN"),
 ("frase corta che non e un identificativo (5+ caratteri)", lambda r: r["evidence"][0].update(phrase="Foo. "), "FAIL"),
]
bad = 0
for nome, mut, atteso in CASI:
    esito, motivi = run(mut)
    ok = esito == atteso
    bad += not ok
    print("%s  %-55s atteso %-11s ottenuto %s" % ("ok " if ok else "ERR", nome, atteso, esito))
# keep_qid giusto (MBDA Italia: etichetta = nome, prova verificata)
r = copy.deepcopy(BASE); r.update(entity_id="IN-0865", entity_name="Mbda Italia", qid="Q131887361",
    wikidata_label="MBDA Italia SpA", verdict="keep_qid", identifiers=[])
esito, _ = C.check(r, ENT, lab, txt)
ok = esito == "PASS"; bad += not ok
print("%s  %-55s atteso %-11s ottenuto %s" % ("ok " if ok else "ERR", "giusto: keep_qid con etichetta uguale e prova", "PASS", esito))
# la rete che cade non e un PASS
def boom(u): raise RuntimeError("403")
esito, _ = C.check(copy.deepcopy(BASE), ENT, lab, boom)
ok = esito == "FAIL"; bad += not ok
print("%s  %-55s atteso %-11s ottenuto %s" % ("ok " if ok else "ERR", "pagina non riaperta (403)", "FAIL", esito))

# --- etichette in piu lingue (label_fn da {lingua: etichetta}, come get_wikidata_labels) --------
def prova(nome, atteso, r, labels, deve_contenere=None):
    """atteso e l'esito; deve_contenere, se c'e, e un testo che deve stare in uno dei motivi."""
    global bad
    esito, motivi = C.check(r, ENT, lambda q: labels, txt)
    ok = esito == atteso and (deve_contenere is None or any(deve_contenere in m for m in motivi))
    bad += not ok
    print("%s  %-55s atteso %-11s ottenuto %s" % ("ok " if ok else "ERR", nome, atteso, esito))
    if not ok:
        for m in motivi: print("      - " + m)

def keep_mbda(label):
    r = copy.deepcopy(BASE); r.update(entity_id="IN-0865", entity_name="Mbda Italia", qid="Q131887361",
        wikidata_label=label, verdict="keep_qid", identifiers=[])
    return r

def base(**kw):
    r = copy.deepcopy(BASE); r.update(**kw); return r

SOLO_MUL = {"ar": "إم بي دي إيه إيطاليا", "mul": "MBDA Italia SpA"}
MUL_EN = {"ar": "دامن", "en": "Damen Group", "mul": "Damen Shipyards Group"}

# O1: ordine dell'etichetta scelta (en, mul, poi alfabetico per codice)
for nome, labels, atteso in [
        ("pick_label: solo mul (e araba) -> mul", SOLO_MUL, ("mul", "MBDA Italia SpA")),
        ("pick_label: mul ed en -> en", MUL_EN, ("en", "Damen Group")),
        ("pick_label: senza en ne mul -> alfabetico", {"fr": "Damen F", "ar": "دامن", "de": "Damen D"}, ("ar", "دامن")),
        ("pick_label: nessuna etichetta", {}, ("", ""))]:
    got = C.pick_label(labels); ok = got == atteso; bad += not ok
    print("%s  %-55s atteso %-11s ottenuto %s" % ("ok " if ok else "ERR", nome, atteso[0] or "-", got[0] or "-"))

# O1: l'etichetta dichiarata va bene se coincide con una qualunque delle etichette vere
prova("solo mul: dichiarata la mul (keep_qid)", "PASS", keep_mbda("MBDA Italia SpA"), SOLO_MUL)
prova("solo mul: dichiarata l'araba (keep_qid, nome diverso)", "NEEDS_HUMAN", keep_mbda("إم بي دي إيه إيطاليا"), SOLO_MUL)
prova("mul ed en: dichiarata la en (remove_qid)", "PASS", base(), MUL_EN)
prova("mul ed en: dichiarata la mul (remove_qid)", "PASS", base(wikidata_label="Damen Shipyards Group"), MUL_EN)
prova("nessuna etichetta e dichiarata vuota", "PASS", base(wikidata_label=""), {})
# O4: prova negativa, l'etichetta dichiarata non e nessuna di quelle vere
prova("NEG: nessuna coincidenza (mul ed en), motivo con la en", "FAIL",
      base(wikidata_label="Damen Naval B.V."), MUL_EN, "vera 'Damen Group' (en;")
prova("NEG: nessuna coincidenza (solo mul), motivo con la mul", "FAIL",
      keep_mbda("MBDA Italia Srl"), SOLO_MUL, "vera 'MBDA Italia SpA' (mul;")
prova("NEG: etichetta dichiarata ma l'elemento non ne ha", "FAIL", base(), {}, "nessuna lingua")

# O2: remove_qid con etichetta vera uguale al nome della scheda -> persona, non FAIL
prova("remove_qid, etichetta = nome scheda: persona", "NEEDS_HUMAN",
      base(wikidata_label="Damen Naval"), {"en": "Damen Naval"}, "verificare a mano")
prova("remove_qid, etichetta mul = nome scheda: persona", "NEEDS_HUMAN",
      base(wikidata_label="Damen Naval BV"), {"mul": "Damen Naval BV", "ar": "دامن"}, "verificare a mano")
# gli altri FAIL di remove_qid restano FAIL anche col nome uguale
prova("remove_qid, nome uguale e senza identificativi ne prove", "FAIL",
      base(wikidata_label="Damen Naval", identifiers=[], evidence=[]), {"en": "Damen Naval"})
r = base(wikidata_label="Damen Naval"); r["evidence"][0].update(phrase="questa frase non esiste nella pagina")
prova("remove_qid, nome uguale e frase non trovata", "FAIL", r, {"en": "Damen Naval"})
# keep_qid invariato: nome uguale passa, nome diverso va a una persona
prova("keep_qid, etichetta = nome scheda (invariato)", "PASS",
      base(verdict="keep_qid", wikidata_label="Damen Naval"), {"en": "Damen Naval"})
prova("keep_qid, etichetta diversa dal nome (invariato)", "NEEDS_HUMAN", base(verdict="keep_qid"), MUL_EN)

# forme giuridiche puntate (B.V., S.p.A. e varianti): norm_name le toglie come BV, SpA, GmbH
for nome, a_, b_, atteso in [
        ("forma: B.V. = senza forma", "Damen Naval B.V.", "Damen Naval", True),
        ("forma: BV = B.V.", "Damen Naval BV", "Damen Naval B.V.", True),
        ("forma: S.p.A. = SpA", "MBDA Italia S.p.A.", "MBDA Italia SpA", True),
        ("forma: S.P.A. e S.p.A (senza punto finale)", "Leonardo S.P.A.", "Leonardo S.p.A", True),
        ("forma: S.A. e S.A.S. = senza forma", "Thales S.A.", "Thales S.A.S.", True),
        ("forma: N.V. = NV", "Airbus N.V.", "Airbus NV", True),
        ("NEG forma: nome diverso con B.V.", "Damen Naval B.V.", "Damen Shipyards B.V.", False),
        ("NEG forma: nome diverso con S.p.A.", "MBDA Italia S.p.A.", "MBDA France S.p.A.", False),
        ("NEG forma: sigla puntata nel mezzo resta", "A.B.C. Defence", "Defence", False)]:
    got = C.norm_name(a_) == C.norm_name(b_); ok = got == atteso; bad += not ok
    print("%s  %-55s atteso %-11s ottenuto %s" % ("ok " if ok else "ERR", nome, atteso, got))
prova("remove_qid, etichetta 'Damen Naval B.V.' = nome scheda: persona", "NEEDS_HUMAN",
      base(wikidata_label="Damen Naval B.V."), {"en": "Damen Naval B.V."}, "verificare a mano")
prova("keep_qid, etichetta 'MBDA Italia S.p.A.' = nome scheda: PASS", "PASS",
      keep_mbda("MBDA Italia S.p.A."), {"en": "MBDA Italia S.p.A."})
print("\nERRORI NEI TEST: %d" % bad)
sys.exit(1 if bad else 0)
