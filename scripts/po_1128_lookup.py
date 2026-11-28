#!/usr/bin/env python3
"""Overnight 2026-11-28 queue C lookup (read-only): does Amazon 111-9477585-4681826
(VIVO dual monitor mount STAND-V002K, $46.28, placed 2026-11-27) have a PO, a
part, or a pending decision line? Also sibling monitor part #1547 for context."""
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

ORDER = "111-9477585-4681826"
for po in PurchaseOrder.objects.filter(Q(supplier_reference__icontains=ORDER) | Q(reference=ORDER)
                                       | Q(description__icontains=ORDER)):
    print(f"EXISTING PO {po.reference} sref={po.supplier_reference} status={po.status}")
print("sp STAND-V002K:", [(s.pk, s.part_id, s.SKU) for s in SupplierPart.objects.filter(SKU__icontains="V002")])
for h in Part.objects.filter(Q(name__icontains="VIVO") | Q(name__icontains="monitor mount")
                             | Q(name__icontains="monitor arm") | Q(description__icontains="STAND-V002")):
    print(f"hit #{h.pk} active={h.active} {h.name[:70]!r}")
p = Part.objects.filter(pk=1547).first()
if p:
    print(f"#1547 {p.name[:60]!r} cat={p.category.pathstring if p.category else '-'}")

for path in ("/Volumes/4TB_Removable/inventree/pending_decisions.md",):
    with open(path) as f:
        for ln in f:
            if ORDER in ln or "VIVO" in ln or "monitor mount" in ln.lower():
                print("DECISION LINE:", ln.rstrip()[:240])
