#!/usr/bin/env python3
"""Overnight 2026-12-23 02:05 probe: queue A open-PO pool + inflow, queue D empty keywords.

Read-only. Same shape as probe_1221_0205.py. Prints every part past #1580 and
the open decision-queue items, so the sweep can tell what is already asked.
"""
import os
import sys

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from django.db.models import Q  # noqa: E402
from order.models import PurchaseOrder  # noqa: E402
from order.status_codes import PurchaseOrderStatus  # noqa: E402
from part.models import Part  # noqa: E402

HWM = 1580

placed = PurchaseOrder.objects.filter(status=PurchaseOrderStatus.PLACED.value)
print(f"placed POs: {placed.count()}")
seen = set()
for po in placed.order_by("-pk"):
    for line in po.lines.all():
        if line.purchase_price is None:
            print(f"UNPRICED {po.reference} sref={po.supplier_reference} "
                  f"supplier={po.supplier.name if po.supplier else '-'} "
                  f"line={line.pk} qty={line.quantity} "
                  f"part={line.part.part_id if line.part else '-'}")
        sp = line.part
        if not sp or sp.part_id in seen:
            continue
        p = sp.part
        seen.add(p.pk)
        if p.image:
            continue
        print(f"NOIMG {po.reference} sref={po.supplier_reference} part={p.pk} "
              f"sku={sp.SKU} supplier={sp.supplier.name} active={p.active} "
              f"link={sp.link or p.link} name={p.name[:70]!r}")
    if po.lines.count() == 0:
        print(f"STUB {po.reference} sref={po.supplier_reference} "
              f"supplier={po.supplier.name if po.supplier else '-'} no lines")
print("newest POs:")
for po in PurchaseOrder.objects.order_by("-pk")[:12]:
    print(f"  {po.reference} sref={po.supplier_reference} {po.supplier.name if po.supplier else '-'} "
          f"status={po.status} lines={po.lines.count()} {po.description[:60]!r}")

for p in Part.objects.filter(pk__gt=HWM).order_by("pk"):
    skus = ",".join(f"{sp.supplier.name}:{sp.SKU}" for sp in p.supplier_parts.all())
    print(f"recent {p.pk} img={'Y' if p.image else 'N'} kw={'Y' if p.keywords else 'N'} "
          f"active={p.active} sp=[{skus}] link={p.link} {p.name[:70]!r}")
    print(f"   cat={p.category.pathstring if p.category else '-'} desc={(p.description or '')[:200]!r}")

act = Part.objects.filter(active=True)
empty_kw = act.filter(Q(keywords__isnull=True) | Q(keywords=""))
print(f"active empty-keywords: {empty_kw.count()}")
for p in empty_kw.order_by("pk")[:80]:
    print(f"  KW {p.pk} cat={p.category.pathstring if p.category else '-'} "
          f"desc={(p.description or '')[:120]!r} name={p.name[:80]!r}")
noimg = act.filter(Q(image="") | Q(image__isnull=True))
print(f"coverage: {act.count() - noimg.count()}/{act.count()} active parts have an image")

pend = "/Volumes/4TB_Removable/inventree/pending_decisions.md"
with open(pend) as fh:
    lines = fh.read().splitlines()
section = ""
open_n = 0
for ln in lines:
    if ln.startswith("## "):
        section = ln
        continue
    if ln.lstrip().startswith("- [ ]"):
        open_n += 1
        print(f"  OPEN [{section[:25]}] {ln[:420]}")
    if "APPROVED" in ln and "done" not in section and "declined" not in section:
        print(f"  APPROVED-PENDING [{section}] {ln[:300]}")
    if "last-po-sweep" in ln:
        print(f"  {ln[:300]}")
print(f"pending_decisions.md: {len(lines)} lines, {open_n} open items")
