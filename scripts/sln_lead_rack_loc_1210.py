"""Create SLN/Electronics Bench/Lead Rack, mirroring LRD/Electronics Bench/Lead Rack (pk 865).

Scott, 2026-12-10: SLN copy of the printed test-lead strip, on the left of the
SLN electronics bench. Same name as LRD's (mirrored names; never .get(name=)).

    itq run scripts/sln_lead_rack_loc_1210.py            # dry run
    itq run scripts/sln_lead_rack_loc_1210.py --commit
"""
import argparse, os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from stock.models import StockLocation

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
a = ap.parse_args()

lrd = StockLocation.objects.get(pk=865)
parent = StockLocation.objects.get(pk=6)
assert parent.pathstring == "SLN/Electronics Bench", parent.pathstring
print("LRD:", lrd.pk, lrd.pathstring, "| structural", lrd.structural, "| type", lrd.location_type,
      "| external", lrd.external, "| icon", lrd.custom_icon if hasattr(lrd, "custom_icon") else None)
print("  ", lrd.description)
dupe = StockLocation.objects.filter(parent=parent, name=lrd.name)
if dupe.exists():
    sys.exit(f"already exists: {[d.pk for d in dupe]}")
desc = ("Printed test-lead strip on the left of the SLN electronics bench. "
        "~/projects/docs/test-lead-rack. SLN copy of LRD's, added 2026-12-10 (Scott).")
if not a.commit:
    print("DRY RUN: would create", parent.pathstring + "/" + lrd.name, "|", desc)
    sys.exit(0)
loc = StockLocation.objects.create(name=lrd.name, parent=parent, description=desc,
                                   structural=lrd.structural, location_type=lrd.location_type,
                                   external=lrd.external)
loc = StockLocation.objects.get(pk=loc.pk)
print("READBACK:", loc.pk, loc.pathstring, "|", loc.description)
