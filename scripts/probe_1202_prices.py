#!/usr/bin/env python3
"""Overnight 2026-12-02: PLACED PO lines with no purchase_price. Read-only.

Queue C says an Amazon stub or unpriced line gets its per-item price from the
order-details page. This lists what is still unpriced so the run knows whether
there is any such page to read tonight.
"""
import os
import sys

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from order.models import PurchaseOrder  # noqa: E402
from order.status_codes import PurchaseOrderStatus  # noqa: E402

placed = PurchaseOrder.objects.filter(status=PurchaseOrderStatus.PLACED.value)
n = 0
for po in placed.order_by("pk"):
    lines = list(po.lines.all())
    if not lines:
        n += 1
        print(f"STUB {po.reference} sref={po.supplier_reference} "
              f"supplier={po.supplier.name if po.supplier else '-'} created={po.creation_date}")
        continue
    for line in lines:
        if line.purchase_price is None:
            n += 1
            sp = line.part
            print(f"UNPRICED {po.reference} sref={po.supplier_reference} "
                  f"supplier={po.supplier.name if po.supplier else '-'} qty={line.quantity} "
                  f"sku={sp.SKU if sp else '-'} part={sp.part_id if sp else '-'} "
                  f"created={po.creation_date}")
print(f"placed POs: {placed.count()}, stub or unpriced lines: {n}")
for ref in ("PO-0308", "PO-0309"):
    po = PurchaseOrder.objects.filter(reference=ref).first()
    if po:
        print(f"CHECK {ref} sref={po.supplier_reference} status={po.status}")
