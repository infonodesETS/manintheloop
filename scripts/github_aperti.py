#!/usr/bin/env python3
"""
github_aperti.py - PR e issue aperte del repo su GitHub, in sola lettura.

Legge l'API pubblica di GitHub senza login (il repo e pubblico; limite di GitHub: 60 richieste
l'ora per indirizzo). Nella richiesta va solo il nome del repo, ricavato da `git remote get-url
origin`. Se la rete non risponde lo dice ed esce con 0: all'avvio non deve bloccare nulla.
Serve perche `gh` non e installato (piano, par. 0.3). Lo chiama l'hook di avvio.

Uso (dalla radice del repo):
    python3 -I scripts/github_aperti.py [--repo proprietario/nome]
"""
import argparse, json, re, subprocess, sys, urllib.request

API = "https://api.github.com/repos/{repo}/issues?state=open&per_page=100"


def repo_da_git():
    r = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True)
    m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$", r.stdout.strip())
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=None)
    repo = ap.parse_args().repo or repo_da_git()
    if not repo:
        print("GitHub: remoto origin non riconosciuto, PR e issue non lette.")
        return
    req = urllib.request.Request(
        API.format(repo=repo),
        headers={"Accept": "application/vnd.github+json", "User-Agent": "status-script"},
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            voci = json.load(r)
    except Exception as e:  # rete assente, limite superato, risposta non JSON
        print(f"GitHub non raggiungibile ({type(e).__name__}): PR e issue non lette.")
        return

    # L'endpoint delle issue restituisce anche le PR: una richiesta sola invece di due.
    prs = [v for v in voci if "pull_request" in v]
    issues = [v for v in voci if "pull_request" not in v]
    print(f"GitHub ({repo}): {len(prs)} PR aperte, {len(issues)} issue aperte")
    for v in prs:
        print(f"  PR    #{v['number']}  {v['user']['login']:<10} {v['created_at'][:10]}  {v['title']}")
    for v in issues:
        print(f"  issue #{v['number']}  {v['user']['login']:<10} {v['created_at'][:10]}  {v['title']}")
    if len(voci) == 100:
        print("  (elenco troncato a 100 voci)")


if __name__ == "__main__":
    sys.exit(main())
