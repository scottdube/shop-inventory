#!/usr/bin/env python3
"""Add the two loose-magnet packs from Amazon order 113-0521512-7052268 as parts.

2026-11-30. Found in Gmail while sizing magnet pockets for docs/test-lead-rack
in ~/projects; InvenTree had no loose magnets (search of name/description for
"magnet"/"neodym"). Scott: "the other 2 should get added to inventree" -- the
10x3 discs and the 10x10 cylinders. The LOVIMAG pot magnets in the same order
are left out until Scott has found them.

Parts + Amazon supplier parts only, NO stock: nobody has counted what is left
or said where it is, and the order (March 2026, shipped to The Villages) is a
purchase document, not a count. Stock goes in with nopo_receive.py once Scott
gives a location and count. No PO: the order mixes weather stripping, CA and
the pot magnets, and a partial PO would claim the order number (nopo_receive's
docstring).

    itq run scripts/magnets_1130.py            # dry run
    itq run scripts/magnets_1130.py --commit
"""
import os
import sys

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from company.models import Company, SupplierPart  # noqa: E402
from part.models import Part, PartCategory  # noqa: E402

COMMIT = "--commit" in sys.argv
ORDER = "Amazon order 113-0521512-7052268, ordered 2026-03-01, shipped to The Villages FL"

ITEMS = [
    dict(
        name="Magnet, neodymium disc, 10 x 3 mm",
        description=("orig: Small Magnets, 60 Pack Refrigerator Magnets 10x3mm Rare Earth "
                     "Magnets Neodymium Magnets for Crafts, Whiteboard, Kitchen Cabinet"),
        keywords="magnet magnets neodymium rare earth NdFeB disc round 10x3 10 x 3 mm press fit pocket",
        asin="B0CCXDMH87", pack=60, price="11.99",
    ),
    dict(
        name="Magnet, neodymium cylinder, 10 x 10 mm (3/8 x 3/8 in)",
        description=("orig: 20 PCS Refrigerator Magnets 3/8\" x3/8\" Cylinder Magnets Small "
                     "Permanent Rare Earth Magnets Neodymium Magnet, 10x10mm"),
        keywords="magnet magnets neodymium rare earth NdFeB cylinder rod 10x10 3/8 inch",
        asin="B09Z25GD1T", pack=20, price="15.88",
    ),
    # Added after Scott found the box (2026-11-30): he had not recalled them.
    dict(
        name="Magnet, neodymium pot, rectangular 60 x 13.5 x 5 mm, countersunk, with screws",
        description=("orig: LOVIMAG Neodymium Rectangular Pot Magnets-80lbs Pulling Force-"
                     "60x13.5x5mm 10 Packs with Countersunk Hole and Matching Screws"),
        keywords=("magnet magnets neodymium rare earth pot magnet channel cup rectangular bar "
                  "countersunk mounting 60x13.5x5 80 lb LOVIMAG"),
        asin="B07T4NX3NC", pack=10, price="18.99",
    ),
]

amazon = Company.objects.get(pk=9)
cat = PartCategory.objects.get(pk=136)  # Hardware: no magnet category exists
assert amazon.name == "Amazon", amazon.name

for it in ITEMS:
    dup_sp = SupplierPart.objects.filter(supplier=amazon, SKU__iexact=it["asin"]).first()
    dup_p = Part.objects.filter(name__iexact=it["name"]).first()
    if dup_sp or dup_p:
        print("SKIP, exists:", it["name"], dup_sp and dup_sp.pk, dup_p and dup_p.pk)
        continue
    print(("CREATE" if COMMIT else "would create"), it["name"], "| SP", it["asin"],
          "pack", it["pack"], "@", it["price"], "per pack")
    if not COMMIT:
        continue
    p = Part.objects.create(name=it["name"], description=it["description"][:250],
                            keywords=it["keywords"], category=cat,
                            purchaseable=True, component=True, active=True)
    sp = SupplierPart(part=p, supplier=amazon, SKU=it["asin"],
                      link=f"https://www.amazon.com/dp/{it['asin']}",
                      description=f"{ORDER}; ${it['price']} per pack of {it['pack']}",
                      pack_quantity=str(it["pack"]))
    sp.save()  # .save(), not .update(): pack_quantity_native is derived in clean()

# read back
for it in ITEMS:
    sp = SupplierPart.objects.filter(supplier=amazon, SKU__iexact=it["asin"]).first()
    if sp:
        print("READBACK part", sp.part.pk, sp.part.name, "| cat", sp.part.category.pathstring,
              "| SP", sp.pk, sp.SKU, "pack", sp.pack_quantity, "native", sp.pack_quantity_native,
              "| stock rows", sp.part.stock_items.count())
    else:
        print("READBACK none for", it["asin"])
