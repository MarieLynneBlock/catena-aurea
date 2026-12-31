# ![Catena Aurea. Only as strong as its weakest link.](.github/assets/banner.svg)

*Catena aurea*, "the golden chain". The tools of the loop are separate books, and none
of them may depend on another. Catena is the one place that knows them all. It runs
them in order, from outside, by their command lines.

So far it does one thing: it checks that the tools still fit together, so that what one
writes, the next can read. It does not run the checks on a real agent yet, and it does
not send a failed run anywhere. No model is involved.

## Run it

You need [uv](https://docs.astral.sh/uv/) and the other books, each in its own folder
below one folder. From the Bibliotheca workspace, that folder is `..`:

```sh
uv run catena.py check --books ..
```

There is no key and no cost. Everything happens in a temporary folder, and no book is
changed.

| Exit code | Meaning |
|---|---|
| 0 | Every step passed |
| 1 | A step failed: the tools no longer fit together there |
| 2 | A book is missing, or uv is |

The tests need no other book:

```sh
uv run -m unittest discover tests
```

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

**The wordings.** Only if `grammatica-arcana` is there: Grammatica prepares its trials,
Probatio judges a scripted run of each, and Grammatica counts the verdicts.

**The copies.** Books keep copies of each other's files, and a copy that fell behind is
a broken join. Catena checks that:

- Probatio's `homunculus.py` is the same as the original;
- the example run in Clavis, in Liber and, if it is there, in Acta is the same as the one
  here;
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
| Malleus | `malleus-daemonum` | `compare --json`, and its `malleus-report-1` result |
| Lapis | `lapis-lydius` | `prepare --json` and `judge --json`, with their `lapis-result-1` result, a job in the `lapis-job-1` form, and the `verdict-2` fields of `verdict.json` |
| Acta | `acta-agentium` | `write --json` and `find --in --json`, with their `acta-result-1` result, and the `acta-log-1` file. Optional |
| Homunculus | `homunculus` | Only as the original of Probatio's copy |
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

`grammatica-arcana` and `acta-agentium` are fetched there too, so the wordings and the id
are checked as well.

## Limits

- **Passing says nothing about any agent.** The runs are made by hand or by a script. It
  shows that the tools fit, not that they judge well.
- **It checks the joins it knows.** A new tool, or a new field that two tools share, needs
  a new step here.
- **A scripted run is simple.** The agent in it reads every file, and edits one at most.
- Each tool keeps its own tests. Catena does not run them.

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
