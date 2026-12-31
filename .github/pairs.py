"""Find the pull requests in other books that belong with this one.

A line such as `Joins: probatio-diabolica#16` in the text of a pull request names one.
The joins check then takes that book as it would be after the merge, and not its `main`.

Used by workflows/joins.yml. Exit codes: 0 when it is clear what to fetch, 2 when not.
"""

import json
import os
import re
import sys
import urllib.request

OWNER = "MarieLynneBlock"
BOOKS = [  # every book that joins.yml fetches
    "acta-agentium", "ars-memoriae", "bibliotheca", "catena-aurea", "circulus-magicus",
    "clavis-sigillata", "familiaris", "grammatica-arcana", "homunculus", "lapis-lydius",
    "liber-paenitentialis", "malleus-daemonum", "probatio-diabolica",
]


class PairError(Exception):
    """A pair is named, and it cannot be checked."""


def find_refs(book, number, fetch):
    """Return what to fetch for each paired book. A book that is not in it stays at `main`.

    `fetch(book, number)` returns a pull request as the GitHub API gives it.
    """
    refs, named = {}, set()
    for line in (fetch(book, number)["body"] or "").splitlines():
        if not line.startswith("Joins:"):
            continue
        match = re.fullmatch(r"Joins: ([a-z-]+)#([0-9]+)", line.strip())
        if not match or match[1] not in BOOKS:
            raise PairError(f"write it as `Joins: <book>#<number>`, with a book of the loop: {line!r}")
        other, pair = match[1], int(match[2])
        if other == book or other in named:
            raise PairError(f"{other} is this book itself, or is named twice")
        named.add(other)

        pull = fetch(other, pair)
        source = (pull["head"]["repo"] or {}).get("full_name")
        if pull["base"]["ref"] != "main" or source != f"{OWNER}/{other}":
            raise PairError(f"{other}#{pair} is not from a branch of {other} to its main")
        if pull["merged"]:
            continue  # it is on main already
        if pull["state"] != "open":
            raise PairError(f"{other}#{pair} was closed without a merge")
        if pull["mergeable"] is False:
            raise PairError(f"{other}#{pair} has conflicts with main")
        refs[other] = f"refs/pull/{pair}/merge"
    return refs


def fetch_pull(book, number):
    request = urllib.request.Request(
        f"https://api.github.com/repos/{OWNER}/{book}/pulls/{number}",
        headers={"Accept": "application/vnd.github+json",
                 "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def main():
    number = os.environ.get("PULL_REQUEST")
    if not number:
        print("Not a pull request: every other book at main.")
        return 0
    try:
        # Asked now and not read from the event: running a check again repeats the old event.
        refs = find_refs(os.environ["GITHUB_REPOSITORY"].split("/")[1], int(number), fetch_pull)
    except (PairError, OSError) as error:
        print(f"Problem: {error}", file=sys.stderr)
        return 2
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        for book, ref in refs.items():
            print(f"{book}={ref}", file=output)
            print(f"Checked together with {book}, {ref}")
    if not refs:
        print("No open pair: every other book at main.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
