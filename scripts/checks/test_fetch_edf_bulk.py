#!/usr/bin/env python3
"""
Prova automatica, senza rete, delle correzioni del 2026-12-10 a scripts/fetch_edf_bulk.py.

Nessuna richiesta esce dal computer: urlopen dello script è sostituito da una
funzione che fa fallire la prova se viene chiamata (salvo nelle prove dei nuovi
tentativi, dove è sostituito da risposte finte), http_get/http_post da un portale
finto e time.sleep da una funzione vuota. Scrive solo in una cartella temporanea:
rawdata/edf_calls.json è solo letto (prova della tabella dei gemelli), docs/data/
non è toccato.

Cosa controlla
  (1) un ccm2Id già pieno non è sostituito da uno vuoto (fase 1, modalità completa);
  (2) un ccm2Id vuoto si legge da data/topicDetails/<id>.json (URL in minuscolo);
  (3) EDF 2021: i progetti del topic gemello «-2» finiscono sotto il topic pubblico,
      con ccm2Id_projects; se il documento del progetto nomina un altro topic, errore;
      la tabella vera (scripts/data/edf_twin_topics_2021.json) è ben formata, ha
      ENGRT I (45297810) e ogni topic pubblico esiste in rawdata/edf_calls.json;
  (4) errore di rete/HTTP diverso da lista vuota: fetch_projects dà None, la call
      tiene i progetti di prima con _projects_error e la data vecchia; nuovi
      tentativi su 429/5xx e su errori di rete, non su 404;
  (5) --update ricontrolla le call senza progetti anche con status vuoto e le call
      con errore;
  (6) --output scrive un file a parte, non tocca il file letto, rifiuta un file
      che esiste già; il risultato è letto da merge_edf_calls.py come prima.
Note della revisione di Pisolo 2 (2026-12-10), una prova ciascuna:
  N1 nel rapporto i «ccm2Id not found» stanno in calls_without_ccm2id, non fra
     gli errori delle richieste (calls_with_errors);
  N2 http.client.IncompleteRead è un errore della richiesta (nuovo tentativo,
     poi FetchError), non ferma la corsa;
  N3 description e budget_overview pieni non si svuotano (fase 1 e ricerca);
  N4 --update ricontrolla una call con status numerico (es. 31094502);
  N7 senza --output rawdata/edf_calls.json non riceve _fetch_report.

Uso: python3 -B -I scripts/checks/test_fetch_edf_bulk.py   (exit 0 se tutto passa, 1 altrimenti)
"""

import contextlib
import hashlib
import http.client
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock
from urllib.error import HTTPError, URLError

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

import fetch_edf_bulk as F  # noqa: E402
import merge_edf_calls  # noqa: E402

PROJ_LIST = F.PROJECTS_API + "?topicId="
DOC = F.DOC_API + "/44181033"
# URL scritto per intero: è quello letto sul portale il 2026-12-10 (registri di Dotto 2)
TOPIC = "https://ec.europa.eu/info/funding-tenders/opportunities/data/topicDetails/"


def no_network(*a, **k):
    raise AssertionError("network call attempted in a test without network")


def _doc(bid, topic_abbr, contrib="1000.00"):
    """Project document as the DOC_API gives it (only the fields the script reads)."""
    part = [{"legalName": f"ORG {bid}", "pic": "999" + bid[-3:], "role": "coordinator",
             "eucontribution": contrib, "postalAddress": {"countryCode": {"description": "France", "abbreviation": "FR"}}}]
    return {"metadata": {"status": ["Ended"], "startDate": ["2022-12-01"], "endDate": ["2026-05-31"],
                         "euContributionAmount": [contrib], "overallBudget": [contrib],
                         "objective": ["obj"], "typeOfAction": ["EDF-RA"],
                         "topicAbbreviation": [topic_abbr], "participants": [json.dumps(part)]}}


def _proj(bid, acr):
    return {"programId": "44181033", "businessIdentifier": bid, "acronym": acr, "title": f"Title {acr}"}


class FakePortal:
    """url → answer; an Exception instance is raised. Records the URLs asked."""

    def __init__(self, answers):
        self.answers = answers
        self.asked = []

    def get(self, url, *a, **k):
        self.asked.append(url)
        if url not in self.answers:
            raise AssertionError(f"unexpected GET {url}")
        ans = self.answers[url]
        if isinstance(ans, Exception):
            raise ans
        return json.loads(json.dumps(ans))

    def post(self, url, params, *a, **k):
        self.asked.append(("POST", params.get("text")))
        key = ("POST", params.get("text"))
        ans = self.answers.get(key, {"results": []})
        if isinstance(ans, Exception):
            raise ans
        return ans


def _err(url, status=None):
    return F.FetchError(url, f"HTTP {status}" if status else "network: down", status)


TWINS = {"EDF-2021-AIR-R-NGRT": [{"twin_ccm2Id": "45297810", "twin_identifier": "EDF-2021-AIR-R-NGRT-2"}]}

OLD_PROJECT = {"title": "Old", "acronym": "OLD", "project_id": "101000001", "url": "u", "status": "Ended",
               "start_date": "", "end_date": "", "overall_budget": "", "eu_contribution": "5",
               "objective": "", "type_of_action": "", "participants": []}


class Base(unittest.TestCase):
    def setUp(self):
        self.patches = [mock.patch.object(F, "urlopen", no_network),
                        mock.patch.object(F.time, "sleep", lambda s: None)]
        for p in self.patches:
            p.start()
        self.quiet = contextlib.redirect_stdout(io.StringIO())
        self.quiet_err = contextlib.redirect_stderr(io.StringIO())
        self.quiet.__enter__()
        self.quiet_err.__enter__()

    def tearDown(self):
        self.quiet_err.__exit__(None, None, None)
        self.quiet.__exit__(None, None, None)
        for p in reversed(self.patches):
            p.stop()

    def portal(self, answers):
        fake = FakePortal(answers)
        for name, fn in (("http_get", fake.get), ("http_post", fake.post)):
            p = mock.patch.object(F, name, fn)
            p.start()
            self.patches.append(p)
        return fake


class TestRetries(Base):
    """(4) nuovi tentativi in _request_json."""

    def _fake_urlopen(self, outcomes):
        calls = []

        class Resp:
            def __init__(self, body):
                self.body = body

            def read(self):
                return self.body

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def fake(req, timeout=None):
            calls.append(req.full_url)
            o = outcomes.pop(0)
            if isinstance(o, Exception):
                raise o
            return Resp(json.dumps(o).encode())
        p = mock.patch.object(F, "urlopen", fake)
        p.start()
        self.patches.append(p)
        return calls

    def test_retry_on_503_then_ok(self):
        calls = self._fake_urlopen([HTTPError("u", 503, "x", None, None),
                                    HTTPError("u", 502, "x", None, None), [1, 2]])
        self.assertEqual(F.http_get("https://example.invalid/a"), [1, 2])
        self.assertEqual(len(calls), 3)

    def test_retry_after_on_429(self):
        waits = []
        p = mock.patch.object(F.time, "sleep", waits.append)
        p.start()
        self.patches.append(p)
        hdr = {"Retry-After": "7"}
        self._fake_urlopen([HTTPError("u", 429, "x", hdr, None), {"ok": 1}])
        self.assertEqual(F.http_get("https://example.invalid/b"), {"ok": 1})
        self.assertEqual(waits, [7])

    def test_incomplete_read_is_retried(self):   # N2
        calls = self._fake_urlopen([http.client.IncompleteRead(b"[1"), [3]])
        self.assertEqual(F.http_get("https://example.invalid/e"), [3])
        self.assertEqual(len(calls), 2)

    def test_incomplete_read_becomes_fetch_error(self):   # N2
        self._fake_urlopen([http.client.IncompleteRead(b"x")] * 3)
        with self.assertRaises(F.FetchError):
            F.http_get("https://example.invalid/f")

    def test_404_no_retry(self):
        calls = self._fake_urlopen([HTTPError("u", 404, "x", None, None)])
        with self.assertRaises(F.FetchError) as cm:
            F.http_get("https://example.invalid/c")
        self.assertEqual(cm.exception.status, 404)
        self.assertEqual(len(calls), 1)

    def test_network_error_after_retries(self):
        calls = self._fake_urlopen([URLError("down")] * 3)
        with self.assertRaises(F.FetchError):
            F.http_post("https://example.invalid/d", {"a": 1})
        self.assertEqual(len(calls), 3)


class TestErrorIsNotEmpty(Base):
    """(4) errore ≠ lista vuota."""

    def test_fetch_projects(self):
        self.portal({PROJ_LIST + "1": _err("x", 500), PROJ_LIST + "2": [], PROJ_LIST + "3": {"error": "x"}})
        self.assertIsNone(F.fetch_projects("1"))
        self.assertEqual(F.fetch_projects("2"), [])
        self.assertIsNone(F.fetch_projects("3"))

    def _call(self):
        return {"identifier": "EDF-2023-DA-X", "ccm2Id": "111", "status": "",
                "projects": [dict(OLD_PROJECT)], "_projects_fetched_at": "2026-06-17T00:00:00"}

    def test_list_error_keeps_projects(self):
        self.portal({PROJ_LIST + "111": _err("x", 503)})
        rec = F.fetch_call_detail(self._call(), {})
        self.assertEqual(rec["projects"], [OLD_PROJECT])
        self.assertEqual(rec["_projects_fetched_at"], "2026-06-17T00:00:00")
        self.assertIn("111", rec["_projects_error"])

    def test_document_error_keeps_projects(self):
        self.portal({PROJ_LIST + "111": [_proj("101000002", "NEW")], DOC + "101000002?apiKey=SEDIA_NONH2020_PROD": _err("x")})
        rec = F.fetch_call_detail(self._call(), {})
        self.assertEqual(rec["projects"], [OLD_PROJECT])
        self.assertIn("101000002", rec["_projects_error"])

    def test_success_clears_error_and_keeps_format(self):
        call = self._call()
        call["_projects_error"] = "old failure"
        self.portal({PROJ_LIST + "111": [_proj("101000002", "NEW")],
                     DOC + "101000002?apiKey=SEDIA_NONH2020_PROD": _doc("101000002", "EDF-2023-DA-X")})
        rec = F.fetch_call_detail(call, {})
        self.assertNotIn("_projects_error", rec)
        self.assertNotEqual(rec["_projects_fetched_at"], "2026-06-17T00:00:00")
        self.assertEqual(set(rec["projects"][0]), set(OLD_PROJECT))   # same project keys as before
        self.assertEqual(rec["projects"][0]["participants"][0]["eu_contribution"], "1000.00")


class TestCcm2Id(Base):
    """(1) e (2)."""

    def test_phase1_keeps_known_ccm2id(self):
        fresh = {"EDF-2022-X": {"identifier": "EDF-2022-X", "ccm2Id": "", "projects": None},
                 "EDF-2022-Y": {"identifier": "EDF-2022-Y", "ccm2Id": "222", "projects": None}}
        old = {"EDF-2022-X": {"identifier": "EDF-2022-X", "ccm2Id": "45113721", "projects": [OLD_PROJECT],
                              "_projects_fetched_at": "d"},
               "EDF-2022-Y": {"identifier": "EDF-2022-Y", "ccm2Id": "111", "projects": []}}
        calls = F.merge_phase1(fresh, old)
        self.assertEqual(calls["EDF-2022-X"]["ccm2Id"], "45113721")
        self.assertEqual(calls["EDF-2022-X"]["projects"], [OLD_PROJECT])
        self.assertEqual(calls["EDF-2022-Y"]["ccm2Id"], "222")   # a fresh non-empty value wins

    def test_phase1_keeps_description_and_budget(self):   # N3
        fresh = {"EDF-2026-X": {"identifier": "EDF-2026-X", "ccm2Id": "1", "description": "",
                                "budget_overview": None, "projects": None}}
        old = {"EDF-2026-X": {"identifier": "EDF-2026-X", "ccm2Id": "1", "description": "<p>old</p>",
                              "budget_overview": {"b": 1}, "projects": []}}
        rec = F.merge_phase1(fresh, old)["EDF-2026-X"]
        self.assertEqual(rec["description"], "<p>old</p>")
        self.assertEqual(rec["budget_overview"], {"b": 1})

    def test_search_meta_does_not_empty_description(self):   # N3
        self.portal({TOPIC + "edf-2022-x.json": _err("x", 404),
                     ("POST", "X"): {"results": [{"metadata": {"identifier": ["EDF-2022-X"], "ccm2Id": ["5"]}}]},
                     PROJ_LIST + "5": []})
        rec = F.fetch_call_detail({"identifier": "EDF-2022-X", "ccm2Id": "", "description": "keep",
                                   "budget_overview": {"b": 1}, "projects": []}, {})
        self.assertEqual(rec["ccm2Id"], "5")
        self.assertEqual(rec["description"], "keep")
        self.assertEqual(rec["budget_overview"], {"b": 1})

    def test_topic_details_fills_ccm2id(self):
        fake = self.portal({
            TOPIC + "edf-2022-ls-ra-dis-nt.json": {"TopicDetails": {"ccm2Id": 45113691, "identifier": "EDF-2022-LS-RA-DIS-NT"}},
            PROJ_LIST + "45113691": [_proj("101121407", "DISCMAM")],
            DOC + "101121407?apiKey=SEDIA_NONH2020_PROD": _doc("101121407", "EDF-2022-LS-RA-DIS-NT"),
        })
        rec = F.fetch_call_detail({"identifier": "EDF-2022-LS-RA-DIS-NT", "ccm2Id": "", "projects": []}, {})
        self.assertEqual(rec["ccm2Id"], "45113691")
        self.assertEqual([p["acronym"] for p in rec["projects"]], ["DISCMAM"])
        self.assertFalse(any(isinstance(a, tuple) for a in fake.asked))   # search API not needed

    def test_topic_details_404_falls_back_to_search(self):
        fake = self.portal({TOPIC + "edf-2022-x.json": _err("x", 404)})
        rec = F.fetch_call_detail({"identifier": "EDF-2022-X", "ccm2Id": "", "projects": None}, {})
        self.assertIn(("POST", "X"), fake.asked)
        self.assertEqual(rec["projects"], [])
        self.assertEqual(rec["_projects_error"], "ccm2Id not found")

    def test_topic_details_500_is_error(self):
        self.portal({TOPIC + "edf-2022-x.json": _err("x", 500)})
        rec = F.fetch_call_detail({"identifier": "EDF-2022-X", "ccm2Id": "", "projects": [OLD_PROJECT]}, {})
        self.assertEqual(rec["projects"], [OLD_PROJECT])
        self.assertIn("ccm2Id lookup failed", rec["_projects_error"])


class TestTwins2021(Base):
    """(3)."""

    def test_twin_projects_go_under_public_topic(self):
        self.portal({
            PROJ_LIST + "44256861": [],
            PROJ_LIST + "45297810": [_proj("101103656", "ENGRT")],
            DOC + "101103656?apiKey=SEDIA_NONH2020_PROD": _doc("101103656", "EDF-2021-AIR-R-NGRT-2", "40000000"),
        })
        rec = F.fetch_call_detail({"identifier": "EDF-2021-AIR-R-NGRT", "ccm2Id": "44256861", "status": "",
                                   "projects": []}, TWINS)
        self.assertEqual([p["project_id"] for p in rec["projects"]], ["101103656"])
        self.assertEqual(rec["ccm2Id"], "44256861")             # public ccm2Id unchanged
        self.assertEqual(rec["ccm2Id_projects"], ["45297810"])
        self.assertNotIn("_projects_error", rec)
        self.assertNotIn("_topic_abbreviation", rec["projects"][0])

    def test_twin_mismatch_is_error(self):
        self.portal({
            PROJ_LIST + "44256861": [],
            PROJ_LIST + "45297810": [_proj("101103656", "ENGRT")],
            DOC + "101103656?apiKey=SEDIA_NONH2020_PROD": _doc("101103656", "EDF-2021-OPEN-R-SME-2"),
        })
        rec = F.fetch_call_detail({"identifier": "EDF-2021-AIR-R-NGRT", "ccm2Id": "44256861", "projects": []}, TWINS)
        self.assertEqual(rec["projects"], [])
        self.assertIn("table says", rec["_projects_error"])

    def test_real_table(self):
        table = F.load_twin_table()
        rows = [r for v in table.values() for r in v]
        self.assertEqual(len(rows), 33)
        self.assertIn("45297810", {r["twin_ccm2Id"] for r in table["EDF-2021-AIR-R-NGRT"]})
        with open(os.path.join(ROOT, "rawdata", "edf_calls.json"), encoding="utf-8") as f:
            raw_calls = json.load(f)["calls"]
        # If this fails in a PR that does not touch the fetcher, a 2021 public topic has
        # left rawdata/edf_calls.json: update scripts/data/edf_twin_topics_2021.json.
        self.assertEqual([k for k in table if k not in raw_calls], [],
                         "twin table names topics missing from rawdata/edf_calls.json")

    def test_bad_table_exits(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.json")
            with open(p, "w") as f:
                json.dump({"rows": [{"twin_ccm2Id": "1", "public_identifier": "EDF-2021-A",
                                     "twin_identifier": "EDF-2021-B-2"}]}, f)
            with self.assertRaises(SystemExit):
                F.load_twin_table(p)


class TestReport(Base):
    """N1."""

    def test_no_ccm2id_is_not_a_request_error(self):
        calls = {"A": {"identifier": "A", "projects": [], "_projects_error": "ccm2Id not found"},
                 "B": {"identifier": "B", "projects": [], "_projects_error": "project list failed for topicId 1"},
                 "C": {"identifier": "C", "projects": []}}
        r = F.build_report("full", calls, {}, [], {}, [])
        self.assertEqual(list(r["calls_with_errors"]), ["B"])
        self.assertEqual(r["calls_without_ccm2id"], ["A"])


class TestUpdate(Base):
    """(5)."""

    def test_needs_detail(self):
        self.assertTrue(F.needs_detail({"status": "", "projects": []}))
        self.assertTrue(F.needs_detail({"status": "31094502", "projects": []}))
        self.assertTrue(F.needs_detail({"status": "", "projects": [OLD_PROJECT], "_projects_error": "x"}))
        self.assertTrue(F.needs_detail({"status": "", "projects": None}))
        self.assertFalse(F.needs_detail({"status": "closed", "projects": [OLD_PROJECT]}))

    def test_numeric_status_rechecked(self):   # N4
        self.assertTrue(F.needs_detail({"status": "31094502", "projects": [OLD_PROJECT]}))
        self.assertFalse(F.needs_detail({"status": "", "projects": [OLD_PROJECT]}))


class TestOutputAndMerge(Base):
    """(6) --output e compatibilità con merge_edf_calls.py."""

    def setUp(self):
        super().setUp()
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        self.raw = os.path.join(d, "rawdata", "edf_calls.json")
        os.makedirs(os.path.dirname(self.raw))
        archive = {"_generated_at": "2026-10-19", "_total_calls": 2, "calls": {
            "EDF-2021-AIR-R-NGRT": {"identifier": "EDF-2021-AIR-R-NGRT", "ccm2Id": "44256861", "status": "",
                                    "projects": [], "_projects_fetched_at": None},
            "EDF-2023-DA-X": {"identifier": "EDF-2023-DA-X", "ccm2Id": "111", "status": "closed",
                              "projects": [dict(OLD_PROJECT)], "_projects_fetched_at": "2026-06-17"}}}
        with open(self.raw, "w", encoding="utf-8") as f:
            json.dump(archive, f, indent=2)
        self.archive_copy = os.path.join(d, "edf_calls_archive.json")
        with open(self.archive_copy, "w", encoding="utf-8") as f:
            json.dump(archive, f, indent=2)
        self.table = os.path.join(d, "twins.json")
        with open(self.table, "w", encoding="utf-8") as f:
            json.dump({"rows": [{"twin_ccm2Id": "45297810", "public_identifier": "EDF-2021-AIR-R-NGRT",
                                 "twin_identifier": "EDF-2021-AIR-R-NGRT-2"}]}, f)
        for name, val in (("OUTPUT_PATH", self.raw), ("TWIN_TABLE_PATH", self.table)):
            p = mock.patch.object(F, name, val)
            p.start()
            self.patches.append(p)
        self.portal({
            PROJ_LIST + "44256861": [],
            PROJ_LIST + "45297810": [_proj("101103656", "ENGRT")],
            DOC + "101103656?apiKey=SEDIA_NONH2020_PROD": _doc("101103656", "EDF-2021-AIR-R-NGRT-2", "40000000"),
        })

    def tearDown(self):
        self.tmp.cleanup()
        super().tearDown()

    def md5(self, p):
        with open(p, "rb") as f:
            return hashlib.md5(f.read()).hexdigest()

    def test_output_separate_and_merge(self):
        before = self.md5(self.raw)
        out = os.path.join(self.tmp.name, "fetch.json")
        F.main(["--update", "--output", out])
        self.assertEqual(self.md5(self.raw), before)           # input untouched
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        for key in ("_generated_at", "_total_calls", "calls"):  # format kept
            self.assertIn(key, data)
        self.assertEqual(data["_fetch_report"]["projects_per_year"], {"2021": 1, "2023": 1})
        ngrt = data["calls"]["EDF-2021-AIR-R-NGRT"]
        self.assertEqual(ngrt["projects"][0]["acronym"], "ENGRT")
        self.assertEqual(data["calls"]["EDF-2023-DA-X"]["projects"], [OLD_PROJECT])   # not re-checked
        # merge_edf_calls.py reads the separate fetch and adds ENGRT (dry-run, nothing written)
        buf = io.StringIO()
        with mock.patch.object(merge_edf_calls, "CURRENT", self.raw), contextlib.redirect_stdout(buf):
            merge_edf_calls.main([self.archive_copy, out])
        self.assertIn("(+1 new)", buf.getvalue())
        self.assertEqual(self.md5(self.raw), before)

    def test_output_refuses_existing_file(self):
        with self.assertRaises(SystemExit) as cm:
            F.main(["--update", "--output", self.archive_copy])
        self.assertEqual(cm.exception.code, 2)

    def test_default_output_is_rawdata(self):
        F.main(["--update"])
        with open(self.raw, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data["calls"]["EDF-2021-AIR-R-NGRT"]["projects"]), 1)
        self.assertEqual(set(data), {"_generated_at", "_total_calls", "calls"})   # N7: no _fetch_report


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=1).result
    sys.exit(0 if result.wasSuccessful() else 1)
