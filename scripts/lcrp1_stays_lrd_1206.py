"""FNIRSI LCR-P1 (part 1056) stays at LRD for good (Scott, 2026-12-06: "yes").

The TC1 component tester (part 1500) goes to SLN MC-T2 to stay, so each site has a
component tester; per the test-gear rule (TECHNIQUES.md, "one at each site") the
LCR-P1 stops commuting. Removes the commutes metadata + tag the way
`trip.py unmark` does, adds a note, reads back.

    itq run scripts/lcrp1_stays_lrd_1206.py [--commit]
"""
import os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from common.models import Note  # noqa: E402
from stock.models import StockItem  # noqa: E402

commit = "--commit" in sys.argv
rows = list(StockItem.objects.filter(part_id=1056))
assert len(rows) == 1, [r.pk for r in rows]
s = rows[0]
print(f"stock {s.pk} {s.part.name[:50]} @ {s.location.pathstring} commutes={'commutes' in (s.metadata or {})}")
NOTE = ("<p>2026-12-06 (Scott): STAYS AT LRD for good; no longer a commuting tool. SLN's component "
        "tester is the TC1 (part 1500), which went north to stay in MC-T2 the same day.</p>")
if not commit:
    print("DRY RUN (pass --commit)")
    sys.exit()
meta = dict(s.metadata or {})
meta.pop("commutes", None)
StockItem.objects.filter(pk=s.pk).update(metadata=meta)
s = StockItem.objects.get(pk=s.pk)
s.tags.remove("commutes")
Note.objects.create(content_object=s, title="Stays at LRD", primary=False, content=NOTE)
s = StockItem.objects.get(pk=s.pk)
ok = "commutes" not in (s.metadata or {}) and "commutes" not in [t.name for t in s.tags.all()]
print(f"read back: metadata={s.metadata} tags={[t.name for t in s.tags.all()]}")
print("ALL VERIFIED" if ok else "NOT VERIFIED")
