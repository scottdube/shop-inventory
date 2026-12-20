"""Tonie Rocket #1555: replace the stale shopping list in the Project note with a
pointer to ~/projects/tonie-rocket/docs/bom.md (Scott said yes 2026-12-10).

The old list predated the 9 V supply, the clear flame and the 5.5x2.1 plug.
The full BOM lives in the repo because InvenTree only holds owned parts.

    itq run scripts/tonie_rocket_note_1210.py            # dry run
    itq run scripts/tonie_rocket_note_1210.py --commit
"""
import os, sys, re, html, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from part.models import Part

NOTES = """**Designed 2026-12-09, in CAD (Fusion "Tonie Rocket"), nothing cut or bought.** Spec: `~/projects/tonie-rocket/docs/specs/2026-12-09-tonie-rocket-design.md`. For Parker (grandson, 3½); built at SLN, lives at his house: **no Wi-Fi / HA**, firmware flashed once.

**Build:** plasma-cut 14 ga silhouette; 16 ga one-bend shelves plug-welded through ¼" holes from the back; 14 mm off the wall (flame tab at the bottom, welded 14 ga U-channel bracket at the top); printed deck housing that is also the Toniebox charger (upward 5.5 × 2.1 plug, one 9 V supply for everything); clear PETG flame over a white backer, color from WS2812B. Painted (2K aerosol), not powder coat.

**Bill of materials and shopping list: `~/projects/tonie-rocket/docs/bom.md`** (have / buy per line, stock checked 2026-12-10). The BOM on this part holds only parts already owned.

**On hand but at LRD only (build is at SLN):** MAX98357 amp (#22), D-FLIFE 3 W speaker (#185). Carry up or buy at SLN.

**Mounting fallback:** SnapToggle BB (#1050, 17 at SLN/Triage), only if studs don't line up; not claimed.
"""

def to_html(md):
    out = []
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

p = Part.objects.get(pk=1555)
note = next(n for n in p.notes if n.title == "Project")
new = to_html(NOTES)
print(f"part #{p.pk} {p.name!r}: note #{note.pk} {len(note.content)} -> {len(new)} chars")
if "--commit" in sys.argv:
    note.content = new
    note.save()
    note.refresh_from_db()
    print("re-read:", len(note.content), "chars, bom.md pointer present:", "docs/bom.md" in note.content,
          "| old USB-C line gone:", "USB-C" not in note.content)
else:
    print("dry run")
