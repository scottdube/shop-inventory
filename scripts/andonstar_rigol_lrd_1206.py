"""Rigol DHO914 (stock 1106) and Andonstar AD249S-M (stock 1107) at LRD (Scott, 2026-12-06).

Both travelled to LRD in October and were never landed; InvenTree still had them
on the SLN Electronics Bench. Scott: both on the LRD Electronics Bench.
  - Rigol: landed with `trip.py land 1106 "LRD:Electronics Bench"`; still commutes,
    back to SLN in spring. Nothing else changes.
  - Andonstar: landed the same way, then `trip.py unmark 1107`: it stays at LRD for
    good. This script moves its part home (195) to LRD/Electronics Bench, adds a
    note, and reads both rows back.

    itq run scripts/andonstar_rigol_lrd_1206.py [--commit]
"""
import os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from common.models import Note  # noqa: E402
from part.models import Part  # noqa: E402
from stock.models import StockItem, StockLocation  # noqa: E402

commit = "--commit" in sys.argv
bench = StockLocation.objects.get(pathstring="LRD/Electronics Bench")
a, r = StockItem.objects.get(pk=1107), StockItem.objects.get(pk=1106)
assert a.part_id == 195 and r.part_id == 481
p = Part.objects.get(pk=195)
print(f"Andonstar part default {p.default_location.pathstring if p.default_location else None} -> {bench.pathstring}")
NOTE = ("<p>2026-12-06 (Scott): STAYS AT LRD for good, on the LRD Electronics Bench; no longer a "
        "commuting tool. It came south in October and was not landed until 2026-12-06, so the record "
        "showed it at SLN until then. SLN has no microscope now (see docs/test-gear-shopping-list.md).</p>")
if not commit:
    print("DRY RUN (pass --commit)")
    sys.exit()
Part.objects.filter(pk=195).update(default_location=bench)
Note.objects.create(content_object=a, title="Stays at LRD", primary=False, content=NOTE)
a, r, p = StockItem.objects.get(pk=1107), StockItem.objects.get(pk=1106), Part.objects.get(pk=195)
ok = (a.location_id == bench.pk and "commutes" not in (a.metadata or {}) and p.default_location_id == bench.pk
      and r.location_id == bench.pk and "commutes" in (r.metadata or {}))
print(f"read back: Andonstar @{a.location.pathstring} commutes={'commutes' in (a.metadata or {})} "
      f"default={p.default_location.pathstring} | Rigol @{r.location.pathstring} "
      f"home={(r.metadata or {}).get('commutes', {}).get('home_path')}")
print("ALL VERIFIED" if ok else "NOT VERIFIED")
