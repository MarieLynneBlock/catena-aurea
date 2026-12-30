# Catena Aurea

The full instructions are in [AGENTS.md](../AGENTS.md). Read that file before
you start, unless it is already in your context. It lists which file in
[instructions/](instructions/) to read for each task.

The critical rules, for tools that cannot open it:

- This book has its own git repository and GitHub remote. Commit and push from this
  folder only, and never add it to the parent `bibliotheca` repository.
- Catena runs other tools by their command lines only. Never import from another book,
  and never write inside one.
- No run with a real model. `example/guilty-run` and every scripted run are made
  without one, and are never real runs.
- A failed step is a finding. Do not weaken a step to make the check pass.
- Never say that the loop works. Say that the tools fit together.
- Do not run `git init`, commit or push unless asked. No AI attribution in commits
  or pull requests.
- Check: `uv run -m unittest discover tests`
