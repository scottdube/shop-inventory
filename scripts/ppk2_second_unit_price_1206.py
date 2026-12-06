"""Second PPK2 (stock 1355): Scott gave the price, 2026-12-06: "$70 2 weeks ago".

Price $70 (paid, Marketplace), bought ~2026-11-22 (two weeks before 12-06, approximate).
    itq run scripts/ppk2_second_unit_price_1206.py [--commit]
"""
import os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from djmoney.money import Money  # noqa: E402
from common.models import Note  # noqa: E402
from django.contrib.contenttypes.models import ContentType  # noqa: E402
from stock.models import StockItem  # noqa: E402

commit = "--commit" in sys.argv
s = StockItem.objects.get(pk=1355)
assert s.part_id == 1184
n = Note.objects.get(model_type=ContentType.objects.get_for_model(s), model_id=s.pk, title="Source")
OLD = "(date and price not recorded; not given 2026-12-06)"
NEW = "for $70, about 2026-11-22 (Scott 2026-12-06: \"$70 2 weeks ago\"; date approximate)"
assert OLD in n.content
print(f"stock {s.pk} price {s.purchase_price} -> $70; note text updated")
if not commit:
    print("DRY RUN (pass --commit)")
    sys.exit()
StockItem.objects.filter(pk=s.pk).update(purchase_price=Money(70, "USD"))
Note.objects.filter(pk=n.pk).update(content=n.content.replace(OLD, NEW))
s, n = StockItem.objects.get(pk=1355), Note.objects.get(pk=n.pk)
ok = s.purchase_price == Money(70, "USD") and NEW in n.content
print(f"read back: price={s.purchase_price} note_ok={NEW in n.content}")
print("ALL VERIFIED" if ok else "NOT VERIFIED")
