"""Queue C, 12:40 daytime sweep 2026-11-27: one Amazon order -> PLACED PO.

  order                 ASIN        seller  qty  line price  arrives
  113-9689868-0362614   B082WXJTH9  Twdrer  1    12.99       "Arriving tomorrow" (2026-11-28)

Price is the item line on the order-details page read in Chrome 2026-11-27 12:4x:
subtotal 12.99, shipping 0.00, tax 0.91, grand total 13.90.

Part mapping (lookup po_1127_1240_lookup.py): NEW part. No supplier part on the ASIN and
no beaker/pipette/dropper/graduated/Twdrer row (the hits were unrelated substring matches:
bench PSUs, hot plate, Kamoer pump). pack_quantity=1: the set is an ASSORTMENT (seven
different beaker sizes plus pipettes), one unit, not interchangeable pieces.

Category: Consumables (#28), the general shop-supplies bucket (labels, tapes, heat-set
inserts; its only child is Solder); no lab or chemistry category exists. Rejected
Tooling/Measuring (#47): that is machinist metrology (squares, mics), not lab ware, and a
search for "beaker" would not look there.

Dry run by default (also prints #28's children so the category can be checked);
--commit writes. PLACED, never received.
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

RUN = "12:40 daytime sweep 2026-11-27"
ISSUE = datetime.date(2026, 11, 27)
ARRIVE = datetime.date(2026, 11, 28)
ORDER = "113-9689868-0362614"
ASIN = "B082WXJTH9"
PRICE = "12.99"
PACK = "1"
CAT_PK = 28
CAT_PATH = "Consumables"
NAME = "Beaker Set, plastic graduated, 7 sizes 30-1000 ml, with 20 x 3 ml pipettes"
PDESC = ("orig: Twdrer 7-Size Plastic Beaker Set with Droppers | Clear Graduated Liquid Containers "
         "(30-1000ml) Plus 20 PCS 3ml Pipettes for Lab & Kitchen Use")
KW = ("beaker beakers graduated plastic measuring cup lab ware labware 30ml 50ml 100ml 250ml 500ml "
      "1000ml 1L pipette pipettes dropper transfer pipette 3ml liquid measuring etchant chemistry Twdrer")
SP_DESC = ("orig: Twdrer 7-Size Plastic Beaker Set with Droppers, Clear Graduated (30-1000ml) Plus 20 PCS "
           "3ml Pipettes (Amazon, sold by Twdrer)")
DESC = "Amazon order 113-9689868-0362614 — Twdrer 7-size plastic beaker set + 20 pipettes x1 (to The Villages FL)"
NOTE = (f"Auto-created by the queue C daytime sweep, {RUN}.\n\nShips to The Villages FL (LRD).\n\n"
        "Line price read from the Amazon order-details page: 1 x $12.99 (sold by Twdrer), subtotal "
        "$12.99, shipping $0.00, tax $0.91, grand total $13.90.\n\n"
        "New part; pack_quantity=1 because the set is an assortment (7 beaker sizes + 20 pipettes), "
        "one unit.\n\nAmazon showed 'Arriving tomorrow' on 2026-11-27 -> target 2026-11-28.\n\n"
        "PLACED, not received.")

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
args = ap.parse_args()

amazon = Company.objects.get(name="Amazon")
cat = PartCategory.objects.get(pk=CAT_PK)
assert cat.pathstring == CAT_PATH, cat.pathstring
print("children of #28:", [(c.pk, c.name, c.parts.count()) for c in cat.children.all()])
print("sample #28 parts:", list(Part.objects.filter(category=cat).values_list("pk", "name")[:12]))

dups = Part.objects.filter(Q(name__icontains="beaker") | Q(description__icontains="beaker")
                           | Q(name__icontains="pipette") | Q(IPN__iexact=ASIN))
print("dup rows:", list(dups.values_list("pk", "name", "active")))
sp_hits = list(SupplierPart.objects.filter(SKU__iexact=ASIN).values_list("pk", "part_id"))
dup = PurchaseOrder.objects.filter(Q(supplier_reference=ORDER) | Q(reference=ORDER))
print(f"{ORDER}: sp hits {sp_hits} existing POs {[(p.reference, p.lines.count()) for p in dup]}")

if not args.commit:
    raise SystemExit("\nDRY RUN -- add --commit")

if dup.exists() and dup.first().lines.count():
    raise SystemExit(f"SKIP {ORDER}: {dup.first().reference} already has lines")

sp = SupplierPart.objects.filter(supplier=amazon, SKU__iexact=ASIN).first()
if sp is None:
    part = Part.objects.filter(name=NAME).first()
    if part is None:
        part = Part(name=NAME, description=PDESC[:250], keywords=KW, category=cat,
                    IPN=ASIN, purchaseable=True, active=True)
        part.save()
        part.refresh_from_db()
        assert part.name == NAME and part.keywords == KW, "part did not stick"
        print(f"CREATED part #{part.pk} {part.name!r} in {CAT_PATH}")
    sp = SupplierPart(supplier=amazon, part=part, SKU=ASIN,
                      link=f"https://www.amazon.com/dp/{ASIN}", description=SP_DESC)
    sp.pack_quantity = PACK
    sp.save()
    sp.refresh_from_db()
    assert sp.SKU == ASIN and sp.part_id == part.pk, "sp did not stick"
    print(f"CREATED sp #{sp.pk} {ASIN} -> part #{part.pk} pack={sp.pack_quantity}/{sp.pack_quantity_native}")
assert float(sp.pack_quantity_native) == float(PACK), (sp.pack_quantity, sp.pack_quantity_native)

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
