#!/usr/bin/env python3
"""Overnight 2026-11-27 queue C lookup: Amazon 113-9170043-8245851 (SWANLAKE 11-piece
multimeter test lead set, ASIN B0F2HQR4F5, 1 x 12.79, placed 2026-11-26).

Read-only. The 22:40 run's po_1126_2240_amazon.py named part #355 as an existing
SWANLAKE 11-piece probe set, so this is probably a reorder: show #355 and its
supplier parts, any PO already keyed on the order number, and any other row that
could be the same item.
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
from part.models import Part  # noqa: E402

ORDER = "113-9170043-8245851"
ASIN = "B0F2HQR4F5"

for po in PurchaseOrder.objects.filter(Q(supplier_reference__icontains=ORDER) | Q(reference=ORDER)
                                       | Q(description__icontains=ORDER)):
    print(f"EXISTING PO {po.reference} sref={po.supplier_reference} status={po.status} lines={po.lines.count()}")

print("sp by ASIN:", [(s.pk, s.part_id, s.supplier.name, s.pack_quantity) for s in
                      SupplierPart.objects.filter(SKU__iexact=ASIN)])

p = Part.objects.filter(pk=355).first()
if p:
    print(f"#355 name={p.name!r} active={p.active} img={'Y' if p.image else 'N'} "
          f"cat={p.category.pathstring if p.category else '-'} IPN={p.IPN!r}")
    print(f"   desc={(p.description or '')[:250]!r}")
    print(f"   kw={(p.keywords or '')[:200]!r}")
    for s in p.supplier_parts.all():
        print(f"   sp #{s.pk} {s.supplier.name}:{s.SKU} pack={s.pack_quantity}/{s.pack_quantity_native} "
              f"link={s.link or '-'} desc={(s.description or '')[:120]!r}")
    for st in p.stock_items.all():
        print(f"   stock #{st.pk} qty={st.quantity} loc={st.location.pathstring if st.location else '-'}")

hits = Part.objects.filter(Q(name__icontains="SWANLAKE") | Q(description__icontains="SWANLAKE")
                           | Q(name__icontains="test lead") | Q(description__icontains="11-Piece")
                           | Q(IPN__iexact=ASIN))
for h in hits.order_by("pk"):
    print(f"hit #{h.pk} active={h.active} {h.name[:70]!r} | {(h.description or '')[:100]!r}")
