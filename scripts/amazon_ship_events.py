"""Amazon shipped/delivered mail -> PO target_date, and "delivered, not received".  MINI.

    itq push <events.json> /tmp/amazon_ship_events.json
    itq run scripts/amazon_ship_events.py /tmp/amazon_ship_events.json            # dry run
    itq run scripts/amazon_ship_events.py /tmp/amazon_ship_events.json --commit

Since 2026-12-05 Amazon POs are made from the order-history export, which carries no
expected delivery date, so BinScan's Pending tab ("> 3 days past target_date, nothing
received") could never flag a lost Amazon box. Amazon's own shipped/delivered mail is in
Gmail, which the block does not touch. The scheduled task "Amazon export watch" reads it
and hands this script one JSON list:

    [{"kind": "shipped" | "delivered", "at": "2026-12-13T19:08:53Z",
      "eta": "2026-12-14",            # shipped only; "Arriving tomorrow" resolved to a date
      "orders": ["113-...", ...],      # EVERY order number in the mail (see below)
      "place": "DOVER, NH"}, ...]

**One mail can cover several orders.** Measured 2026-12-14: the "Delivered 3 items"
mail of 12-12 printed `Order # 113-2762006-4452204` (PO-0325, 2 lines) in its text and
`orderId=113-1377789-9812262` (PO-0324, 1 line) in its tracking link: one box, two
orders. Taking only the "Order #" line would have missed PO-0324. So the task passes every
order number in the mail and this script applies the event to each.

What it writes, per PO (metadata key `amazon_mail`, so it is idempotent and re-runnable
over the same 21 days of mail):
  * target_date = eta, but only when target_date is empty or is the eta this script set
    before (a date a person typed is never overwritten). A later shipped mail for the same
    order (split shipment) moves it to the later eta.
  * delivered_at / place recorded. A PO still not complete gets reported ONCE as
    delivered-not-received (`alerted` set on --commit), so the email is not a daily nag.

Prints one JSON object. Orders with no PO yet (export not imported) are listed under
no_po and picked up on a later run while the mail is still inside the search window.
"""
import datetime
import json
import os
import re
import sys

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from django.db import transaction  # noqa: E402
from order.models import PurchaseOrder  # noqa: E402
from order.status_codes import PurchaseOrderStatusGroups  # noqa: E402

KEY = "amazon_mail"
ORDER_RE = re.compile(r"^\d{3}-\d{7}-\d{7}$")
SITE = {"NH": "SLN", "FL": "LRD"}


def site_of(place):
    m = re.search(r",\s*([A-Z]{2})\s*$", place or "")
    return SITE.get(m.group(1), "other") if m else "other"


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    commit = "--commit" in sys.argv
    events = json.load(open(sys.argv[1]))
    events.sort(key=lambda e: e["at"])            # later mail wins

    pos = {}
    for po in PurchaseOrder.objects.filter(supplier__name__istartswith="Amazon"):
        if po.supplier_reference:
            pos[po.supplier_reference.strip()] = po

    bad, no_po, plan = [], set(), {}
    for e in events:
        if e.get("kind") not in ("shipped", "delivered"):
            bad.append({"event": e, "why": "kind"})
            continue
        if e["kind"] == "shipped":
            try:
                datetime.date.fromisoformat(e.get("eta") or "")
            except ValueError:
                bad.append({"event": e, "why": "eta is not YYYY-MM-DD"})
                continue
        for o in set(e.get("orders") or []):
            if not ORDER_RE.match(o):
                bad.append({"order": o, "why": "not an Amazon order number"})
                continue
            po = pos.get(o)
            if po is None:
                no_po.add(o)
                continue
            p = plan.setdefault(po.pk, {"po": po, "order": o, "ship": None, "deliv": None})
            p["ship" if e["kind"] == "shipped" else "deliv"] = e

    set_dates, waiting, already = [], [], []
    for pk, p in plan.items():
        po = p["po"]
        md = dict((po.metadata or {}).get(KEY) or {})
        new_md = dict(md)
        new_target = None
        if p["ship"]:
            eta = p["ship"]["eta"]
            new_md["eta"], new_md["shipped_at"] = eta, p["ship"]["at"]
            ours = md.get("eta")
            cur = po.target_date.isoformat() if po.target_date else None
            if cur is None or cur == ours:
                if cur != eta:
                    new_target = eta
                    set_dates.append({"po": po.reference, "order": p["order"],
                                      "from": cur, "to": eta})
        if p["deliv"]:
            new_md["delivered_at"] = p["deliv"]["at"]
            new_md["place"] = p["deliv"].get("place", "")
            open_po = po.status in PurchaseOrderStatusGroups.OPEN
            if open_po and not md.get("alerted"):
                lines = [f'{float(ln.quantity):g} x {ln.part.part.name if ln.part else "?"}'
                         + (f' ({float(ln.received):g} received)' if ln.received else "")
                         for ln in po.lines.all()]
                waiting.append({"po": po.reference, "order": p["order"],
                                "delivered": p["deliv"]["at"][:10],
                                "site": site_of(new_md["place"]), "lines": lines})
                new_md["alerted"] = datetime.datetime.now().isoformat(timespec="minutes")
            elif open_po:
                already.append(po.reference)
        if commit and (new_md != md or new_target):
            with transaction.atomic():
                meta = dict(po.metadata or {})
                meta[KEY] = new_md
                upd = {"metadata": meta}
                if new_target:
                    upd["target_date"] = datetime.date.fromisoformat(new_target)
                PurchaseOrder.objects.filter(pk=pk).update(**upd)
            chk = PurchaseOrder.objects.get(pk=pk)       # verify every write
            if (chk.metadata or {}).get(KEY) != new_md or (
                    new_target and chk.target_date.isoformat() != new_target):
                raise SystemExit(f"READBACK FAILED on {po.reference}")

    print(json.dumps({"mode": "commit" if commit else "dry-run",
                      "target_dates_set": set_dates,
                      "delivered_not_received": waiting,
                      "still_waiting_already_reported": sorted(already),
                      "no_po_yet": sorted(no_po), "rejected": bad}, indent=1))


if __name__ == "__main__":
    main()
