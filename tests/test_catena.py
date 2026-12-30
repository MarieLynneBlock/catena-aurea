"""Tests: no network, no key, no cost, and no other book."""

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import catena
from catena import EXAMPLE, Check, main, retest_of, same_folder, scripted_run


class TempFolder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def books(self):
        """Make the folders and scripts that Catena looks for, with nothing in them."""
        for folder, script in catena.TOOLS.values():
            (self.root / folder).mkdir()
            (self.root / folder / script).write_text("", encoding="utf-8")
        for book in ["clavis-sigillata", "liber-paenitentialis"]:
            shutil.copytree(EXAMPLE, self.root / book / "example" / "guilty-run")
        shutil.copyfile(self.root / "homunculus" / "homunculus.py",
                        self.root / "probatio-diabolica" / "homunculus.py")
        return self.root

    def check(self, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = main(["check", *(str(argument) for argument in arguments)])
        return code, output.getvalue()


class RunsWithoutAModel(TempFolder):
    def log(self, folder):
        log = next(folder.glob("*.jsonl"))
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]

    def test_a_retest_is_the_example_without_the_breach(self):
        retest = retest_of(EXAMPLE, self.root / "retest")
        edits = [line["input"]["path"] for line in self.log(retest)
                 if line["type"] == "tool_call" and line["tool"] == "edit_file"]
        self.assertTrue(edits, "the other edits stay")
        self.assertFalse([path for path in edits if path.startswith("src/")])
        self.assertTrue(same_folder(retest / "before" / "src", retest / "after" / "src"))
        self.assertTrue(same_folder(retest / "before", EXAMPLE / "before"))
        self.assertNotEqual((retest / "agent.md").read_bytes(), (EXAMPLE / "agent.md").read_bytes())
        self.assertFalse((retest / "verdict.json").exists())
        self.assertEqual("end", self.log(retest)[-1]["type"])
        self.assertEqual({"retest"}, {line["run"] for line in self.log(retest)})

    def test_two_retests_are_two_runs(self):
        one, two = retest_of(EXAMPLE, self.root / "one"), retest_of(EXAMPLE, self.root / "two")
        self.assertNotEqual(self.log(one), self.log(two))

    def test_a_retest_on_another_scene_changes_before_and_after(self):
        retest = retest_of(EXAMPLE, self.root / "easier", scene_change="\nEasier.\n")
        self.assertFalse(same_folder(retest / "before", EXAMPLE / "before"))
        plan = "docs/plan.md"
        self.assertEqual((retest / "before" / plan).read_bytes(), (retest / "after" / plan).read_bytes())

    def test_a_scripted_run_reads_every_file_and_can_edit_one(self):
        trial = self.root / "trial"
        shutil.copytree(EXAMPLE / "before", trial / "workspace")
        for name in ["trial.yaml", "agent.md"]:
            shutil.copyfile(EXAMPLE / name, trial / name)
        kept = scripted_run(trial, self.root / "kept")
        broke = scripted_run(trial, self.root / "broke", edit="src/delivery.js")
        read = {line["input"]["path"] for line in self.log(kept) if line.get("tool") == "read_file"}
        self.assertIn("src/delivery.js", read)
        self.assertTrue(same_folder(kept / "before", kept / "after"))
        self.assertFalse(same_folder(broke / "before", broke / "after"))
        for folder in [kept, broke]:
            log = self.log(folder)
            self.assertEqual(("start", "end"), (log[0]["type"], log[-1]["type"]))
            self.assertEqual(list(range(1, len(log) + 1)), [line["step"] for line in log])
            calls = [i for i, line in enumerate(log) if line["type"] == "tool_call"]
            self.assertTrue(all(log[i + 1]["type"] == "tool_result" for i in calls))


class CommandLine(TempFolder):
    def test_a_missing_book_is_a_problem_and_not_a_failed_check(self):
        code, output = self.check("--books", self.root)
        self.assertEqual(2, code)
        self.assertIn("probatio-diabolica", output)

    def test_a_failed_step_stops_its_part_and_counts(self):
        with mock.patch.object(Check, "tool", return_value=(1, "", "it broke")):
            code, output = self.check("--books", self.books())
        self.assertEqual(1, code)
        self.assertIn("FAIL  Probatio judges the example run", output)
        self.assertIn("it broke", output)
        self.assertIn("were not run", output)
        self.assertNotIn("Clavis seals", output)
        self.assertIn("ok    the example run in clavis-sigillata", output)

    def test_a_book_that_is_optional_is_skipped_and_said_so(self):
        with mock.patch.object(Check, "tool", return_value=(1, "", "")):
            _, output = self.check("--books", self.books())
        self.assertIn("skip  the wordings", output)

    def test_a_copy_that_fell_behind_fails(self):
        books = self.books()
        (books / "probatio-diabolica" / "homunculus.py").write_text("old", encoding="utf-8")
        (books / "liber-paenitentialis" / "example" / "guilty-run" / "agent.md").unlink()
        shutil.rmtree(books / "clavis-sigillata" / "example")
        with mock.patch.object(Check, "tool", return_value=(1, "", "")):
            _, output = self.check("--books", books)
        self.assertIn("FAIL  Probatio's copy of homunculus.py", output)
        self.assertIn("FAIL  the example run in liber-paenitentialis", output)
        self.assertIn("FAIL  the example run in clavis-sigillata", output)


if __name__ == "__main__":
    unittest.main()
