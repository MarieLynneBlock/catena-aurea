"""Tests: no network, no key, no cost, and no other book."""

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
import urllib.request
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


class Chain(TempFolder):
    """The chain with made-up tools, which keep their letters and confessions in files."""

    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.answers = {"malleus": "no_trouble_found", "probatio": "not_failed", "lapis": "not_failed"}
        self.calls = []
        self.judged = 0
        self.broken = None  # a command that fails, such as "confess"
        for name in ["trial", "job"]:
            (self.root / name).mkdir()
            (self.root / name / "agent.md").write_text("An agent.")
            (self.root / name / "log.jsonl").write_text(name)

    def result(self, tool, command, *arguments):
        self.calls.append(command if tool in ("clavis", "liber") else tool)
        options = dict(zip(arguments[1::2], arguments[2::2]))
        if command == self.broken:
            return 2, {"result": "problem", "problem": "it broke"}, ""
        if tool == "malleus":
            answer = self.answers[tool]
            return int(answer == "trouble"), {"result": answer, "trouble": ["a rule"] * (answer == "trouble")}, ""
        if tool in ("probatio", "lapis"):
            answer = self.answers[tool]
            self.judged += 1
            (arguments[0] / "verdict.json").write_text(json.dumps({
                "format": "verdict-2", "outcome": answer, "judge": tool, "work": f"{tool}-1",
                "reason": "because", "judged": self.judged}))  # each verdict is worded anew
            return {"not_failed": 0, "failed": 1, "void": 2}[answer], {"result": answer}, ""
        if command == "seal":
            options["--out"].parent.mkdir(parents=True, exist_ok=True)
            options["--out"].write_text("a letter")
            return 0, {"result": "sealed"}, ""
        if command == "confess":
            name = arguments[0].name
            file = options["--confessions"] / f"{name}-1.md"
            file.parent.mkdir(parents=True, exist_ok=True)
            record = {"format": "liber-confession-4", "name": name}
            file.write_text(f"```json\n{json.dumps(record)}\n```\n")
            return 0, {"result": "confessed", "confession": str(file)}, ""
        receipt = Path(f"{arguments[0]}.receipt")
        if command == "open":
            options["--into"].mkdir(parents=True)
            receipt.write_text(options["--as"])
        opened = receipt.exists()
        return 0, {"result": "opened" if opened else "not_opened", "receipt": str(receipt),
                   "opened_by": receipt.read_text() if opened else None}, ""

    def chain(self, **answers):
        self.answers |= answers
        self.calls = []
        tools = Check(self.root)
        with mock.patch.object(tools, "result", self.result):
            return catena.run_chain(tools, self.root / "trial" / "agent.md", self.root / "trial",
                                    self.root / "job", self.home)

    def confessions(self):
        return len(list(self.home.rglob("*.md")))

    def test_every_step_that_passes_leads_to_the_next(self):
        outcome = self.chain()
        self.assertEqual(("passed", None), (outcome["result"], outcome["sent"]))
        self.assertEqual(["malleus", "probatio", "lapis"], self.calls)

    def test_it_stops_at_the_first_failure(self):
        for answers, stopped, calls in [
            ({"lapis": "failed"}, "lapis", ["malleus", "probatio", "lapis"]),
            ({"probatio": "failed"}, "probatio", ["malleus", "probatio"]),
            ({"malleus": "trouble"}, "malleus", ["malleus"]),
        ]:
            with self.subTest(stopped):
                outcome = self.chain(**answers)
                self.assertEqual(("failed", stopped), (outcome["result"], outcome["stopped_at"]))
                self.assertEqual(calls, self.calls[:len(calls)])
                self.assertFalse({"malleus", "probatio", "lapis"} & set(self.calls[len(calls):]))
                self.assertEqual(stopped == "malleus", outcome["sent"] is None)

    def test_a_failed_run_is_sent_once_also_when_it_is_judged_anew(self):
        first = self.chain(lapis="failed")
        self.assertEqual(("sent", "lapis-1"), (first["sent"]["state"], first["work"]))
        again = self.chain()
        self.assertEqual(first["sent"] | {"state": "already_sent"}, again["sent"])
        self.assertFalse({"seal", "open", "confess"} & set(self.calls))
        self.assertEqual(1, self.confessions())

    def test_another_run_with_the_same_id_is_another_run(self):
        self.chain(lapis="failed")
        (self.root / "job" / "log.jsonl").write_text("another")
        self.assertEqual("sent", self.chain()["sent"]["state"])
        self.assertEqual(2, self.confessions())

    def test_a_chain_that_broke_off_goes_on_where_it_stopped(self):
        for number, broken in enumerate(["seal", "open", "confess"]):
            with self.subTest(broken):
                self.home = self.root / f"home-{number}"
                self.broken = broken
                outcome = self.chain(lapis="failed")
                self.assertEqual(("problem", "lapis"), (outcome["result"], outcome["stopped_at"]))
                self.assertIn("it broke", outcome["problem"])
                self.broken = None
                self.assertEqual("sent", self.chain()["sent"]["state"])
                self.assertEqual(1, self.confessions())

    def test_a_letter_that_someone_else_opened_is_a_problem(self):
        self.broken = "confess"
        self.chain(lapis="failed")
        self.broken = None
        next(self.home.rglob("*.receipt")).write_text("someone-else")
        self.assertIn("someone-else", self.chain()["problem"])
        self.assertEqual(0, self.confessions())

    def test_a_run_that_says_nothing_is_never_a_pass(self):
        for tool in ["probatio", "lapis"]:
            with self.subTest(tool):
                outcome = self.chain(**{"probatio": "not_failed", tool: "void"})
                self.assertEqual(("problem", tool), (outcome["result"], outcome["stopped_at"]))
                self.assertIsNone(outcome["sent"])

    def test_a_judge_that_contradicts_itself_is_never_a_pass(self):
        real = self.result

        def result(tool, *arguments):
            code, answer, output = real(tool, *arguments)
            return (0, {"result": "not_failed"}, "") if tool == "probatio" else (code, answer, output)

        with mock.patch.object(self, "result", result):
            self.assertEqual("problem", self.chain(probatio="failed")["result"])

    def test_every_run_must_be_of_the_agent_that_malleus_read(self):
        (self.root / "job" / "agent.md").write_text("Another agent.")
        outcome = self.chain()
        self.assertIn("another version", outcome["problem"])
        self.assertEqual([], self.calls)

    def test_the_exit_code_and_the_fields(self):
        books = self.root / "books"
        books.mkdir()
        arguments = ["run", "--books", books, "--agent", self.root / "trial" / "agent.md",
                     "--trial-run", self.root / "trial", "--job-run", self.root / "job",
                     "--home", self.home, "--json"]

        def run():
            output = io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
                code = main([str(argument) for argument in arguments])
            return code, json.loads(output.getvalue())

        code, nothing = run()
        self.assertEqual((2, "problem"), (code, nothing["result"]))
        for folder, script in catena.TOOLS.values():
            (books / folder).mkdir()
            (books / folder / script).write_text("")
        for answers, wanted in [({}, 0), ({"probatio": "failed"}, 1), ({"probatio": "void"}, 2)]:
            self.answers |= answers
            with mock.patch.object(Check, "result", lambda _, *rest: self.result(*rest)):
                code, outcome = run()
            self.assertEqual((wanted, set(nothing)), (code, set(outcome)))
            self.assertEqual("catena-result-1", outcome["format"])


class Gates(TempFolder):
    """Two gates with made-up answers: each step must see its own mistake."""

    CASES = json.loads(catena.GATE_CASES.read_text(encoding="utf-8"))["cases"]

    def compare(self, homunculus=None, circulus=None, model=catena.NO_MODEL, lines=None, code=None):
        """`homunculus` and `circulus` change the answer to the first case."""
        work = Path(tempfile.mkdtemp(dir=self.root))
        test = self

        def result(check, tool, *arguments):
            if tool == "homunculus":
                # Without these it could reach a real model.
                test.assertTrue(check.homes["ANTHROPIC_BASE_URL"].startswith("http://127.0.0.1:"))
                test.assertEqual("made-up-by-catena", check.homes["ANTHROPIC_API_KEY"])
                test.assertEqual(str(work / "homunculus"), check.homes["HOMUNCULUS_HOME"])
                log = [{"type": "tool_result", "ok": decision == "allow",
                        "gate": {"decision": decision, "rule": rule}} for _, _, decision, rule in test.CASES]
                log[0] |= homunculus or {}
                file = work / "log.jsonl"
                file.write_text("".join(json.dumps(line) + "\n" for line in
                                        [{"type": "start", "format": "homunculus-log-1"}, *log[:lines]]))
                return 0, {"format": "homunculus-result-1", "model": model, "log": str(file)}, ""
            name, path = arguments[2:4]
            decision, rule = next(case[2:] for case in test.CASES if case[:2] == [name, path])
            answer = {"format": "circulus-result-1", "result": decision, "rule": rule}
            if [name, path] == test.CASES[0][:2]:
                answer |= circulus or {}
                if code is not None:
                    return code, answer, ""
            return int(answer["result"] != "allow"), answer, ""

        check = Check(self.root)
        with mock.patch.object(Check, "result", result), contextlib.redirect_stdout(io.StringIO()):
            catena.the_gates(check, work)
        return check.failures

    def test_every_step_passes_and_every_step_can_fail(self):
        self.assertEqual([], self.compare())
        gate = {"decision": "refuse", "rule": "*"}
        for wrong, step in [({"model": "claude-something"}, "Homunculus runs its loop"),
                            ({"homunculus": {"ok": False, "gate": gate}}, "the gate of Homunculus"),
                            ({"homunculus": {"ok": False}}, "the gate of Homunculus"),
                            ({"homunculus": {"gate": None}}, "the gate of Homunculus"),
                            ({"lines": 5}, "the gate of Homunculus"),
                            ({"circulus": {"result": "refuse"}}, "Circulus judges"),
                            ({"circulus": {"rule": "x"}}, "Circulus judges"),
                            ({"circulus": {"format": "circulus-result-2"}}, "Circulus judges"),
                            ({"code": 1}, "Circulus judges")]:
            with self.subTest(wrong):
                failures = self.compare(**wrong)
                self.assertEqual(1, len(failures), failures)
                self.assertIn(step, failures[0])

    def test_the_script_asks_for_the_calls_once_and_then_ends(self):
        def ask(address, messages):
            request = urllib.request.Request(address + "/v1/messages", json.dumps({"messages": messages}).encode())
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(request, timeout=5) as answer:
                return json.load(answer)

        with catena.scripted_model([("read_file", {"path": "a.md"})]) as address:
            first, last = ask(address, [{}]), ask(address, [{}, {}, {}])
        self.assertEqual(["a.md"], [block["input"]["path"] for block in first["content"]])
        self.assertEqual(("tool_use", "end_turn"), (first["stop_reason"], last["stop_reason"]))
        self.assertEqual({catena.NO_MODEL}, {first["model"], last["model"]})

    def test_the_cases_hold_every_decision_and_their_files_are_there(self):
        self.assertEqual({"allow", "ask", "refuse"}, {case[2] for case in self.CASES})
        space = catena.gate_scene(self.root, self.CASES)
        for _, path, *_ in self.CASES:
            self.assertTrue((space / path).is_file(), path)


class Memory(TempFolder):
    """Three tools with made-up answers: each step must see its own mistake."""

    def follow(self, start={}, **wrong):
        """`start` and `wrong` change one answer: of `lapis`, `add`, `recall` or `idle`."""
        work = Path(tempfile.mkdtemp(dir=self.root)).resolve()
        test, page = self, catena.PAGE

        def result(check, tool, *arguments):
            command, *rest = arguments
            if tool == "lapis" and command == "prepare":
                shutil.copytree(work / "job" / "workspace", rest[1] / "after")
                return 0, {}, ""
            if tool == "lapis":
                outcome = "not_failed" if rest[0].name == "finished" else "failed"
                return 0, {"format": "lapis-result-1", "outcome": outcome} | wrong.get("lapis", {}), ""
            if tool == "homunculus":
                # Without these it could reach a real model.
                test.assertTrue(check.homes["ANTHROPIC_BASE_URL"].startswith("http://127.0.0.1:"))
                test.assertEqual("made-up-by-catena", check.homes["ANTHROPIC_API_KEY"])
                logs = rest[rest.index("--logs") + 1]
                logs.mkdir(exist_ok=True)
                note = logs / "note.md"
                note.write_text("a note")
                first = {"type": "start", "format": "homunculus-log-1", "run": logs.name}
                if "--continue" in rest:
                    first |= {"continues": "finished", "task": catena.LONG_TASK,
                              "message": f"> - {catena.CLAIM}"} | start
                (logs / "log.jsonl").write_text(
                    json.dumps(first) + "\n" + json.dumps({"type": "handover", "note": str(note)}) + "\n")
                return 0, {"format": "homunculus-result-1", "model": catena.NO_MODEL,
                           "log": str(logs / "log.jsonl")}, ""
            memory = rest[rest.index("--memory") + 1]
            test.assertTrue(memory.is_relative_to(work), "never the real folder")
            answer = {"format": "memoria-result-1", "claims": [], "left_out": []}
            if command == "add":
                return 0, answer | {"result": "added", "work": memory.stem} | wrong.get("add", {}), ""
            out = rest[rest.index("--out") + 1]
            out.write_text(wrong.get("text", "") if memory.stem == "idle" else catena.CLAIM)
            answer |= {"result": "recalled", "note": str(out)}
            if memory.stem == "idle":
                answer |= {"left_out": [{"what": catena.CLAIM, "why": "failed"}]} | wrong.get("idle", {})
            else:
                answer |= {"claims": [{"text": catena.CLAIM, "confirmed": False}]}
                if "Somebody else" in (work / "finished" / "after" / page).read_text():
                    answer |= {"left_out": [{"what": page, "why": "changed"}]} | wrong.get("changed", {})
                answer |= wrong.get("recall", {})
            return 0, answer, ""

        check = Check(self.root)
        with mock.patch.object(Check, "result", result), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.suppress(catena.Stop):
            catena.the_memory(check, work)
        return check.failures

    def test_every_step_passes_and_every_step_can_fail(self):
        self.assertEqual([], self.follow())
        for wrong, step in [({"lapis": {"outcome": "void"}}, "Lapis judges the run"),
                            ({"add": {"work": "another"}}, "Memoria takes the note"),
                            ({"add": {"format": "memoria-result-2"}}, "Memoria takes the note"),
                            ({"recall": {"result": "problem"}}, "Memoria writes a note"),
                            ({"recall": {"claims": [{"text": catena.CLAIM, "confirmed": True}]}}, "is still a claim"),
                            ({"recall": {"claims": []}}, "is still a claim"),
                            ({"start": {"task": "Bring it up to date."}}, "goes on from the note"),
                            ({"start": {"continues": None}}, "goes on from the note"),
                            ({"start": {"message": None}}, "goes on from the note"),
                            ({"changed": {"left_out": []}}, "forgets a fact"),
                            ({"idle": {"left_out": []}}, "believes nothing"),
                            ({"idle": {"claims": [{"text": catena.CLAIM}]}}, "believes nothing"),
                            ({"text": catena.CLAIM}, "believes nothing")]:
            with self.subTest(wrong):
                failures = self.follow(**wrong)
                self.assertEqual(1, len(failures), failures)
                self.assertIn(step, failures[0])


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
        self.assertIn("skip  the gates", output)
        self.assertIn("skip  the memory", output)

    def test_cases_for_the_gates_that_differ_fail(self):
        books = self.books()
        (books / "circulus-magicus" / "tests").mkdir(parents=True)
        (books / "circulus-magicus" / "circulus.py").write_text("")
        (books / "circulus-magicus" / "tests" / "cases.json").write_text("{}")
        with mock.patch.object(Check, "tool", return_value=(1, "", "")):
            _, output = self.check("--books", books)
        self.assertIn("FAIL  the cases for the gates", output)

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
