"""Queue C, 12:40 daytime sweep 2026-11-26: two Amazon orders -> PLACED POs.

  order                 ASIN        seller       qty  line price  arrives
  113-8625856-2011425   B0FMXQD5YG  PATOO Store  1    232.81      "Arriving Saturday" (2026-11-28)
  113-4700386-9620251   B07R8LWDGP  ZZTX         1    9.47        "Arriving Saturday" (2026-11-28)

Prices are the item lines on the order-details pages read in Chrome 2026-11-26 12:4x.
  ATTEN: subtotal 232.81, shipping 0.00, coupon -11.64, tax 15.48, grand total 236.65.
         Line price kept at 232.81 (the verbatim line); the order-level coupon goes in the
         PO note rather than being spread into the line, which would be a derived price.
  Rules: subtotal 9.47, shipping 0.00, tax 0.66, grand total 10.13.

Part mapping:
  ATTEN -> existing part #445 (ATTEN ST-862D, Equipment/Soldering; #91 is its merge receipt).
    Same identity, so a new Amazon supplier part on #445 (different ASIN), not a new part.
  Rules -> NEW part in Tooling/Measuring (#47). Lookup 12:40 found no ruler/rule part
    (only a soldering mat with a printed scale, #353). Stock counts pieces, so the 12-pack is
    pack_quantity=12 on the supplier part, written through .save() (pack_quantity_native).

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

RUN = "12:40 daytime sweep 2026-11-26"
ISSUE = datetime.date(2026, 11, 26)
ARRIVE = datetime.date(2026, 11, 28)

RULE_NAME = "Steel Rule 6 in Stainless"
RULE_DESC = ("orig: ZZTX Metal Ruler 6 Inches Stainless Steel 12 Pack | Rust-proof, Straight edge, "
             "Precise markings, Clear read")
RULE_KW = "ruler rule steel rule 6 inch 6in 150mm stainless scale straightedge measuring ZZTX"

ORDERS = [
    dict(order="113-8625856-2011425", asin="B0FMXQD5YG", price="232.81", pack="1", part_pk=445,
         sp_desc="orig: Hot Air Rework Station, ATTEN ST-862D 1000W Hot Air Station, Hot Air "
                 "Soldering Station of the Desoldering Gun can be used for BGA Chip Soldering, "
                 "Repair Digital, Air Volume Adjustment Range 1-120 (Amazon, sold by PATOO Store)",
         desc="Amazon order 113-8625856-2011425 — ATTEN ST-862D hot air rework station x1 (to The Villages FL)",
         note=("Line price read from the Amazon order-details page: 1 x $232.81, subtotal $232.81, "
               "shipping $0.00, coupon savings -$11.64, tax $15.48, grand total $236.65. The coupon is "
               "order-level; the line keeps the verbatim $232.81.\n\n"
               "Line is on part #445 (the existing ATTEN ST-862D): a second station, presumably for "
               "the LRD bench, bought alongside the FR-301 on PO-0310.")),
    dict(order="113-4700386-9620251", asin="B07R8LWDGP", price="9.47", pack="12", part_pk=None,
         sp_desc="orig: ZZTX Metal Ruler 6 Inches Stainless Steel 12 Pack (Amazon, sold by ZZTX)",
         desc="Amazon order 113-4700386-9620251 — ZZTX 6 in stainless rules, 12-pack x1 (to The Villages FL)",
         note=("Line price read from the Amazon order-details page: 1 x $9.47 (one 12-pack), subtotal "
               "$9.47, shipping $0.00, tax $0.66, grand total $10.13.\n\n"
               "Supplier part pack_quantity=12, so receiving books 12 pieces at $0.789 each.")),
]

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
args = ap.parse_args()

amazon = Company.objects.get(name="Amazon")
cat = PartCategory.objects.get(pk=47)
assert cat.pathstring == "Tooling/Measuring", cat.pathstring

p445 = Part.objects.get(pk=445)
assert "ST-862D" in p445.name and p445.active, p445.name

rule_dups = Part.objects.filter(Q(name__icontains="rule") | Q(description__icontains="ruler")
                                | Q(name__icontains="straightedge") | Q(keywords__icontains="ruler")
                                | Q(IPN__iexact="B07R8LWDGP"))
print("rule-ish rows:", list(rule_dups.values_list("pk", "name", "active")))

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
        if o["part_pk"]:
            part = Part.objects.get(pk=o["part_pk"])
        else:
            part = Part.objects.filter(name=RULE_NAME).first()
            if part is None:
                part = Part(name=RULE_NAME, description=RULE_DESC, keywords=RULE_KW, category=cat,
                            IPN=o["asin"], purchaseable=True, active=True)
                part.save()
                part.refresh_from_db()
                assert part.name == RULE_NAME and part.keywords == RULE_KW, "part did not stick"
                print(f"CREATED part #{part.pk} {part.name!r} in {cat.pathstring}")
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
