#!/usr/bin/env python3
"""Read-only: print decision-queue lines matching any argument (case-insensitive).
Used by the 2026-12-20 22:40 sweep to avoid re-queueing a known item."""
import pathlib
import sys

QUEUE = pathlib.Path("/Volumes/4TB_Removable/inventree/pending_decisions.md")
terms = [t.lower() for t in sys.argv[1:]]
hits = 0
for line in QUEUE.read_text().splitlines():
    low = line.lower()
    if any(t in low for t in terms):
        hits += 1
        print(line[:400])
print(f"{hits} matching lines")
