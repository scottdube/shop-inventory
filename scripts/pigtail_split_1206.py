"""Split the PO-0305 USB-A pigtails (part 1542, 4 pcs at bare LRD) per Scott 2026-12-06:
1 LRD electronics bench, 1 going to SLN (Scott's Backpack until landed), 2 in the USB tub on Cab5-S4."""
import os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from django.contrib.auth import get_user_model
from part.models import Part
from stock.models import StockItem, StockLocation
commit = "--commit" in sys.argv
user = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
p = Part.objects.get(pk=1542)
si = StockItem.objects.get(pk=1334)
assert si.part_id == 1542 and float(si.quantity) == 4 and si.location.pathstring == "LRD", (si.quantity, si.location)
shelf = StockLocation.objects.get(pk=645)
bench = StockLocation.objects.get(pk=823)
pack = StockLocation.objects.get(pk=864)
tub = StockLocation.objects.filter(parent=shelf, name="USB Tub").first()
print("tub exists" if tub else "will create LRD/Countertop Wall/Cab5/Cab5-S4/USB Tub")
if not commit:
    print("dry run: 1 -> bench, 1 -> backpack (SLN-bound), 2 -> tub; default_location -> tub"); sys.exit()
if not tub:
    tub = StockLocation.objects.create(parent=shelf, name="USB Tub",
        description="Tub of USB cables and leads on Cab5 shelf 4. Created 2026-12-06 for the PO-0305 USB-A pigtails (Scott: 'the usb tub in cab5s4').")
si.move(bench, "Split 2026-12-06 (Scott): 1 at the LRD electronics bench", user, quantity=1)
si.refresh_from_db()
si.move(pack, "Split 2026-12-06 (Scott): 1 going to SLN with Scott; land it on arrival", user, quantity=1)
si.refresh_from_db()
si.move(tub, "Split 2026-12-06 (Scott): the balance in the USB tub, Cab5-S4", user)
Part.objects.filter(pk=1542).update(default_location=tub)
print("--- read back")
for r in StockItem.objects.filter(part_id=1542):
    print(f"SI #{r.pk} qty={r.quantity} loc={r.location and r.location.pathstring}")
print("default_location:", Part.objects.get(pk=1542).default_location.pathstring)
