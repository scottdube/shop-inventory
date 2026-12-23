#!/usr/bin/env python3
"""Book PO-0338 (9 V center-negative pedal adapter) for return, and give the PO-0339 glue its home.

Scott, 2026-12-23: "339 is here, 338 is to be returned". PO-0338 goes the PO-0259 / PO-0182 way: never
received, no stock rows, so status 60 RETURNED with complete_date None. refund_watch.py keeps it listed
until [REFUND-CONFIRMED] lands. Not cancelled: the goods did arrive. No reason given, none recorded.
#1578's default_location becomes the Adhesives bin (where the other adhesives live); its stock row is
NOT moved there, because nobody has said it was put there.

    itq run scripts/return_po338_1223.py [--commit]
"""
import os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from django.db import transaction
from order.models import PurchaseOrder
from part.models import Part
from stock.models import StockItem, StockLocation
from plugins.notes_compat import note_text, note_append
NOTE = '2026-12-23: status RETURNED (pending). Scott: "338 is to be returned". Delivered 2026-12-19, never booked into stock. Refund not yet seen.'
with transaction.atomic():
    po = PurchaseOrder.objects.get(reference="PO-0338"); ln = po.lines.get()
    assert ln.part.part_id == 1575 and po.status == 20 and float(ln.received) == 0
    assert not StockItem.objects.filter(part_id=1575).exists()
    PurchaseOrder.objects.filter(pk=po.pk).update(status=60)
    note_append(po, NOTE)
    po = PurchaseOrder.objects.get(pk=po.pk)
    assert po.status == 60 and po.complete_date is None and NOTE[:40] in note_text(po)
    home = StockLocation.objects.get(pathstring="SLN/Storage/WS2/WS2-S4/Adhesives")
    Part.objects.filter(pk=1578).update(default_location=home)
    g = Part.objects.get(pk=1578); assert g.default_location_id == home.pk
    print(po.reference, po.status_text, "complete_date", po.complete_date, "| #1578 home", g.default_location.pathstring)
    if "--commit" not in sys.argv: transaction.set_rollback(True); print("DRY RUN")
