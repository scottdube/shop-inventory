#!/usr/bin/env python3
"""Overnight 2026-12-15 queue A: maker-page images for two open-PO Amazon parts.

amazon.com is still refused by the agent Chrome (chrome-ext-blocks-amazon-1205),
so, as in img_1206.py, the image comes from the MAKER's own page, read in Chrome:

  #1558 J-B Weld ClearWeld 50112 (PO-0322, B009EU5ZM0): jbweld.com/products/
        clearweld-syringe, h1 "ClearWeld Syringe", og:image file 50112_Package-Front.
  #1561 Polymaker PETG clear 1.75 mm 1 kg (PO-0325, B0H1MZXZ94): shop.polymaker.com
        /products/petg.json, image alt "...PETG 1.75mm ... - Clear", file
        PolyLite-PETG_1.75mm_1kg_Clear.png (the 1 kg clear spool, matches the part).

Not done tonight, and why (no maker page proves the identity):
  SUNLU white PETG #1560: sunlu.com has PETG and PETG 2.0 lines; the Amazon title
    does not say which, so a picture could show the wrong product.
  Auibor #1567 (no site loads), uxcell #1564 (site search finds nothing), and the
    seller-brand parts #1556 #1559 #1562 #1563 #1565 have no maker page.

PNG transparency is flattened onto white (a bare convert('RGB') goes black).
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
    (1558, "B009EU5ZM0", "50112",
     "https://www.jbweld.com/cdn/shop/files/50112_Package-Front_3500.jpg", "jbweld"),
    (1561, "B0H1MZXZ94", "Polymaker",
     "https://cdn.shopify.com/s/files/1/0548/7299/7945/files/"
     "PolyLite-PETG_1.75mm_1kg_Clear.png", "polymaker"),
]


def flatten(img):
    if img.mode in ("RGBA", "LA", "P"):
        rgba = img.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[3])
        return bg
    return img.convert("RGB")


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
    print(f"{pk} fetched {len(raw)//1024}KB {img.format} {img.mode} {w}x{h} "
          f"sha={hashlib.sha256(raw).hexdigest()[:12]} {p.name[:50]!r}")
    if min(w, h) < MIN_PX:
        print(f"XX {pk}: {w}x{h} below {MIN_PX}px -- rejected")
        continue
    if COMMIT:
        buf = io.BytesIO()
        flatten(img).save(buf, format="JPEG", quality=90)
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
