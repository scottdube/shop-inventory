"""Queue C, 16:40 daytime sweep 2026-11-24: two Amazon orders -> two PLACED POs.

  order                 ASIN        qty  pack  price  arrives
  113-9978472-7452210   B0CRQ21J7T  1    4     8.74   "Arriving tomorrow" (11-25)
  113-7081193-5689035   B0B9BFWJR1  1    1     7.49   "Arriving tomorrow" (11-25)

Both placed 2026-11-24 ~15:30-16:20 EST, ship to The Villages FL (LRD), Prime Visa x2949.
Prices are the item lines on the Amazon order-details pages read in Chrome 2026-11-24
16:5x: $8.74 (subtotal 8.74, ship 0, tax 0.61, total 9.35) and $7.49 (subtotal 7.49,
ship 0, tax 0.52, total 8.01).

B0CRQ21J7T is a 4-pack of USB-A male to bare-wire pigtails: pack 4, stock in pieces.
B0B9BFWJR1 is a 25-piece hex bit SET, an assortment, so ONE unit, pack 1.

A third order the same afternoon (113-0591513-2973849, BEICHI 12-pack flameless LED
tealights, $11.88) is household decor and was skipped, not imported.

part_find.py was run 2026-11-24 16:5x for 'USB pigtail' and 'hex bit': no bare-wire USB
pigtail and no hex-shank Allen bit set exist (closest: DC barrel pigtails #1200/#1201,
the Wiha precision hex driver set #1413). This script re-checks before creating.

Dry run prints duplicates and candidate categories; --commit --cat-usb <pk> --cat-bits <pk>
writes. PLACED, never received.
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

RUN = "16:40 daytime sweep 2026-11-24"
ISSUE = datetime.date(2026, 11, 24)
ARRIVE = datetime.date(2026, 11, 25)

ORDERS = [
    dict(
        key="usb",
        order="113-9978472-7452210",
        asin="B0CRQ21J7T",
        qty=1, price="8.74", pack="4",
        name="Cable, USB-A male plug to bare-wire pigtail, 4-wire, USB 2.0",
        desc=("orig: HATMINI 4Pcs USB 2.0 Male Plug 4pin Bare Wire USB Power Data Cable DIY "
              "Pigtail Cable for USB Equipment Installed or Replacement Repair DIY Cable (USB A Male)"),
        kw=("USB-A, USB A male, USB 2.0, pigtail, bare wire, flying leads, tinned leads, 4-wire, "
            "VBUS, D+, D-, GND, 5V power lead, USB power cable, DIY, repair, HATMINI"),
        notes=("USB-A male plug on one end, four bare (unterminated) wires on the other: VBUS, D-, "
               "D+, GND. For powering a 5 V device from a USB port or splicing a USB plug onto a "
               "project. Length not stated on the order page. Sold as a 4-pack (Amazon B0CRQ21J7T, "
               "seller yimaihui); stock counts cables, the supplier part carries pack 4."),
        sp_desc="HATMINI USB-A male to bare-wire pigtail, 4-pack",
        terms=["usb pigtail", "bare wire", "usb 2.0 male plug", "hatmini", "usb power cable",
               "pigtail cable", "B0CRQ21J7T"],
        dup_words=["usb", "pigtail"],
        cat_terms=["cable", "wire", "usb", "connector"],
    ),
    dict(
        key="bits",
        order="113-7081193-5689035",
        asin="B0B9BFWJR1",
        qty=1, price="7.49", pack="1",
        name="Hex (Allen) driver bit set, SAE + metric, magnetic tips, 25 pc",
        desc=("orig: Premium 25-Piece Allen Key Drill Bit Set - Durable Allen Wrench Bits with Strong "
              "Magnetic Tips, SAE & Metric Hex Keys"),
        kw=("hex bit, allen bit, allen key bit, hex key, driver bit, drill driver bit, impact bit, "
            "SAE, metric, magnetic, 25 piece, bit set, SEDY TOOLS"),
        notes=("25-piece set of hex (Allen) driver bits, SAE and metric sizes, magnetic tips, for a "
               "drill or driver. Shank size not stated on the order page (read it off the set). An "
               "assortment: ONE unit, pack 1. Amazon B0B9BFWJR1, seller SEDY TOOLS."),
        sp_desc="SEDY 25-piece SAE+metric hex (Allen) driver bit set",
        terms=["allen bit", "hex bit", "allen key", "hex key set", "driver bit", "bit set",
               "sedy", "B0B9BFWJR1"],
        dup_words=["allen", "hex bit"],
        cat_terms=["tool", "hand", "bit", "driver", "tooling"],
    ),
]

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
ap.add_argument("--cat-usb", type=int)
ap.add_argument("--cat-bits", type=int)
args = ap.parse_args()
cat_arg = {"usb": args.cat_usb, "bits": args.cat_bits}

amazon = Company.objects.get(name="Amazon")

for o in ORDERS:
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
    o["dup"] = dup

if not args.commit:
    raise SystemExit("\nDRY RUN -- add --commit --cat-usb <pk> --cat-bits <pk>")

for o in ORDERS:
    pk = cat_arg[o["key"]]
    assert pk, f"--cat-{o['key']} required with --commit"
    category = PartCategory.objects.get(pk=pk)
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

    dup = o["dup"]
    if dup.exists():
        assert dup.count() == 1
        po = dup.first()
        if po.lines.count():
            print(f"SKIP {order}: {po.reference} already has lines")
            continue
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
                 f"per pack of {o['pack']}, shipping $0.00.\n\nPLACED, not received.")
    assert note_text(po).startswith("Auto-created"), "PO note did not stick"
    li = PurchaseOrderLineItem(order=po, part=sp, quantity=o["qty"],
                               purchase_price=o["price"], purchase_price_currency="USD")
    li.save()
    li.refresh_from_db()
    assert float(li.quantity) == o["qty"] and float(li.purchase_price.amount) == float(o["price"])
    po.refresh_from_db()
    print(f"CREATED {po.reference} supplier_ref={po.supplier_reference} status={po.status} "
          f"target={po.target_date} lines={po.lines.count()} ({o['qty']} x sp #{sp.pk} @ {o['price']})")
