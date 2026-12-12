#!/usr/bin/env python3
"""
Prova automatica, senza rete, di scripts/github_aperti.py (opzione --contenuti, 2026-12-12).

Sostituisce la funzione che scarica dall'API di GitHub con un GitHub finto (un dizionario
URL -> risposta) e controlla:
  1. elenco semplice: senza --contenuti fa una sola richiesta e non scrive file;
  2. --contenuti: per una PR legge commenti, revisioni, commenti alle righe e commit; per una
     issue senza commenti non fa richieste; salva il JSON nel file indicato con --uscita;
     stampa solo gli eventi dopo --dopo (commento, revisione, commit, issue aperta dopo),
     non quelli prima; dice «nessuna novità» quando non ce ne sono;
  3. errori: una richiesta che fallisce con 403 segna la voce «non letti» con il limite
     orario e lo script va avanti; l'elenco irraggiungibile dà exit 0 e un avviso;
     --dopo non valido dà exit 2 senza chiamare la rete;
  4. --leggi (2026-12-12): senza rete stampa per intero il file salvato (un testo di 5000
     caratteri e un commento di 3000 escono interi, nessun «…»), tutti i commenti e i commit
     con il messaggio completo; --voce N stampa solo quella voce; un numero di commenti diverso
     da quello contato da GitHub dà exit 1; file mancante dà exit 2.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_github_aperti.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import contextlib, importlib.util, io, json, os, sys, tempfile, unittest, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(ROOT, "scripts", "github_aperti.py")

spec = importlib.util.spec_from_file_location("github_aperti", SCRIPT)
ga = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ga)

R = "https://api.github.com/repos/finto/repo"


def utente(login):
    return {"login": login}


def github_finto():
    pr = {"number": 7, "title": "PR finta", "user": utente("andrea"), "created_at": "2026-12-01T10:00:00Z",
          "body": "testo della PR", "comments": 2, "pull_request": {}}
    issue_vecchia = {"number": 3, "title": "Issue senza commenti", "user": utente("nelson"),
                     "created_at": "2026-11-01T10:00:00Z", "body": "vecchia", "comments": 0}
    issue_nuova = {"number": 9, "title": "Issue nuova", "user": utente("davide"),
                   "created_at": "2026-12-12T09:00:00Z", "body": "aperta oggi", "comments": 0}
    return {
        f"{R}/issues?state=open&per_page=100": [pr, issue_vecchia, issue_nuova],
        f"{R}/issues/7/comments": [
            {"user": utente("nelson"), "created_at": "2026-12-05T10:00:00Z", "body": "commento VECCHIO"},
            {"user": utente("andrea"), "created_at": "2026-12-11T10:00:00Z", "body": "commento NUOVO"},
        ],
        f"{R}/pulls/7/reviews": [
            {"user": utente("nelson"), "submitted_at": "2026-12-11T11:00:00Z", "state": "APPROVED", "body": "ok"},
        ],
        f"{R}/pulls/7/comments": [],
        f"{R}/pulls/7/commits": [
            {"sha": "abc1234def", "author": utente("andrea"),
             "commit": {"message": "commit NUOVO\n\ncorpo", "committer": {"date": "2026-12-11T09:00:00Z"}}},
            {"sha": "0001112223", "author": utente("andrea"),
             "commit": {"message": "commit VECCHIO", "committer": {"date": "2026-12-02T09:00:00Z"}}},
        ],
    }


class GitHubFinto:
    def __init__(self, risposte, fallisce=()):
        self.risposte, self.fallisce, self.chiamate = risposte, set(fallisce), []

    def __call__(self, url, timeout=8):
        self.chiamate.append(url)
        if url in self.fallisce:
            raise urllib.error.HTTPError(url, 403, "rate limit", {}, io.BytesIO(b""))
        if url not in self.risposte:
            raise AssertionError(f"URL non previsto: {url}")
        return json.loads(json.dumps(self.risposte[url]))


def lancia(argv, finto):
    vecchio = ga.scarica
    ga.scarica = finto
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            codice = ga.main(argv)
    finally:
        ga.scarica = vecchio
    return codice, out.getvalue()


class Prova(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.uscita = os.path.join(self.tmp.name, "sotto", "aperti.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_elenco_semplice(self):
        finto = GitHubFinto(github_finto())
        codice, out = lancia(["--repo", "finto/repo"], finto)
        self.assertEqual(codice, 0)
        self.assertEqual(len(finto.chiamate), 1)
        self.assertIn("1 PR aperte, 2 issue aperte", out)
        self.assertNotIn("Contenuti", out)

    def test_contenuti_e_novita(self):
        finto = GitHubFinto(github_finto())
        codice, out = lancia(["--repo", "finto/repo", "--contenuti", "--dopo", "2026-12-10T00:00:00Z",
                              "--uscita", self.uscita], finto)
        self.assertEqual(codice, 0, out)
        # elenco + 4 per la PR; nessuna richiesta per le issue senza commenti
        self.assertEqual(len(finto.chiamate), 5)
        for atteso in ("commento NUOVO", "revisione approved", "commit abc1234: commit NUOVO",
                       "issue #9 Issue nuova", "aperta: aperta oggi", "richieste 5, non riuscite 0"):
            self.assertIn(atteso, out)
        novita = out.split("Contenuti di PR e issue", 1)[1]
        for assente in ("commento VECCHIO", "commit VECCHIO", "Issue senza commenti", "non letti"):
            self.assertNotIn(assente, novita)
        with open(self.uscita, encoding="utf-8") as f:
            dati = json.load(f)
        pr = [v for v in dati["voci"] if v["number"] == 7][0]
        self.assertEqual(len(pr["commenti"]), 2)
        self.assertEqual(len(pr["commit"]), 2)
        self.assertEqual(pr["revisioni"][0]["state"], "APPROVED")
        self.assertTrue(dati["dopo"].startswith("2026-12-10"))

    def test_nessuna_novita(self):
        finto = GitHubFinto(github_finto())
        codice, out = lancia(["--repo", "finto/repo", "--contenuti", "--dopo", "2026-12-31",
                              "--uscita", self.uscita], finto)
        self.assertEqual(codice, 0)
        self.assertIn("nessuna novità in nessuna PR o issue aperta", out)

    def test_richiesta_fallita(self):
        finto = GitHubFinto(github_finto(), fallisce=[f"{R}/pulls/7/reviews"])
        codice, out = lancia(["--repo", "finto/repo", "--contenuti", "--dopo", "2026-12-31",
                              "--uscita", self.uscita], finto)
        self.assertEqual(codice, 0)
        self.assertIn("non letti: revisioni: HTTP 403, probabile limite di 60 richieste l'ora", out)
        self.assertIn("non riuscite 1", out)
        self.assertIn("PR #7 PR finta", out)

    def test_elenco_irraggiungibile(self):
        finto = GitHubFinto({}, fallisce=[f"{R}/issues?state=open&per_page=100"])
        codice, out = lancia(["--repo", "finto/repo", "--contenuti", "--uscita", self.uscita], finto)
        self.assertEqual(codice, 0)
        self.assertIn("GitHub non raggiungibile (HTTP 403", out)
        self.assertFalse(os.path.exists(self.uscita))

    def _salva(self, risposte):
        finto = GitHubFinto(risposte)
        codice, _ = lancia(["--repo", "finto/repo", "--contenuti", "--dopo", "2026-12-31",
                            "--uscita", self.uscita], finto)
        self.assertEqual(codice, 0)

    def test_leggi_tutto_senza_tagli(self):
        risposte = github_finto()
        lungo = "INIZIO " + "x" * 5000 + " FINE-CORPO"
        risposte[f"{R}/issues?state=open&per_page=100"][0]["body"] = lungo
        risposte[f"{R}/issues/7/comments"][1]["body"] = "C" * 3000 + " FINE-COMMENTO"
        self._salva(risposte)
        finto = GitHubFinto({})
        codice, out = lancia(["--leggi", self.uscita], finto)
        self.assertEqual(codice, 0, out)
        self.assertEqual(finto.chiamate, [])  # nessuna rete
        for atteso in (lungo, "C" * 3000 + " FINE-COMMENTO", "commento VECCHIO", "commit VECCHIO",
                       "commit NUOVO\n\ncorpo", "revisione approved", "issue #3 Issue senza commenti",
                       "issue #9 Issue nuova", "(coincidono)"):
            self.assertIn(atteso, out)
        self.assertNotIn("…", out)

    def test_leggi_una_voce(self):
        self._salva(github_finto())
        codice, out = lancia(["--leggi", self.uscita, "--voce", "9"], GitHubFinto({}))
        self.assertEqual(codice, 0, out)
        self.assertIn("aperta oggi", out)
        self.assertNotIn("PR finta", out)
        codice, out = lancia(["--leggi", self.uscita, "--voce", "99"], GitHubFinto({}))
        self.assertEqual(codice, 2)

    def test_leggi_segnala_mancanze(self):
        risposte = github_finto()
        risposte[f"{R}/issues?state=open&per_page=100"][0]["comments"] = 3  # GitHub ne conta 3, arrivano 2
        self._salva(risposte)
        codice, out = lancia(["--leggi", self.uscita], GitHubFinto({}))
        self.assertEqual(codice, 1)
        self.assertIn("COMMENTI MANCANTI: GitHub ne conta 3, nel file ce ne sono 2", out)

    def test_leggi_senza_file(self):
        codice, out = lancia(["--leggi", os.path.join(self.tmp.name, "manca.json")], GitHubFinto({}))
        self.assertEqual(codice, 2)
        self.assertIn("Nessun file dei contenuti", out)

    def test_dopo_non_valido(self):
        finto = GitHubFinto(github_finto())
        codice, out = lancia(["--repo", "finto/repo", "--contenuti", "--dopo", "ieri"], finto)
        self.assertEqual(codice, 2)
        self.assertEqual(finto.chiamate, [])


if __name__ == "__main__":
    risultato = unittest.main(exit=False, verbosity=1).result
    sys.exit(0 if risultato.wasSuccessful() else 1)
