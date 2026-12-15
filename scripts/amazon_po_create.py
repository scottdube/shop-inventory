"""Decisions file from scripts/amazon_export.py -> PLACED Amazon POs.  Runs on the Mini.

    scripts/itq push <decisions.json> /tmp/amazon_decisions.json
    scripts/itq run scripts/amazon_po_create.py /tmp/amazon_decisions.json            # dry run
    scripts/itq run scripts/amazon_po_create.py /tmp/amazon_decisions.json --commit

Replaces the per-order po_MMDD_*.py scripts the sweeps wrote while the amazon.com
order-details page was readable (until 2026-12-05). The facts come from Amazon's own
order-history export; the judgement (in/out, part name, category, pack) comes from the
decisions file, which a person checks before --commit. This script only executes it.

Per order with action "in":
  - skip if a PO already carries the order id with lines (idempotent; supplier_reference
    is the key, as in every queue C script)
  - each line: an existing Amazon supplier part (by ASIN), or the part given by
    {"pk": n}, or a new part from {"new": {...}}. A new part is refused if the dedup
    checks (task rule 2: IPN/ASIN, exact name, orig: title, part-number token) hit
    anything and the line carries no "dup_ok" reason.
  - a new supplier part needs "pack" (pieces per Amazon unit); it is never defaulted,
    because a defaulted 1 is how 688 of 706 supplier parts got pack 1 (CLAUDE.md).
  - line price = export Unit Price per Amazon unit, pre-tax. Never a grand total.
  - PO PLACED, issue date = order date. NEVER received here: receiving is receive_po.py
    or BinScan when the box is in hand.
Orders with action "?" or anything unexpected stop the run before a single write.

fill_prices entries with "apply": true set a null purchase_price on an existing line.
"""
import argparse
import datetime
import json
import os
import re
import sys

import django
from django.db import transaction
from django.db.models import Q

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from company.models import Company, SupplierPart  # noqa: E402
from order.models import PurchaseOrder, PurchaseOrderLineItem  # noqa: E402
from order.status_codes import PurchaseOrderStatus  # noqa: E402
from part.models import Part, PartCategory  # noqa: E402
from plugins.notes_compat import note_set, note_text  # noqa: E402

SITE_TEXT = {"SLN": "to Dover NH", "LRD": "to The Villages FL"}
TOKEN = re.compile(r"\b(?=[A-Z0-9-]*\d)(?=[A-Z0-9-]*[A-Z])[A-Z0-9-]{5,}\b")

ap = argparse.ArgumentParser()
ap.add_argument("decisions")
ap.add_argument("--commit", action="store_true")
args = ap.parse_args()

D = json.load(open(args.decisions))
amazon = Company.objects.get(name="Amazon")
PLACED = PurchaseOrderStatus.PLACED.value
problems, plan = [], []


def dup_hits(new, asin, title):
    q = Q(IPN__iexact=asin) | Q(name__iexact=new["name"]) | Q(description__icontains=title[:40])
    for t in set(TOKEN.findall(new["name"].upper())):
        q |= Q(name__icontains=t)
    return list(Part.objects.filter(q).values_list("pk", "name", "active")[:8])


# ---------------------------------------------------------------- validate everything first
for o in D["orders"]:
    oid, act = o["order"], o["action"]
    if act == "out":
        print(f"OUT  {oid}  {o['why']}")
        continue
    if act != "in":
        problems.append(f"{oid}: action is {act!r} ({o['why']}) -- decide in/out first")
        continue
    po = PurchaseOrder.objects.filter(Q(supplier_reference=oid) | Q(reference=oid)).first()
    if po and po.lines.exists():
        print(f"SKIP {oid}: {po.reference} already has {po.lines.count()} line(s)")
        continue
    lines = []
    for ln in o["lines"]:
        if ln.get("skip"):
            continue
        asin, title = ln["asin"], ln["title"]
        if ln.get("unit_price") is None and not ln.get("price_null_ok"):
            problems.append(f"{oid} {asin}: no unit price in the export")
        if ln.get("price_conflict"):
            problems.append(f"{oid} {asin}: export rows disagree on price {ln['price_conflict']}")
        sp = SupplierPart.objects.filter(supplier=amazon, SKU__iexact=asin).first()
        entry = {"ln": ln, "sp": sp, "part": None, "new": None}
        if sp is None:
            spec = ln.get("part") or {}
            if not ln.get("pack"):
                problems.append(f"{oid} {asin}: new supplier part needs 'pack'")
            if "pk" in spec:
                entry["part"] = Part.objects.filter(pk=spec["pk"]).first()
                if entry["part"] is None:
                    problems.append(f"{oid} {asin}: part #{spec['pk']} does not exist")
            elif "new" in spec:
                new = spec["new"]
                cat = PartCategory.objects.filter(pk=new.get("cat")).first()
                if cat is None or not new.get("name"):
                    problems.append(f"{oid} {asin}: new part needs name and a real cat")
                hits = dup_hits(new, asin, title)
                if hits and not spec.get("dup_ok"):
                    problems.append(f"{oid} {asin}: dedup hits {hits} and no dup_ok reason")
                entry["new"], entry["cat"], entry["hits"] = new, cat, hits
            else:
                problems.append(f"{oid} {asin}: no supplier part and no 'part' decision")
        lines.append(entry)
    plan.append({"o": o, "po": po, "lines": lines})

fills = []
for f in D.get("fill_prices", []):
    if f.get("apply") is not True:
        if f.get("apply") == "?":
            problems.append(f"fill {f['po']} line {f['line']}: apply is '?' -- check and set true/false")
        continue
    li = PurchaseOrderLineItem.objects.filter(pk=f["line"], order__reference=f["po"]).first()
    if li is None:
        problems.append(f"fill {f['po']} line {f['line']}: no such line")
    elif li.purchase_price is not None:
        print(f"SKIP fill {f['po']} line {li.pk}: already priced {li.purchase_price}")
    else:
        fills.append((f, li))

# ---------------------------------------------------------------- report the plan
for p in plan:
    o = p["o"]
    print(f"\nPO   {o['order']}  {o['date']}  {o['site']}  "
          f"{'resume ' + p['po'].reference if p['po'] else 'new PO'}  -- {o['why']}")
    for e in p["lines"]:
        ln = e["ln"]
        if e["sp"]:
            what = f"sp #{e['sp'].pk} -> part #{e['sp'].part_id} {e['sp'].part.name} (pack {e['sp'].pack_quantity_native:g})"
        elif e["part"]:
            what = f"NEW sp, pack {ln.get('pack')} -> existing part #{e['part'].pk} {e['part'].name}"
        elif e["new"]:
            cat = e.get("cat")
            what = (f"NEW part {e['new']['name']!r} in {cat.pathstring if cat else '?'}, pack {ln.get('pack')}"
                    + (f"\n          dedup hits {e['hits']} -- dup_ok: {ln['part'].get('dup_ok')}" if e["hits"] else ""))
        else:
            what = "??"
        print(f"     {ln['asin']}  {ln['qty']} x ${ln['unit_price']}  {what}"
              + (f"\n          UNPRICED: {ln['price_null_ok']}" if ln.get("unit_price") is None else ""))
for f, li in fills:
    print(f"\nFILL {f['po']} line {li.pk} ({li.part.SKU if li.part else '-'}) <- ${f['unit_price']}  ({f['match']})")

if problems:
    print("\nSTOP -- fix the decisions file, nothing written:")
    for p in problems:
        print("  -", p)
    raise SystemExit(1)
if not args.commit:
    raise SystemExit(f"\nDRY RUN ok: {len(plan)} PO(s), {len(fills)} price fill(s) -- add --commit")

# ---------------------------------------------------------------- write, one order per transaction
made = datetime.date.today().isoformat()
src = f"{D.get('source', 'Amazon order-history export')} (decisions file made {D.get('made', '?')})"
from_mail = "email" in D.get("source", "")
for p in plan:
    o = p["o"]
    with transaction.atomic():
        sps = []
        for e in p["lines"]:
            ln, sp = e["ln"], e["sp"]
            if sp is None:
                part = e["part"]
                if part is None:
                    n = e["new"]
                    part = Part(name=n["name"], description=n.get("desc", "")[:250], keywords=n.get("kw", ""),
                                category=e["cat"], IPN=ln["asin"], purchaseable=True, active=True)
                    part.save()
                    part.refresh_from_db()
                    assert part.name == n["name"], "part did not stick"
                    print(f"CREATED part #{part.pk} {part.name!r}")
                sp = SupplierPart(supplier=amazon, part=part, SKU=ln["asin"],
                                  link=f"https://www.amazon.com/dp/{ln['asin']}",
                                  description=("orig: " + ln["title"])[:250])
                sp.pack_quantity = str(ln["pack"])
                sp.save()  # .save(), not .update(): pack_quantity_native is derived here (CLAUDE.md)
                sp.refresh_from_db()
                assert sp.SKU == ln["asin"] and float(sp.pack_quantity_native) == float(ln["pack"]), \
                    (sp.SKU, sp.pack_quantity, sp.pack_quantity_native)
                print(f"CREATED sp #{sp.pk} {sp.SKU} -> part #{part.pk} pack {sp.pack_quantity_native:g}")
            sps.append((ln, sp))

        po = p["po"]
        first = sps[0][1].part.name
        desc = (f"Amazon order {o['order']} — {first}" + (f" + {len(sps) - 1} more" if len(sps) > 1 else "")
                + f" ({SITE_TEXT.get(o['site'], o['site'])})")[:250]
        if po is None:
            po = PurchaseOrder(supplier=amazon, reference=PurchaseOrder.generate_reference(),
                               supplier_reference=o["order"], description=desc,
                               issue_date=datetime.date.fromisoformat(o["date"]), status=PLACED)
            po.save()
            po.refresh_from_db()
        assert po.supplier_id == amazon.pk and po.supplier_reference == o["order"] and po.status == PLACED
        tax = sum((ln.get("unit_tax") or 0) * ln["qty"] for ln, _ in sps)
        disc = sum(ln.get("discount") or 0 for ln, _ in sps)
        note_set(po, (f"Created {made} by amazon_po_create.py from the {src}.\n\n"
                      f"Classified: {o['why']}.\n\n"
                      + (f"Line prices are the confirmation email's line price per Amazon unit; "
                         f"email grand total ${o.get('grand_total')}." if from_mail else
                         f"Line prices are the export's Unit Price per Amazon unit, pre-tax. "
                         f"Tax ${tax:.2f}; discounts ${disc:.2f}.")
                      + "".join(f" Line {ln['asin']} UNPRICED: {ln['price_null_ok']}."
                                for ln, _ in sps if ln.get("unit_price") is None)
                      + (f" ({o['personal_items_dropped']} personal item(s) on this order not recorded.)"
                         if o.get("personal_items_dropped") else "")
                      + "\n\nPLACED, not received."))
        assert note_text(po).startswith("Created"), "PO note did not stick"
        for ln, sp in sps:
            up = ln.get("unit_price")
            li = PurchaseOrderLineItem(order=po, part=sp, quantity=ln["qty"],
                                       purchase_price=None if up is None else str(up),
                                       purchase_price_currency="USD")
            li.save()
            li.refresh_from_db()
            assert float(li.quantity) == ln["qty"]
            assert li.purchase_price is None if up is None else float(li.purchase_price.amount) == float(up)
        po.refresh_from_db()
        print(f"CREATED {po.reference} supplier_ref={po.supplier_reference} lines={po.lines.count()} status={po.status}")

for f, li in fills:
    PurchaseOrderLineItem.objects.filter(pk=li.pk, purchase_price__isnull=True).update(
        purchase_price=str(f["unit_price"]), purchase_price_currency="USD")
    li.refresh_from_db()
    assert li.purchase_price is not None and float(li.purchase_price.amount) == float(f["unit_price"]), li.purchase_price
    print(f"FILLED {f['po']} line {li.pk} = {li.purchase_price}")
print("DONE")
