"""Two Amazon orders the sweep held as decisions, settled by Scott 2026-12-05.

  order                 what                                   ruling
  111-9477585-4681826   VIVO STAND-V002K dual monitor mount    SHOP: holds the ASUS (PO-0314) on
                        (2026-11-27)                           the LRD electronics bench
  113-6920415-5660201   2 x Aceirmc GC9A01 6-pack (B0GZ2KMYMZ) club Info Orbs, shipped to Yang;
                        (2026-12-03, arriving Mon 12-07)       goes with the club display POs

Both get a PO as the record and are then closed with deploy_po.py, the same way as
PO-0314 (the monitor) and PO-0283/0284 (club displays). Rejected for the Yang order:
no PO at all (the sweep's option a). Scott: "I can go with that group of things" --
the other club-display orders are POs closed as deployed, so this one matches them.

PRICES. VIVO: the Amazon order page is unreadable (Claude in Chrome refuses amazon.com
since 2026-12-05 12:40), and the task file allows no other source for an Amazon item
price, so the line is NULL and the PO is tagged [needs-price]. The $46.28 in the queue
entry is not used: its origin is not recorded and Amazon totals carry tax and points.
Yang: 2 x $25.99 per 6-pack, read from the order page on 2026-12-03 22:40.

Dry run by default; --commit writes. Leaves both PLACED for deploy_po.py to close.
"""
import argparse
import datetime
import os
import sys

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from company.models import Company, SupplierPart  # noqa: E402
from order.models import PurchaseOrder, PurchaseOrderLineItem  # noqa: E402
from order.status_codes import PurchaseOrderStatus  # noqa: E402
from part.models import Part, PartCategory  # noqa: E402
from plugins.notes_compat import note_set, note_text  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
a = ap.parse_args()

amazon = Company.objects.get(name="Amazon")
displays = PartCategory.objects.get(pk=25)
assert displays.pathstring == "Displays", displays.pathstring

ORDERS = [
    dict(order="111-9477585-4681826", issue=datetime.date(2026, 11, 27), target=None,
         desc="Amazon order 111-9477585-4681826 — VIVO STAND-V002K dual monitor mount x1 "
              "(to The Villages FL) [needs-price]",
         note=("Created 2026-12-05 from pending decision amz-111-9477585-4681826 after Scott ruled "
               "it SHOP: it holds the ASUS ProArt monitor (PO-0314) on the LRD electronics bench.\n\n"
               "needs-price: the Amazon order-details page could not be read (Claude in Chrome "
               "refuses amazon.com since 2026-12-05 12:40). The queue entry's $46.28 is not an "
               "item price and is not used."),
         part=dict(name="Monitor Mount, dual arm, VESA 100x100, desk clamp - VIVO STAND-V002K",
                   desc="orig: VIVO Dual Mechanical Monitor Mount STAND-V002K (2 arms, VESA 100x100)",
                   kw="monitor mount arm dual stand VESA 75 100 desk clamp grommet VIVO STAND-V002K",
                   cat=displays),
         sku="STAND-V002K", pack="1", qty=1, price=None),
    dict(order="113-6920415-5660201", issue=datetime.date(2026, 12, 3),
         target=datetime.date(2026, 12, 7),
         desc="Amazon order 113-6920415-5660201 — Aceirmc 1.28in round TFT GC9A01 240x240 SPI "
              "display module, 6 pcs x2 (to Yang Shen, club Info Orbs)",
         note=("Created 2026-12-05 from pending decision amz-113-6920415-5660201-shipto-yang. Ships "
               "to Yang Shen, not to SLN or LRD; for the HOT club Info Orbs build (Scott 2026-12-05). "
               "Line price from the Amazon order-details page read 2026-12-03 22:40: 2 x $25.99, "
               "subtotal $51.98, tax $3.64, total $55.62. Amazon said arriving Monday (2026-12-07)."),
         part=None, sku="B0GZ2KMYMZ", pack="6", qty=2, price="25.99"),
]

for o in ORDERS:
    dup = PurchaseOrder.objects.filter(supplier_reference=o["order"])
    print(f"{o['order']}: existing {[(p.reference, p.lines.count()) for p in dup]}")
    sp = SupplierPart.objects.filter(supplier=amazon, SKU__iexact=o["sku"]).first()
    print(f"   sp {o['sku']}: {sp.pk if sp else None}"
          + (f" -> part #{sp.part_id} pack {float(sp.pack_quantity_native):g}" if sp else ""))
    if o["part"]:
        hits = Part.objects.filter(name__icontains="VIVO") | Part.objects.filter(name__icontains="monitor mount")
        print(f"   part dups: {list(hits.values_list('pk', 'name'))}")

if not a.commit:
    raise SystemExit("\nDRY RUN -- add --commit")

for o in ORDERS:
    dup = PurchaseOrder.objects.filter(supplier_reference=o["order"]).first()
    if dup and dup.lines.count():
        print(f"SKIP {o['order']}: {dup.reference} already has lines")
        continue
    sp = SupplierPart.objects.filter(supplier=amazon, SKU__iexact=o["sku"]).first()
    if sp is None:
        P = o["part"]
        part = Part.objects.filter(name=P["name"]).first()
        if part is None:
            part = Part(name=P["name"], description=P["desc"][:250], keywords=P["kw"],
                        category=P["cat"], purchaseable=True, active=True)
            part.save()
            part.refresh_from_db()
            assert part.name == P["name"], "part did not stick"
            print(f"CREATED part #{part.pk} {part.name!r}")
        sp = SupplierPart(supplier=amazon, part=part, SKU=o["sku"], description=P["desc"])
        sp.pack_quantity = o["pack"]
        sp.save()
        sp.refresh_from_db()
        assert sp.part_id == part.pk, "sp did not stick"
        print(f"CREATED sp #{sp.pk} {o['sku']} -> part #{part.pk}")
    assert float(sp.pack_quantity_native) == float(o["pack"]), (sp.pack_quantity, sp.pack_quantity_native)

    po = dup or PurchaseOrder(supplier=amazon, reference=PurchaseOrder.generate_reference(),
                              supplier_reference=o["order"], description=o["desc"],
                              issue_date=o["issue"], target_date=o["target"],
                              status=PurchaseOrderStatus.PLACED.value)
    if not dup:
        po.save()
    po.refresh_from_db()
    assert po.supplier_reference == o["order"] and po.reference != o["order"]
    note_set(po, o["note"])
    assert note_text(po).startswith("Created 2026-12-05"), "PO note did not stick"
    li = PurchaseOrderLineItem(order=po, part=sp, quantity=o["qty"], purchase_price=o["price"],
                               purchase_price_currency="USD")
    li.save()
    li.refresh_from_db()
    assert float(li.quantity) == o["qty"]
    assert (li.purchase_price is None) == (o["price"] is None)
    print(f"CREATED {po.reference} {o['order']} status={po.status} lines={po.lines.count()} "
          f"({o['qty']} x sp #{sp.pk} @ {o['price'] or 'NULL needs-price'})")
