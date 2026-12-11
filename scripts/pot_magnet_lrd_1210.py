"""Relieve the 2 pot magnets glued into the LRD test-lead rack.

Scott, 2026-12-10: the LRD count of 7 (2026-11-30) was taken BEFORE the LRD
rack's 2 magnets were glued, so LRD Cab3-D2 holds 5.

    itq run scripts/pot_magnet_lrd_1210.py            # dry run
    itq run scripts/pot_magnet_lrd_1210.py --commit
"""
import argparse, os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from django.contrib.auth.models import User
from stock.models import StockItem

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
a = ap.parse_args()

s = StockItem.objects.get(pk=1318)
print("row:", s.pk, s.part_id, s.location.pathstring, float(s.quantity))
if s.part_id != 1551 or float(s.quantity) != 7:
    sys.exit("refusing: row is not part 1551 at 7 (already relieved?)")
if not a.commit:
    print("DRY RUN: would take 2, leaving 5")
    sys.exit(0)
user = User.objects.filter(is_superuser=True).order_by("pk").first()
s.take_stock(2, user, notes="2 glued into the LRD test-lead rack (on the bench by 2026-12-05); "
             "the 2026-11-30 count of 7 predates the glue-up (Scott, 2026-12-10)")
s = StockItem.objects.get(pk=1318)
print("READBACK:", s.pk, float(s.quantity))
