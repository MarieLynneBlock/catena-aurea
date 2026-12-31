# Catena Aurea

Read [README.md](README.md) first, then [catena.py](catena.py). The code is one file:
running a tool, the chain itself, a run without a model, the id, the chain, the job, the whole,
the wordings, the gates, the memory, the copies, the command line.

## Always

- Catena runs other tools by their command lines only. Never import from another book,
  and never read a file inside one, apart from the copies that are compared.
- Never write inside another book. `check` does everything in a temporary folder. If a tool
  can only write in its own folder, ask for an option in that tool.
- `run` lets the tools write in their home folders, which hold private things. Give `--home`
  when you try it, and do not run it without unless asked.
- `run` starts no agent. What is void, unreadable or contradicts itself is a problem, and
  never a pass.
- A run is sent once. The receipt and the confession say so: keep no list beside them.
- A change to the fields of the JSON result needs a new `format` name.
- The folder with the other books comes from `--books`. Never assume where it is.
- Rely on a tool's named formats and exit codes, not on the text it prints for people.
  Where a step still reads such text, say so in a comment.
- No run with a real model. This book costs nothing to run. Ask before that changes.
- The gates and the memory run the loop of Homunculus with a script on this computer in place
  of the model. Keep the made-up address and key there: without them it could reach a real one.
- `example/guilty-run` and every scripted run are made without a model. Never present
  one as a real run, and never count one.
- Never say that the loop works, or that an agent is safe. Say that the tools fit
  together.
- A failed step is a finding. Do not weaken or remove a step to make the check pass:
  report it, and fix the tool or ask.
- A new step needs a test here that does not need another book.
- When a tool changes its commands or a named format, change the table in the README too.
- Keep it one code file that can be read in one sitting, and no dependency without asking.
- Out of scope unless asked: running a real agent, copying a fix to another book, a dashboard.
- Nothing may depend on one tool for agents: no hooks, slash commands or settings that
  only Claude Code or only Copilot understands.
- Use British spelling in prose. Plain names in the code: the Latin belongs in the README.
- This book has its own git repository and GitHub remote. Commit and push from this
  folder only, and never add it to the parent `bibliotheca` repository.
- Do not run `git init`, commit or push unless asked.
- Check: `uv run -m unittest discover tests`, and `uv run catena.py check --books ..`
  when the other books are there.

## Before you

Read the file for the task first. Not every tool loads these by itself.

| Before you | Read |
|---|---|
| Commit | [commits.instructions.md](.github/instructions/commits.instructions.md) |
| Create a branch | [branches.instructions.md](.github/instructions/branches.instructions.md) |
| Open or edit a pull request | [pull-requests.instructions.md](.github/instructions/pull-requests.instructions.md) |

The paths start at this book's root, the folder that holds `catena.py`.

## About these files

Edit this file first. `.claude/CLAUDE.md` is a symlink to it, for Claude Code.
`.github/copilot-instructions.md` points here and repeats the critical rules, for
Copilot tools that do not read `AGENTS.md`. Rules for one topic go in
`.github/instructions/`, with a row in the table above.
