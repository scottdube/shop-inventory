"""Queue C, 12:40 daytime sweep 2026-12-16: two eBay orders -> two POs, one line each.

  02-15591-05702  placed 2026-12-16 (offer accepted), ship to Dover NH (SLN), est. delivery Sat Dec 26
    Starrett S167MDZ metric radius gage set 1-15 mm, 15 piece, new in box
        eBay item 840031856116  seller future_mammothhub  $60.00 x1
        Subtotal 60.00, shipping free, total charged 60.00.

  18-15560-57805  placed 2026-12-16 (offer accepted), ship to Dover NH (SLN), est. delivery Dec 19-26
    Vintage L. S. Starrett No. S167C radius gage set, stainless, w/ pouch & box
        eBay item 189015565174  seller tinyear2002  $40.00 x1
        Subtotal 40.00, shipping 10.40, total charged 50.40. The 50.40 is NOT a price.

PRICE SOURCE -- the eBay order-confirmation emails, itemised "Price:" lines.

SUPPLIER: eBay (Company #14), SKU = eBay item id, link = /itm/<item id>.
One gage set -> pack_quantity 1 (a set is an assortment = ONE unit, not 15 pieces).

Dry run lists candidates + categories. Write with:
  --metric-cat <pk> | --metric-part <pk>     for the S167MDZ
  --inch-part <pk>  | --inch-cat <pk>        for the S167C (#1350 is the S167C already owned)
  --commit
PLACED, never received.
"""
import argparse
import datetime
import os
import sys

import django
from django.db.models import Q, Sum

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from company.models import Company, SupplierPart  # noqa: E402
from order.models import PurchaseOrder, PurchaseOrderLineItem  # noqa: E402
from order.status_codes import PurchaseOrderStatus  # noqa: E402
from part.models import Part, PartCategory  # noqa: E402
from plugins.notes_compat import note_set, note_text  # noqa: E402

LI_HAS_NOTES = any(f.name == "notes" and f.concrete for f in PurchaseOrderLineItem._meta.get_fields())

RUN = "12:40 daytime sweep 2026-12-16"
TODAY = datetime.date(2026, 12, 16)

HITS = (Q(name__icontains="radius") | Q(description__icontains="radius gage")
        | Q(description__icontains="radius gauge") | Q(keywords__icontains="radius gage")
        | Q(name__icontains="S167") | Q(description__icontains="S167")
        | Q(name__icontains="fillet gage") | Q(keywords__icontains="fillet"))
CATS = (Q(name__icontains="measur") | Q(name__icontains="metrolog") | Q(name__icontains="inspect")
        | Q(name__icontains="gauge") | Q(name__icontains="gage"))

ORDERS = [
    dict(
        key="metric",
        order="02-15591-05702", item="840031856116", price="60.00", qty=1, pack="1",
        seller="future_mammothhub", subtotal="60.00", ship="0.00 (free)", tax="0.00", total="60.00",
        arrive=datetime.date(2026, 12, 26), eta="Sat Dec 26",
        name="Radius gage set, metric 1-15 mm, 15 pc - Starrett S167MDZ",
        desc="orig: Starrett S167MDZ Metric Radius Gage Set 1-15mm 15 Piece New in Box",
        kw=("radius gage, radius gauge, fillet gage, metric, 1-15 mm, 15 piece, Starrett, S167MDZ, "
            "metrology, measuring, inspection"),
        notes=("Starrett S167MDZ: metric radius (fillet) gage set, 1-15 mm, 15 leaves. New in box "
               "per the eBay listing. One set -> pack_quantity 1 (an assortment, not 15 pieces). "
               "Inch counterpart: Starrett S167C (#1350)."),
        sp_desc="Starrett S167MDZ metric radius gage set 1-15 mm (new in box)",
        po_desc="eBay order 02-15591-05702 — Starrett S167MDZ metric radius gage set (to Dover NH)",
    ),
    dict(
        key="inch",
        order="18-15560-57805", item="189015565174", price="40.00", qty=1, pack="1",
        seller="tinyear2002", subtotal="40.00", ship="10.40", tax="0.00", total="50.40",
        arrive=datetime.date(2026, 12, 26), eta="Sat Dec 19 - Sat Dec 26",
        name=None, desc="orig: Vintage L. S. Starrett No. S167C Radius Gage Set Stainless Steel w/Pouch & Box",
        kw=None, notes=None,
        sp_desc="Starrett S167C radius gage set, vintage, stainless, w/ pouch & box (secondhand)",
        po_desc="eBay order 18-15560-57805 — vintage Starrett S167C radius gage set (to Dover NH)",
    ),
]

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
ap.add_argument("--metric-cat", type=int)
ap.add_argument("--metric-part", type=int)
ap.add_argument("--inch-cat", type=int)
ap.add_argument("--inch-part", type=int)
args = ap.parse_args()

ebay = Company.objects.get(name="eBay")
print(f"supplier: #{ebay.pk} {ebay.name}")

for L in ORDERS:
    dup = PurchaseOrder.objects.filter(Q(supplier_reference=L["order"]) | Q(reference=L["order"]))
    if dup.exists():
        sys.exit(f"!! PO already exists for {L['order']}: {[p.reference for p in dup]}")
    sp = SupplierPart.objects.filter(supplier=ebay, SKU=L["item"]).first()
    if sp:
        print(f"  {L['key']}: supplier part {L['item']} already exists: sp #{sp.pk} -> part #{sp.part_id}")

print("candidate parts:")
for h in Part.objects.filter(HITS)[:40]:
    q = h.stock_items.aggregate(s=Sum("quantity"))["s"] or 0
    print(f"  #{h.pk}: {h.name}  active={h.active}  stock={float(q):g}  cat={h.category_id}: {h.category}"
          f"\n      desc: {h.description[:120]}")
print("categories:")
for c in PartCategory.objects.filter(CATS):
    print(f"  {c.pk}: {c.pathstring}  ({c.parts.count()} parts)")

if not args.commit:
    raise SystemExit("\nDRY RUN -- add --metric-cat/--metric-part, --inch-part/--inch-cat, --commit")

for L in ORDERS:
    print(f"=== {L['order']}")
    cat_arg = getattr(args, f"{L['key']}_cat")
    part_arg = getattr(args, f"{L['key']}_part")
    sp = SupplierPart.objects.filter(supplier=ebay, SKU=L["item"]).first()
    if sp:
        print(f"REUSING sp #{sp.pk} part #{sp.part_id}")
    else:
        if part_arg:
            part = Part.objects.get(pk=part_arg)
            print(f"REUSING part #{part.pk} {part.name}")
        else:
            assert cat_arg and L["name"], f"need --{L['key']}-cat or --{L['key']}-part"
            assert len(L["kw"]) <= 250 and len(L["name"]) <= 100 and len(L["desc"]) <= 250
            cat = PartCategory.objects.get(pk=cat_arg)
            part = Part(name=L["name"], description=L["desc"], category=cat, keywords=L["kw"],
                        component=False, purchaseable=True, assembly=False)
            part.save()
            part.refresh_from_db()
            assert part.name == L["name"] and part.category_id == cat.pk and part.keywords == L["kw"]
            note_set(part, L["notes"] + f"\n\nOrdered 2026-12-16 to Dover NH (SLN), eBay {L['order']}."
                           f"\n\nCreated by the queue C daytime sweep, {RUN}.")
            assert note_text(part).startswith(L["notes"][:30]), "part note did not stick"
            print(f"CREATED part #{part.pk} {part.name}  cat={part.category.pathstring}")
        sp = SupplierPart(supplier=ebay, part=part, SKU=L["item"],
                          link=f"https://www.ebay.com/itm/{L['item']}", description=L["sp_desc"])
        sp.pack_quantity = L["pack"]
        sp.save()
        sp.refresh_from_db()
        assert sp.SKU == L["item"] and sp.part_id == part.pk, "sp did not stick"
        assert float(sp.pack_quantity_native) == float(L["pack"]), sp.pack_quantity_native
        print(f"  sp #{sp.pk}  pack_quantity={sp.pack_quantity} native={sp.pack_quantity_native}")

    po = PurchaseOrder(
        supplier=ebay,
        reference=PurchaseOrder.generate_reference(),
        supplier_reference=L["order"],
        description=L["po_desc"],
        issue_date=TODAY, target_date=L["arrive"],
        status=PurchaseOrderStatus.PLACED.value,
    )
    po.save()
    po.refresh_from_db()
    assert po.status == PurchaseOrderStatus.PLACED.value
    assert po.supplier_reference == L["order"] and po.reference != L["order"]
    note_set(po, (f"Auto-created by the queue C daytime sweep, {RUN}.\n\n"
                  f"Ships to Dover NH (SLN); eBay estimated delivery {L['eta']}. Offer accepted by the seller.\n\n"
                  f"PRICE SOURCE: the eBay order-confirmation email, itemised — Price: ${L['price']} "
                  f"x{L['qty']}. Subtotal ${L['subtotal']}, shipping ${L['ship']}, total charged ${L['total']}.\n\n"
                  f"Sold by the eBay seller {L['seller']}; supplier is eBay as the platform. "
                  f"The total charged is not a price and is deliberately not on the line.\n\n"
                  f"{L['desc']}\n\nPLACED, not received."))
    assert note_text(po).startswith("Auto-created"), "PO note did not stick"
    li_note = (f"Per-item price from the eBay order confirmation (${L['price']}, seller "
               f"{L['seller']}), NOT the ${L['total']} total charged.")
    li = PurchaseOrderLineItem(order=po, part=sp, quantity=L["qty"],
                               purchase_price=L["price"], purchase_price_currency="USD")
    if LI_HAS_NOTES:
        li.notes = li_note
    li.save()
    if not LI_HAS_NOTES:
        note_set(li, li_note)
    li.refresh_from_db()
    assert float(li.purchase_price.amount) == float(L["price"]), li.purchase_price
    assert float(li.quantity) == float(L["qty"]), li.quantity
    print(f"  line: sp #{sp.pk} qty {li.quantity} @ {li.purchase_price}")
    po.refresh_from_db()
    print(f"CREATED {po.reference} supplier_ref={po.supplier_reference} status={po.status} "
          f"target={po.target_date} lines={po.lines.count()}")
