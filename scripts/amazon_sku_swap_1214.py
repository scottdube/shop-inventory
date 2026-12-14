"""Replace stand-in Amazon SKUs with the ASIN from the order-history export (2026-12-14).

    itq push ~/Documents/amazon-exports/sku-swap-plan-2026-12-14.json /tmp/sku_swap.json
    itq run scripts/amazon_sku_swap_1214.py /tmp/sku_swap.json            # dry run
    itq run scripts/amazon_sku_swap_1214.py /tmp/sku_swap.json --commit

Why: old importers keyed Amazon supplier parts on "<order id>-<part pk>",
"ORDER-...", "AMZ-..." or a vendor code, so the export importer
(amazon_po_create.py), which looks supplier parts up by ASIN, would not find
them and would create duplicates on the next reorder.

swap:  SKU -> ASIN, link -> /dp/ASIN when empty, optional pack fix (.save(),
       the only write that sets pack_quantity_native), optional line fix
       (lines booked in pieces become one Amazon unit at the unit price; the
       line total must not change; stock rows are untouched, their per-piece
       prices were already right).
merge: the ASIN already sits on another supplier part of the same part, so the
       PO line and stock rows move there and the stand-in is deactivated, not
       deleted.
"""
import json
import os
import sys
from decimal import Decimal

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from django.db import transaction  # noqa: E402
from company.models import Company, SupplierPart  # noqa: E402
from order.models import PurchaseOrderLineItem  # noqa: E402
from stock.models import StockItem  # noqa: E402

plan = json.load(open(sys.argv[1]))
COMMIT = "--commit" in sys.argv
amz = Company.objects.get(name="Amazon")
problems = []


def f(x):
    return float(x) if x is not None else None


def line_check(sp, fix):
    lines = list(PurchaseOrderLineItem.objects.filter(part=sp))
    if not fix:
        return lines, None
    if len(lines) != 1:
        problems.append(f"sp{sp.pk}: line fix wants 1 line, has {len(lines)}")
        return lines, None
    ln = lines[0]
    q, p, r = fix
    old_total = f(ln.quantity) * f(ln.purchase_price.amount)
    if abs(old_total - q * p) > 0.02:
        problems.append(f"sp{sp.pk}: line total {old_total:.2f} != new {q * p:.2f}")
    if f(ln.received) != f(ln.quantity):
        problems.append(f"sp{sp.pk}: line not fully received ({f(ln.received)}/{f(ln.quantity)})")
    return lines, ln


def apply_line(ln, fix):
    q, p, r = fix
    PurchaseOrderLineItem.objects.filter(pk=ln.pk).update(quantity=Decimal(str(q)), received=Decimal(str(r)),
                                                          purchase_price=Decimal(str(p)))
    ln.refresh_from_db()
    assert (f(ln.quantity), f(ln.purchase_price.amount), f(ln.received)) == (q, p, r), f"line {ln.pk} re-read"


def set_pack(sp, pack):
    sp.pack_quantity = str(pack)
    sp.save()
    sp.refresh_from_db()
    assert f(sp.pack_quantity_native) == pack, f"sp{sp.pk} pack native {sp.pack_quantity_native}"


plans = []
for s in plan["swap"]:
    sp = SupplierPart.objects.get(pk=s["sp"])
    if sp.supplier_id != amz.pk:
        problems.append(f"sp{sp.pk}: not an Amazon supplier part")
    clash = SupplierPart.objects.filter(supplier=amz, part=sp.part, SKU__iexact=s["asin"]).exclude(pk=sp.pk)
    if clash.exists():
        problems.append(f"sp{sp.pk}: part {sp.part_id} already has {s['asin']} on sp{clash[0].pk}")
    elsewhere = list(SupplierPart.objects.filter(supplier=amz, SKU__iexact=s["asin"]).exclude(part=sp.part)
                     .values_list("pk", "part_id"))
    lines, ln = line_check(sp, s["line"])
    plans.append(("swap", s, sp, ln))
    print(f"SWAP  sp{sp.pk:>4} part {sp.part_id:>4} {sp.SKU[:28]:28} -> {s['asin']}"
          f"{'  pack ' + str(f(sp.pack_quantity_native)) + '->' + str(s['pack']) if s['pack'] else ''}"
          f"{'  line ' + ln.order.reference + ' ' + str((f(ln.quantity), f(ln.purchase_price.amount), f(ln.received))) + '->' + str(tuple(s['line'])) if ln else ''}"
          f"{'  link' if not (sp.link or '').count('/dp/') else ''}  | {sp.part.name[:40]}"
          f"{'  (ASIN also on other parts ' + str(elsewhere) + ')' if elsewhere else ''}")

for m in plan["merge"]:
    sp = SupplierPart.objects.get(pk=m["sp"])
    into = SupplierPart.objects.get(pk=m["into"])
    if into.part_id != sp.part_id or into.supplier_id != amz.pk or sp.supplier_id != amz.pk:
        problems.append(f"merge sp{sp.pk}->sp{into.pk}: different part or supplier")
    lines, ln = line_check(sp, m["line"])
    m["lines"] = [x.pk for x in lines]
    stock = list(StockItem.objects.filter(supplier_part=sp).values_list("pk", flat=True))
    plans.append(("merge", m, sp, ln))
    print(f"MERGE sp{sp.pk:>4} {sp.SKU[:28]:28} -> sp{into.pk} {into.SKU}"
          f"{'  pack ' + str(f(into.pack_quantity_native)) + '->' + str(m['pack']) if m['pack'] else ''}"
          f"  lines {[x.order.reference for x in lines]}{' -> ' + str(tuple(m['line'])) if m['line'] else ''}  stock {stock}  | {sp.part.name[:40]}")

for x in plan.get("leave", []):
    print(f"LEAVE sp{x['sp']}: {x['why']}")

if problems:
    print("STOP:\n  " + "\n  ".join(problems))
    sys.exit(1)
if not COMMIT:
    print(f"DRY RUN ok: {len(plans)} supplier parts -- add --commit")
    sys.exit(0)

for kind, s, sp, ln in plans:
    with transaction.atomic():
        if kind == "swap":
            if s["pack"]:
                set_pack(sp, s["pack"])
            sp.SKU = s["asin"]
            if not (sp.link or "").count("/dp/"):
                sp.link = f"https://www.amazon.com/dp/{s['asin']}"
            sp.save()
            sp.refresh_from_db()
            if sp.SKU != s["asin"]:
                SupplierPart.objects.filter(pk=sp.pk).update(SKU=s["asin"], link=f"https://www.amazon.com/dp/{s['asin']}")
                sp.refresh_from_db()
            assert sp.SKU == s["asin"] and "/dp/" in (sp.link or ""), f"sp{sp.pk} re-read {sp.SKU} {sp.link}"
            if ln:
                apply_line(ln, s["line"])
            print(f"SWAPPED sp{sp.pk} -> {sp.SKU} pack {f(sp.pack_quantity_native)}")
        else:
            into = SupplierPart.objects.get(pk=s["into"])
            if s["pack"]:
                set_pack(into, s["pack"])
            if not (into.link or "").count("/dp/"):
                SupplierPart.objects.filter(pk=into.pk).update(link=f"https://www.amazon.com/dp/{into.SKU}")
            PurchaseOrderLineItem.objects.filter(pk__in=s["lines"]).update(part=into)
            if ln:
                apply_line(ln, s["line"])
            assert all(x.part_id == into.pk for x in PurchaseOrderLineItem.objects.filter(pk__in=s["lines"])), "lines not moved"
            n = StockItem.objects.filter(supplier_part=sp).update(supplier_part=into)
            assert not StockItem.objects.filter(supplier_part=sp).exists()
            SupplierPart.objects.filter(pk=sp.pk).update(active=False)
            assert not SupplierPart.objects.get(pk=sp.pk).active
            assert not PurchaseOrderLineItem.objects.filter(part=sp).exists()
            print(f"MERGED sp{sp.pk} -> sp{into.pk} ({n} stock rows moved), sp{sp.pk} inactive")
print("COMMIT done")
