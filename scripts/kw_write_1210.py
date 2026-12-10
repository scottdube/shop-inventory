"""Queue D, 2026-12-10: the one empty-keyword part, #1555 Tonie Rocket Shelf.

probe_1210_0205.py measured the pool tonight: 1 active part with empty
keywords, #1555, the Projects assembly made by tonie_rocket_project.py on
2026-12-09 (that script set no keywords; nothing in it says that was a
choice). Vocabulary is what Scott would type months later to find the build:
who it is for, what it holds, and what it is made of.

Guards unchanged from kw_write_1103.py: never overwrite a non-empty field,
write through .update(), verify by re-reading the row, check the name token.

Usage:  kw_write_1210.py [--commit]
"""
import argparse
import os
import sys

import django
from django.db.models import Q

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()

from part.models import Part  # noqa: E402

LIMIT = 250

KW = {
    1555: ("Tonie Rocket",
           "Toniebox, Tonies, Tonie shelf, rocket shelf, wall shelf, Parker, "
           "grandson, kids, plasma cut, steel, launch button, flame light, "
           "sound, gift, display shelf"),
}

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
a = ap.parse_args()


def trim(s):
    s = " ".join(s.split())
    if len(s) <= LIMIT:
        return s
    cut = s[:LIMIT]
    return cut[: cut.rfind(",")].strip() if "," in cut else cut.strip()


wrote = skipped = missing = failed = inactive = mismatch = 0
for pk, (tok, raw) in sorted(KW.items()):
    kw = trim(raw)
    p = Part.objects.filter(pk=pk).first()
    if not p:
        print(f"?? {pk}: no such part")
        missing += 1
        continue
    if tok not in p.name + " ":
        print(f"!! {pk}: name {p.name!r} lacks {tok.strip()!r} -- skipped")
        mismatch += 1
        continue
    if not p.active:
        print(f"-  {pk}: active=False -- tombstone, deliberately left blank")
        inactive += 1
        continue
    if (p.keywords or "").strip():
        print(f"=  {pk}: keywords already set -- left alone ({p.keywords[:45]})")
        skipped += 1
        continue
    if not a.commit:
        print(f"~  {pk}: [{len(kw)}] {kw}")
        continue

    Part.objects.filter(pk=pk).update(keywords=kw)
    fresh = Part.objects.get(pk=pk)
    if (fresh.keywords or "").strip() == kw:
        print(f"+  {pk}: {kw[:72]}")
        wrote += 1
    else:
        print(f"!! {pk}: write did not stick (row reads {fresh.keywords!r})")
        failed += 1

EMPTY = Q(keywords="") | Q(keywords__isnull=True)
still = Part.objects.filter(EMPTY)
print(f"\nwrote={wrote} skipped_nonempty={skipped} inactive={inactive} missing={missing} "
      f"name_mismatch={mismatch} failed_verify={failed}{'  (DRY RUN)' if not a.commit else ''}")
print(f"keywords still empty: {still.count()} / {Part.objects.count()} "
      f"({still.filter(active=True).count()} of them LIVE)")
