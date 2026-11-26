"""Queue C, 12:40 daytime sweep 2026-11-26: read-only lookup before importing two Amazon orders.

  113-8625856-2011425  B0FMXQD5YG  ATTEN ST-862D hot air rework station
  113-4700386-9620251  B07R8LWDGP  ZZTX 6 in stainless rule, 12 pack

Prints candidate existing parts (name/description/IPN/keywords) and supplier-part SKU hits,
plus the categories the closest existing rows live in. Writes nothing.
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
    "atten": ["ST-862", "ST862", "ATTEN", "hot air", "rework station"],
    "ruler": ["ruler", "6 in rule", "6\" rule", "steel rule", "6 inch rule", "scale rule"],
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

for asin in ["B0FMXQD5YG", "B07R8LWDGP"]:
    hits = SupplierPart.objects.filter(SKU__iexact=asin)
    print(f"{asin}: {[(s.pk, s.supplier.name, s.part_id) for s in hits]}")

for name in ["Soldering", "Measuring", "Metrology", "Rules", "Rework", "Hand Tools"]:
    for c in PartCategory.objects.filter(name__icontains=name):
        print(f"cat #{c.pk} {c.pathstring} parts={c.parts.count()}")
