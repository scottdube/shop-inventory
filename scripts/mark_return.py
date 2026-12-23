#!/usr/bin/env python3
"""Mark a PLACED, never-received order as going back: status 60 RETURNED, complete_date left unset.

The PO-0182 / 0259 / 0338 path, which had been a new one-off script each time. refund_watch.py reads 60
as "a return is in play" and lists it until [REFUND-CONFIRMED] lands. Not cancelled: the goods arrived.
REFUSES if any line was received or stock came from this order; that is plugins/receiving/returns.py's
job (scripts/returns.py), which quarantines the row until the refund.

    itq run scripts/mark_return.py PO-0336 --said "336 is also going to be returned" [--commit]
"""
import argparse, datetime, os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from django.db import transaction
from order.models import PurchaseOrder
from stock.models import StockItem
from plugins.notes_compat import note_text, note_append
ap = argparse.ArgumentParser()
ap.add_argument("reference"); ap.add_argument("--said", required=True, help="Scott's words"); ap.add_argument("--commit", action="store_true")
a = ap.parse_args()
with transaction.atomic():
    po = PurchaseOrder.objects.get(reference=a.reference)
    print(po.reference, po.status_text, "|", po.description, "|", (po.metadata or {}).get("amazon_mail")); print(note_text(po), "\n")
    for l in po.lines.all():
        p = l.part.part
        print(f"  line {l.quantity:g} received {l.received:g} {l.purchase_price} | #{p.pk} {p.name} | other stock {p.total_stock:g}")
    if po.status != 20: sys.exit(f"REFUSED: status is {po.status_text}, expected Placed")
    if any(l.received for l in po.lines.all()) or StockItem.objects.filter(purchase_order=po).exists():
        sys.exit("REFUSED: goods were booked in; use scripts/returns.py")
    note = f'{datetime.date.today()}: status RETURNED (pending). Scott: "{a.said}". Never booked into stock. Refund not yet seen.'
    PurchaseOrder.objects.filter(pk=po.pk).update(status=60)
    note_append(po, note)
    po = PurchaseOrder.objects.get(pk=po.pk)
    assert po.status == 60 and po.complete_date is None and note[:40] in note_text(po), "did not stick"
    print("->", po.reference, po.status_text, "complete_date", po.complete_date)
    if not a.commit: transaction.set_rollback(True); print("DRY RUN")
