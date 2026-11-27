"""Queue C, overnight run 2026-11-27 02:05: one Amazon order -> PLACED PO (reorder).

  order                 ASIN        seller   qty  line price  arrives
  113-9170043-8245851   B0F2HQR4F5  SYT-SW   1    12.79       "Arriving tomorrow" (2026-11-28)

Found on order-history page 1 during the 02:05 preflight: it was placed 2026-11-26
but is not among the 22:40 sweep's POs (PO-0313/0314), so the confirmation mail
probably landed after that sweep's window read. Price is the item line on the
order-details page read in Chrome 2026-11-27 02:0x: subtotal 12.79, shipping
0.00, tax 0.90, grand total 13.69.

Part mapping (lookup po_1127_0205_lookup.py): a REORDER of part #355 (SWANLAKE
11-piece test lead set, IPN B0F2HQR4F5) through its existing supplier part #257.
No new part, no new supplier part. pack_quantity stays 1: the 11-piece set is an
assortment (probes, clips, needles), one unit, not 11 interchangeable pieces.
Rejected creating a fresh part like PO-0313's #1546: that was a different listing
(2-piece banana-to-alligator), this ASIN is already on #355.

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
from plugins.notes_compat import note_set, note_text  # noqa: E402

RUN = "overnight run 2026-11-27 02:05"
ISSUE = datetime.date(2026, 11, 26)
ARRIVE = datetime.date(2026, 11, 28)
ORDER = "113-9170043-8245851"
ASIN = "B0F2HQR4F5"
PRICE = "12.79"
SP_PK = 257
PART_PK = 355
DESC = "Amazon order 113-9170043-8245851 — SWANLAKE 11-piece multimeter test lead set x1, reorder of #355 (to The Villages FL)"
NOTE = (f"Auto-created by queue C, {RUN} (found on order-history page 1 during the "
        "Amazon preflight; not picked up by the 22:40 sweep).\n\nShips to The Villages FL (LRD).\n\n"
        "Line price read from the Amazon order-details page: 1 x $12.79 (sold by SYT-SW), "
        "subtotal $12.79, shipping $0.00, tax $0.90, grand total $13.69.\n\n"
        "Reorder of part #355 via its existing supplier part #257 (same ASIN). pack_quantity=1: "
        "the 11-piece set is one assortment, not 11 pieces.\n\n"
        "Amazon showed 'Arriving tomorrow' on 2026-11-27 -> target 2026-11-28.\n\nPLACED, not received.")

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
args = ap.parse_args()

amazon = Company.objects.get(name="Amazon")
sp = SupplierPart.objects.get(pk=SP_PK)
assert sp.supplier_id == amazon.pk and sp.SKU == ASIN and sp.part_id == PART_PK, (sp.supplier, sp.SKU, sp.part_id)
assert float(sp.pack_quantity_native) == 1.0, sp.pack_quantity_native
dup = PurchaseOrder.objects.filter(Q(supplier_reference=ORDER) | Q(reference=ORDER))
print(f"sp #{sp.pk} {sp.SKU} -> part #{sp.part_id} {sp.part.name[:60]!r}; existing POs "
      f"{[(p.reference, p.lines.count()) for p in dup]}")

if not args.commit:
    raise SystemExit("\nDRY RUN -- add --commit")

if dup.exists() and dup.first().lines.count():
    raise SystemExit(f"SKIP {ORDER}: {dup.first().reference} already has lines")

if dup.exists():
    po = dup.first()
    print(f"RESUMING {po.reference} (0 lines)")
else:
    po = PurchaseOrder(supplier=amazon, reference=PurchaseOrder.generate_reference(),
                       supplier_reference=ORDER, description=DESC,
                       issue_date=ISSUE, target_date=ARRIVE,
                       status=PurchaseOrderStatus.PLACED.value)
    po.save()
    po.refresh_from_db()
assert po.supplier_id == amazon.pk and po.supplier_reference == ORDER
assert po.status == PurchaseOrderStatus.PLACED.value and po.reference != ORDER
note_set(po, NOTE)
assert note_text(po).startswith("Auto-created"), "PO note did not stick"
li = PurchaseOrderLineItem(order=po, part=sp, quantity=1, purchase_price=PRICE,
                           purchase_price_currency="USD")
li.save()
li.refresh_from_db()
assert float(li.quantity) == 1 and float(li.purchase_price.amount) == float(PRICE)
po.refresh_from_db()
print(f"CREATED {po.reference} supplier_ref={po.supplier_reference} status={po.status} "
      f"target={po.target_date} lines={po.lines.count()} (1 x sp #{sp.pk} @ {PRICE})")
