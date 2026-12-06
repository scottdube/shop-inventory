"""Test equipment by site: which instruments exist at SLN only, LRD only, or both.

Scott, 2026-12-06: test equipment is to be bought for BOTH sites over time, so
nothing has to commute. "SLN only" / "LRD only" rows are the slow shopping list;
C marks a tool still tracked by trip.py as commuting. Matches the test
categories PLUS a name regex, because a lot of test gear is filed elsewhere
(OpenScope under Prototyping, the ESR meter under Capacitors, the clamp meter
under Semiconductors). Prints machine-shop measuring tools and some parts too;
read past them. Anything missing from InvenTree (no multimeter is catalogued at
all, 2026-12-06) is invisible here.

    itq run scripts/test_gear_by_site.py
"""
import os, sys, django
from collections import defaultdict
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from django.db.models import Q  # noqa: E402
from part.models import Part, PartCategory  # noqa: E402
from stock.models import StockItem  # noqa: E402

cats = PartCategory.objects.filter(Q(pathstring__iregex=r"test") )
allc = set()
for c in cats:
    allc |= set(c.get_descendants(include_self=True).values_list("pk", flat=True))
print("categories:", sorted({c.pathstring for c in PartCategory.objects.filter(pk__in=allc)}))
rows = defaultdict(lambda: {"SLN": 0, "LRD": 0, "other": []})
for s in StockItem.objects.filter(Q(part__category__in=allc) | Q(part__name__iregex=r"multimeter|oscillo|scope|analy[sz]er|tester|profiler|power supply|ammeter|voltmeter|clamp meter|ESR|LCR|signal gen|function gen|thermal cam|probe|IR thermometer|insulation|megger|frequency counter"), quantity__gt=0).select_related("part", "location"):
    site = (s.location.pathstring.split("/")[0] if s.location else "none")
    r = rows[(s.part.pk, s.part.name[:60], s.part.category.pathstring)]
    if site in ("SLN", "LRD"):
        r[site] += float(s.quantity)
    else:
        r["other"].append(site)
    if (s.metadata or {}).get("commutes"):
        r["commutes"] = True
for (pk, name, cat), r in sorted(rows.items(), key=lambda kv: kv[0][2]):
    flag = "BOTH" if r["SLN"] and r["LRD"] else ("SLN only" if r["SLN"] else ("LRD only" if r["LRD"] else "??"))
    print(f"{flag:9} {'C' if r.get('commutes') else ' '} [{pk}] {name} | {cat} | SLN {r['SLN']:g} LRD {r['LRD']:g} {r['other'] or ''}")
