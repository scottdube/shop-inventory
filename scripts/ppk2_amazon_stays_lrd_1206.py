"""Amazon PPK2 (stock 797) stays at LRD for good (Scott, 2026-12-06).

Its commute rested on "no second one, and not cheap to duplicate"; the $70
Marketplace unit (stock 1355) now lives at SLN MC-T2, so each site has one.
Commute metadata removed with `trip.py unmark 797`; this script adds the note
saying why and reads both rows back.

    itq run scripts/ppk2_amazon_stays_lrd_1206.py [--commit]
"""
import os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from common.models import Note  # noqa: E402
from stock.models import StockItem  # noqa: E402

commit = "--commit" in sys.argv
s = StockItem.objects.get(pk=797)
assert s.part_id == 1184
print(f"stock 797 @ {s.location.pathstring}, commutes={'commutes' in (s.metadata or {})}")
NOTE = ("<p>2026-12-06 (Scott): STAYS AT LRD for good; no longer a commuting tool. The second PPK2 "
        "(stock 1355, Facebook Marketplace, $70) lives at SLN MC-T2, so the old reason for carrying this "
        "one (\"no second one\") is gone.</p>")
if not commit:
    print("DRY RUN (pass --commit)")
    sys.exit()
Note.objects.create(content_object=s, title="Stays at LRD", primary=False, content=NOTE)
s = StockItem.objects.get(pk=797)
ok = "commutes" not in (s.metadata or {}) and "commutes" not in [t.name for t in s.tags.all()]
print(f"read back: metadata={s.metadata} tags={[t.name for t in s.tags.all()]}")
print("ALL VERIFIED" if ok else "NOT VERIFIED")
