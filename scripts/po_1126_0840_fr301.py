"""Queue C, 08:40 daytime sweep 2026-11-26: Amazon order 113-6321047-4736267 -> PLACED PO.

  order                 ASIN        seller        qty  price    arrives
  113-6321047-4736267   B07BKSLLG9  JAPAN-M-SHOP  1    207.00   "Arriving Saturday" (2026-11-28)

Placed 2026-11-26, ship to The Villages FL (LRD), Prime Visa. Price is the item line on
the order-details page read in Chrome 2026-11-26 08:4x: 1 x $207.00, subtotal $207.00,
shipping $0.00, tax $14.49, grand total $221.49 (grand total includes tax: not a price).
Listing title: "FR-301 Portable Desoldering Tool".

Part mapping: the shop already has a Hakko FR-301 desoldering gun, part #474 (its spare
filter set was filed off it 2026-08-24, add_fr301_filters.py). Same component identity, so
this order gets an Amazon supplier part on #474, not a new part. Rejected a new part: one
row per identity, and the second gun is interchangeable with the first; the site split is
a location fact at receive time. The script asserts #474 really is the FR-301 before writing.

Dry run by default; --commit writes. PLACED, never received.
"""
import argparse
import datetime
import os
import sys

import django
from django.db.models import Q

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from company.models import Company, SupplierPart  # noqa: E402
from order.models import PurchaseOrder, PurchaseOrderLineItem  # noqa: E402
from order.status_codes import PurchaseOrderStatus  # noqa: E402
from part.models import Part  # noqa: E402
from plugins.notes_compat import note_set, note_text  # noqa: E402
from stock.models import StockItem  # noqa: E402

RUN = "08:40 daytime sweep 2026-11-26"
ORDER = "113-6321047-4736267"
ASIN = "B07BKSLLG9"
PRICE = "207.00"
ISSUE = datetime.date(2026, 11, 26)
ARRIVE = datetime.date(2026, 11, 28)
PART_PK = 474
SP_DESC = "orig: FR-301 Portable Desoldering Tool (Amazon, sold by JAPAN-M-SHOP)"

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
args = ap.parse_args()

part = Part.objects.get(pk=PART_PK)
print(f"part #{part.pk} {part.name!r} active={part.active} cat={part.category.pathstring if part.category else None}")
print(f"   desc={part.description!r}")
print(f"   kw={part.keywords!r}")
for s in SupplierPart.objects.filter(part=part):
    print(f"   sp #{s.pk} {s.supplier} {s.SKU!r} pack={s.pack_quantity}/{s.pack_quantity_native}")
for si in StockItem.objects.filter(part=part):
    print(f"   stock #{si.pk} qty={si.quantity} loc={si.location}")
assert "FR-301" in (part.name + " " + (part.description or "")).upper().replace("FR301", "FR-301"), "not the FR-301"

others = Part.objects.filter(Q(name__icontains="FR-301") | Q(name__icontains="FR301")
                             | Q(description__icontains="FR-301") | Q(IPN__icontains="FR-301")
                             | Q(IPN__icontains="FR301")).exclude(pk=PART_PK)
print("other FR-301 rows:", list(others.values_list("pk", "name", "active")))
hits = list(SupplierPart.objects.filter(SKU__iexact=ASIN))
print(f"{ASIN}: sp hits {[(s.pk, s.supplier.name, s.part_id) for s in hits]}")
for s in hits:
    assert s.part_id == PART_PK, f"{ASIN} sp #{s.pk} points at part #{s.part_id}"
dup = PurchaseOrder.objects.filter(Q(supplier_reference=ORDER) | Q(reference=ORDER))
print(f"{ORDER}: existing={[(p.reference, p.lines.count()) for p in dup]}")

if not args.commit:
    raise SystemExit("\nDRY RUN -- add --commit")

amazon = Company.objects.get(name="Amazon")
sp = SupplierPart.objects.filter(supplier=amazon, SKU__iexact=ASIN).first()
if sp is None:
    sp = SupplierPart(supplier=amazon, part=part, SKU=ASIN,
                      link=f"https://www.amazon.com/dp/{ASIN}", description=SP_DESC)
    sp.pack_quantity = "1"
    sp.save()
    sp.refresh_from_db()
    assert sp.SKU == ASIN and sp.part_id == PART_PK, "sp did not stick"
    print(f"CREATED sp #{sp.pk} {ASIN} -> part #{PART_PK} pack native={sp.pack_quantity_native}")
assert float(sp.pack_quantity_native) == 1.0

if dup.exists():
    assert dup.count() == 1
    po = dup.first()
    if po.lines.count():
        raise SystemExit(f"SKIP {ORDER}: {po.reference} already has lines")
    print(f"RESUMING {po.reference} (0 lines)")
else:
    po = PurchaseOrder(supplier=amazon, reference=PurchaseOrder.generate_reference(),
                       supplier_reference=ORDER,
                       description=f"Amazon order {ORDER} — Hakko FR-301 desoldering tool x1 (to The Villages FL)",
                       issue_date=ISSUE, target_date=ARRIVE,
                       status=PurchaseOrderStatus.PLACED.value)
    po.save()
    po.refresh_from_db()
assert po.supplier_id == amazon.pk and po.supplier_reference == ORDER
assert po.status == PurchaseOrderStatus.PLACED.value and po.reference != ORDER
note_set(po, f"Auto-created by the queue C daytime sweep, {RUN}.\n\nShips to The Villages FL (LRD).\n\n"
             "Line price read from the Amazon order-details page: 1 x $207.00, subtotal $207.00, "
             "shipping $0.00, tax $14.49, grand total $221.49.\n\n"
             "Amazon showed 'Arriving Saturday' -> target 2026-11-28.\n\n"
             f"Line is on part #{PART_PK} (the existing FR-301): a second gun, presumably for the LRD bench.\n\n"
             "PLACED, not received.")
assert note_text(po).startswith("Auto-created"), "PO note did not stick"
li = PurchaseOrderLineItem(order=po, part=sp, quantity=1, purchase_price=PRICE,
                           purchase_price_currency="USD")
li.save()
li.refresh_from_db()
assert float(li.quantity) == 1 and float(li.purchase_price.amount) == float(PRICE)
po.refresh_from_db()
print(f"CREATED {po.reference} supplier_ref={po.supplier_reference} status={po.status} "
      f"target={po.target_date} lines={po.lines.count()} (1 x sp #{sp.pk} @ {PRICE})")
