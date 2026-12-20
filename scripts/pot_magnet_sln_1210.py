"""Seed the SLN pack of LOVIMAG pot magnets and relieve the 2 glued into the SLN lead rack.

Scott, 2026-12-10: printed a second test-lead rack for SLN, glued in 2 pot
magnets like the LRD one, 5 left, kept on WS2 shelf 3. The SLN pack was never
in InvenTree: Amazon order 114-6953561-5009859, shipped to Dover Aug 2025
(shipping email only; shipment total $19.99, no order-confirmation email found,
so no unit price is booked). Seeded as 7 (5 counted + 2 used today) so the
removal leaves a tracking entry instead of a bare 5.

    itq run scripts/pot_magnet_sln_1210.py            # dry run
    itq run scripts/pot_magnet_sln_1210.py --commit
"""
import argparse, os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from django.contrib.auth.models import User
from part.models import Part
from stock.models import StockItem, StockLocation
from common.models import Note

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
a = ap.parse_args()

PART, LOC, LEFT, USED = 1551, 455, 5, 2
part = Part.objects.get(pk=PART)
loc = StockLocation.objects.get(pk=LOC)
user = User.objects.filter(is_superuser=True).order_by("pk").first()
existing = StockItem.objects.filter(part=part, location=loc)
print("part:", part.pk, part.name)
print("location:", loc.pk, loc.pathstring)
print("existing rows here:", [(s.pk, float(s.quantity)) for s in existing])
# Re-runnable: the first --commit created the row (InvenTree logs its own
# "created" entry) and then died on add_tracking_entry, which wants an enum,
# not an int. Pick that row up rather than make a second one.
if existing.count() > 1 or (existing.exists() and float(existing[0].quantity) != LEFT + USED):
    sys.exit("refusing: unexpected row(s) here; check by hand")
if not a.commit:
    print(f"DRY RUN: would create {LEFT + USED} then take {USED}, leaving {LEFT}")
    sys.exit(0)

s = existing.first() or StockItem.objects.create(part=part, location=loc, quantity=LEFT + USED)
Note.objects.create(
    model_type_id=Note.objects.get(pk=2767).model_type_id, model_id=s.pk, primary=True,
    title="Note",
    content="<p>SLN pack. Source: Amazon order 114-6953561-5009859, shipped to Dover "
            "Aug 2025 (shipping email; shipment total $19.99, unit price not booked). "
            "2026-12-10 (Scott): 2 glued into the SLN test-lead rack, 5 left on WS2-S3.</p>")
s.take_stock(USED, user, notes="2 glued into the SLN test-lead rack (Scott, 2026-12-10); "
             "same mount as the LRD rack, ~/projects/docs/test-lead-rack")

s = StockItem.objects.get(pk=s.pk)  # re-read: .save() has written nothing before
print("READBACK:", s.pk, s.location.pathstring, float(s.quantity))
print("notes:", [n.content for n in Note.objects.filter(model_type_id=s and Note.objects.get(pk=2767).model_type_id, model_id=s.pk)])
print("part total:", float(Part.objects.get(pk=PART).total_stock))
