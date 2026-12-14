#!/usr/bin/env python3
"""Amazon order-history export -> InvenTree decisions file.  Runs on the LAPTOP.

Since 2026-12-05 the browser tools refuse amazon.com, so the order-details page the
overnight job read prices from is gone. Amazon's own data export carries the same
facts per item (ASIN, full title, quantity, unit price, tax, discounts). Measured
2026-12-14 against all 117 Amazon POs: matches by order ID, prices agree per piece.
See docs/TRAPS.md "Shop (shop.app) is the missing itemised source" and its updates.

    python3 -I scripts/amazon_export.py candidates "<export dir or Order History.csv>" \\
        --since 2026-12-05

writes ~/Documents/amazon-exports/decisions-<date>.json and prints the orders that have
no PO yet. Fill in each order's "action" (in/out) and, for lines with no supplier part,
"part" + "pack"; then

    scripts/itq push <decisions.json> /tmp/amazon_decisions.json
    scripts/itq run scripts/amazon_po_create.py /tmp/amazon_decisions.json            # dry run
    scripts/itq run scripts/amazon_po_create.py /tmp/amazon_decisions.json --commit

PRIVACY. The export holds shipping/billing addresses and payment types and this repo is
public. Only these fields ever leave this script: order id, date, site label (SLN/LRD/
other, derived from the ship-to state), ASIN, title, qty, prices, department. Health,
beauty and baby items are dropped before anything is written, title and all (task rule
3: medical items never enter the inventory system or its logs in detail). The decisions
file is written outside the repo and the script refuses a path inside it.
"""
import argparse
import collections
import csv
import datetime
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.expanduser("~/Documents/amazon-exports")
LOCAL_TZ = ZoneInfo("America/New_York")
ASIN_RE = re.compile(r"^(B0[0-9A-Z]{8}|\d{9}[\dX])$")

# Dropped before anything is written: no title, no line, a count only.
PERSONAL_DEPTS = {"Health and Beauty", "Baby Product"}
PERSONAL_WORDS = re.compile(
    r"\b(vitamins?|supplements?|capsules|softgels?|probiotics?|medicine|medication|pharmacy|"
    r"prescription|glucose|cgm|bandages?|ointment|lotion|shampoo|conditioner|toothpaste|"
    r"toothbrush|deodorant|razor|condoms?|incontinence|hearing aids?|denture|ibuprofen|"
    r"acetaminophen|antacid|allergy relief|eye drops)\b", re.I)
# Departments that are never shop stock: listed as OUT, not dropped.
HOUSEHOLD_DEPTS = {"Grocery", "Apparel", "Shoes", "Jewelry", "Ecard Gift Certificate",
                   "Paperback", "Hardcover", "Mass Market Paperback", "Digital Audiobook",
                   "Video Game", "DVD", "Audio CD", "Toy", "Target"}
SITE_BY_STATE = {"NH": "SLN", "FL": "LRD"}


def money(s):
    s = (s or "").strip().strip("'\"").replace(",", "")  # '1,159' occurs
    if s in ("", "Not Available", "Not Applicable"):
        return None
    return round(float(s), 2)


def local_date(iso):
    dt = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return dt.astimezone(LOCAL_TZ).date().isoformat()


def site(addr):
    m = re.search(r"\b([A-Z]{2})\s+\d{5}", addr or "")
    return SITE_BY_STATE.get(m.group(1), "other") if m else "unknown"


def find_csv(path):
    if os.path.isdir(path):
        for root, _, files in os.walk(path):
            if "Order History.csv" in files:
                return os.path.join(root, "Order History.csv")
        sys.exit(f"no 'Order History.csv' under {path}")
    return path


def load(csv_path):
    """-> {order_id: {date, site, status, lines:{asin: {...}}, personal: n}}; addresses never kept."""
    orders = {}
    for r in csv.DictReader(open(csv_path, encoding="utf-8-sig")):
        oid = r["Order ID"]
        o = orders.setdefault(oid, {"order": oid, "date": local_date(r["Order Date"]),
                                    "site": site(r["Shipping Address"]),
                                    "status": r["Order Status"], "lines": {}, "personal": 0})
        title = r["Product Name"]
        if r["Department"] in PERSONAL_DEPTS or PERSONAL_WORDS.search(title):
            o["personal"] += 1
            continue
        qty = int(float(r["Original Quantity"] or 0))
        if r["Order Status"] == "Cancelled" or qty == 0:
            continue
        asin = r["ASIN"].upper()
        ln = o["lines"].get(asin)
        up = money(r["Unit Price"])
        if ln is None:
            o["lines"][asin] = {"asin": asin, "title": title, "dept": r["Department"],
                                "qty": qty, "unit_price": up, "unit_tax": money(r["Unit Price Tax"]),
                                "discount": money(r["Total Discounts"]) or 0.0,
                                "condition": r["Product Condition"]}
        else:  # split shipment: same item on several rows
            ln["qty"] += qty
            ln["discount"] = round(ln["discount"] + (money(r["Total Discounts"]) or 0.0), 2)
            if up != ln["unit_price"]:
                ln["price_conflict"] = sorted({ln["unit_price"], up}, key=lambda x: x or 0)
    for o in orders.values():
        o["lines"] = list(o["lines"].values())
    return orders


def known():
    """Ask the Mini (read-only) which orders and ASINs InvenTree already has."""
    out = subprocess.run([os.path.join(REPO, "scripts", "itq"), "run",
                          os.path.join(REPO, "scripts", "amazon_known.py")],
                         capture_output=True, text=True, cwd=REPO)
    i = out.stdout.find("JSON")
    if i < 0:
        sys.exit(f"amazon_known.py failed:\n{out.stdout[-2000:]}\n{out.stderr[-2000:]}")
    return json.loads(out.stdout[i + 4:].splitlines()[0])


def candidates(args):
    orders = load(find_csv(args.export))
    k = known()
    asins, inv = k["asins"], k["orders"]
    new, fills = [], []

    for oid, o in sorted(orders.items(), key=lambda kv: kv[1]["date"]):
        if oid in inv:
            # existing PO: offer prices for lines that have none
            po = inv[oid]
            by_asin = {ln["asin"]: ln for ln in o["lines"]}
            for pl in po["lines"]:
                if pl["price"] is not None:
                    continue
                ex = by_asin.get((pl["sku"] or "").upper())
                how = "asin"
                if ex is None and len(po["lines"]) == 1 and len(o["lines"]) == 1:
                    ex, how = o["lines"][0], "single-line (sku is not the ASIN: check the title)"
                if ex and ex["unit_price"] is not None:
                    fills.append({"po": po["ref"], "line": pl["pk"], "sku": pl["sku"],
                                  "export_asin": ex["asin"], "export_title": ex["title"],
                                  "unit_price": ex["unit_price"], "match": how,
                                  "apply": True if how == "asin" else "?"})
            continue
        if o["date"] < args.since or o["status"] == "Cancelled" or not o["lines"]:
            continue
        lines = []
        for ln in o["lines"]:
            hit = [h for h in asins.get(ln["asin"], [])]
            d = dict(ln)
            if hit:
                d["sp"] = hit[0]["sp"]
                d["known_as"] = f'part #{hit[0]["part"]} {hit[0]["name"]} (pack {hit[0]["pack"]:g}' \
                                f'{", INACTIVE" if not hit[0]["active"] else ""})'
            else:
                d["sp"] = None
                d["part"] = None   # {"pk": n} to reuse a part, or {"new": {name, desc, kw, cat}}
                d["pack"] = None   # pieces per Amazon unit: REQUIRED for a new supplier part
            d["skip"] = False
            lines.append(d)
        reorder = all(ln["sp"] for ln in lines)
        household = all(ln["dept"] in HOUSEHOLD_DEPTS for ln in lines)
        action = "in" if reorder else ("out" if household or o["site"] == "other" else "?")
        new.append({"order": oid, "date": o["date"], "site": o["site"], "action": action,
                    "why": "every ASIN already has a supplier part" if reorder else
                           ("household department" if household else
                            ("shipped to neither site" if o["site"] == "other" else "")),
                    "personal_items_dropped": o["personal"], "lines": lines})

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.abspath(args.out or os.path.join(
        OUT_DIR, f"decisions-{datetime.date.today().isoformat()}.json"))
    if out.startswith(REPO + os.sep):
        sys.exit("refusing to write the decisions file inside the repo (public)")
    json.dump({"made": datetime.datetime.now().isoformat(timespec="minutes"),
               "since": args.since, "orders": new, "fill_prices": fills},
              open(out, "w"), indent=1)

    print(f"{len(new)} orders since {args.since} with no PO; {len(fills)} price fills for existing POs")
    for o in new:
        print(f"\n{o['order']}  {o['date']}  {o['site']}  action={o['action']}  {o['why']}"
              + (f"  [{o['personal_items_dropped']} personal item(s) dropped]"
                 if o["personal_items_dropped"] else ""))
        for ln in o["lines"]:
            tag = f"REORDER -> {ln['known_as']}" if ln["sp"] else "new"
            print(f"   {ln['asin']}  {ln['qty']} x ${ln['unit_price']}  [{ln['dept']}]  {tag}")
            print(f"      {ln['title'][:110]}")
    for f in fills:
        print(f"\nFILL {f['po']} line {f['line']} ({f['sku']}) <- ${f['unit_price']}  "
              f"{f['match']}  apply={f['apply']}\n      {f['export_title'][:110]}")
    print(f"\nwrote {out}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("candidates")
    c.add_argument("export")
    c.add_argument("--since", required=True, help="YYYY-MM-DD, order date (local) on or after")
    c.add_argument("--out")
    a = ap.parse_args()
    {"candidates": candidates}[a.cmd](a)


if __name__ == "__main__":
    main()
