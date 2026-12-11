"""Book the per-magnet purchase price on both pot-magnet stock rows (part 1551).

LRD row 1318: $18.99 per 10-pack, Amazon order 113-0521512-7052268 confirmation (2026-03-01).
SLN row 1358: $19.99 shipment total, order 114-6953561-5009859 shipping email (Aug 2025);
the only item in the shipment and NH has no sales tax, so taken as the pack price.
Stock counts pieces, so the price is per piece (pack / 10).

    itq run scripts/pot_magnet_price_1210.py --commit
"""
import argparse, os, sys, django
from decimal import Decimal
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from djmoney.money import Money
from stock.models import StockItem

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
a = ap.parse_args()

PRICES = {1318: Decimal("1.899"), 1358: Decimal("1.999")}
for pk, each in PRICES.items():
    s = StockItem.objects.get(pk=pk)
    print("before:", pk, s.location.name, float(s.quantity), s.purchase_price)
    if not a.commit:
        continue
    s.purchase_price = Money(each, "USD")
    s.save()
    if StockItem.objects.get(pk=pk).purchase_price != Money(each, "USD"):
        print("  .save() wrote nothing; falling back to .update()")
        StockItem.objects.filter(pk=pk).update(purchase_price=each, purchase_price_currency="USD")
    print("READBACK:", pk, StockItem.objects.get(pk=pk).purchase_price)
