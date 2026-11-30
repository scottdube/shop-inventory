"""Park Scott's 2026-11-30 magnet counts on the parts until they have a home.

The counts are tallied (Scott counted them at LRD), but no location was given,
and a stock row needs one. Rather than invent a location or lose the numbers,
they go on the part notes; the stock rows are made (with a stocktake date, not
[ESTIMATE]) once a home is named. See magnets_1130.py.
"""
import os, sys
import django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from part.models import Part  # noqa: E402
from plugins.notes_compat import note_append, note_text  # noqa: E402

COUNTS = {1549: 56, 1550: 12, 1551: 7}
for pk, n in COUNTS.items():
    p = Part.objects.get(pk=pk)
    line = (f"2026-11-30: Scott counted {n} on hand at LRD (tallied, not estimated). "
            "No stock row yet: no home named. Amazon order 113-0521512-7052268, 2026-03-01.")
    if line not in (note_text(p) or ""):
        note_append(p, line)
    assert line in (note_text(Part.objects.get(pk=pk)) or ""), f"note on {pk} did not stick"
    print(pk, p.name, "->", n, "note verified")
