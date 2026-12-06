"""KAIWEETS multimeter (part 248) is SLN's multimeter (Scott, 2026-12-06: "yes, the KAIWEETS is at SLN").

The part had no stock row at all. Drawer not given, so the row goes on the bare
SLN root ("at SLN, drawer not recorded"), and the part's default_location, which
WAS the bare SLN root, is cleared: a site root is never a home (location policy
rule 3; rule 4, no home yet = leave it empty). Scott is at SLN from 2026-12-07;
the drawer gets set when he says where it is.

    itq run scripts/kaiweets_sln_1206.py [--commit]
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
p = Part.objects.get(pk=248)
sln = StockLocation.objects.get(pathstring="SLN")
assert "KAIWEETS" in p.name and not StockItem.objects.filter(part=p).exists()
print(f"part 248 default {p.default_location.pathstring if p.default_location else None} -> (empty); add 1 @ SLN")
if not commit:
    print("DRY RUN (pass --commit)")
    sys.exit()
u = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
SRC = ("Scott, 2026-12-06: SLN's multimeter (one at each site; LRD's is the Klein CL220, part 1554). "
       "Drawer not recorded; set it when known. Price not recorded.")
Part.objects.filter(pk=248).update(default_location=None)
s = StockItem(part=p, location=sln, quantity=1)
s.save()
Note.objects.create(content_object=s, title="Source", primary=True, content=f"<p>{SRC}</p>")
s.add_tracking_entry(StockHistoryCode.CREATED, u, deltas={"quantity": 1.0}, notes=SRC)
p, s = Part.objects.get(pk=248), StockItem.objects.get(pk=s.pk)
ok = p.default_location_id is None and s.location_id == sln.pk and s.quantity == 1
print(f"read back: default={p.default_location} | stock {s.pk} x{s.quantity:g} @ {s.location.pathstring}")
print("ALL VERIFIED" if ok else "NOT VERIFIED")
