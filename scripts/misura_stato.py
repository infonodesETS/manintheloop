#!/usr/bin/env python3
"""
misura_stato.py - misura lo stato del repo e lo confronta con i valori attesi di STATUS.md.

Lancia in sola lettura i controlli elencati in STATUS.md («Come si misura lo stato»), ne estrae
i valori e li confronta con il blocco ```valori-attesi``` della sezione «Ripartenza» di
STATUS.md. Stampa una tabella: chiave, atteso, misurato, esito (coincide / NON coincide / solo
misurato). Non scrive nulla. Usa la rete solo per il sito vivo (md5 di database.json), con
--senza-rete la salta.

Formato del blocco (una riga per chiave; le chiavi sconosciute si segnalano):
    ```valori-attesi
    main_uguale_origin: si
    validate: PASSED
    entita: 2734
    relazioni: 3994
    ...
    branch_locali: main, v.2026-c, ...
    ```

Uso (dalla radice del repo):
    python3 -I scripts/misura_stato.py [--status STATUS.md] [--senza-rete]
Exit code: 0 tutto coincide; 1 almeno un valore non coincide o un controllo non e partito.
"""
import argparse, hashlib, re, subprocess, sys, urllib.request

SITO_DB = "https://mitl.infonodes.org/data/database.json"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def cerca(pattern, testo, gruppo=1):
    m = re.search(pattern, testo)
    return m.group(gruppo) if m else None


def attesi(path):
    testo = open(path, encoding="utf-8").read()
    m = re.search(r"```valori-attesi\n(.*?)```", testo, re.S)
    if not m:
        return {}
    out = {}
    for riga in m.group(1).splitlines():
        if ":" in riga and not riga.strip().startswith("#"):
            k, v = riga.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def misura(rete):
    py = [sys.executable, "-I"]
    v = {}

    run(["git", "fetch", "--quiet", "--prune"])
    _, main = run(["git", "rev-parse", "main"])
    _, orig = run(["git", "rev-parse", "origin/main"])
    v["main_uguale_origin"] = "si" if main.strip() == orig.strip() else "no"
    _, ult = run(["git", "log", "--merges", "--first-parent", "-1", "--format=%s", "origin/main"])
    v["ultima_pr_fusa"] = cerca(r"#(\d+)", ult) or "?"
    _, br = run(["git", "branch", "--format=%(refname:short)"])
    v["branch_locali"] = ", ".join(sorted(br.split()))

    rc, out = run([*py, "scripts/validate.py"])
    v["validate"] = "PASSED" if "VALIDATION PASSED" in out else "FALLITO"
    v["entita"] = cerca(r"Total entities:\s+(\d+)", out)
    v["relazioni"] = cerca(r"Relationships:\s+(\d+)", out)

    rc, out = run([*py, "scripts/check_b3_branch.py"])
    v["qid_condivisi"] = cerca(r"condivisi tra entita attive: (\d+)", out)

    rc, out = run([*py, "scripts/checks/check_site_refs.py"])
    v["site_refs"] = cerca(r"controllati: (\d+)", out)
    v["site_refs_mancanti"] = "0" if rc == 0 and "nessun file mancante" in out else "vedi output"

    rc, out = run([*py, "scripts/checks/check_site_clean.py"])
    v["site_clean_file"] = cerca(r"File in docs/: (\d+)", out)

    rc, out = run([*py, "scripts/checks/check_index.py"])
    av = cerca(r"SUPERATO con (\d+) avvisi", out)
    v["indice_avvisi"] = av if av else ("0" if rc == 0 else "FALLITO")

    rc, out = run([*py, "scripts/checks/check_secrets_paths.py"])
    v["segreti_percorsi"] = "ok" if rc == 0 else "FALLITO"

    rc, out = run([*py, "scripts/sync_site_data.py", "--check"])
    v["sync_site_data"] = "ok" if rc == 0 else "FALLITO"

    rc, out = run([*py, "scripts/check_docs.py"])
    esito = cerca(r"ESITO: (.*)", out) or "?"
    v["check_docs"] = "in pari" if rc == 0 else "arretrato"
    mancanti = sorted(set(re.findall(r"^\s+#(\d+)\s", out, re.M)), key=int)
    v["check_docs_pr_mancanti"] = ", ".join(mancanti) or "nessuna"

    if rete:
        try:
            req = urllib.request.Request(SITO_DB, headers={"User-Agent": "status-script"})
            with urllib.request.urlopen(req, timeout=20) as r:
                vivo = hashlib.md5(r.read()).hexdigest()
            res = subprocess.run(["git", "show", "origin/main:docs/data/database.json"],
                                 capture_output=True)
            v["sito_vivo_uguale_main"] = "si" if vivo == hashlib.md5(res.stdout).hexdigest() else "no"
        except Exception as e:
            v["sito_vivo_uguale_main"] = f"non misurato ({type(e).__name__})"
    else:
        v["sito_vivo_uguale_main"] = "non misurato (--senza-rete)"
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", default="STATUS.md")
    ap.add_argument("--senza-rete", action="store_true")
    a = ap.parse_args()

    att = attesi(a.status)
    if not att:
        print(f"Avviso: nessun blocco ```valori-attesi``` in {a.status}: stampo solo le misure.\n")
    mis = misura(not a.senza_rete)

    ok = True
    note = []
    print(f"{'chiave':<24} {'atteso':<28} {'misurato':<28} esito")
    for k in list(mis) + [k for k in att if k not in mis]:
        e, m = att.get(k), mis.get(k)
        if k not in mis:
            esito = "chiave sconosciuta"
            ok = False
        elif k == "branch_locali":
            sm = {x.strip() for x in (m or "").split(",") if x.strip()}
            m = f"{len(sm)} branch"
            if e is None:
                esito = "solo misurato"
                note.append("branch locali: " + ", ".join(sorted(sm)))
            else:
                se = {x.strip() for x in e.split(",") if x.strip()}
                e = f"{len(se)} branch"
                esito = "coincide" if se == sm else "NON coincide"
                if sm - se:
                    note.append("branch locali in piu: " + ", ".join(sorted(sm - se)))
                if se - sm:
                    note.append("branch locali attesi che mancano: " + ", ".join(sorted(se - sm)))
                ok = ok and se == sm
        elif e is None:
            esito = "solo misurato"
        elif str(m).startswith("non misurato"):
            esito = "non misurato"  # rete assente o saltata: si dice, non fa fallire
        else:
            esito = "coincide" if str(e) == str(m) else "NON coincide"
            ok = ok and esito == "coincide"
        print(f"{k:<24} {str(e or '-'):<28} {str(m or '-'):<28} {esito}")
    for n in note:
        print("\n" + n)
    if mis.get("check_docs") == "arretrato":
        print("\nNota: le PR di check_docs_pr_mancanti vanno registrate (piano, log, CHANGELOG.md).")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
