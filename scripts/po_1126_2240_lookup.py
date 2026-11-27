"""Queue C, 22:40 daytime sweep 2026-11-26: read-only lookup before importing two Amazon orders.

  113-0349631-3152212  B0F7LK5BPS  SWANLAKE banana plug to alligator clip test leads, 2-piece
  113-9875775-9437807  B0BQPSX5CR  ASUS ProArt PA279CRV 27 in 4K monitor

Prints candidate existing parts and supplier-part SKU hits, plus the categories the closest
existing rows live in (and where earlier monitors were filed). Writes nothing.
"""
import os
import sys

import django
from django.db.models import Q

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from company.models import SupplierPart  # noqa: E402
from part.models import Part, PartCategory  # noqa: E402

TERMS = {
    "leads": ["banana", "alligator", "gator clip", "test lead", "SWANLAKE"],
    "monitor": ["monitor", "ProArt", "PA279", "ASUS", "display 27", "4K"],
}
for key, terms in TERMS.items():
    q = Q()
    for t in terms:
        q |= (Q(name__icontains=t) | Q(description__icontains=t) | Q(IPN__icontains=t)
              | Q(keywords__icontains=t))
    print(f"== {key}")
    for p in Part.objects.filter(q).order_by("pk"):
        cat = p.category.pathstring if p.category else None
        print(f"  #{p.pk} active={p.active} {p.name!r} cat={cat} IPN={p.IPN!r}")
        print(f"      desc={(p.description or '')[:160]!r}")
        for s in SupplierPart.objects.filter(part=p):
            print(f"      sp #{s.pk} {s.supplier.name} {s.SKU!r} pack={s.pack_quantity}/{s.pack_quantity_native}")

for asin in ["B0F7LK5BPS", "B0BQPSX5CR"]:
    hits = SupplierPart.objects.filter(SKU__iexact=asin)
    print(f"{asin}: {[(s.pk, s.supplier.name, s.part_id) for s in hits]}")

for name in ["Test", "Lead", "Cable", "Display", "Monitor", "Computer", "Equipment"]:
    for c in PartCategory.objects.filter(name__icontains=name):
        print(f"cat #{c.pk} {c.pathstring} parts={c.parts.count()}")
