"""Read-only, runs on the Mini: what InvenTree already knows about Amazon, as JSON.

Feeds scripts/amazon_export.py on the laptop. Prints one line, "JSON" + payload:
  orders: supplier_reference -> {ref, status, lines:[{pk, sku, qty, price}]}
  asins:  Amazon SupplierPart SKU -> [{sp, part, name, active, pack}]
"""
import json
import os
import re
import sys

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from company.models import Company, SupplierPart  # noqa: E402
from order.models import PurchaseOrder  # noqa: E402

OID = re.compile(r"\d{3}-\d{7}-\d{7}")
amz = Company.objects.get(name="Amazon")

orders = {}
for po in PurchaseOrder.objects.filter(supplier=amz):
    ids = set(OID.findall(f"{po.supplier_reference or ''} {po.description or ''}"))
    lines = [{"pk": ln.pk, "sku": ln.part.SKU if ln.part else None, "qty": float(ln.quantity),
              "price": float(ln.purchase_price.amount) if ln.purchase_price is not None else None}
             for ln in po.lines.all()]
    for i in ids:
        orders[i] = {"ref": po.reference, "status": po.status, "lines": lines}

asins = {}
for sp in SupplierPart.objects.filter(supplier=amz).select_related("part"):
    asins.setdefault(sp.SKU.upper(), []).append(
        {"sp": sp.pk, "part": sp.part_id, "name": sp.part.name, "active": sp.part.active,
         "pack": float(sp.pack_quantity_native)})

print("JSON" + json.dumps({"orders": orders, "asins": asins}))
