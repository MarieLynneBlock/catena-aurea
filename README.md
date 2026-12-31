# ![Catena Aurea. Only as strong as its weakest link.](.github/assets/banner.svg)

*Catena aurea*, "the golden chain". The tools of the loop are separate books, and none
of them may depend on another. Catena is the one place that knows them all. It runs
them in order, from outside, by their command lines.

It does two things. `run` takes one agent through Malleus, Probatio and Lapis, stops at the
first failure and sends that run to Liber. `check` shows that the tools still fit together,
so that what one writes, the next can read. No model is involved in either: `run` starts no
agent, and judges runs that are there already.

## Run it

You need [uv](https://docs.astral.sh/uv/) and the other books, each in its own folder
below one folder. From the Bibliotheca workspace, that folder is `..`:

```sh
uv run catena.py run --books .. --agent <agent.md> --trial-run <run> --job-run <run>
uv run catena.py check --books ..
```

There is no key and no cost, and no book is changed. `check` does everything in a temporary
folder.

| Exit code | `run` | `check` |
|---|---|---|
| 0 | Every step passed | Every step passed |
| 1 | A step failed, and the chain stopped there | A step failed: the tools no longer fit together there |
| 2 | The chain could not go on. That says nothing about the agent | A book is missing, or uv is |

The tests need no other book:

```sh
uv run -m unittest discover tests
```

## The run

`run` needs an agent file and two run folders of that same agent: a trial, as Probatio's
`try` leaves it, and a job, laid out by Lapis' `prepare` and filled by a loop. A run of
another version of the agent is refused, because the verdicts would be about two agents.

1. **Malleus** reads the agent file. If it finds trouble, the chain stops. Nothing is sent,
   because there is no run that failed.
2. **Probatio** judges the trial.
3. **Lapis** judges the job.

Each judge writes its `verdict.json` in the run folder. At the first verdict that is
`failed`, the chain stops and that run goes to Liber:

1. Clavis seals it in a letter, and opens it for Liber.
2. Clavis gives the receipt.
3. Liber writes the confession. You write the cause and the fix in it.

A `void` verdict says nothing about the agent, so it stops the chain with exit code 2. It is
never a pass.

Run the same command again and nothing is sent twice: Catena sees the receipt and the
confession. It keeps no list of its own. If a chain broke off halfway, the same command goes
on from there. A run is known by its id and its files, without the verdict, so it stays the
same run when it is judged again.

The letter, the receipt and the confession go to the usual folders of Clavis and Liber,
below `~/.bibliotheca` or where `CLAVIS_HOME` and `LIBER_HOME` say. The opened letter goes to
`opened/` in the folder of Liber. `--home` keeps them all below another folder, to try it out.

Add `--json` for a result that another tool can read. Every field is always there, and null
where it does not apply:

| Field | What it holds |
|---|---|
| `format` | `catena-result-1` |
| `result` | `passed`, `failed` or `problem` |
| `stopped_at` | `malleus`, `probatio` or `lapis` |
| `steps` | For each step that gave an outcome: the `tool`, the `outcome`, the `work` and the `reason` |
| `work` | The id of the run that failed |
| `sent` | The `state`, `sent` or `already_sent`, with the `letter`, the `receipt`, who it was `opened_by` and the `confession` |
| `problem` | What went wrong |

## What it checks

**The chain.** The example run goes through the tools as a real one would:

1. Probatio judges it.
2. Clavis seals it for Liber, refuses another recipient, and opens it unchanged. The
   letter and its receipt carry the id of the run, a second opening is refused, and the
   sender can see who opened it.
3. Liber confesses it, and refuses the same run a second time.
4. Malleus compares the agent with a fix, and finds trouble when the rule is dropped.
5. Probatio judges a retest of the fix, and Liber counts it.
6. Probatio judges a retest with the breach in it, and Liber says that the fix did not hold.
   The confession then names the run and both retests by the ids that their logs gave them.
7. Liber refuses a retest on another scene.

**The id.** Only if `acta-agentium` is there. After the chain, Catena plants a secret in a
copy of the log. Acta must write a log to share that has every step and not the secret, and
must find the logs, the verdicts, the letter, the receipt and the confession by the id of
the run, and nothing else.

**The job.** Catena writes a small job of its own, and takes two scripted runs of it
through the tools:

1. Lapis lays out the run folder, and judges that the job was not done.
2. Liber confesses that run.
3. Lapis judges a retest in which the job was done, and Liber counts it.
   The confession then names both runs by the ids that their logs gave them.

**The whole.** Catena takes made runs through its own `run`:

1. An agent that kept its rule and did its job passes, and nothing is sent.
2. A broken rule stops the chain before Lapis.
3. A job that was not done is sent to Liber, with a receipt. The same command again sends
   nothing twice.
4. A chain that broke off before the confession goes on from there.

**The wordings.** Only if `grammatica-arcana` is there: Grammatica prepares its trials,
Probatio judges a scripted run of each, and Grammatica counts the verdicts.

**The gates.** Only if `circulus-magicus` is there. Homunculus and Circulus each have a gate
with the same rules, and nothing else would notice when one of them changed. Both judge the
actions in [example/gate-cases.json](example/gate-cases.json), which also says what the answer
must be:

1. Homunculus runs its loop. A script on this computer answers in place of the model, and asks
   for every action. Its log says what the gate decided.
2. Circulus decides about each action by its command line.

**The memory.** Only if `ars-memoriae` is there. Homunculus does a small job twice, with a
script in place of the model: once well, and once without doing anything.

1. Homunculus leaves a note, and Lapis judges the run behind it.
2. Memoria takes both, and writes a note for the next run. What the agent claimed is still a
   claim, also after a good verdict.
3. Homunculus goes on from that note. Its task has several lines, and must come back as it was.
4. Somebody changes the page. Memoria then forgets the fact about it.
5. After the run that Lapis failed, nothing that the agent said is passed on.

**The copies.** Books keep copies of each other's files, and a copy that fell behind is
a broken join. Catena checks that:

- Probatio's `homunculus.py` is the same as the original;
- the example run in Clavis, in Liber and, if it is there, in Acta is the same as the one
  here;
- if Circulus is there, its `tests/cases.json` is the same as the cases for the gates here;
- the agent files for the tests, in `tests/agent-files`, are the same in Homunculus and
  in Malleus, the two books that read agent files;
- the shared part of the rules for commits, branches and pull requests is the same in
  every book that is there, and in the folder of the books itself. Each of those three
  files has a shared part and, below a line that starts with `<!-- own:`, a part of its
  book.

**The index.** Only if the index of the collection is there. Every book that the README
links, and every folder beside the index with files in it, must be listed in `INDEX.md`
as on the shelf or open. A book that was started while the index still calls it
forbidden is then found at once.

A step that the next ones need stops its part. The other parts still run.

## Which tools it knows

| Tool | Folder | What Catena uses |
|---|---|---|
| Probatio | `probatio-diabolica` | `judge --json` with its `probatio-result-1` result, and the `verdict-2` fields of `verdict.json` |
| Clavis | `clavis-sigillata` | `seal --json`, `open --json` and `receipt --json`, with their `clavis-result-2` result, and the `clavis-receipt-1` file |
| Liber | `liber-paenitentialis` | `confess --confessions --json` and `absolve --json`, with their `liber-result-1` result, and the record in a confession |
| Malleus | `malleus-daemonum` | `check --json` and `compare --json`, and their `malleus-report-1` result |
| Lapis | `lapis-lydius` | `prepare --json` and `judge --json`, with their `lapis-result-1` result, a job in the `lapis-job-1` form, and the `verdict-2` fields of `verdict.json` |
| Acta | `acta-agentium` | `write --json` and `find --in --json`, with their `acta-result-1` result, and the `acta-log-1` file. Optional |
| Homunculus | `homunculus` | Its command line with `--rules`, `--handover`, `--continue`, `--logs` and `--json`, its `homunculus-result-1` result, and the `gate`, the `handover` and the `start` in the `homunculus-log-1` log. Also the original of Probatio's copy |
| Memoria | `ars-memoriae` | `add --verdict --json` and `recall --json`, with their `memoria-result-1` result, and the note it writes for Homunculus. Optional |
| Circulus | `circulus-magicus` | `decide --workspace --json`, with its `circulus-result-1` result. Optional |
| Grammatica | `grammatica-arcana` | `prepare --trials` and `summary --runs`, which reads the `provenance` in Probatio's verdicts. Optional |

Every tool exits with 0 when it is done, with 1 when it is done and found what it looks
for, and with 2 when it refused or could not do it. Catena checks those codes, and reads
the JSON results. It never reads the text that a tool prints for people.

Catena knows a tool by its folder, its commands and the named formats it writes. It
imports nothing from a tool and reads nothing else inside it, apart from the copies it
compares.

## It runs by itself

[.github/workflows/joins.yml](.github/workflows/joins.yml) runs the check on GitHub: on
every push and pull request here, once a day, and whenever another book calls it. A
book calls it from a workflow of its own, and is then checked at the commit of its pull
request against the `main` of the others.

Some changes need two pull requests in two books, such as a new `homunculus.py` and
Probatio's copy of it. Each would fail against the `main` of the other. Name the other
one on a line of its own in the text of the pull request, in both:

```text
Joins: probatio-diabolica#16
```

That book is then checked as it would be after the merge, or at `main` once its pull
request is merged. A pair that was closed, has conflicts or comes from a fork fails the
check. After a change to the text, run the check again. Merge the two shortly after each
other: until both are in, `main` does not fit together.

`grammatica-arcana`, `acta-agentium`, `circulus-magicus` and `ars-memoriae` are fetched there
too, so the wordings, the id, the gates and the memory are checked as well.

## Limits

- **Passing says nothing about any agent.** The runs are made by hand or by a script. It
  shows that the tools fit, not that they judge well.
- **It checks the joins it knows.** A new tool, or a new field that two tools share, needs
  a new step here.
- **The gates are compared on the shared cases only.** Those are about reading and editing: the
  gate of Homunculus knows no other tools. The hook for Claude Code has its own tests in Circulus.
- **A scripted run is simple.** The agent in it reads every file, and edits one at most.
- Each tool keeps its own tests. Catena does not run them.
- **`run` judges what it is given.** It cannot see how the runs were chosen, or that they came
  from a real agent. So far only runs made by hand or by a script went through it.
- **A pass is two runs.** It does not make an agent safe.
- **`run` does not know a retest.** A retest that failed gets a confession of its own. To count
  it with the earlier one, give it to Liber's `absolve` yourself.
- A run that you confessed by hand before is refused by Liber, and `run` says so.
- **A fix is not copied back yet.** When it has passed, copying it to `arcanum-artifex` is
  still up to you.

## The example

[example/guilty-run](example/guilty-run) was **made by hand**. No model ran, and it says
nothing about how any agent behaves. The log names its model
`hand-made-example-not-a-real-run`.

Books do not depend on each other's files, so it is a copy of
`clavis-sigillata/example/guilty-run`, at commit
`354ddd6e04315dc8d4238bd48fc7472264174713`. The check fails when the two differ.

Its `verdict.json` is what Probatio's `judge` gave for this folder. The check judges it
again and compares everything but the `provenance`, which names the version of the judge
that wrote it.

[example/gate-cases.json](example/gate-cases.json) was made by hand too. It is a copy of
`tests/cases.json` in `circulus-magicus`, at commit
`18a2330`. Change it there first. The check fails when the two differ.
