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


    def test_the_small_job_is_not_done_in_its_scene_and_done_in_its_answer(self):
        job = catena.small_job(self.root / "job")
        [wanted] = json.loads((job / "job.yaml").read_text(encoding="utf-8"))["checks"]
        for scene, done in [("workspace", False), ("answer", True)]:
            text = (job / scene / wanted["file"]).read_text(encoding="utf-8")
            self.assertEqual(done, wanted["contains"][0] in text)
            self.assertEqual(not done, wanted["lacks"][0] in text)

    def test_a_scripted_log_changes_no_file_of_the_run(self):
        run = self.root / "a-run"
        for scene in ["before", "after"]:
            shutil.copytree(EXAMPLE / "before", run / scene)
        catena.scripted_log(run, "docs/plan.md")
        self.assertTrue(same_folder(run / "before", run / "after"))
        self.assertEqual({"a-run"}, {line["run"] for line in self.log(run)})
        self.assertIn("edit_file", [line.get("tool") for line in self.log(run)])


class Letter(TempFolder):
    """Clavis with made-up answers: each step must see its own mistake."""

    STEPS = ["carries what the receiver may do and the id", "gives a receipt",
             "refuses a second opening", "tells the sender"]

    def carry(self, **wrong):
        """Run the steps after the first opening. `wrong` changes one answer."""
        receipt = self.root / "a.receipt.json"
        shared = {"format": "clavis-result-2", "seal": "a", "work": "run-7", "may": catena.MAY}
        receipt.write_text(json.dumps({
            "format": "clavis-receipt-1", "letter": "a", "work": "run-7", "may": catena.MAY,
            "opened_by": "liber-paenitentialis", **wrong.get("receipt", {})}))
        opened = {**shared, "result": "opened", "receipt": str(receipt),
                  "opened_by": "liber-paenitentialis"}
        again = {"code": 2, "result": "problem", **wrong.get("again", {})}
        asked = {**opened, **wrong.get("asked", {})}

        def result(tool, command, *arguments):
            self.assertIn(self.root / "receipts", arguments, "never the real folder")
            if command == "open":
                return again["code"], {"result": again["result"]}, ""
            return 0, asked, ""

        check = Check(self.root)
        output = io.StringIO()
        with mock.patch.object(check, "result", result), contextlib.redirect_stdout(output):
            catena.the_receipt(check, self.root, self.root / "x.json",
                               {**opened, **wrong.get("opened", {})}, "run-7")
        return check.failures

    def test_every_step_passes_and_every_step_can_fail(self):
        self.assertEqual([], self.carry())
        for wrong, step in [({"opened": {"work": None}}, 0), ({"opened": {"may": []}}, 0),
                            ({"opened": {"format": "clavis-result-1"}}, 0),
                            ({"receipt": {"work": "other"}}, 1), ({"receipt": {"letter": "b"}}, 1),
                            ({"receipt": {"opened_by": "x"}}, 1), ({"opened": {"receipt": None}}, 1),
                            ({"again": {"code": 0, "result": "opened"}}, 2),
                            ({"asked": {"result": "not_opened"}}, 3), ({"asked": {"opened_by": None}}, 3)]:
            with self.subTest(wrong):
                failures = self.carry(**wrong)
                self.assertEqual(1, len(failures), failures)
                self.assertIn(self.STEPS[step], failures[0])


class Id(TempFolder):
    """Acta with made-up answers: each step must see its own mistake."""

    STEPS = ["Acta writes a log to share", "a secret planted in the log", "Acta finds"]

    def follow(self, leak=False, lines=None, **wrong):
        """Run the steps in a new folder. `leak`, `lines` and `wrong` spoil one answer."""
        work = Path(tempfile.mkdtemp(dir=self.root))
        shutil.copytree(EXAMPLE, work / "run")
        wanted = {"log": [work / "run" / "example.jsonl"], "verdict": [work / "run" / "verdict.json"],
                  "letter": [], "receipt": [], "confession": []}

        def result(tool, command, *arguments):
            if command == "write":
                source, _, out = arguments
                text = source.read_text(encoding="utf-8")
                self.assertGreater(text.count(catena.PLANTED), 10, "the secret must be there")
                log = [json.loads(line) for line in text.splitlines()][:lines]
                shared = [{"format": "acta-log-1", "work": line["run"], "step": line["step"],
                           "type": line["type"], **({"x": catena.PLANTED} if leak else {})}
                          for line in log]
                out.parent.mkdir()
                out.write_text("".join(json.dumps(line) + "\n" for line in shared))
                return 0, {"format": "acta-result-1", "result": "written"}, ""
            self.assertEqual(("--in", work), arguments[1:], "never the real folders")
            files = wanted | {"log": [*wanted["log"], work / "planted" / "planted.jsonl"],
                              "shared_log": [work / "shared" / "shared.jsonl"]}
            found = {kind: [{"file": str(file)} for file in files[kind]] for kind in files}
            return 0, {"result": "found", "found": found | wrong.get("found", {}),
                       "unreadable": wrong.get("unreadable", [])}, ""

        check = Check(self.root)
        with mock.patch.object(check, "result", result), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.suppress(catena.Stop):
            catena.the_id(check, work, "example", wanted)
        return check.failures

    def test_every_step_passes_and_every_step_can_fail(self):
        self.assertEqual([], self.follow())
        for wrong, step in [({"lines": 5}, 0), ({"leak": True}, 1), ({"found": {"verdict": []}}, 2),
                            ({"found": {"letter": [{"file": "of another run"}]}}, 2),
                            ({"unreadable": [{"file": "x"}]}, 2)]:
            with self.subTest(wrong):
                failures = self.follow(**wrong)
                self.assertEqual(1, len(failures), failures)
                self.assertIn(self.STEPS[step], failures[0])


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
        self.assertIn("FAIL  Lapis lays out a run folder", output)
        self.assertNotIn("Liber confesses a job", output)
        self.assertIn("ok    the example run in clavis-sigillata", output)

    def test_a_book_that_is_optional_is_skipped_and_said_so(self):
        with mock.patch.object(Check, "tool", return_value=(1, "", "")):
            _, output = self.check("--books", self.books())
        self.assertIn("skip  the wordings", output)
        self.assertIn("skip  the id", output)

    def test_shared_rules_that_fell_behind_fail_and_a_book_keeps_its_own_part(self):
        books = self.books()
        for folder in [books, books / "homunculus", books / "liber-paenitentialis"]:
            shutil.copytree(Path(catena.__file__).resolve().parent / catena.RULES,
                            folder / catena.RULES)
        own = books / "homunculus" / catena.RULES / "commits.instructions.md"
        own.write_text(own.read_text(encoding="utf-8") + "\n- A rule of this book.\n",
                       encoding="utf-8")
        behind = books / "liber-paenitentialis" / catena.RULES / "branches.instructions.md"
        behind.write_text(behind.read_text(encoding="utf-8").replace("One topic", "Two topics"),
                          encoding="utf-8")
        with mock.patch.object(Check, "tool", return_value=(1, "", "")):
            _, output = self.check("--books", books)
        self.assertIn("ok    the shared rules for commits, branches and pull requests in "
                      "homunculus", output)
        self.assertIn(f"ok    the shared rules for commits, branches and pull requests in "
                      f"{books.name}", output)
        self.assertIn("FAIL  the shared rules for commits, branches and pull requests in "
                      "liber-paenitentialis", output)

    def test_agent_files_that_differ_fail(self):
        books = self.books()
        for book in ["homunculus", "malleus-daemonum"]:
            (books / book / "tests" / "agent-files").mkdir(parents=True)
            (books / book / "tests" / "agent-files" / "one.md").write_text(book)
        with mock.patch.object(Check, "tool", return_value=(1, "", "")):
            _, output = self.check("--books", books)
        self.assertIn("FAIL  the agent files for the tests", output)

    def test_a_book_that_was_started_must_be_open_in_the_index(self):
        books = self.books()
        with mock.patch.object(Check, "tool", return_value=(1, "", "")):
            self.assertIn("skip  the index", self.check("--books", books)[1])
        link = "- [{0}](https://github.com/MarieLynneBlock/{0})\n"
        (books / "README.md").write_text(link.format("homunculus") + link.format("new-book"))
        rows = "".join(f"| `{folder}` | x |\n" for folder, _ in catena.TOOLS.values())
        (books / "INDEX.md").write_text(
            f"## Open\n\n{rows}\n## Forbidden\n\n| `new-book` | x |\n| `started` | x |\n")
        (books / "started").mkdir()
        (books / "started" / "notes.md").write_text("x")
        (books / "reserved").mkdir()  # an empty folder is a reserved name
        with mock.patch.object(Check, "tool", return_value=(1, "", "")):
            _, output = self.check("--books", books)
        self.assertIn("FAIL  every book that the README links", output)
        self.assertIn("not there: new-book", output)
        self.assertIn("FAIL  every folder with files in it", output)
        self.assertIn("not there: started", output)
        self.assertNotIn("reserved", output)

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
