"""Queue C, 22:40 daytime sweep 2026-11-30: one Walmart order -> one PO, one line.

  2000154-83885193  placed 2026-11-30, ship to The Villages FL (LRD), "Arrives Tue, Dec 1"
    1. Gorilla Glue Epoxy Resin and Hardener Clear 0.85 oz Syringe
                                        Walmart item 626168582   quantity 1

WALMART PRICE SOURCE -- the order-details page, read in Chrome 2026-11-30 22:4x:
  Item (1) $11.00, Savings -$4.22, Subtotal $6.78, shipping $0 ("Normally $6.99, Now $0" --
  a waived delivery fee, shown separately from the item savings), taxes $0.47, total $7.25.

PRICE WRITTEN 6.78, marked DERIVED. One line, one unit: the page's own subtotal IS that line,
pre-tax and pre-shipping, so no division happens. The subtotal/qty rule (identical lines AND zero
tax and shipping) exists to stop tax or shipping leaking into a divided price; neither can leak
here because both are itemised below the subtotal. Rejected: leaving it null like the Sterilite
PO -- that case divided a two-unit subtotal, this one does not.

PACK: one syringe, stock counts syringes -> pack 1.

Dry run lists existing candidate parts and categories. Pass --cat <pk> (or --part <pk> to
reuse) and --commit to write. PLACED, never received.
"""
import argparse
import datetime
import os
import sys
from decimal import Decimal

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

RUN = "22:40 daytime sweep 2026-11-30"
TODAY = datetime.date(2026, 11, 30)
ARRIVE = datetime.date(2026, 12, 1)

HITS = (Q(name__icontains="epoxy") | Q(description__icontains="epoxy")
        | Q(keywords__icontains="epoxy") | Q(name__icontains="gorilla")
        | Q(description__icontains="gorilla") | Q(description__icontains="626168582"))
CATS = (Q(name__icontains="adhesive") | Q(name__icontains="glue") | Q(name__icontains="epoxy")
        | Q(name__icontains="consumable") | Q(name__icontains="chemical"))

L = dict(
    order="2000154-83885193",
    item="626168582", qty=1, pack="1", price=Decimal("6.78"),
    name="Epoxy, 2-part clear, 0.85 oz syringe - Gorilla",
    desc=("orig: Gorilla Glue Epoxy Resin and Hardener Clear 0.85 oz Syringe; "
          "Walmart item 626168582"),
    kw=("epoxy, two-part epoxy, 2-part, resin, hardener, adhesive, glue, syringe, clear epoxy, "
        "5 minute epoxy, Gorilla, Gorilla Glue, 0.85 oz, 25 ml"),
    sp_desc="Gorilla Glue clear epoxy, 0.85 oz dual syringe",
    notes=("Gorilla clear two-part epoxy (resin + hardener) in a 0.85 oz dual syringe. "
           "Stock counts syringes."),
    po_desc="Walmart order 2000154-83885193 — Gorilla clear epoxy 0.85 oz syringe x1 (to The Villages FL)",
)

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
ap.add_argument("--cat", type=int)
ap.add_argument("--part", type=int)
ap.add_argument("--resume", action="store_true")
args = ap.parse_args()

walmart = Company.objects.get(name="Walmart")

dup = PurchaseOrder.objects.filter(Q(supplier_reference=L["order"]) | Q(reference=L["order"])
                                   | Q(supplier_reference=L["order"].replace("-", "")))
RESUME = None
if dup.exists():
    if not args.resume:
        sys.exit(f"!! PO already exists for {L['order']}: {[p.reference for p in dup]}")
    assert dup.count() == 1, [p.reference for p in dup]
    RESUME = dup.first()
    assert RESUME.lines.count() == 0, f"{RESUME.reference} already has lines -- nothing to resume"
    print(f"RESUMING {RESUME.reference} (lines=0, status={RESUME.status})")
assert len(L["kw"]) <= 250 and len(L["name"]) <= 100 and len(L["desc"]) <= 250, \
    (len(L["kw"]), len(L["name"]), len(L["desc"]))
print(f"--- {L['name']}")
sp = SupplierPart.objects.filter(supplier=walmart, SKU__iexact=L["item"]).first()
if sp:
    print(f"  supplier part {L['item']} already exists: sp #{sp.pk} -> part #{sp.part_id} "
          f"pack={sp.pack_quantity} native={sp.pack_quantity_native}")
for h in Part.objects.filter(HITS)[:40]:
    q = h.stock_items.aggregate(s=Sum("quantity"))["s"] or 0
    sps = [(s.supplier.name, s.SKU, s.pack_quantity) for s in h.supplier_parts.all()]
    print(f"  candidate part #{h.pk}: {h.name}  active={h.active}  stock={float(q):g}  "
          f"cat={h.category_id}: {h.category}  sps={sps}")
print("  categories:")
for c in PartCategory.objects.filter(CATS):
    print(f"    {c.pk}: {c.pathstring}  ({c.parts.count()} parts)")

if not args.commit:
    raise SystemExit("\nDRY RUN -- add --cat <pk> (or --part <pk>) --commit")

sp = SupplierPart.objects.filter(supplier=walmart, SKU__iexact=L["item"]).first()
if sp:
    print(f"REUSING sp #{sp.pk} part #{sp.part_id}")
else:
    if args.part:
        part = Part.objects.get(pk=args.part)
        print(f"REUSING part #{part.pk} {part.name}")
    else:
        assert args.cat, "need --cat or --part"
        cat = PartCategory.objects.get(pk=args.cat)
        part = Part(name=L["name"], description=L["desc"], category=cat, keywords=L["kw"],
                    component=False, purchaseable=True, assembly=False)
        part.save()
        part.refresh_from_db()
        assert part.name == L["name"] and part.category_id == cat.pk and part.keywords == L["kw"]
        note_set(part, L["notes"] + f"\n\nOrdered 2026-11-30 to The Villages FL (LRD), "
                       f"Walmart {L['order']}.\n\nCreated by the queue C daytime sweep, {RUN}.")
        assert note_text(part).startswith(L["notes"][:30]), "part note did not stick"
        print(f"CREATED part #{part.pk} {part.name}  cat={part.category.pathstring}")
    sp = SupplierPart(supplier=walmart, part=part, SKU=L["item"],
                      link=f"https://www.walmart.com/ip/{L['item']}", description=L["sp_desc"])
    sp.pack_quantity = L["pack"]
    sp.save()
    sp.refresh_from_db()
    assert sp.SKU == L["item"] and sp.part_id == part.pk, "sp did not stick"
    assert float(sp.pack_quantity_native) == float(L["pack"]), \
        f"pack native {sp.pack_quantity_native} != {L['pack']}"
    print(f"  sp #{sp.pk}  pack_quantity={sp.pack_quantity} native={sp.pack_quantity_native}")

if RESUME:
    po = RESUME
else:
    po = PurchaseOrder(
        supplier=walmart,
        reference=PurchaseOrder.generate_reference(),
        supplier_reference=L["order"],
        description=L["po_desc"],
        issue_date=TODAY, target_date=ARRIVE,
        status=PurchaseOrderStatus.PLACED.value,
    )
    po.save()
    po.refresh_from_db()
assert po.supplier_id == walmart.pk and po.description == L["po_desc"], (po.supplier_id, po.description)
assert po.status == PurchaseOrderStatus.PLACED.value
assert po.supplier_reference == L["order"] and po.reference != L["order"]
note_set(po, (f"Auto-created by the queue C daytime sweep, {RUN}.\n\n"
              "Ships to The Villages FL (LRD).\n\n"
              "DERIVED price: the order-details page shows Item (1) $11.00, Savings -$4.22, "
              "Subtotal $6.78, shipping $0 (waived $6.99 delivery fee, listed separately), "
              "taxes $0.47, total $7.25. One line of one unit, so the subtotal is that line's "
              "pre-tax price; no division.\n\nPLACED, not received."))
assert note_text(po).startswith("Auto-created"), "PO note did not stick"
li_note = "DERIVED: single-unit order subtotal $6.78 (list $11.00 less $4.22 savings), pre-tax."
li = PurchaseOrderLineItem(order=po, part=sp, quantity=L["qty"], purchase_price=L["price"])
if LI_HAS_NOTES:
    li.notes = li_note
li.save()
if not LI_HAS_NOTES:
    note_set(li, li_note)
li.refresh_from_db()
assert li.purchase_price is not None and li.purchase_price.amount == L["price"], li.purchase_price
assert float(li.quantity) == float(L["qty"]), li.quantity
print(f"  line: sp #{sp.pk} qty {li.quantity} @ {li.purchase_price}")
po.refresh_from_db()
print(f"CREATED {po.reference} supplier_ref={po.supplier_reference} status={po.status} "
      f"target={po.target_date} lines={po.lines.count()}")
