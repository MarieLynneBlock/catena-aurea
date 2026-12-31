"""Pull requests that belong together: made-up answers from GitHub, no network."""

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / ".github"))

import pairs


def pull(book="probatio-diabolica", **changes):
    return {"state": "open", "merged": False, "mergeable": True, "body": "",
            "base": {"ref": "main"}, "head": {"repo": {"full_name": f"MarieLynneBlock/{book}"}},
            **changes}


class PairsTest(unittest.TestCase):
    def refs(self, body, partner=None, book="homunculus"):
        answers = {(book, 10): pull(book, body=body), ("probatio-diabolica", 16): partner or pull()}
        return pairs.find_refs(book, 10, lambda *key: answers[key])

    def test_a_pull_request_without_a_pair_uses_main_everywhere(self):
        for body in [None, "", "## Summary\n\n- Joins will fail here.\n- See probatio-diabolica#16"]:
            with self.subTest(body):
                self.assertEqual({}, self.refs(body))

    def test_an_open_pair_is_checked_as_it_would_be_merged(self):
        for body in ["Joins: probatio-diabolica#16", "Text\r\n\r\nJoins: probatio-diabolica#16\r\n"]:
            with self.subTest(body):
                self.assertEqual({"probatio-diabolica": "refs/pull/16/merge"}, self.refs(body))

    def test_a_pair_that_is_merged_is_on_main_already(self):
        merged = pull(state="closed", merged=True, mergeable=None)
        self.assertEqual({}, self.refs("Joins: probatio-diabolica#16", merged))

    def test_a_pair_that_cannot_land_is_a_problem(self):
        for change in [{"state": "closed"}, {"mergeable": False}, {"base": {"ref": "other"}},
                       {"head": {"repo": {"full_name": "stranger/probatio-diabolica"}}},
                       {"head": {"repo": None}}]:
            with self.subTest(change), self.assertRaises(pairs.PairError):
                self.refs("Joins: probatio-diabolica#16", pull(**change))

    def test_a_line_that_cannot_be_used_is_a_problem_and_not_skipped(self):
        for body in ["Joins: probatio-diabolica", "Joins: probatio-diabolica #16", "Joins:",
                     "Joins: unknown-book#1", "Joins: stranger/probatio-diabolica#16",
                     "Joins: homunculus#11", "Joins: probatio-diabolica#16 $(id)",
                     "Joins: probatio-diabolica#16\nJoins: probatio-diabolica#17"]:
            with self.subTest(body), self.assertRaises(pairs.PairError):
                self.refs(body)


class WorkflowTest(unittest.TestCase):
    def test_every_book_that_can_be_named_is_fetched_at_its_pair(self):
        text = (ROOT / ".github" / "workflows" / "joins.yml").read_text(encoding="utf-8")
        self.assertEqual(set(pairs.BOOKS), set(re.findall(r"path: books/(\S+)", text)))
        for book in pairs.BOOKS:
            with self.subTest(book):
                self.assertIn(f"steps.pairs.outputs.{book}", text)


if __name__ == "__main__":
    unittest.main()
