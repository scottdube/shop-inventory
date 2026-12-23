"""SLN ALLECIN electrolytic kit (loc 870): SLN/Receiving -> L2-D4/Kits (Scott, 2026-12-23).
.save(), not .update(): update moves the FK and leaves the MPTT tree and pathstrings behind.
    itq run scripts/move_allecin_sln.py [--commit]"""
import os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from django.db import transaction
from stock.models import StockItem, StockLocation
with transaction.atomic():
    kits = StockLocation.objects.get(pk=463); loc = StockLocation.objects.get(pk=870)
    assert kits.pathstring == "SLN/Laser Area/L2/L2-D4/Kits" and loc.name == "Kit - ALLECIN 24-Value Electrolytic"
    loc.parent = kits
    loc.description = loc.description.replace("In Receiving until its drawer is known.", "In L2-D4 Kits since 2026-12-23 (Scott).")
    loc.save()
    loc = StockLocation.objects.get(pk=870)
    rows = StockItem.objects.filter(location=loc)
    assert loc.pathstring == kits.pathstring + "/" + loc.name and loc.level == kits.level + 1, loc.pathstring
    assert loc in StockLocation.objects.get(pk=463).get_descendants() and loc not in StockLocation.objects.get(pk=472).get_descendants()
    print(loc.pathstring, "|", loc.description, "|", rows.count(), "rows", sum(float(s.quantity) for s in rows), "pcs")
    if "--commit" not in sys.argv: transaction.set_rollback(True); print("DRY RUN")
