"""Queue C, 22:40 daytime sweep 2026-11-26: two Amazon orders -> PLACED POs.

  order                 ASIN        seller       qty  line price  arrives
  113-0349631-3152212   B0F7LK5BPS  SYT-SW       1    6.39        "Arriving Saturday" (2026-11-28)
  113-9875775-9437807   B0BQPSX5CR  Amazon.com   1    349.00      "Arriving Saturday" (2026-11-28)

Prices are the item lines on the order-details pages read in Chrome 2026-11-26 22:4x.
  Leads:   subtotal 6.39, shipping 0.00, tax 0.45, grand total 6.84.
  Monitor: subtotal 349.00, shipping 0.00, tax 24.43, grand total 373.43.

Part mapping (lookup po_1126_2240_lookup.py):
  Leads -> NEW part in Equipment/Test Equipment (#38). Nearest rows are #355 (SWANLAKE 11-piece
    probe set, a different kit) and #309 (WGGE 22 AWG clip leads, no banana end): neither is
    this item. The listing is "2-Piece" = one red + one black lead; stock counts pieces, so the
    supplier part carries pack_quantity=2 (written through .save()). Rejected counting it as one
    "pair": the two leads are interchangeable singles that get used and lost one at a time.
  Monitor -> NEW part in Displays (#25), where the earlier monitors live (#1047 WIMAXIT,
    #1188 VSDISPLAY bar). No ASUS/ProArt/PA279 row exists. Imported rather than left out
    because Amazon is a swept vendor and monitors have been inventory here before; whether it
    is a deployed desk item (deploy_po.py) is Scott's call when it lands.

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
from part.models import Part, PartCategory  # noqa: E402
from plugins.notes_compat import note_set, note_text  # noqa: E402

RUN = "22:40 daytime sweep 2026-11-26"
ISSUE = datetime.date(2026, 11, 26)
ARRIVE = datetime.date(2026, 11, 28)

ORDERS = [
    dict(order="113-0349631-3152212", asin="B0F7LK5BPS", price="6.39", pack="2", cat_pk=38,
         cat_path="Equipment/Test Equipment",
         name="Test Lead, banana plug to alligator clip, 1000V 15A, 1 m",
         pdesc=("orig: SWANLAKE 2-Piece Banana Plug to Alligator Clip Test Leads, 1000V 15A 3.5ft/1M "
                "Multimeter Electrical Alligator Clips, Flexible Copper Cable Banana Plug, Electrical "
                "Wires with Gator Clips"),
         kw="test lead banana plug alligator clip gator clip 4mm multimeter 1000V 15A 1m 3.5ft red black SWANLAKE",
         sp_desc="orig: SWANLAKE 2-Piece Banana Plug to Alligator Clip Test Leads, 1000V 15A 3.5ft/1M (Amazon, sold by SYT-SW)",
         desc="Amazon order 113-0349631-3152212 — SWANLAKE banana-to-alligator test leads, 2-piece x1 (to The Villages FL)",
         note=("Line price read from the Amazon order-details page: 1 x $6.39 (one 2-piece set), subtotal "
               "$6.39, shipping $0.00, tax $0.45, grand total $6.84.\n\n"
               "Supplier part pack_quantity=2, so receiving books 2 leads at $3.195 each.")),
    dict(order="113-9875775-9437807", asin="B0BQPSX5CR", price="349.00", pack="1", cat_pk=25,
         cat_path="Displays",
         name="ASUS ProArt PA279CRV 27in 4K UHD IPS Monitor, USB-C PD 96W",
         pdesc=("orig: ASUS ProArt PA279CRV 27 Inch 4K UHD USB-C HDR Professional Monitor for Mac | "
                "Calman Verified, Delta E<2, Daisy Chain, IPS, USB-C PD 96W, Height Adjustable, "
                "99% DCI-P3, 99% Adobe RGB"),
         kw="monitor display 27 inch 27in 4K UHD 3840x2160 IPS USB-C PD 96W DisplayPort daisy chain ASUS ProArt PA279CRV color calibrated",
         sp_desc="orig: ASUS ProArt PA279CRV 27 Inch 4K UHD USB-C HDR Professional Monitor (Amazon, sold by Amazon.com)",
         desc="Amazon order 113-9875775-9437807 — ASUS ProArt PA279CRV 27in 4K monitor x1 (to The Villages FL)",
         note=("Line price read from the Amazon order-details page: 1 x $349.00, subtotal $349.00, "
               "shipping $0.00, tax $24.43, grand total $373.43.\n\n"
               "Imported as a Displays part like the earlier monitors (#1047, #1188). If it goes onto a "
               "desk as a fixture rather than a shop item, close it with deploy_po.py instead of "
               "receiving it.")),
]

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
args = ap.parse_args()

amazon = Company.objects.get(name="Amazon")
for o in ORDERS:
    c = PartCategory.objects.get(pk=o["cat_pk"])
    assert c.pathstring == o["cat_path"], c.pathstring

dups = Part.objects.filter(Q(name__icontains="PA279") | Q(name__icontains="ProArt")
                           | Q(name__icontains="banana plug to alligator")
                           | Q(IPN__iexact="B0F7LK5BPS") | Q(IPN__iexact="B0BQPSX5CR"))
print("dup rows:", list(dups.values_list("pk", "name", "active")))

for o in ORDERS:
    hits = list(SupplierPart.objects.filter(SKU__iexact=o["asin"]))
    dup = PurchaseOrder.objects.filter(Q(supplier_reference=o["order"]) | Q(reference=o["order"]))
    print(f"{o['order']}: sp hits {[(s.pk, s.part_id) for s in hits]} existing POs "
          f"{[(p.reference, p.lines.count()) for p in dup]}")

if not args.commit:
    raise SystemExit("\nDRY RUN -- add --commit")

for o in ORDERS:
    dup = PurchaseOrder.objects.filter(Q(supplier_reference=o["order"]) | Q(reference=o["order"]))
    if dup.exists() and dup.first().lines.count():
        print(f"SKIP {o['order']}: {dup.first().reference} already has lines")
        continue

    sp = SupplierPart.objects.filter(supplier=amazon, SKU__iexact=o["asin"]).first()
    if sp is None:
        part = Part.objects.filter(name=o["name"]).first()
        if part is None:
            part = Part(name=o["name"], description=o["pdesc"][:250], keywords=o["kw"],
                        category=PartCategory.objects.get(pk=o["cat_pk"]),
                        IPN=o["asin"], purchaseable=True, active=True)
            part.save()
            part.refresh_from_db()
            assert part.name == o["name"] and part.keywords == o["kw"], "part did not stick"
            print(f"CREATED part #{part.pk} {part.name!r} in {o['cat_path']}")
        sp = SupplierPart(supplier=amazon, part=part, SKU=o["asin"],
                          link=f"https://www.amazon.com/dp/{o['asin']}", description=o["sp_desc"])
        sp.pack_quantity = o["pack"]
        sp.save()
        sp.refresh_from_db()
        assert sp.SKU == o["asin"] and sp.part_id == part.pk, "sp did not stick"
        print(f"CREATED sp #{sp.pk} {o['asin']} -> part #{part.pk} pack={sp.pack_quantity}/{sp.pack_quantity_native}")
    assert float(sp.pack_quantity_native) == float(o["pack"]), (sp.pack_quantity, sp.pack_quantity_native)

    if dup.exists():
        po = dup.first()
        print(f"RESUMING {po.reference} (0 lines)")
    else:
        po = PurchaseOrder(supplier=amazon, reference=PurchaseOrder.generate_reference(),
                           supplier_reference=o["order"], description=o["desc"],
                           issue_date=ISSUE, target_date=ARRIVE,
                           status=PurchaseOrderStatus.PLACED.value)
        po.save()
        po.refresh_from_db()
    assert po.supplier_id == amazon.pk and po.supplier_reference == o["order"]
    assert po.status == PurchaseOrderStatus.PLACED.value and po.reference != o["order"]
    note_set(po, f"Auto-created by the queue C daytime sweep, {RUN}.\n\nShips to The Villages FL (LRD).\n\n"
                 + o["note"] + "\n\nAmazon showed 'Arriving Saturday' -> target 2026-11-28.\n\nPLACED, not received.")
    assert note_text(po).startswith("Auto-created"), "PO note did not stick"
    li = PurchaseOrderLineItem(order=po, part=sp, quantity=1, purchase_price=o["price"],
                               purchase_price_currency="USD")
    li.save()
    li.refresh_from_db()
    assert float(li.quantity) == 1 and float(li.purchase_price.amount) == float(o["price"])
    po.refresh_from_db()
    print(f"CREATED {po.reference} supplier_ref={po.supplier_reference} status={po.status} "
          f"target={po.target_date} lines={po.lines.count()} (1 x sp #{sp.pk} @ {o['price']})")
