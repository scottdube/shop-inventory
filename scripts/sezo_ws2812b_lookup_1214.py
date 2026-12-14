#!/usr/bin/env python3
"""Read-only: is held Amazon order 113-1377789-9812262 a reorder?

The 2026-12-13 Amazon seller-feedback mail identifies that order's one item as
SEZO WS2812B ECO strip, 1 m, 144 LED/m, ASIN B097BXFDR3. Check whether that
ASIN is already on a SupplierPart, and list WS2812-ish parts for dedup, and
confirm no PO carries the order number yet.
"""
import os
import sys

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from django.db.models import Q  # noqa: E402
from company.models import SupplierPart  # noqa: E402
from order.models import PurchaseOrder  # noqa: E402
from part.models import Part  # noqa: E402

ASIN = "B097BXFDR3"
ORDER = "113-1377789-9812262"

for sp in SupplierPart.objects.filter(Q(SKU__icontains=ASIN) | Q(link__icontains=ASIN)):
    print(f"SP {sp.pk} sku={sp.SKU} supplier={sp.supplier.name} part={sp.part_id} "
          f"{sp.part.name[:70]!r}")
print("asin check done")

for p in Part.objects.filter(Q(name__icontains="WS2812") | Q(description__icontains="WS2812")
                             | Q(name__icontains="SEZO") | Q(description__icontains="SEZO")):
    print(f"PART {p.pk} active={p.active} img={'Y' if p.image else 'N'} {p.name[:80]!r}")
    print(f"    desc={(p.description or '')[:160]!r}")

pos = PurchaseOrder.objects.filter(Q(supplier_reference__icontains=ORDER) | Q(reference__icontains=ORDER))
print(f"PO for {ORDER}: {[po.reference for po in pos] or 'absent'}")
