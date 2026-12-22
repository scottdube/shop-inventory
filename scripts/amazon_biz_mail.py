#!/usr/bin/env python3
"""Amazon Business order-confirmation email -> decisions file.  Runs on the LAPTOP.

Personal Amazon confirmations since ~2026-12-05 carry only a grand total. Business
ones ("Ordered: "<title>..."", body line "<name> - <CITY>, <ST> - On behalf of <business>")
carry each line's full title, quantity and price, and the ASIN inside the title link's
tracking wrapper (U=https://business.amazon.com/abredir/dp/<ASIN>). Measured 2026-12-14,
docs/AMAZON-PO-WORKFLOW.md. So a business order becomes a full PO from the mail alone.

Input: the JSON of Gmail get_thread with messageFormat FULL_CONTENT. The HTML is
~120 KB, so the connector saves the result to a file and names it; pass that path.
The link is READ out of the text, never fetched.

    python3 -I scripts/amazon_biz_mail.py <get_thread.json> [more.json ...] [--out F]

then, as for the export (amazon_po_create.py executes the decisions file):

    scripts/itq push <decisions.json> /tmp/amazon_decisions.json
    scripts/itq run scripts/amazon_po_create.py /tmp/amazon_decisions.json   [--commit]

Price: a quantity-1 line's mail price is its unit price. For quantity > 1 nobody has
yet seen whether the mail shows the unit price or the line total, so the line goes in
UNPRICED (price_null_ok) rather than guessed. Measure on the first such order and
change PRICE_BASIS here.

Not a business confirmation (no "On behalf of"), a personal/medical title, an ASIN
count that does not match the item count, or an unparsed line: the order is left
out and said so. Nothing private leaves this script: no address beyond the site
label, no business name. The decisions file is written outside the repo.
"""
import argparse
import datetime
import html
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from amazon_export import OUT_DIR, PERSONAL_WORDS, REPO, SITE_BY_STATE, known, local_date  # noqa: E402

PRICE_BASIS = None   # "unit" or "line" once a quantity>1 business order has been measured
ORDER_RE = re.compile(r"Order #\s*\n\s*(\d{3}-\d{7}-\d{7})")
SHIPTO_RE = re.compile(r"^.+? - ([A-Z .'-]+), ([A-Z]{2}) - On behalf of .+$", re.M)
# The plain text drops trailing zeros: $3.30 is "3.3 USD" (measured 2026-12-22), so cents are optional.
ITEM_RE = re.compile(r"^\* (.+?)\n\s+Quantity: (\d+)\n\s+([\d,]+(?:\.\d{1,2})?) USD", re.M | re.S)
TOTAL_RE = re.compile(r"Grand Total:\s*\n\s*([\d,]+(?:\.\d{1,2})?) USD")
ASIN_LINK = re.compile(r"/dp/(B0[0-9A-Z]{8}|\d{9}[\dX])\?ref_=[^&\"]*_t_fed_asin_title")


def parse(msg):
    """-> (order dict, None) or (None, reason)."""
    text = msg.get("plaintextBody") or ""
    page = urllib.parse.unquote(urllib.parse.unquote(html.unescape(msg.get("htmlBody") or "")))
    oid = ORDER_RE.search(text)
    if not oid:
        return None, "no order number"
    oid = oid.group(1)
    ship = SHIPTO_RE.search(text)
    if not ship:
        return None, f"{oid}: no 'On behalf of' line -- not a business order"
    items = ITEM_RE.findall(text)
    if not items:
        return None, f"{oid}: no item lines found (layout changed?)"
    asins = []
    for a in ASIN_LINK.findall(page):
        if a not in asins:
            asins.append(a)
    if len(asins) != len(items):
        return None, f"{oid}: {len(items)} item(s) but {len(asins)} ASIN link(s) -- not matched"
    total = TOTAL_RE.search(text)
    lines, personal = [], 0
    for (title, qty, price), asin in zip(items, asins):
        title = " ".join(title.split())
        if PERSONAL_WORDS.search(title):
            personal += 1
            continue
        qty, price = int(qty), round(float(price.replace(",", "")), 2)
        ln = {"asin": asin, "title": title, "qty": qty, "mail_line_price": price}
        if qty == 1 or PRICE_BASIS == "unit":
            ln["unit_price"] = price
        elif PRICE_BASIS == "line":
            ln["unit_price"] = round(price / qty, 4)
        else:
            ln["unit_price"] = None
            ln["price_null_ok"] = "qty>1: mail price basis (unit vs line total) not yet measured"
        lines.append(ln)
    return {"order": oid, "date": local_date(msg["date"]),
            "site": SITE_BY_STATE.get(ship.group(2), "other"),
            "grand_total": float(total.group(1).replace(",", "")) if total else None,
            "personal_items_dropped": personal, "lines": lines}, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("threads", nargs="+", help="get_thread FULL_CONTENT JSON file(s)")
    ap.add_argument("--out")
    a = ap.parse_args()

    found, skipped = {}, []
    for path in a.threads:
        d = json.load(open(path))
        for msg in d.get("messages", []):
            o, why = parse(msg)
            if o:
                found.setdefault(o["order"], o)
            else:
                skipped.append(why)

    k = known()
    asins, inv = k["asins"], k["orders"]
    orders = []
    for oid, o in sorted(found.items(), key=lambda kv: kv[1]["date"]):
        if oid in inv and inv[oid]["lines"]:
            skipped.append(f"{oid}: {inv[oid]['ref']} already has lines")
            continue
        if not o["lines"]:
            skipped.append(f"{oid}: only personal items")
            continue
        for ln in o["lines"]:
            hit = asins.get(ln["asin"], [])
            ln["sp"] = hit[0]["sp"] if hit else None
            if hit:
                ln["known_as"] = f'part #{hit[0]["part"]} {hit[0]["name"]} (pack {hit[0]["pack"]:g})'
            else:
                ln["part"] = None   # {"pk": n} or {"new": {name, desc, kw, cat}}
                ln["pack"] = None   # pieces per Amazon unit: REQUIRED for a new supplier part
            ln["skip"] = False
        o["action"] = "in"
        o["why"] = "Amazon Business order (placed on behalf of the shop)"
        orders.append(o)

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.abspath(a.out or os.path.join(
        OUT_DIR, f"biz-decisions-{datetime.datetime.now():%Y-%m-%d-%H%M}.json"))
    if out.startswith(REPO + os.sep):
        sys.exit("refusing to write the decisions file inside the repo (public)")
    json.dump({"made": datetime.datetime.now().isoformat(timespec="minutes"),
               "source": "Amazon Business order-confirmation email",
               "orders": orders, "fill_prices": []}, open(out, "w"), indent=1)

    print(json.dumps({"decisions": out, "orders": len(orders),
                      "new_parts_needed": sum(1 for o in orders for ln in o["lines"] if not ln["sp"]),
                      "unpriced_lines": sum(1 for o in orders for ln in o["lines"] if ln["unit_price"] is None),
                      "skipped": skipped}))
    for o in orders:
        print(f"\n{o['order']}  {o['date']}  {o['site']}  grand total ${o['grand_total']}")
        for ln in o["lines"]:
            tag = f"REORDER -> {ln['known_as']}" if ln["sp"] else "new"
            print(f"   {ln['asin']}  {ln['qty']} x ${ln['unit_price']}  {tag}\n      {ln['title'][:110]}")


if __name__ == "__main__":
    main()
