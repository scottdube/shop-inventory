"""Case-insensitive search of pending_decisions.md lines (read-only).

Usage: itq run scripts/queue_grep.py <term> [<term> ...]
Prints every line containing any term, with its open/closed state, so a sweep
can check whether a candidate is already queued before adding a duplicate.
"""

import pathlib
import sys

QUEUE = pathlib.Path("/Volumes/4TB_Removable/inventree/pending_decisions.md")


def main() -> None:
    terms = [t.lower() for t in sys.argv[1:]]
    if not terms:
        print("usage: queue_grep.py <term> [...]")
        return
    if not QUEUE.exists():
        print(f"MISSING: {QUEUE}")
        return
    hits = 0
    for n, line in enumerate(QUEUE.read_text().splitlines(), 1):
        low = line.lower()
        if any(t in low for t in terms):
            hits += 1
            print(f"{n}: {line[:400]}")
    print(f"-- {hits} matching lines for {terms}")


if __name__ == "__main__":
    main()
