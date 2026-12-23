"""Receive PO-0337 (ALLECIN 24-value electrolytic kit, 240 pcs) and explode it into value stock.

Scott 2026-12-23: "337 is also rec and should be exploded". Same listing (B0C1VBXCQM) as the LRD
copy exploded by seed_allecin_lrd.py, so the 24 value-parts are reused and none is created.
10 per value is the LID's number, not a tally: rows are [ESTIMATE] with no stocktake date.

The kit is a LOCATION, under SLN/Receiving because nobody has said which drawer it is in. Filing it
in L2-D4/Kits by plan would claim a sighting nobody made. Re-parent it with .save() (not .update(),
which leaves the MPTT tree and pathstring behind) once Scott says where it lives.

No stock row is made for kit part #6: it is retired, and a kit row beside its own contents counts the
goods twice. The PO line is marked received and the order closed here for the same reason
receive_po.py cannot be used. Cost per piece = line price / 240.

    itq run scripts/explode_allecin_sln.py [--commit]
"""
import datetime, os, sys, time, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from decimal import Decimal
from django.db import OperationalError, transaction
from order.models import PurchaseOrder
from part.models import Part
from stock.models import StockItem, StockLocation
from plugins.notes_compat import note_text, note_set, note_append

COMMIT = "--commit" in sys.argv
WHEN, PER, NAME = datetime.date(2026, 12, 23), 10, "Kit - ALLECIN 24-Value Electrolytic"
DESC = ("ALLECIN 240pcs electrolytic kit, 24 values x 10 pcs, 10-50V, 0.1-1000uF. SLN copy, received "
        "2026-12-23 from PO-0337 (Scott). In Receiving until its drawer is known. Kit part #6 (retired).")


class DryRun(Exception):
    pass


def work():
    with transaction.atomic():
        po = PurchaseOrder.objects.get(reference="PO-0337")
        ln = po.lines.get()
        assert ln.part.part_id == 6 and float(ln.quantity) == 1, "not the kit line"
        recv = StockLocation.objects.get(pk=472)
        assert recv.pathstring == "SLN/Receiving", recv.pathstring
        # The LRD copy's rows ARE the lid: same listing, transcribed from its photo.
        src = StockLocation.objects.get(pk=662)
        parts = [s.part for s in StockItem.objects.filter(location=src).select_related("part").order_by("pk")]
        assert len(parts) == 24 == len({p.pk for p in parts}) and all(p.active for p in parts), len(parts)
        loc = StockLocation.objects.filter(parent=recv, name=NAME).first() or \
            StockLocation.objects.create(parent=recv, name=NAME, description=DESC)
        if po.status == 30 or StockItem.objects.filter(location=loc).exists():
            print("already done, nothing written"); return
        unit = (Decimal(str(ln.purchase_price.amount)) / (24 * PER)).quantize(Decimal("0.000001"))
        for p in parts:
            s = StockItem.objects.create(part=p, location=loc, quantity=PER, purchase_order=po,
                                         purchase_price=unit, purchase_price_currency="USD")
            note_set(s, f"[ESTIMATE] Kit card claim: ALLECIN 240pcs 24-value electrolytic, **10 pcs per value** "
                        f"(printed on the lid of the same kit at LRD, not divided out).\n\nNOT counted. New kit "
                        f"received {WHEN} from PO-0337 (Scott), ${unit} each. Correct it on a physical count.")
        ln.received = ln.quantity; ln.save(); ln.refresh_from_db()
        PurchaseOrder.objects.filter(pk=po.pk).update(status=30, complete_date=WHEN)
        note_append(Part.objects.get(pk=6),
                    f"=== SLN COPY EXPLODED {WHEN} ===\nBought new on PO-0337, received at SLN (Scott). Its values "
                    f"live as stock in '{NAME}' (loc {loc.pk}), 10 pcs per value, [ESTIMATE] from the lid. This "
                    f"supersedes 'SLN COPY UNCONFIRMED' for search purposes; an older SLN copy is still unseen.")
        # re-read everything
        po.refresh_from_db(); loc.refresh_from_db()
        rows = list(StockItem.objects.filter(location=loc).select_related("part").order_by("pk"))
        assert len(rows) == 24 and all(float(s.quantity) == PER and s.stocktake_date is None
                                       and note_text(s).startswith("[ESTIMATE]") for s in rows), "rows wrong"
        assert po.status == 30 and float(ln.received) == 1, "order did not close"
        assert "SLN COPY EXPLODED" in note_text(Part.objects.get(pk=6)), "kit note missing"
        for s in rows:
            print(f"  si{s.pk} #{s.part_id} {s.part.name}: {s.quantity:g} at {s.purchase_price}")
        print(f"[{loc.pk}] {loc.pathstring}: {len(rows)} rows, {sum(float(s.quantity) for s in rows):g} pcs")
        print(f"{po.reference} status {po.status} complete {po.complete_date}, line received {ln.received:g}")
        if not COMMIT:
            raise DryRun


for i in range(6):
    try:
        work(); print("COMMITTED" if COMMIT else ""); break
    except DryRun:
        print("DRY RUN, rolled back"); break
    except OperationalError as e:
        if "locked" not in str(e).lower() or i == 5:
            raise
        time.sleep(0.5 * 2 ** i)
