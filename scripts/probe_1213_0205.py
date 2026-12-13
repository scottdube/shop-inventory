#!/usr/bin/env python3
"""Overnight 2026-12-13 probe: queue A open-PO pool + inflow, queue D empty keywords.

Read-only. Same shape as probe_1212_0205.py. The 12-12 run saw no inflow past
#1555; daytime tonie-rocket board sessions on 12-12 may have made parts, so
inflow tonight is anything past #1555. Also prints unpriced lines on placed POs
and any APPROVED decision lines not yet executed.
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

HWM = 1555

placed = PurchaseOrder.objects.filter(status=PurchaseOrderStatus.PLACED.value)
print(f"placed POs: {placed.count()}")
seen = set()
for po in placed.order_by("-pk")[:60]:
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
              f"link={p.link or '-'} splink={sp.link or '-'} "
              f"kw={'Y' if p.keywords else 'N'} name={p.name[:70]!r}")
    if po.lines.count() == 0:
        print(f"STUB {po.reference} sref={po.supplier_reference} "
              f"supplier={po.supplier.name if po.supplier else '-'} no lines")

hwm = Part.objects.order_by("-pk").first()
print(f"part HWM: {hwm.pk} {hwm.name[:60]!r}")
for p in Part.objects.filter(pk__gt=HWM).order_by("pk"):
    skus = ",".join(f"{sp.supplier.name}:{sp.SKU}" for sp in p.supplier_parts.all())
    print(f"recent {p.pk} img={'Y' if p.image else 'N'} kw={'Y' if p.keywords else 'N'} "
          f"active={p.active} sp=[{skus}] {p.name[:70]!r}")
    print(f"   cat={p.category.pathstring if p.category else '-'}")
    print(f"   desc={(p.description or '')[:200]!r}")
    print(f"   kw={(p.keywords or '')[:200]!r}")
    print(f"   link={p.link or '-'}")

act = Part.objects.filter(active=True)
empty_kw = act.filter(Q(keywords__isnull=True) | Q(keywords=""))
print(f"active empty-keywords: {empty_kw.count()}")
for p in empty_kw.order_by("pk")[:30]:
    print(f"  KW {p.pk} cat={p.category.pathstring if p.category else '-'} "
          f"desc={(p.description or '')[:80]!r} name={p.name[:60]!r}")
noimg = act.filter(Q(image="") | Q(image__isnull=True))
have = act.count() - noimg.count()
print(f"coverage: {have}/{act.count()} active parts have an image")
for p in noimg.order_by("-pk")[:10]:
    skus = ",".join(f"{sp.supplier.name}:{sp.SKU}" for sp in p.supplier_parts.all())
    print(f"  NOIMG-ACTIVE {p.pk} sp=[{skus}] link={p.link or '-'} {p.name[:60]!r}")
for po in PurchaseOrder.objects.order_by("-pk")[:5]:
    print(f"PO {po.reference} sref={po.supplier_reference} status={po.status} "
          f"supplier={po.supplier.name if po.supplier else '-'} "
          f"created={po.creation_date} lines={po.lines.count()}")

ROOT = "/Volumes/4TB_Removable/inventree"
pend = os.path.join(ROOT, "pending_decisions.md")
try:
    with open(pend) as fh:
        lines = fh.read().splitlines()
except OSError as e:
    print(f"pending_decisions: {e}")
    lines = []
section = ""
open_n = 0
for ln in lines:
    if ln.startswith("## "):
        section = ln
        continue
    if ln.lstrip().startswith("- [ ]"):
        open_n += 1
    if "APPROVED" in ln and "done" not in section and "declined" not in section:
        print(f"  APPROVED-PENDING [{section}] {ln[:220]}")
    if "last-po-sweep" in ln:
        print(f"  {ln}")
print(f"pending_decisions.md: {len(lines)} lines, {open_n} open items")
