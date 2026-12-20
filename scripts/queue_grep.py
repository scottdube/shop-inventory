"""Read-only: print decision-queue and journal lines matching any given term.

Why: unattended sweeps need to ask "is this sender already queued or already
ruled on?" before adding a decision, and the queue file lives on the Mini
(reached only through itq). decide.py dedupes on the exact key only, so a
sender queued under a different key would be re-asked.

  itq run scripts/queue_grep.py barclays intuit
"""
import sys

FILES = [
    "/Volumes/4TB_Removable/inventree/pending_decisions.md",
    "/Volumes/4TB_Removable/inventree/enrich_progress.md",
]
terms = [t.lower() for t in sys.argv[1:]]
for path in FILES:
    try:
        lines = open(path, errors="replace").read().splitlines()
    except OSError as e:
        print(f"!! {path}: {e}")
        continue
    hits = [(i, ln) for i, ln in enumerate(lines, 1)
            if any(t in ln.lower() for t in terms)]
    print(f"-- {path}: {len(hits)} hit(s)")
    for i, ln in hits[-15:]:
        print(f"{i}: {ln[:400]}")
