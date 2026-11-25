"""Queue C, 22:40 daytime sweep 2026-11-24: one Amazon order -> one PLACED PO.

  order                 ASIN        qty  pack  price  arrives
  113-1785569-2382640   B08QJFK7V3  1    1     6.29   "Arriving tomorrow" (11-25)

Placed 2026-11-24, ship to The Villages FL (LRD), Prime Visa x2949, seller Rongxia.
Price is the item line on the Amazon order-details page read in Chrome 2026-11-24
22:4x: $6.29 (subtotal 6.29, ship 0, tax 0.44, total 6.73). No confirmation email
had arrived for this order by 22:45; the order page is the source.

B08QJFK7V3 is a KIT: 60 fiberglass-reinforced 1-1/4" rotary cut-off wheels plus 4
mandrels. Two different things in one bag, so ONE unit, pack 1 (the assortment
rule), with the counts in the notes. Rejected pack 60: the mandrels would then be
booked as wheels.

part_find.py run 2026-11-24 22:4x for 'cut off wheel', 'cutoff' and 'mandrel': no
rotary cut-off wheel exists (hits were lathe parting tools, a rivnut tool and a
lathe test bar). This script re-checks before creating.

Dry run prints duplicates and candidate categories; --commit --cat <pk> writes.
PLACED, never received.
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

RUN = "22:40 daytime sweep 2026-11-24"
ISSUE = datetime.date(2026, 11, 24)
ARRIVE = datetime.date(2026, 11, 25)

O = dict(
    order="113-1785569-2382640",
    asin="B08QJFK7V3",
    qty=1, price="6.29", pack="1",
    name="Cut-off wheel kit, rotary tool, 1-1/4 in fiberglass-reinforced, 60 wheels + 4 mandrels",
    desc=("orig: 60Pcs Rotary Tool Cut Off Wheel 1-1/4 inch Reinforced Fiberglass Cut Off Wheels "
          "and 4Pcs Mandrels"),
    kw=("cut-off wheel, cutoff wheel, cutting disc, rotary tool, Dremel, 1-1/4 inch, 32 mm, "
        "fiberglass reinforced, abrasive, mandrel, 1/8 shank, 60 pack, Rongxia"),
    notes=("Kit of 60 fiberglass-reinforced cut-off wheels, 1-1/4 in (about 32 mm) diameter, for a "
           "Dremel-class rotary tool, plus 4 screw mandrels (shank size not stated on the order page; "
           "1/8 in is the usual). A kit of two different things: ONE unit, pack 1. "
           "Amazon B08QJFK7V3, seller Rongxia."),
    sp_desc="Rongxia 60 pc 1-1/4 in reinforced rotary cut-off wheels + 4 mandrels",
    terms=["cut off wheel", "cut-off wheel", "cutoff wheel", "cutting disc", "rotary tool",
           "mandrel", "B08QJFK7V3"],
    dup_words=["cut", "wheel"],
    cat_terms=["abrasive", "consumable", "cutting", "rotary", "tool", "tooling"],
)

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
ap.add_argument("--cat", type=int)
args = ap.parse_args()

amazon = Company.objects.get(name="Amazon")
o = O

print(f"\n== {o['order']} {o['asin']} {o['name']!r}")
q = Q()
for t in o["terms"]:
    q |= (Q(name__icontains=t) | Q(description__icontains=t) | Q(keywords__icontains=t)
          | Q(IPN__icontains=t))
cands = Part.objects.filter(q).distinct()
for c in cands:
    print(f"  cand #{c.pk} active={c.active} {c.name!r} "
          f"cat={c.category.pathstring if c.category else None!r}")
sp_hits = SupplierPart.objects.filter(Q(SKU__iexact=o["asin"]))
print(f"  sp hits: {[(s.pk, s.SKU, s.part_id) for s in sp_hits]}")
dup = PurchaseOrder.objects.filter(Q(supplier_reference=o["order"]) | Q(reference=o["order"]))
print(f"  existing PO={[(p.reference, p.lines.count()) for p in dup]}")
assert not sp_hits, "ASIN already has a supplier part"
for c in cands:
    if c.active and all(w in c.name.lower() for w in o["dup_words"]):
        raise SystemExit(f"possible dupe: #{c.pk} {c.name!r}")
cq = Q()
for t in o["cat_terms"]:
    cq |= Q(name__icontains=t)
for cat in PartCategory.objects.filter(cq):
    print(f"  category #{cat.pk} {cat.pathstring!r} parts={cat.parts.count()}")

if not args.commit:
    raise SystemExit("\nDRY RUN -- add --commit --cat <pk>")

assert args.cat, "--cat required with --commit"
category = PartCategory.objects.get(pk=args.cat)
asin, order = o["asin"], o["order"]

sp = SupplierPart.objects.filter(supplier=amazon, SKU__iexact=asin).first()
if sp is None:
    part = Part.objects.filter(name__iexact=o["name"]).first()
    if part is None:
        part = Part(name=o["name"], description=o["desc"], keywords=o["kw"], category=category,
                    link=f"https://www.amazon.com/dp/{asin}",
                    component=False, purchaseable=True, assembly=False)
        part.save()
        part.refresh_from_db()
        assert part.name == o["name"] and part.keywords == o["kw"], "part did not stick"
        note_set(part, o["notes"] + f"\n\nCreated by the queue C daytime sweep, {RUN}.")
        assert note_text(part).startswith(o["notes"][:30]), "part note did not stick"
        print(f"CREATED part #{part.pk} {part.name} in {category.pathstring}")
    else:
        print(f"REUSE part #{part.pk} {part.name}")
    sp = SupplierPart(supplier=amazon, part=part, SKU=asin,
                      link=f"https://www.amazon.com/dp/{asin}", description=o["sp_desc"])
    sp.pack_quantity = o["pack"]
    sp.save()  # .save(), never .update(): only pack_quantity_native is read at receive
    sp.refresh_from_db()
    assert sp.SKU == asin and sp.part_id == part.pk, "sp did not stick"
    assert float(sp.pack_quantity_native) == float(o["pack"]), sp.pack_quantity_native
    print(f"CREATED sp #{sp.pk} {asin} -> part #{part.pk} pack native={sp.pack_quantity_native}")

if dup.exists():
    assert dup.count() == 1
    po = dup.first()
    if po.lines.count():
        raise SystemExit(f"SKIP {order}: {po.reference} already has lines")
    print(f"RESUMING {po.reference} (0 lines)")
else:
    po = PurchaseOrder(supplier=amazon, reference=PurchaseOrder.generate_reference(),
                       supplier_reference=order,
                       description=f"Amazon order {order} — {o['sp_desc']} x{o['qty']} (to The Villages FL)",
                       issue_date=ISSUE, target_date=ARRIVE,
                       status=PurchaseOrderStatus.PLACED.value)
    po.save()
    po.refresh_from_db()
assert po.supplier_id == amazon.pk and po.supplier_reference == order
assert po.status == PurchaseOrderStatus.PLACED.value and po.reference != order
note_set(po, f"Auto-created by the queue C daytime sweep, {RUN}.\n\nShips to The Villages FL (LRD).\n\n"
             f"Line price is the item line from the Amazon order-details page: ${o['price']} "
             f"for the kit (pack {o['pack']}), shipping $0.00.\n\nPLACED, not received.")
assert note_text(po).startswith("Auto-created"), "PO note did not stick"
li = PurchaseOrderLineItem(order=po, part=sp, quantity=o["qty"],
                           purchase_price=o["price"], purchase_price_currency="USD")
li.save()
li.refresh_from_db()
assert float(li.quantity) == o["qty"] and float(li.purchase_price.amount) == float(o["price"])
po.refresh_from_db()
print(f"CREATED {po.reference} supplier_ref={po.supplier_reference} status={po.status} "
      f"target={po.target_date} lines={po.lines.count()} ({o['qty']} x sp #{sp.pk} @ {o['price']})")
