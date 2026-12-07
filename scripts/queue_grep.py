"""Print decision-queue lines matching any of the given terms (case-insensitive).

Read-only. Exists so a sweep can ask "is this already queued?" in the one
sanctioned command shape (`itq run scripts/queue_grep.py term ...`) instead of a
grep against a path that only exists on the Mini.
"""
import sys

PATH = "/Volumes/4TB_Removable/inventree/pending_decisions.md"
terms = [t.lower() for t in sys.argv[1:]]
for n, ln in enumerate(open(PATH), 1):
    low = ln.lower()
    hit = [t for t in terms if t in low]
    if hit:
        print(f"{n}: [{','.join(hit)}] {ln.rstrip()[:400]}")
print("terms:", terms)
