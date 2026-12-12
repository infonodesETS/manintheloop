#!/usr/bin/env python3
"""
github_aperti.py - PR e issue aperte del repo su GitHub, in sola lettura.

Legge l'API pubblica di GitHub senza login (il repo e pubblico; limite di GitHub: 60 richieste
l'ora per indirizzo). Nella richiesta va solo il nome del repo, ricavato da `git remote get-url
origin`. Se la rete non risponde lo dice ed esce con 0: all'avvio non deve bloccare nulla.
Serve perche `gh` non e installato (piano, par. 0.3). Lo chiama l'hook di avvio.

Senza opzioni stampa solo l'elenco (titoli). Con --contenuti (regola di Nelson del 2026-12-12:
all'avvio si legge il contenuto di ogni PR e issue aperta, non solo l'elenco) scarica anche:
  - per ogni PR: commenti, revisioni, commenti alle righe, commit;
  - per ogni issue: i commenti (solo se ne ha).
Il testo della PR o della issue e gia nell'elenco. Salva tutto in un file JSON fuori dal
repo tracciato, in <git-common-dir>/github-aperti/aperti-AAAA-MM-GG.json (dentro .git, quindi
mai committato), e stampa per ogni voce gli eventi successivi alla data di riferimento:
autore, data, tipo e l'inizio del testo. Il file completo va letto per le voci con novita.

Data di riferimento (--dopo): per default l'ultimo commit che ha cambiato STATUS.md su
origin/main o su un branch origin/docs/chiusura-sessione-*, cioe l'ultima chiusura di sessione
(anche se non ancora fusa). Formato accettato: AAAA-MM-GG o una data ISO 8601 completa.

Richieste: 1 per l'elenco, 4 per ogni PR, 1 per ogni issue con commenti (con 3 PR e 9 issue,
circa 20). Se una richiesta fallisce (rete, limite superato) la voce e segnata «non letta» e
si continua con le altre.

Con --leggi [FILE] (regola di Nelson del 2026-12-12, dopo un avvio in cui il file era stato
letto con un comando scritto a mano che tagliava i testi) non usa la rete: stampa per intero il
file JSON salvato da --contenuti (per default il piu recente in .git/github-aperti/), voce per
voce: testo della PR o issue, commenti, revisioni, commenti alle righe, commit con il messaggio
completo, in ordine di data. Nessun testo e tagliato. In fondo a ogni voce e alla fine stampa
quanti caratteri di testo ha stampato su quanti ne ha il file: devono coincidere. Con --voce N
stampa solo la voce N (per leggere a pezzi se l'output e troppo lungo, invece di tagliare).

Uso (dalla radice del repo):
    python3 -I scripts/github_aperti.py [--repo proprietario/nome]
    python3 -I scripts/github_aperti.py --contenuti [--dopo 2026-12-11] [--uscita FILE]
    python3 -I scripts/github_aperti.py --leggi [FILE] [--voce N]
"""
import argparse, json, os, re, subprocess, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

BASE = "https://api.github.com/repos/{repo}"
ELENCO = BASE + "/issues?state=open&per_page=100"
ESTRATTO = 300  # caratteri del testo stampati per ogni evento


def repo_da_git():
    r = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True)
    m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", r.stdout.strip())
    return m.group(1) if m else None


def scarica(url, timeout=8):
    """Una pagina (lista o oggetto). Le liste con 100 voci continuano alla pagina dopo."""
    risultato, pagina = [], 1
    while True:
        sep = "&" if "?" in url else "?"
        req = urllib.request.Request(
            f"{url}{sep}per_page=100&page={pagina}",
            headers={"Accept": "application/vnd.github+json", "User-Agent": "status-script"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            dati = json.load(r)
        if not isinstance(dati, list):
            return dati
        risultato += dati
        if len(dati) < 100:
            return risultato
        pagina += 1


def leggi_data(testo):
    """AAAA-MM-GG o ISO 8601 completa -> datetime con fuso (UTC se manca)."""
    t = testo.strip().replace("Z", "+00:00")
    d = datetime.fromisoformat(t)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def data_ultima_chiusura():
    """Data dell'ultimo commit su STATUS.md in origin/main e nei branch di chiusura remoti."""
    refs = ["refs/remotes/origin/main"]
    r = subprocess.run(
        ["git", "for-each-ref", "--format=%(refname)", "refs/remotes/origin/docs/chiusura-sessione-*"],
        capture_output=True, text=True,
    )
    refs += [x for x in r.stdout.split() if x]
    date = []
    for ref in refs:
        r = subprocess.run(["git", "log", "-1", "--format=%cI", ref, "--", "STATUS.md"],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            date.append(leggi_data(r.stdout.strip()))
    return max(date) if date else None


def eventi(voce):
    """Eventi di una voce scaricata: (data, autore, tipo, testo), in ordine di data."""
    out = []
    for c in voce.get("commenti") or []:
        out.append((c.get("created_at"), (c.get("user") or {}).get("login"), "commento", c.get("body")))
    for r in voce.get("revisioni") or []:
        if r.get("submitted_at"):
            out.append((r["submitted_at"], (r.get("user") or {}).get("login"),
                        f"revisione {r.get('state', '').lower()}", r.get("body")))
    for c in voce.get("commenti_righe") or []:
        out.append((c.get("created_at"), (c.get("user") or {}).get("login"),
                    f"commento alla riga ({c.get('path')})", c.get("body")))
    for c in voce.get("commit") or []:
        info = c.get("commit") or {}
        autore = (c.get("author") or {}).get("login") or (info.get("author") or {}).get("name")
        data = (info.get("committer") or {}).get("date") or (info.get("author") or {}).get("date")
        out.append((data, autore, f"commit {c.get('sha', '')[:7]}", (info.get("message") or "").splitlines()[0:1]))
    norm = []
    for data, autore, tipo, testo in out:
        if isinstance(testo, list):
            testo = testo[0] if testo else ""
        if data:
            norm.append((leggi_data(data), autore or "?", tipo, testo or ""))
    return sorted(norm, key=lambda e: e[0])


def nuovi(voce, dopo):
    """Eventi successivi a `dopo`; anche la voce stessa, se e stata aperta dopo."""
    ev = [e for e in eventi(voce) if dopo is None or e[0] > dopo]
    creata = voce.get("created_at")
    if creata and (dopo is None or leggi_data(creata) > dopo):
        ev.insert(0, (leggi_data(creata), (voce.get("user") or {}).get("login") or "?", "aperta",
                      voce.get("body") or ""))
    return ev


def estratto(testo, n=ESTRATTO):
    t = " ".join((testo or "").split())
    return t if len(t) <= n else t[: n - 1] + "…"


def scarica_contenuti(repo, voci):
    """Aggiunge a ogni voce commenti, revisioni, commenti alle righe e commit (PR)."""
    base = BASE.format(repo=repo)
    compiti = []
    for v in voci:
        n = v["number"]
        if "pull_request" in v:
            compiti += [(v, "commenti", f"{base}/issues/{n}/comments"),
                        (v, "revisioni", f"{base}/pulls/{n}/reviews"),
                        (v, "commenti_righe", f"{base}/pulls/{n}/comments"),
                        (v, "commit", f"{base}/pulls/{n}/commits")]
        elif v.get("comments"):
            compiti.append((v, "commenti", f"{base}/issues/{n}/comments"))
        else:
            v["commenti"] = []

    def esegui(compito):
        v, chiave, url = compito
        try:
            return v, chiave, scarica(url), None
        except Exception as e:  # rete, limite superato, risposta non JSON
            return v, chiave, None, motivo(e)

    errori = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        for v, chiave, dati, errore in pool.map(esegui, compiti):
            if errore:
                errori += 1
                v.setdefault("non_letti", []).append(f"{chiave}: {errore}")
            else:
                v[chiave] = dati
    return len(compiti), errori


def motivo(e):
    """Nome dell'errore, con il codice HTTP; 403 e 429 sono quasi sempre il limite orario."""
    codice = getattr(e, "code", None)
    if codice in (403, 429):
        return f"HTTP {codice}, probabile limite di 60 richieste l'ora"
    return f"HTTP {codice}" if codice else type(e).__name__


def percorso_uscita():
    r = subprocess.run(["git", "rev-parse", "--git-common-dir"], capture_output=True, text=True)
    git_dir = r.stdout.strip() or ".git"
    oggi = datetime.now().strftime("%Y-%m-%d")
    return os.path.join(os.path.abspath(git_dir), "github-aperti", f"aperti-{oggi}.json")


def file_piu_recente():
    cartella = os.path.dirname(percorso_uscita())
    try:
        nomi = sorted(n for n in os.listdir(cartella) if n.startswith("aperti-") and n.endswith(".json"))
    except FileNotFoundError:
        return None
    return os.path.join(cartella, nomi[-1]) if nomi else None


def testi_voce(voce):
    """Tutti i testi di una voce, interi: (data, autore, tipo, testo), in ordine di data."""
    out = [(voce.get("created_at"), (voce.get("user") or {}).get("login"), "testo", voce.get("body"))]
    for c in voce.get("commenti") or []:
        out.append((c.get("created_at"), (c.get("user") or {}).get("login"), "commento", c.get("body")))
    for r in voce.get("revisioni") or []:
        out.append((r.get("submitted_at"), (r.get("user") or {}).get("login"),
                    f"revisione {(r.get('state') or '').lower()}", r.get("body")))
    for c in voce.get("commenti_righe") or []:
        dove = f"{c.get('path')}, riga {c.get('line') or c.get('original_line')}"
        out.append((c.get("created_at"), (c.get("user") or {}).get("login"),
                    f"commento alla riga ({dove})", c.get("body")))
    for c in voce.get("commit") or []:
        info = c.get("commit") or {}
        autore = (c.get("author") or {}).get("login") or (info.get("author") or {}).get("name")
        data = (info.get("committer") or {}).get("date") or (info.get("author") or {}).get("date")
        out.append((data, autore, f"commit {c.get('sha', '')[:7]}", info.get("message")))
    return sorted(((d or "", a or "?", t, x or "") for d, a, t, x in out), key=lambda e: e[0])


def leggi(percorso, voce_n=None):
    """Stampa per intero il file salvato da --contenuti. Exit 0 se i conteggi tornano, 1 se no."""
    percorso = percorso or file_piu_recente()
    if not percorso or not os.path.exists(percorso):
        print("Nessun file dei contenuti: lanciare prima github_aperti.py --contenuti.")
        return 2
    with open(percorso, encoding="utf-8") as f:
        dati = json.load(f)
    voci = dati.get("voci") or []
    if voce_n is not None:
        voci = [v for v in voci if v.get("number") == voce_n]
        if not voci:
            print(f"La voce #{voce_n} non è nel file {percorso}.")
            return 2
    print(f"File: {percorso}")
    print(f"Scaricato: {dati.get('scaricato')}; novità contate dopo: {dati.get('dopo')}")
    tot_file = tot_stampati = mancanze = 0
    for v in voci:
        tipo = "PR" if "pull_request" in v else "issue"
        print()
        print("=" * 78)
        print(f"{tipo} #{v.get('number')} {v.get('title')} ({(v.get('user') or {}).get('login')}, "
              f"aperta {(v.get('created_at') or '')[:10]}, aggiornata {(v.get('updated_at') or '')[:10]})")
        print(v.get("html_url") or "")
        if v.get("non_letti"):
            print(f"!! NON LETTI (richieste fallite, rilanciare --contenuti): {', '.join(v['non_letti'])}")
            mancanze += 1
        attesi, presenti = v.get("comments"), len(v.get("commenti") or [])
        if isinstance(attesi, int) and attesi != presenti:
            print(f"!! COMMENTI MANCANTI: GitHub ne conta {attesi}, nel file ce ne sono {presenti}")
            mancanze += 1
        testi = testi_voce(v)
        nel_file = sum(len(t[3]) for t in testi)
        stampati = 0
        for data, autore, cosa, testo in testi:
            print()
            print(f"--- {data}  {autore}  {cosa}")
            print(testo)
            stampati += len(testo)
        print()
        print(f"[#{v.get('number')}: {len(testi)} testi, stampati {stampati} caratteri su {nel_file}]")
        tot_file += nel_file
        tot_stampati += stampati
    print()
    esito = "coincidono" if tot_stampati == tot_file else "NON COINCIDONO"
    print(f"Totale: {len(voci)} voci, stampati {tot_stampati} caratteri di testo su {tot_file} nel file "
          f"({esito}).")
    if mancanze:
        print(f"!! {mancanze} voci con contenuti mancanti nel file: rilanciare --contenuti.")
    return 0 if tot_stampati == tot_file and not mancanze else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="PR e issue aperte su GitHub, in sola lettura.")
    ap.add_argument("--repo", default=None)
    ap.add_argument("--leggi", nargs="?", const="", default=None, metavar="FILE",
                    help="stampa per intero, senza rete, il file salvato da --contenuti "
                         "(default: il più recente)")
    ap.add_argument("--voce", type=int, default=None, help="con --leggi: solo la PR o issue N")
    ap.add_argument("--contenuti", action="store_true",
                    help="scarica anche commenti, revisioni e commit e stampa le novità")
    ap.add_argument("--dopo", default=None,
                    help="data di riferimento delle novità (default: ultima chiusura di sessione)")
    ap.add_argument("--uscita", default=None, help="file JSON dei contenuti (default: dentro .git)")
    args = ap.parse_args(argv)
    if args.voce is not None and args.leggi is None:
        print("--voce si usa solo con --leggi.")
        return 2
    if args.leggi is not None:
        return leggi(args.leggi or None, args.voce)
    try:
        dopo_esplicito = leggi_data(args.dopo) if args.dopo else None
    except ValueError:
        print(f"--dopo non valido: {args.dopo!r} (serve AAAA-MM-GG o una data ISO 8601).")
        return 2
    repo = args.repo or repo_da_git()
    if not repo:
        print("GitHub: remoto origin non riconosciuto, PR e issue non lette.")
        return 0
    try:
        voci = scarica(ELENCO.format(repo=repo))
    except Exception as e:  # rete assente, limite superato, risposta non JSON
        print(f"GitHub non raggiungibile ({motivo(e)}): PR e issue non lette.")
        return 0

    # L'endpoint delle issue restituisce anche le PR: una richiesta sola invece di due.
    prs = [v for v in voci if "pull_request" in v]
    issues = [v for v in voci if "pull_request" not in v]
    print(f"GitHub ({repo}): {len(prs)} PR aperte, {len(issues)} issue aperte")
    for v in prs:
        print(f"  PR    #{v['number']}  {v['user']['login']:<10} {v['created_at'][:10]}  {v['title']}")
    for v in issues:
        print(f"  issue #{v['number']}  {v['user']['login']:<10} {v['created_at'][:10]}  {v['title']}")
    if not args.contenuti:
        return 0

    dopo = dopo_esplicito or data_ultima_chiusura()
    richieste, errori = scarica_contenuti(repo, prs + issues)
    uscita = args.uscita or percorso_uscita()
    os.makedirs(os.path.dirname(os.path.abspath(uscita)), exist_ok=True)
    with open(uscita, "w", encoding="utf-8") as f:
        json.dump({"repo": repo, "scaricato": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "dopo": dopo.isoformat() if dopo else None, "voci": prs + issues},
                  f, ensure_ascii=False, indent=1)

    rif = dopo.astimezone().strftime("%Y-%m-%d %H:%M") if dopo else "sempre"
    print()
    print(f"Contenuti di PR e issue (richieste {richieste + 1}, non riuscite {errori}); novità dopo {rif}:")
    con_novita = 0
    for v in prs + issues:
        tipo = "PR" if "pull_request" in v else "issue"
        ev = nuovi(v, dopo)
        mancanti = v.get("non_letti")
        if not ev and not mancanti:
            continue
        con_novita += 1
        print(f"  {tipo} #{v['number']} {v['title']}")
        for data, autore, cosa, testo in ev:
            print(f"    {data.astimezone().strftime('%Y-%m-%d %H:%M')}  {autore}  {cosa}: {estratto(testo)}")
        if mancanti:
            print(f"    !! non letti: {', '.join(mancanti)}")
    if not con_novita:
        print("  nessuna novità in nessuna PR o issue aperta.")
    print(f"Contenuto completo (testo, commenti, revisioni, commit): {uscita}")
    print("Per leggerlo per intero, senza tagli: python3 -I scripts/github_aperti.py --leggi")
    return 0


if __name__ == "__main__":
    sys.exit(main())
