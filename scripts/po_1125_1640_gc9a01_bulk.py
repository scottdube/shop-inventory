"""Queue C, 16:40 daytime sweep 2026-11-25: two Amazon orders -> two PLACED POs.

  order                 ASIN        seller   qty x pack price  arrives
  113-5329863-8347402   B0DCBM8KV1  D-FLIFE  13 x  5    22.99  "Arriving November 27 - December 2"
  113-2307666-8959422   B0GZ2KMYMZ  Aceirmc  23 x  6    25.99  "Order received" (no date shown)

Both placed 2026-11-25, ship to The Villages FL (LRD). Prices are the item lines on the
order-details pages read in Chrome 2026-11-25 16:4x:
  - D-FLIFE: 13 x $22.99, subtotal $298.87, shipping $0, tax $20.93, grand total $319.80.
    Listing "D-FLIFE 1.28 Inch TFT LCD Display Module Round RGB 240 * 240 GC9A01 Driver 4 Wire
    SPI Interface 240x240 PCB for Arduino (5pcs)" -> pack 5 (13 x 5 = 65 displays).
  - Aceirmc: 23 x $25.99, subtotal $597.77, shipping $0, tax $41.86, rewards points -$7.21,
    grand total $632.42 (the grand total is NOT a price: points applied). Same listing as
    PO-0292 / the 11-13 order -> pack 6 (23 x 6 = 138 displays).

Part mapping: the D-FLIFE module is the same component identity (1.28in round GC9A01 240x240
4-wire SPI) as the part the Aceirmc supplier part already points to, so it gets a SECOND Amazon
supplier part on that SAME part (different seller, different pack), not a new part. Rejected a
new part: stock is counted in displays and one display is interchangeable with the other.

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

RUN = "16:40 daytime sweep 2026-11-25"
ISSUE = datetime.date(2026, 11, 25)
REF_ASIN = "B0GZ2KMYMZ"  # existing Aceirmc 6-pack supplier part; its part is the GC9A01 part

ORDERS = [
    dict(order="113-5329863-8347402", asin="B0DCBM8KV1", qty=13, price="22.99", pack=5,
         arrive=datetime.date(2026, 12, 2),
         sp_desc="D-FLIFE 1.28in round TFT GC9A01 240x240 SPI display module, 5 pcs",
         money="13 x $22.99, subtotal $298.87, shipping $0.00, tax $20.93, grand total $319.80",
         when="Amazon showed 'Arriving November 27 - December 2'; target is the late end"),
    dict(order="113-2307666-8959422", asin="B0GZ2KMYMZ", qty=23, price="25.99", pack=6,
         arrive=None,
         sp_desc="Aceirmc 1.28in round TFT GC9A01 240x240 SPI display module, 6 pcs",
         money=("23 x $25.99, subtotal $597.77, shipping $0.00, tax $41.86, rewards points "
                "-$7.21, grand total $632.42 (grand total is not a price: points applied)"),
         when="Amazon showed only 'Order received', no delivery estimate; target left empty"),
]

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
args = ap.parse_args()

amazon = Company.objects.get(name="Amazon")
ref_sps = list(SupplierPart.objects.filter(supplier=amazon, SKU__iexact=REF_ASIN))
assert len(ref_sps) == 1, f"expected one sp for {REF_ASIN}, found {len(ref_sps)}"
part = ref_sps[0].part
assert part.active and "GC9A01" in (part.name + (part.description or "")), "ref part not GC9A01"
print(f"GC9A01 part #{part.pk} {part.name!r}")
for s in SupplierPart.objects.filter(part=part):
    print(f"   sp #{s.pk} {s.supplier} {s.SKU!r} pack={s.pack_quantity}/{s.pack_quantity_native}")

for o in ORDERS:
    hits = list(SupplierPart.objects.filter(SKU__iexact=o["asin"]))
    print(f"{o['asin']}: sp hits {[(s.pk, s.supplier.name, s.part_id, s.pack_quantity_native) for s in hits]}")
    dup = PurchaseOrder.objects.filter(Q(supplier_reference=o["order"]) | Q(reference=o["order"]))
    print(f"{o['order']}: existing={[(p.reference, p.lines.count()) for p in dup]}")
    for s in hits:
        assert s.part_id == part.pk, f"{o['asin']} sp #{s.pk} points at part #{s.part_id}, not #{part.pk}"

if not args.commit:
    raise SystemExit("\nDRY RUN -- add --commit")

for o in ORDERS:
    sp = SupplierPart.objects.filter(supplier=amazon, SKU__iexact=o["asin"]).first()
    if sp is None:
        sp = SupplierPart(supplier=amazon, part=part, SKU=o["asin"],
                          link=f"https://www.amazon.com/dp/{o['asin']}", description=o["sp_desc"])
        sp.pack_quantity = str(o["pack"])
        sp.save()  # .save(), never .update(): only pack_quantity_native is read at receive
        sp.refresh_from_db()
        assert sp.SKU == o["asin"] and sp.part_id == part.pk, "sp did not stick"
        print(f"CREATED sp #{sp.pk} {o['asin']} -> part #{part.pk} pack native={sp.pack_quantity_native}")
    assert float(sp.pack_quantity_native) == float(o["pack"]), f"{o['asin']} pack native {sp.pack_quantity_native}"

    dup = PurchaseOrder.objects.filter(Q(supplier_reference=o["order"]) | Q(reference=o["order"]))
    if dup.exists():
        assert dup.count() == 1
        po = dup.first()
        if po.lines.count():
            print(f"SKIP {o['order']}: {po.reference} already has lines")
            continue
        print(f"RESUMING {po.reference} (0 lines)")
    else:
        po = PurchaseOrder(supplier=amazon, reference=PurchaseOrder.generate_reference(),
                           supplier_reference=o["order"],
                           description=f"Amazon order {o['order']} — {o['sp_desc']} x{o['qty']} (to The Villages FL)",
                           issue_date=ISSUE, target_date=o["arrive"],
                           status=PurchaseOrderStatus.PLACED.value)
        po.save()
        po.refresh_from_db()
    assert po.supplier_id == amazon.pk and po.supplier_reference == o["order"]
    assert po.status == PurchaseOrderStatus.PLACED.value and po.reference != o["order"]
    n = o["qty"] * o["pack"]
    note_set(po, f"Auto-created by the queue C daytime sweep, {RUN}.\n\nShips to The Villages FL (LRD).\n\n"
                 f"Line price read from the Amazon order-details page: {o['money']}.\n\n{o['when']}.\n\n"
                 f"Line is in packs of {o['pack']} at the pack price; supplier part {o['asin']} carries "
                 f"pack_quantity {o['pack']}, so receive_po.py books {n} displays.\n\nPLACED, not received.")
    assert note_text(po).startswith("Auto-created"), "PO note did not stick"
    li = PurchaseOrderLineItem(order=po, part=sp, quantity=o["qty"],
                               purchase_price=o["price"], purchase_price_currency="USD")
    li.save()
    li.refresh_from_db()
    assert float(li.quantity) == o["qty"] and float(li.purchase_price.amount) == float(o["price"])
    po.refresh_from_db()
    print(f"CREATED {po.reference} supplier_ref={po.supplier_reference} status={po.status} "
          f"target={po.target_date} lines={po.lines.count()} ({o['qty']} x sp #{sp.pk} @ {o['price']}) = {n} displays")
