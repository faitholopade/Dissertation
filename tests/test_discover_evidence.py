"""Network-free checks for the optional evidence search."""

import csv
import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src import discover_evidence as evidence

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/evidence.json"


def batch(scenario, *results):
    return {"scenario": scenario, "results": list(results)}


class ReviewTests(unittest.TestCase):
    def test_example_separates_exact_links_and_clues(self):
        report, record, hiring = evidence.review_rows(json.loads(EXAMPLE.read_text(encoding="utf-8")))
        self.assertEqual(report["corpus_matches"], "")
        self.assertIn("AIAAIC0350", report["title_clues"])
        self.assertIn("AIAAIC0107", report["title_clues"])
        self.assertEqual(record["corpus_matches"], "AIAAIC0107")
        self.assertEqual(record["title_clues"], "")
        # A shared adjective with an unrelated case is never an exact match.
        self.assertEqual(hiring["corpus_matches"], "")
        for row in (report, record, hiring):
            self.assertEqual(row["decision"], "pending")

    def test_url_matches_even_if_the_source_title_changes(self):
        snapshot = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        record = snapshot["searches"][0]["results"][1]
        record["title"] = "Updated headline"
        record["url"] += "?utm_medium=email"
        self.assertEqual(evidence.review_rows(snapshot)[1]["corpus_matches"], "AIAAIC0107")

    def test_distinct_documents_keep_their_own_ranks(self):
        url = "https://example.org/case?id=1"
        rows = evidence.review_rows({"searches": [
            batch("A", {"url": url}, {"url": "https://example.org/case?id=2"}),
            batch("E", {"url": url + "&utm_source=test#part", "title": "Fallout"}),
        ]})
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["hits"], "A#1, E#1")
        self.assertEqual(rows[0]["title"], "Fallout")
        self.assertEqual(rows[1]["hits"], "A#2")

    def test_same_title_does_not_merge_two_different_sources(self):
        items = [{"url": f"https://example.org/{i}", "title": " Australia ROBODEBT welfare  debt recovery"}
                 for i in range(2)]
        rows = evidence.review_rows({"searches": [batch("A", *items)]})
        self.assertEqual([r["corpus_matches"] for r in rows], ["AIAAIC0107", "AIAAIC0107"])

    def test_invalid_or_non_web_inputs(self):
        for bad in (None, {}, {"searches": [batch("Z")]},
                    {"searches": [batch("B", {"url": "file:///tmp/file"})]},
                    {"searches": [batch("C", {"url": "https://user:pass@example.org/"})]}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                evidence.review_rows(bad)

    def test_no_hits(self):
        self.assertEqual(evidence.review_rows({"searches": [batch("D")]}), [])

    def test_spreadsheet_formula_escaped(self):
        for prefix in ("=", "+", "-", "@"):
            self.assertEqual(evidence.csv_cell("\n  " + prefix + "value"), "'" + prefix + "value")


@patch.object(evidence, "HTTPSConnection")
class CommandTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "review"
        self.original = evidence.CORPUS.read_bytes()

    def tearDown(self):
        self.assertEqual(evidence.CORPUS.read_bytes(), self.original)

    def run_cli(self, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            evidence.main(["--out", str(self.out), *args])

    def test_offline_review_and_protection_of_existing_work(self, connect):
        self.run_cli("--replay", str(EXAMPLE))
        with (self.out / "review.csv").open(newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["related_record"], "")
        self.assertEqual(rows[0]["notes"], "")
        with patch.dict(os.environ, EXA_API_KEY="test"), self.assertRaises(SystemExit):
            self.run_cli("--live")
        connect.assert_not_called()

    def test_no_key_no_request(self, connect):
        with patch.dict(os.environ, clear=True), self.assertRaises(SystemExit):
            self.run_cli("--live")
        connect.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_one_request_for_repeated_scenario_and_identical_replay(self, connect):
        connection = connect.return_value
        response = connection.getresponse.return_value
        response.status = 200
        response.read.return_value = json.dumps({
            "requestId": "id-1", "results": [{"url": "https://example.org/item",
                "title": "=test", "text": "private text", "publishedDate": None}]
        }).encode()
        with patch.dict(os.environ, EXA_API_KEY="fake-key"):
            self.run_cli("--live", "--scenario", "B", "--scenario", "B",
                         "--limit", "3", "--since", "2026-01-01")
        connection.request.assert_called_once()
        method, path, body, headers = connection.request.call_args.args
        self.assertEqual((method, path, headers["x-api-key"]), ("POST", "/search", "fake-key"))
        self.assertEqual(json.loads(body), {"query": evidence.QUERIES["B"], "numResults": 3,
                                           "type": "auto", "startPublishedDate": "2026-01-01T00:00:00Z"})
        snapshot = self.out / "snapshot.json"
        saved = snapshot.read_text(encoding="utf-8")
        self.assertNotIn("fake-key", saved)
        self.assertNotIn("private text", saved)
        self.assertIn("id-1", saved)
        first = (self.out / "review.csv").read_bytes()
        self.assertIn(b"'=test", first)
        self.out = self.out.parent / "replay"
        self.run_cli("--replay", str(snapshot))
        self.assertEqual((self.out / "review.csv").read_bytes(), first)
        connect.assert_called_once()

    def test_api_error_does_not_publish_an_empty_review(self, connect):
        connect.return_value.getresponse.return_value.status = 429
        with patch.dict(os.environ, EXA_API_KEY="test"), self.assertRaises(SystemExit):
            self.run_cli("--live")
        self.assertFalse(self.out.exists())
        connect.return_value.close.assert_called_once()

    def test_filter_mistakes_are_caught_before_search(self, connect):
        for args in (["--live", "--limit", "40"], ["--live", "--since", "2026-02-31"],
                     ["--replay", str(EXAMPLE), "--scenario", "B"]):
            with self.subTest(args=args), self.assertRaises(SystemExit):
                self.run_cli(*args)
        connect.assert_not_called()
