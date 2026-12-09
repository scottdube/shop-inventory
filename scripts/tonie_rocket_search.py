"""Read-only: which Tonie Rocket parts are already owned, and where (2026-12-09)."""
import os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from django.db.models import Q
from part.models import Part
from stock.models import StockItem

TERMS = {
    "xiao": ["xiao"],
    "ws2812": ["ws2812", "neopixel", "sk6812", "addressable"],
    "i2s amp": ["max98357", "i2s"],
    "speaker": ["speaker"],
    "arcade button": ["arcade"],
    "slide switch": ["slide switch", "sp3t", "3 position", "3-position"],
    "usb-c jack": ["usb-c", "usb c", "type-c", "type c"],
    "edge trim": ["edge trim", "edge guard", "u-channel", "u channel"],
    "2k paint": ["2k", "spraymax", "self etching", "self-etching", "primer"],
    "petg translucent": ["petg"],
    "rubber feet / misc": ["keyhole", "snaptoggle", "toggle bolt"],
    "steel sheet": ["14 ga", "14ga", "16 ga", "16ga", "sheet steel", "cold rolled"],
    "existing project?": ["tonie", "rocket"],
}
for label, words in TERMS.items():
    q = Q()
    for w in words:
        q |= Q(name__icontains=w) | Q(description__icontains=w)
    parts = Part.objects.filter(q, active=True).order_by("pk")
    print(f"\n== {label}: {parts.count()} part(s) for {words}")
    for p in parts[:25]:
        rows = StockItem.objects.filter(part=p, quantity__gt=0)
        where = "; ".join(f"#{s.pk} {s.quantity:g}@{s.location.pathstring if s.location else '-'}"
                          f" free={s.unallocated_quantity():g}" for s in rows[:4])
        print(f"  #{p.pk:5} {p.name[:60]:60} | {where or 'no stock'}")
    if parts.count() > 25:
        print(f"  ... {parts.count() - 25} more (capped)")
