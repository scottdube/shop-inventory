"""2026-12-14  Merge the two ESP32 dev-board parts: 58 -> 62. Scott: "Yes, merge them".

    itq run scripts/merge_esp32_58_62_1214.py            # dry run
    itq run scripts/merge_esp32_58_62_1214.py --commit

Same item on two rows. The Amazon export puts PO-0008's order 113-3620347-3726651
(2026-08-08) on ASIN B0D8S22V7L, "3PCS ESP32 ... 38 Pin CP2012 USB C", which is
the ASIN part 58 already carried as IPN and supplier part 68. It is the only
order for that ASIN.

ONE 3-PACK WAS COUNTED ONTO BOTH PARTS. On 2026-08-19 the two boards in
B3-R6C3 were counted "in hand: 2" onto part 62 (row 100) and, separately, onto
part 58 (row 253, "Two of the 3-pack ordered 2026-08-07"). Row 101's own note
says it was zeroed as "one of the two counted into B3-R6C3". Row 100 has since
had 1 pulled for the desklrd kit (2026-12-11), so the bin holds 1 and InvenTree
said 3. Row 253 is zeroed here as the duplicate; no new count is invented, row
100 keeps its two measured events (counted 2, pulled 1).

SURVIVOR IS 62, not the better-named 58. 62 holds the PO line, the stock rows
(one of them installed in the Standing Desk Controller, #120), and the desklrd
docs and scripts cite #62. 58 contributes its name (38-pin USB-C is right; 62's
"2.4GHz WiFi+BT" says nothing), IPN, image, keywords, supplier part 68 and its
Geo Aux Heat BOM line. Rejected moving the stock to 58: re-parenting stock rows,
one of them installed inside another item, is the expensive direction.

Supplier side: sp 68 (SKU = ASIN, no lines, no stock) is re-pointed to part 62;
stand-in sp 541 is merged into it (line + stock rows moved, 541 deactivated).
Line 13 was booked in pieces (3 @ $4.9967) and becomes one 3-pack at $14.99 with
sp 68 pack 3 set through .save(); stock rows keep their per-piece price.

NOT resolved, recorded: BO-0003 consumed the third board into the desk
controller, while part 58's note says the third went to Geo Aux Heat. One board,
two claims. The Geo Aux Heat BOM line moves to 62 unchanged.
"""
import os
import sys
from decimal import Decimal

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.db import transaction  # noqa: E402
from company.models import SupplierPart  # noqa: E402
from order.models import PurchaseOrderLineItem  # noqa: E402
from part.models import BomItem, Part  # noqa: E402
from plugins.notes_compat import note_append, note_text  # noqa: E402
from stock.models import StockItem  # noqa: E402
from stock.status_codes import StockHistoryCode  # noqa: E402

COMMIT = "--commit" in sys.argv
LOSER, SURV, SP_KEEP, SP_DROP, LINE, DUP_ROW = 58, 62, 68, 541, 13, 253
user = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()

loser, surv = Part.objects.get(pk=LOSER), Part.objects.get(pk=SURV)
sp_keep, sp_drop = SupplierPart.objects.get(pk=SP_KEEP), SupplierPart.objects.get(pk=SP_DROP)
line = PurchaseOrderLineItem.objects.get(pk=LINE)
dup = StockItem.objects.get(pk=DUP_ROW)

# --- preconditions: the state the docstring describes, or stop
assert sp_keep.part_id == LOSER and sp_keep.SKU == "B0D8S22V7L", sp_keep.SKU
assert not PurchaseOrderLineItem.objects.filter(part=sp_keep).exists()
assert not StockItem.objects.filter(supplier_part=sp_keep).exists()
assert sp_drop.part_id == SURV and line.part_id == SP_DROP
assert float(line.quantity) == float(line.received) == 3.0 and abs(3 * float(line.purchase_price.amount) - 14.99) < 0.02, \
    (line.quantity, line.purchase_price, line.received)
assert dup.part_id == LOSER and float(dup.quantity) == 2.0 and dup.purchase_order_id is None
assert list(StockItem.objects.filter(part=loser).values_list("pk", flat=True)) == [DUP_ROW]
row100 = StockItem.objects.get(pk=100)
assert row100.part_id == SURV and float(row100.quantity) == 1.0 and row100.location_id == dup.location_id
boms = list(BomItem.objects.filter(sub_part=loser))
assert not BomItem.objects.filter(part__in=[b.part_id for b in boms], sub_part=surv).exists(), "BOM would double"

kw = sorted({k.strip() for k in f"{surv.keywords},{loser.keywords}".split(",") if k.strip()}, key=str.lower)
NEWKW, NEWNAME, IPN, IMG = ", ".join(kw), loser.name, loser.IPN, loser.image.name
moved_stock = list(StockItem.objects.filter(supplier_part=sp_drop).values_list("pk", flat=True))

MERGE_NOTE = (
    "## Merged 2026-12-14\n\n"
    f"Part #{LOSER} (\"{loser.name}\") was the same board on a second row and is now inactive as a merge "
    f"receipt. The Amazon export puts this part's order 113-3620347-3726651 on ASIN {IPN}, the 3-pack of "
    "38-pin USB-C boards, and it is the only order for it.\n\n"
    f"The 3-pack had been counted onto both parts: the two boards in B3-R6C3 went in as row 100 here and as "
    f"row {DUP_ROW} on #{LOSER}, both 'counted in hand 2026-08-19: 2'. Row {DUP_ROW} was zeroed as the duplicate. "
    "After the desklrd pull of 2026-12-11 the bin should hold 1: count it to confirm.\n\n"
    "Unresolved: BO-0003 consumed the third board into the Standing Desk Controller, while "
    f"#{LOSER}'s note said it went to Geo Aux Heat. Both BOMs now point here.\n\n"
    "NOT a 30-pin DevKit V1: the desklrd board expects 30-pin DOIT pinout, and this listing is 38-pin.\n\n"
    f"### Notes carried over from #{LOSER}\n\n{note_text(loser).strip() or '(none)'}"
)

print(f"survivor [{SURV}] {surv.name!r} -> {NEWNAME!r}  IPN {surv.IPN!r} -> {IPN!r}  image -> {IMG}")
print(f"  kw -> {NEWKW}")
print(f"  BOM lines to repoint {LOSER}->{SURV}: {[(b.pk, b.part.name) for b in boms]}")
print(f"  sp {SP_KEEP} ({sp_keep.SKU}) part {LOSER} -> {SURV}, pack {float(sp_keep.pack_quantity_native):g} -> 3")
print(f"  sp {SP_DROP} ({sp_drop.SKU}) merged into sp {SP_KEEP}: line {LINE} {line.order.reference} "
      f"(3, {float(line.purchase_price.amount):.4f}, 3) -> (1, 14.99, 1); stock {moved_stock}; sp {SP_DROP} inactive")
print(f"  stock {DUP_ROW} on #{LOSER}: 2 -> 0 (duplicate of row 100, which shows 1 in "
      f"{row100.location.pathstring})")
print(f"  loser [{LOSER}] -> {loser.name + ' [merged]'!r}, IPN cleared, active False")
if not COMMIT:
    print("\nDRY RUN - nothing written.")
    sys.exit(0)

with transaction.atomic():
    # 1. stand-in supplier part into the ASIN one, which moves to the survivor
    SupplierPart.objects.filter(pk=SP_KEEP).update(part=surv)
    sp_keep.refresh_from_db()
    sp_keep.pack_quantity = "3"
    sp_keep.save()
    sp_keep.refresh_from_db()
    assert sp_keep.part_id == SURV and float(sp_keep.pack_quantity_native) == 3, "sp keep"
    PurchaseOrderLineItem.objects.filter(pk=LINE).update(part=sp_keep, quantity=Decimal("1"), received=Decimal("1"),
                                                         purchase_price=Decimal("14.99"))
    line.refresh_from_db()
    assert (line.part_id, float(line.quantity), float(line.purchase_price.amount), float(line.received)) == \
        (SP_KEEP, 1.0, 14.99, 1.0), "line"
    StockItem.objects.filter(supplier_part=sp_drop).update(supplier_part=sp_keep)
    assert not StockItem.objects.filter(supplier_part=sp_drop).exists()
    SupplierPart.objects.filter(pk=SP_DROP).update(active=False)

    # 2. BOM lines
    BomItem.objects.filter(sub_part=loser).update(sub_part=surv)
    assert not BomItem.objects.filter(sub_part=loser).exists()

    # 3. duplicate count off the loser
    # Not take_stock(): emptying a row makes InvenTree delete it (delete_on_deplete),
    # and this row is the merge receipt. Zeroed in place like row 101 was in August.
    StockItem.objects.filter(pk=DUP_ROW).update(quantity=Decimal("0"))
    dup.add_tracking_entry(StockHistoryCode.STOCK_REMOVE, user, notes=(
        f"2026-12-14 merge into #{SURV}: duplicate of stock row 100 (same two boards counted 2026-08-19 "
        "onto both parts). Not a loss."), deltas={"removed": 2.0, "quantity": 0.0})
    dup.refresh_from_db()
    assert float(dup.quantity) == 0, dup.quantity
    note_append(dup, f"ZEROED 2026-12-14: duplicate count of row 100 on part #{SURV}, same two boards. Not a loss.",
                user=user)

    # 4. loser out of the way first (IPN), then the survivor
    Part.objects.filter(pk=LOSER).update(name=loser.name + " [merged]", IPN="", active=False)
    Part.objects.filter(pk=SURV).update(name=NEWNAME, IPN=IPN, keywords=NEWKW, image=IMG)
    note_append(surv, MERGE_NOTE, user=user)

# --- read back
surv.refresh_from_db(); loser.refresh_from_db()
ok = [surv.name == NEWNAME, surv.IPN == IPN, surv.keywords == NEWKW, "Merged 2026-12-14" in note_text(surv),
      not loser.active, loser.name.endswith("[merged]"), loser.total_stock == 0,
      BomItem.objects.filter(sub_part=surv).count() == 2,
      not SupplierPart.objects.get(pk=SP_DROP).active,
      list(SupplierPart.objects.filter(part=surv, active=True).values_list("pk", flat=True)) == [SP_KEEP]]
print("READBACK", "OK" if all(ok) else f"FAILED {ok}")
print(f"  [{surv.pk}] {surv.name} IPN={surv.IPN} stock={surv.total_stock}")
for s in StockItem.objects.filter(part=surv):
    print(f"    row {s.pk} q={float(s.quantity):g} loc={s.location.pathstring if s.location else None} "
          f"sp={s.supplier_part_id} in_stock={s.in_stock}")
print(f"  [{loser.pk}] {loser.name} active={loser.active} stock={loser.total_stock}")
