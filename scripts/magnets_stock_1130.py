"""Stock rows for the three magnet parts, counted by Scott 2026-11-30, in LRD Cab3-D2.

Tallied counts (Scott counted the boxes), so stocktake_date is set and there is
no [ESTIMATE]. Not nopo_receive.py: it stamps every row "PURCHASED QUANTITY,
NOT A COUNT", which would be false here. Cab3-D2 is also set as each part's
default_location, since it is where the spares live (location policy).
Location fetched by pk, never by bare name (mirrored SLN/LRD names).

    itq run scripts/magnets_stock_1130.py            # dry run
    itq run scripts/magnets_stock_1130.py --commit
"""
import datetime
import os
import sys

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from company.models import SupplierPart  # noqa: E402
from part.models import Part  # noqa: E402
from stock.models import StockItem, StockLocation  # noqa: E402
from plugins.notes_compat import note_set, note_text  # noqa: E402

COMMIT = "--commit" in sys.argv
TODAY = datetime.date(2026, 11, 30)
LOC = StockLocation.objects.get(pk=633)
assert LOC.pathstring == "LRD/Countertop Wall/Cab3/Cab3-D2", LOC.pathstring
ORDER = "Amazon order 113-0521512-7052268 (2026-03-01)"
COUNTS = {1549: 56, 1550: 12, 1551: 7}

for pk, n in COUNTS.items():
    p = Part.objects.get(pk=pk)
    existing = StockItem.objects.filter(part=p)
    if existing.exists():
        print("SKIP, stock exists:", pk, [(s.pk, s.quantity, str(s.location)) for s in existing])
        continue
    sp = SupplierPart.objects.filter(part=p, supplier_id=9).first()
    note = f"Counted {n} by Scott {TODAY} in Cab3-D2. Source: {ORDER}, pack of {sp.pack_quantity}."
    print(("CREATE" if COMMIT else "would create"), pk, p.name, "qty", n, "@", LOC.pathstring)
    if not COMMIT:
        continue
    si = StockItem.objects.create(part=p, supplier_part=sp, location=LOC, quantity=n)
    note_set(si, note)
    StockItem.objects.filter(pk=si.pk).update(stocktake_date=TODAY)
    Part.objects.filter(pk=pk).update(default_location=LOC)

for pk, n in COUNTS.items():
    rows = list(StockItem.objects.filter(part_id=pk))
    p = Part.objects.get(pk=pk)
    for r in rows:
        print("READBACK part", pk, "stock", r.pk, "qty", r.quantity, "| loc", r.location_id,
              "| stocktake", r.stocktake_date, "| SP", r.supplier_part_id,
              "| default_loc", p.default_location_id, "| note", note_text(r)[:60])
    if COMMIT:
        assert len(rows) == 1 and rows[0].quantity == n and rows[0].location_id == 633 \
            and rows[0].stocktake_date == TODAY and p.default_location_id == 633 \
            and note_text(rows[0]).startswith(f"Counted {n} by Scott"), (pk, rows)
print("VERIFIED" if COMMIT else "dry run")
