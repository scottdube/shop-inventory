#!/usr/bin/env python3
"""Receive a purchase order whose goods were INSTALLED on arrival, and close it.

Written 2026-10-08 while Scott walked the open-PO list from the bench:
"po 171 rec all deployed at flight sim", "po 169 rec, deployed flight sim".
Hardware that is wired into the sim (or the building) is not inventory, but
the ORDER still has to be received and closed or it ages into OVERDUE.

What it does, per outstanding line:
  - books the pieces (pack-aware, piece price = line price / pack) as a stock
    row at --to, exactly as receive_po.py would, so the receipt is on record;
  - then writes "DEPLOYED <why>, N pcs from PO-x at $y" onto the PART notes
    and DELETES the row. A row kept at 0 was tried first (2026-10-08) and Scott
    saw it on the dashboard and the location list: "shows up on dashboard
    even though it is marked as returned". Zero rows are still rows. The PO
    line keeps the price; the part note keeps the fate;
  - virtual parts (STL downloads) get no row at all, only the line receipt.
Then closes the order.

    itq run scripts/deploy_po.py PO-0169 --to 624 --why "flight sim cockpit"
    itq run scripts/deploy_po.py PO-0169 --to 624 --why "flight sim cockpit" --commit

Dry run by default. --keep <part_pk> [...] leaves those parts in stock
(the one plug of six that was not installed, etc).
"""
import argparse
import datetime
import os
import sys
from decimal import Decimal

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from django.contrib.auth.models import User  # noqa: E402
from order.models import PurchaseOrder  # noqa: E402
from part.models import Part  # noqa: E402
from stock.models import StockItem, StockLocation  # noqa: E402
from plugins.notes_compat import note_text, note_set, note_append, note_prepend, filter_notes  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("reference")
ap.add_argument("--to", required=True, help="StockLocation pk the goods were received at")
ap.add_argument("--why", required=True, help="where it was installed, in Scott's words")
ap.add_argument("--keep", nargs="*", type=int, default=[], help="part pks NOT deployed")
ap.add_argument("--commit", action="store_true")
a = ap.parse_args()

po = PurchaseOrder.objects.get(reference=a.reference)
dest = StockLocation.objects.get(pk=int(a.to))
user = User.objects.filter(is_superuser=True).first()
when = datetime.date.today()
print(f"{po.reference}  status={po.status}  {po.description[:60]}")
print(f"received at {dest.pathstring}, deployed: {a.why}\n")

plan = []
def _money(u):
    return f"${u:.4f}" if u is not None else "price not yet known (needs-price)"


for ln in po.lines.all():
    outstanding = float(ln.quantity) - float(ln.received)
    if outstanding <= 0:
        print(f"  = already received: {ln.part.part.name[:50]}")
        continue
    sp = ln.part
    pack = float(sp.pack_quantity_native or 1)
    pieces = outstanding * pack
    # A needs-price line (Amazon order page unreadable) has no price yet; deploy it
    # anyway and say so, rather than crash or book $0 as if it were known.
    unit = (Decimal(str(ln.purchase_price.amount)) / Decimal(str(pack))
            if ln.purchase_price is not None else None)
    keep = sp.part.pk in a.keep
    virt = sp.part.virtual
    plan.append((ln, sp, pack, pieces, unit, keep, virt))
    tag = "VIRTUAL, no row" if virt else ("KEEP in stock" if keep else "DEPLOY -> 0")
    print(f"  {outstanding:g} x pack {pack:g} = {pieces:g} at {_money(unit)}  {tag}")
    print(f"     {sp.part.name[:60]}")

if not a.commit:
    print("\nDRY RUN - nothing written. Re-run with --commit.")
    sys.exit(0)

for ln, sp, pack, pieces, unit, keep, virt in plan:
    if not virt:
        row = StockItem.objects.create(
            part=sp.part, location=dest, quantity=pieces,
            supplier_part=sp, purchase_order=po,
            purchase_price=unit, purchase_price_currency="USD")
        row.refresh_from_db()
        note_set(row, (f"RECEIVED {pieces:g} on {when} from {po.reference} at {_money(unit)} each "
                       f"(line qty {float(ln.quantity):g} x pack {pack:g})."))
        assert float(row.quantity) == pieces, "quantity did not stick"
        if not keep:
            part = sp.part
            line = (f"DEPLOYED {a.why} {when} (Scott): {pieces:g} pcs from "
                    f"{po.reference} at {_money(unit)} each. Not inventory any more; "
                    f"the PO carries the price.")
            note_append(part, line)
            assert line[:20] in note_text(Part.objects.get(pk=part.pk)), "part note did not stick"
            rid = row.pk
            row.delete()
            assert not StockItem.objects.filter(pk=rid).exists(), "row not deleted"
            print(f"  + {sp.part.name[:44]}: received {pieces:g}, deployed, row removed")
        else:
            print(f"  + row {row.pk}: {sp.part.name[:44]} -> {float(row.quantity):g} kept")
    ln.received = ln.quantity
    ln.save(); ln.refresh_from_db()
    assert float(ln.received) == float(ln.quantity), "line did not mark received"

po.refresh_from_db()
if all(float(l.received) >= float(l.quantity) for l in po.lines.all()):
    PurchaseOrder.objects.filter(pk=po.pk).update(status=30, complete_date=when)
    po.refresh_from_db()
    assert po.status == 30, "order did not close"
    print(f"\n{po.reference} CLOSED - status 30, complete_date {po.complete_date}")
else:
    print(f"\n{po.reference} left open - lines still outstanding")
