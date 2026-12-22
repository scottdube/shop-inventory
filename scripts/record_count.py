#!/usr/bin/env python3
"""Record a physical count on a stock row, without leaving a contradiction.

Written 2026-09-07 after making the same mistake twice in two days.

Counting an imported row means THREE writes, and doing two of them is worse
than doing none:

    quantity        <- what was counted
    stocktake_date  <- proof somebody counted
    [ESTIMATE]      <- must be REMOVED

The McMaster and Amazon importers open a row's notes with an [ESTIMATE] block
saying "quantity is what was PURCHASED, not a count... no stocktake date on
purpose". Set a date and leave that paragraph and the row now asserts both
"never counted" and "counted on this date". The dashboard flags it as ROW
CONTRADICTS ITSELF, correctly.

**Which half is stale is decided by ONE question: did a human actually count
it?** If yes the marker goes and the date stays, which is this script. If no —
somebody stamped a date without counting — then the DATE goes and the marker
stays, which is the opposite fix and is NOT what this does. Both cases have
happened here; see docs/TRAPS.md.

    itq run scripts/record_count.py 546 92
    itq run scripts/record_count.py 546 92 --note "bagged separately, recount is pick-up-bag"
"""
import argparse
import datetime
import os
import re
import sys

import django
from django.db import transaction

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from plugins.notes_compat import (  # noqa: E402
    _write_16_html, filter_notes, note_html, note_prepend, note_text)
from stock.models import StockItem  # noqa: E402

MARK = "[ESTIMATE]"
# On 1.6 a note is HTML, so the importer's boilerplate is a <p> block.
MARK_BLOCK = re.compile(r"<p[^>]*>\s*" + re.escape(MARK) + r".*?</p>\s*", re.S)

ap = argparse.ArgumentParser()
ap.add_argument("stock_pk", type=int)
ap.add_argument("quantity", type=float)
ap.add_argument("--note", default="", help="anything worth recording about the count")
ap.add_argument("--date", default=None, help="count date, default today")
a = ap.parse_args()

si = StockItem.objects.get(pk=a.stock_pk)
user = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
when = datetime.date.fromisoformat(a.date) if a.date else datetime.date.today()
before = float(si.quantity)

# Keep every paragraph EXCEPT the importer's estimate boilerplate. The rest is
# real history - provenance, prices, earlier corrections - and deleting it to
# clear a marker would trade one wrong record for a poorer one.
html = note_html(si)
kept = MARK_BLOCK.sub("", html)
had_marker = kept != html

head = (f"COUNTED {when}: {a.quantity:g}"
        + (f", was {before:g} on record" if before != a.quantity else "")
        + ". A real count.")
if had_marker:
    head += (f"\n\nThe estimate marker was REMOVED because somebody counted this. A "
             f"counted figure carries a stocktake date and a reasoned guess does not; "
             f"both together is the contradiction the dashboard flags.")
if a.note:
    head += f"\n\n{a.note}"

with transaction.atomic():
    # stocktake() rather than setting quantity: it leaves a tracking entry.
    si.stocktake(a.quantity, user, notes=head.split("\n\n")[0])
    StockItem.objects.filter(pk=si.pk).update(stocktake_date=when)
    if had_marker:
        _write_16_html(si, kept, user)
    note_prepend(si, head, user)
    si = StockItem.objects.get(pk=a.stock_pk)
    assert float(si.quantity) == a.quantity, "quantity did not stick"
    assert si.stocktake_date == when, "stocktake date did not stick"
    assert not note_text(si).startswith(MARK), "marker still leading the notes"
print(f"#{si.pk} {si.part.name[:48]}")
print(f"  {before:g} -> {float(si.quantity):g}   stocktake {si.stocktake_date}"
      f"   marker {'removed' if had_marker else 'was not present'}")

left = filter_notes(StockItem.objects.filter(stocktake_date__isnull=False),
                    prefix=MARK).count()
print(f"  self-contradicting rows in the whole install: {left}")
