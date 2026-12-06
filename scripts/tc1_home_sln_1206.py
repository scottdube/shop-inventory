"""TC1 component tester (part 1500) goes to SLN on the 2026-12-06 trip and stays there.

Scott, 2026-12-06: "that's going to New Hampshire with me on this trip, and I think
it will be left there. Put it with the other debug tools."

The debug-tools drawer at SLN is MC-T2 (pk 431): OpenScope MZ, GME ESR tester,
USB-CAN FD adapter, logic analyzer homed there. So:
  - part default_location -> MC-T2 now (the HOME is decided; that is a fact today)
  - stock row 1242 STAYS at LRD Cab4-D4 until it is physically in MC-T2.
    Moving it now would claim it is already in NH (an earmark is a note about the
    future, a location is a claim about the present). A note on the stock row says
    where it is going.
Not trip.py: that tracks tools that come BACK. Not florida.py: that is LRD-bound.

    itq run scripts/tc1_home_sln_1206.py [--commit]
"""
import os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from common.models import Note  # noqa: E402
from part.models import Part  # noqa: E402
from stock.models import StockItem, StockLocation  # noqa: E402

commit = "--commit" in sys.argv
PART, STOCK, HOME = 1500, 1242, 431
p = Part.objects.get(pk=PART)
s = StockItem.objects.get(pk=STOCK)
home = StockLocation.objects.get(pk=HOME)
assert s.part_id == p.pk and home.pathstring == "SLN/Mobile Cart/MC-T2", (s.part_id, home.pathstring)
print(f"part {p.pk} {p.name}\n  default {p.default_location.pathstring} -> {home.pathstring}")
print(f"stock {s.pk} stays at {s.location.pathstring} until it lands")
NOTE = ("<p>2026-12-06 (Scott): travels to New Hampshire on the 12-06 trip and STAYS there, "
        "with the other debug tools in SLN/Mobile Cart/MC-T2. Home set to MC-T2 that day; this stock "
        "row stays at LRD Cab4-D4 until it is physically in MC-T2, then move it there.</p>")
if not commit:
    print("DRY RUN (pass --commit)")
    sys.exit()
p.default_location = home
p.save()
Note.objects.create(content_object=s, title="Going to SLN", primary=False, content=NOTE)
p, s = Part.objects.get(pk=PART), StockItem.objects.get(pk=STOCK)
ok = p.default_location_id == HOME and s.location.pathstring == "LRD/Countertop Wall/Cab4/Cab4-D4"
print(f"read back: default={p.default_location.pathstring} stock@{s.location.pathstring}")
print("ALL VERIFIED" if ok else "NOT VERIFIED")
