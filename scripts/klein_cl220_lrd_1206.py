"""Klein Tools CL220 clamp meter: LRD's multimeter, in LRD BL-D3 (Scott, 2026-12-06).

Scott sent a photo: "This is the multimeter I have in Lake Ridge Drive. It's in BL3."
BL3 = LRD/Electronics Bench/BL/BL-D3 (pk 853; the LRD bench pedestals are BL-D1..5).
Duplicate check: no Klein / CL220 part; the only multimeter part is the KAIWEETS
(part 248), read here and left alone. Identity from the photo (face markings);
price and date not given, so not recorded. AC current only: the dial has
2/20A~ and 200/400A~, no DC amps, so it does NOT replace the UT210E (AC+DC clamp)
on the LRD shopping list.

    itq push <photo> /tmp/cl220.jpg            (upright, rotated 90 deg CW)
    itq run scripts/klein_cl220_lrd_1206.py [--commit]
"""
import os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from django.contrib.auth import get_user_model  # noqa: E402
from django.core.files.base import ContentFile  # noqa: E402
from django.db.models import Q  # noqa: E402
from common.models import Attachment, Note  # noqa: E402
from InvenTree.status_codes import StockHistoryCode  # noqa: E402
from part.models import Part, PartCategory  # noqa: E402
from stock.models import StockItem, StockLocation  # noqa: E402

commit = "--commit" in sys.argv
NAME = "Klein Tools CL220 Clamp Meter, 400A AC, True RMS, multimeter"
DESC = ("Klein Tools CL220 digital clamp meter: 400 A AC clamp, True RMS, 2000 counts, CAT III 600 V. "
        "Dial: OFF, V~, V DC, 200/400A~, 2/20A~, continuity, ohms, temperature F/C; NCV on SEL; MAX, "
        "RANGE, backlight. AC current only (no DC amps). Leads in COM and V-ohm jacks.")
loc = StockLocation.objects.get(pk=853)
cat = PartCategory.objects.get(pathstring="Equipment/Test Equipment")
assert loc.pathstring == "LRD/Electronics Bench/BL/BL-D3", loc.pathstring
dups = list(Part.objects.filter(Q(name__icontains="CL220") | Q(name__icontains="Klein")))
assert not dups, dups
k = Part.objects.get(pk=248)
print(f"KAIWEETS part 248: {k.name[:80]} | default={k.default_location}")
for s in StockItem.objects.filter(part=k):
    print(f"   stock {s.pk} qty={s.quantity:g} @ {s.location.pathstring if s.location else None}")
print(f"would create '{NAME}' in {cat.pathstring}, 1 @ {loc.pathstring}, home there, photo, no price")
if not commit:
    print("DRY RUN (pass --commit)")
    sys.exit()
u = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
SRC = "Scott, 2026-12-06: LRD's multimeter, in BL3. Identified from his photo. Price and purchase date not recorded."
p = Part(name=NAME, description=DESC[:250], category=cat, default_location=loc, component=False,
         purchaseable=True, keywords="Klein CL220 clamp meter multimeter DMM True RMS NCV temperature")
p.save()
Note.objects.create(content_object=p, title="Source", primary=True, content=f"<p>{DESC}</p><p>{SRC}</p>")
s = StockItem(part=p, location=loc, quantity=1)
s.save()
Note.objects.create(content_object=s, title="Source", primary=True, content=f"<p>{SRC}</p>")
s.add_tracking_entry(StockHistoryCode.CREATED, u, deltas={"quantity": 1.0}, notes=f"Into {loc.name}. {SRC}")
data = open("/tmp/cl220.jpg", "rb").read()
for mt, pk in (("stockitem", s.pk), ("part", p.pk)):
    a = Attachment(model_type=mt, model_id=pk, comment="Scott's photo 2026-12-06, LRD", upload_user=u)
    a.attachment.save("klein-cl220.jpg", ContentFile(data), save=True)
p.image.save("klein-cl220.jpg", ContentFile(data), save=True)
p, s = Part.objects.get(pk=p.pk), StockItem.objects.get(pk=s.pk)
ok = s.quantity == 1 and s.location_id == loc.pk and p.default_location_id == loc.pk and bool(p.image)
print(f"read back: part {p.pk} img={bool(p.image)} default={p.default_location.pathstring} | stock {s.pk} x{s.quantity:g} @ {s.location.pathstring}")
print("ALL VERIFIED" if ok else "NOT VERIFIED")
