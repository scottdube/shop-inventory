"""Tonie Rocket Shelf project: assembly Part + BOM + Build order, claim what's on hand.

Designed 2026-12-09 for Scott's grandson (3½). Spec:
~/projects/tonie-rocket/docs/specs/2026-12-09-tonie-rocket-design.md. Built at SLN, lives
at my grandson's house, so it must run on its own (no Wi-Fi/HA).

Only parts that already exist go in the BOM. Items never bought (arcade button, slide
switch, edge trim, paint, PETG, USB-C jack/adapter) are listed in the notes instead of
being created as empty parts: they get their part records when they are ordered, from
the real listing, rather than guessed names that a later importer would duplicate.

Allocated: only the SLN XIAO row. The amp and speaker exist only at LRD and the build is
at SLN, so they are BOM lines without a claim; the notes say so.

    itq run scripts/tonie_rocket_project.py            # dry run
    itq run scripts/tonie_rocket_project.py --commit
"""
import argparse, os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from django.contrib.auth import get_user_model
from django.db import transaction
from part.models import Part, PartCategory, BomItem
from build.models import Build, BuildLine, BuildItem
from stock.models import StockItem
from common.models import Note

ap = argparse.ArgumentParser()
ap.add_argument("--commit", action="store_true")
a = ap.parse_args()

# One-shot: ran 2026-12-09 and made part #1555. The live part name carries the grandson's
# name, kept out of this PUBLIC repo, so NAME no longer matches it: do not re-run (it would
# make a duplicate part); edit #1555 instead.
NAME = "Tonie Rocket Shelf"
DESC = ("Flat steel rocket wall shelf for my grandson's Toniebox + ~20 Tonies, printed launch "
        "deck with LAUNCH button, lit printed flame with sound. Self-contained, no Wi-Fi.")
NOTES = """**Designed 2026-12-09, not started.** Spec: `~/projects/tonie-rocket/docs/specs/2026-12-09-tonie-rocket-design.md`. For my grandson (3½); built at SLN, lives at his house: **no Wi-Fi / HA**, firmware flashed once.

**Build:** plasma-cut 14 ga silhouette, 16 ga brake-formed shelves plug-welded through ~4 mm holes from the back; printed deck housing (electronics, button, speaker, Off/Quiet/Loud switch underneath) on a welded steel shelf; translucent PETG flame with ~20 WS2812B. Painted (2K aerosol), not powder coat.

**On hand but at LRD only (build is at SLN):** MAX98357 amp (#22), D-FLIFE 3 W speaker (#185). Carry up or buy at SLN.

**Not owned yet, create the part when ordered:**
- WS2812B strip ~20 LEDs (part #328 exists, 0 stock)
- 60 mm arcade button with LED, yellow
- SP3T slide switch (Off/Quiet/Loud)
- USB-C panel jack + 5 V USB-C wall adapter
- rubber U-channel edge trim, dark grey, ~3 m (perimeter not yet drawn)
- self-etching primer, 2K urethane aerosol white + red (e.g. SprayMax 2K)
- translucent PETG yellow + orange/red for the flame, white for the deck
- 14 ga and 16 ga steel sheet (shop remnants? not tracked)

**Mounting fallback:** SnapToggle BB (#1050, 17 at SLN/Triage), only if studs don't line up; not claimed.
"""


def to_html(md):
    """Paragraphs, '- ' lists, **bold**, `code`: all these notes use."""
    import re, html
    out, items = [], []
    def inline(t):
        t = html.escape(t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        return re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    for block in md.strip().split("\n\n"):
        lines = block.splitlines()
        head = [l for l in lines if not l.startswith("- ")]
        lis = [l[2:] for l in lines if l.startswith("- ")]
        if head:
            out.append("<p>" + inline(" ".join(head)) + "</p>")
        if lis:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in lis) + "</ul>")
    return "\n".join(out)

# (part pk, qty, stock row to take from or None, why)
BOM = [
    (101, 1, 209,  "XIAO ESP32-S3 controller, Wi-Fi off (SLN row B3-R3C4)"),
    (22,  1, None, "MAX98357 I2S amp for countdown/rumble (only at LRD)"),
    (185, 1, None, "3 W 8 ohm speaker in the deck housing (only at LRD)"),
    (328, 1, None, "WS2812B strip, ~20 LEDs cut for the flame spine (none in stock)"),
]

user = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
cat = PartCategory.objects.get(name="Projects", parent=None)

existing = Part.objects.filter(name=NAME).first()
print(f"assembly: {'#%d exists' % existing.pk if existing else 'would create'}")
last = Build.objects.order_by("-reference_int").first()
nxt = last.reference_int + 1
assert last.reference == f"BO-{last.reference_int:04d}", f"reference_int diverged on {last.reference}"
assert not Build.objects.filter(reference=f"BO-{nxt:04d}").exists(), f"BO-{nxt:04d} already taken"
print(f"next build reference: BO-{nxt:04d} (last {last.reference}; {Build.objects.count()} builds)")
for pk, qty, row, why in BOM:
    p = Part.objects.get(pk=pk)
    free = sum(s.unallocated_quantity() for s in StockItem.objects.filter(part=p))
    print(f"  BOM {qty}x #{pk} {p.name[:44]:44} free={free:g}  {why}")
if not a.commit:
    print("\nDRY RUN — nothing written"); sys.exit()

with transaction.atomic():
    asm, created = Part.objects.get_or_create(
        name=NAME, defaults=dict(category=cat, assembly=True, component=False,
                                 purchaseable=False, description=DESC[:250]))
    # 1.6: notes are common.Note rows (TRAPS 2026-11-02); laser_exhaust_project.py predates it
    if not any(n.title == "Project" for n in asm.notes):
        Note.objects.create(content_object=asm, title="Project", primary=True,
                            content=to_html(NOTES))
    lines = []
    for pk, qty, row, why in BOM:
        sub = Part.objects.get(pk=pk)
        bom, _ = BomItem.objects.get_or_create(part=asm, sub_part=sub,
                                               defaults={"quantity": qty, "note": why[:500]})
        lines.append((bom, sub, qty, row))
    build = Build.objects.filter(part=asm).first()
    if not build:
        build = Build.objects.create(part=asm, quantity=1, reference=f"BO-{nxt:04d}",
                                     title="Tonie rocket shelf for my grandson", issued_by=user)
    if not BuildLine.objects.filter(build=build).exists():
        build.create_build_line_items()
    for bom, sub, need, row in lines:
        if row is None:
            continue
        line = BuildLine.objects.get(build=build, bom_item=bom)
        si = StockItem.objects.get(pk=row, part=sub)
        BuildItem.objects.get_or_create(build_line=line, stock_item=si,
                                        defaults={"quantity": min(need, si.unallocated_quantity())})

# verify by re-reading, never trust the write
asm = Part.objects.get(name=NAME)
build = Build.objects.get(part=asm)
print(f"\nverify: part #{asm.pk} assembly={asm.assembly} cat={asm.category.name} notes={[ (n.title, len(n.content)) for n in asm.notes ]}")
print(f"build {build.reference} reference_int={build.reference_int} status={build.status} '{build.title}'")
for bom in BomItem.objects.filter(part=asm):
    line = BuildLine.objects.filter(build=build, bom_item=bom).first()
    alloc = sum(bi.quantity for bi in BuildItem.objects.filter(build_line=line)) if line else 0
    rows = ", ".join(f"#{bi.stock_item.pk}@{bi.stock_item.location.name if bi.stock_item.location else '-'}"
                     for bi in BuildItem.objects.filter(build_line=line)) if line else ""
    print(f"  #{bom.sub_part.pk:4} {bom.sub_part.name[:40]:40} need {bom.quantity:g} allocated {alloc:g} {rows}")
