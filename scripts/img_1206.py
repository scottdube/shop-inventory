#!/usr/bin/env python3
"""Overnight 2026-12-06 queue A: #1553 VIVO STAND-V002K, the one part past HWM #1552.

Amazon is unreadable in the agent Chrome tonight (extension safety block,
queued as chrome-ext-blocks-amazon-1205) and the supplier part's SKU is the
maker's model number, not an ASIN. So the image comes from the MAKER's page
instead: vivo-us.com/products/stand-v002k, read in Chrome; its h1 "Mechanical
Arm Dual Monitor Desk Mount" matches the part's orig text, and the og:image
file is itself named STAND-V002K_01. Same shape as img_1201.py.

Never overwrites, dry run unless --commit, re-read after save.
"""
import hashlib
import io
import os
import sys
import urllib.request

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from django.core.files.base import ContentFile  # noqa: E402
from part.models import Part  # noqa: E402
from PIL import Image  # noqa: E402

COMMIT = "--commit" in sys.argv
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0 Safari/537.36")
MIN_PX = 300

ROWS = [
    (1553, "STAND-V002K", "STAND-V002K",
     "https://vivo-us.com/cdn/shop/files/STAND-V002K_01_v_4.0_"
     "abb79a8d-5147-4f74-ab01-b15415a996a8.jpg?v=1794582906", "vivo"),
]

written = 0
for pk, sku, name_has, url, tag in ROWS:
    p = Part.objects.filter(pk=pk).first()
    if not p:
        print(f"?? {pk}: no such part -- skipped")
        continue
    if name_has not in p.name:
        print(f"!! {pk}: name {p.name!r} lacks {name_has!r} -- skipped")
        continue
    if len([sp for sp in p.supplier_parts.all() if sp.SKU == sku]) != 1:
        print(f"!! {pk}: expected one supplier part {sku} -- skipped")
        continue
    if p.image:
        print(f"=  {pk}: already has an image ({p.image.name}) -- left alone")
        continue
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        raw = urllib.request.urlopen(req, timeout=30).read()
        img = Image.open(io.BytesIO(raw))
        img.load()
    except Exception as e:  # noqa: BLE001
        print(f"XX {pk}: fetch/decode failed: {e}")
        continue
    w, h = img.size
    print(f"{pk} fetched {len(raw)//1024}KB {img.format} {w}x{h} "
          f"sha={hashlib.sha256(raw).hexdigest()[:12]} {p.name[:50]!r}")
    if min(w, h) < MIN_PX:
        print(f"XX {pk}: {w}x{h} below {MIN_PX}px -- rejected")
        continue
    if COMMIT:
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=90)
        p.image.save(f"part_{pk}_{tag}.jpg", ContentFile(buf.getvalue()), save=True)
        fresh = Part.objects.get(pk=pk)
        if fresh.image:
            written += 1
            print(f"written {pk}: {fresh.image.name}")
        else:
            print(f"!! {pk}: save reported success but the row is still empty")
    else:
        print(f"~  {pk}: WOULD set image (DRY RUN)")

print(f"images written this run: {written}")
act = Part.objects.filter(active=True)
have = act.exclude(image="").exclude(image__isnull=True).count()
print(f"coverage: {have}/{act.count()} active parts have an image")
