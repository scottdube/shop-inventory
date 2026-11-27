#!/usr/bin/env python3
"""12:40 daytime sweep 2026-11-27 queue C lookup: Amazon 113-9689868-0362614
(Twdrer 7-size plastic beaker set + 20 x 3 ml pipettes, ASIN B082WXJTH9, 1 x 12.99).

Read-only. Shows any PO keyed on the order, any supplier part on the ASIN, any part
that could be the same item (beaker / pipette / graduated / Twdrer), and the
categories a lab-ware part could go in.
"""
import os
import sys

import django
from django.db.models import Q

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from company.models import SupplierPart  # noqa: E402
from order.models import PurchaseOrder  # noqa: E402
from part.models import Part, PartCategory  # noqa: E402

ORDER = "113-9689868-0362614"
ASIN = "B082WXJTH9"

for po in PurchaseOrder.objects.filter(Q(supplier_reference__icontains=ORDER) | Q(reference=ORDER)
                                       | Q(description__icontains=ORDER)):
    print(f"EXISTING PO {po.reference} sref={po.supplier_reference} status={po.status} lines={po.lines.count()}")

print("sp by ASIN:", [(s.pk, s.part_id, s.supplier.name, s.pack_quantity) for s in
                      SupplierPart.objects.filter(SKU__iexact=ASIN)])

terms = ["beaker", "pipette", "pipet", "dropper", "graduated", "Twdrer", "measuring cup", "lab "]
q = Q(IPN__iexact=ASIN)
for t in terms:
    q |= Q(name__icontains=t) | Q(description__icontains=t) | Q(keywords__icontains=t)
for h in Part.objects.filter(q).order_by("pk"):
    print(f"hit #{h.pk} active={h.active} cat={h.category.pathstring if h.category else '-'} "
          f"{h.name[:70]!r} | {(h.description or '')[:110]!r}")

cq = Q()
for t in ["lab", "chem", "consum", "shop suppl", "supplies", "etch", "measur"]:
    cq |= Q(name__icontains=t)
for c in PartCategory.objects.filter(cq).order_by("pk"):
    print(f"cat #{c.pk} {c.pathstring} parts={c.parts.count()}")
