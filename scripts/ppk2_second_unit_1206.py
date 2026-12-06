"""Second Nordic PPK2 (part 1184): bought on Facebook Marketplace, never catalogued.

Scott, 2026-12-06: "I'm also taking the PPK2 that I bought off of Facebook
Marketplace to New Hampshire, and it will be left there as well." Asked whether it
was the Amazon unit (stock 797): "Second unit". Nothing in InvenTree, docs or
memory mentioned it -- a Marketplace buy leaves no order email, so the sweep
cannot see it by construction.

New stock row, same part (a different location, so not a merge case):
  - location LRD/Receiving: it is in Florida until the trip and its drawer was not
    given; Receiving = "here, not put away". Move to SLN MC-T2 when it lands.
  - price NOT RECORDED (not given; never invent one).
  - not a commuting tool: it stays at SLN. The Amazon unit's commute metadata is
    left alone -- whether it now stays at LRD is Scott's call.

    itq run scripts/ppk2_second_unit_1206.py [--commit]
"""
import os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from django.contrib.auth import get_user_model  # noqa: E402
from common.models import Note  # noqa: E402
from InvenTree.status_codes import StockHistoryCode  # noqa: E402
from part.models import Part  # noqa: E402
from stock.models import StockItem, StockLocation  # noqa: E402

commit = "--commit" in sys.argv
p = Part.objects.get(pk=1184)
assert "PPK2" in p.name, p.name
loc = StockLocation.objects.get(pathstring="LRD/Receiving")
rows = list(StockItem.objects.filter(part=p))
print(f"part {p.pk} {p.name}; existing rows: " + ", ".join(f"{s.pk}@{s.location.pathstring}" for s in rows))
assert len(rows) == 1 and rows[0].pk == 797, "expected only the Amazon unit"
print(f"would add 1 at {loc.pathstring}, price not recorded")
SRC = ("<p>SECOND PPK2. Bought by Scott on Facebook Marketplace (date and price not recorded; "
       "not given 2026-12-06). Not the Amazon unit (stock 797). Never catalogued: a Marketplace buy "
       "leaves no order email, so the purchase sweep never saw it.</p>"
       "<p>2026-12-06 (Scott): goes to New Hampshire on the 12-06 trip and STAYS there, with the debug "
       "tools in SLN/Mobile Cart/MC-T2. Sits in LRD/Receiving here only because its Florida drawer was "
       "not given; move it to MC-T2 when it lands. Not a commuting tool.</p>")
if not commit:
    print("DRY RUN (pass --commit)")
    sys.exit()
u = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
s = StockItem(part=p, location=loc, quantity=1)
s.save()
Note.objects.create(content_object=s, title="Source", primary=True, content=SRC)
s.add_tracking_entry(StockHistoryCode.CREATED, u, deltas={"quantity": 1.0},
                     notes="Second PPK2, Facebook Marketplace; going to SLN MC-T2 (Scott 2026-12-06)")
s = StockItem.objects.get(pk=s.pk)
ok = s.part_id == 1184 and s.location_id == loc.pk and s.quantity == 1 and not s.purchase_price
print(f"read back: stock {s.pk} x{s.quantity:g} @ {s.location.pathstring} price={s.purchase_price}")
print("ALL VERIFIED" if ok else "NOT VERIFIED")
