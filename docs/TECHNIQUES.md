# Techniques

Physical methods that make the inventory work go faster. Not software, not
traps — just things that turned out to work, written down so they survive the
session they were discovered in.

## Bagging small parts: funnel over the bag mouth

Slip the open bag over the spout of a printed funnel, tip the parts into the
cone, and they land in the bag instead of on the floor. Beats the two-handed
pinch-the-bag-open method that scatters anything round.

Matters here because bagging is the bottleneck in this whole project: the
drawers hold hundreds of loose small parts that each need a bag and a label
before they can be counted, and anything that shaves a few seconds and one
dropped-part hunt off each one compounds over a few hundred bags.

The funnel is shop-printed — see the funnel part in the catalogue, whose STL
should be attached to it.

## Print the label before filling the bag

A bag with a label on it is inventory; a bag without one is a mystery in six
months. The label carries a QR that resolves to the part, so the bag does not
need to be readable — it needs to be scannable.

Part labels do not carry a quantity, which is what makes this order work: the
label can be printed and applied before the bag is counted, and stays correct
as the count changes.

## Coarse pre-sort: four buckets beat one pile

When loose hardware appears faster than it can be catalogued, do not tip it all
into one "miscellaneous" drawer. Split it four ways as it goes in. The final
sort then starts from four small like-with-like piles instead of one heap, and
that is most of the work.

`A2-R8C5..C8` are the bank, designated 2026-08-21:

| Drawer | Bucket | The test |
|---|---|---|
| R8C5 | Machine-threaded | Could a nut spin onto it? |
| R8C6 | Self-threading | Is the end pointed? |
| R8C7 | Nuts & washers | Does it thread *onto* something? |
| R8C8 | Everything else | None of the above |

**The discriminator has to be answerable by looking.** That is the whole design
constraint. "Is it 1/4-20 or M6?" is a real distinction and a terrible pre-sort
question, because it needs a gauge and turns a two-second decision into a
thirty-second one — at which point nobody pre-sorts and it all goes in the heap
anyway. Thread pitch, length and finish are the *final* sort's problem; they
survive fine in a bucket of like things.

Four is close to the ceiling. Each extra bucket is another decision per piece
and another drawer to walk, and past about five the sorting costs more than it
saves.

These are queues, not homes: contents are **not counted**, and nothing ever gets
a `default_location` pointing at them. See the parking rule in `CONTEXT.md`.

## Whether to keep an offcut

Free material is not free — it costs the space it occupies, and in this shop
bulky storage is the binding constraint. Keep an offcut only if it passes all
three:

1. **Can't be remade quickly** from stock already on hand
2. **Worth meaningfully more** than the storage it takes
3. **Stored in a form you would actually reach for** — not a tangle

Worked example, 2026-08-21, both from the same Emporia Vue install:

| | ~60 CT lead offcuts, 22 ga | 6 offcuts, 14 AWG |
|---|---|---|
| Remade from stock? | yes — 100 ft of 22 AWG and two ferrule crimpers on hand | no 14 AWG catalogued |
| Worth > the space? | ~$30 against a shelf, and there is no free shelf | ~$3.50 against a sandwich bag |
| Reachable form? | one tangled boxful | six coiled pieces |
| **Verdict** | **binned** | **kept** |

Three things that example teaches:

- **The deciding variable was volume, not the wire.** Sixty pieces of anything
  is a storage problem; six is not. Ask "how many" before "what is it".
- **A tangle is not stock.** If retrieving one takes longer than making a new
  one, it will never be retrieved. Test 3 does more work than it looks.
- **Do not strip offcuts for scrap.** 90 ft of 22 AWG stranded holds about
  2 oz of copper — roughly 40 cents. There is no third option where scrap
  value rescues a keep-or-bin decision at this scale.

And the reframe that unsticks it: *"I hate to throw out wire"* is about money
already spent, which is gone either way. The only live question is whether the
material is worth the space **going forward**.

### For "might be handy someday", ask how often someday comes

Test 2 needs sharpening when the item is *insurance* rather than stock. A strip
of leftover TV-mount hardware — VESA screws in four thread sizes, anchors, lag
bolts — looked worth keeping: those sizes are genuinely annoying to source
mid-job. The argument survived two rounds and died on one question: **how often
does a TV actually go up?**

Rarely. And every mount ships its own hardware, so the claim would almost never
be made. Binned 2026-08-21.

The question generalises: for anything kept "in case", estimate **how often the
case arises** and whether the thing would even be reached for when it does. A
spare that is superseded by whatever arrives with the next job is not insurance,
it is storage. Scott, getting there the long way: *"Took me a while, but I got
there."* The long way is fine — the failure is never asking.


## Label a shop-built board, or it becomes a mystery

A Teensy 3.2 + MCP2562 CAN board turned up on the staging table in 2026 with
**no markings of any kind** — eight screw-terminal positions and nothing to say
which was CAN, which was power, or which were GPIO. Scott, holding a board he
built himself: *"I'm not quite sure how we would hook it up."*

The parts were fine. The information was gone.

**An unlabelled assembly is worth less than the components in it**, because
working out what it does can cost more than rebuilding it. This one is
recoverable in about fifteen minutes only because both ICs have fixed pinouts,
so continuity from a known chip pin identifies every terminal. A board built
around a bare microcontroller and discrete parts would not have that luxury.

So, when a shop-built board goes in a drawer:

- **Write the terminal functions on the board itself.** Tape and a marker.
  `CANH CANL +12 GND` costs ten seconds and survives everything.
- **Record the pinout on the part**, not in a notebook or a chat log.
- **Say whether it is terminated.** This one measures 4.6k, not 120 ohm, so it
  is *not* a bus terminator — the useful case, because it can join a
  terminated bus without becoming the third terminator. That single fact
  decides whether plugging it in works.
- **Note whether firmware exists and where.** This board had none: the GitHub
  repo behind it is a fork with zero commits. Knowing that up front is worth
  more than the board.

## Identify a mystery object by querying what has no home

An imported order history is not just a record of what was bought. It is a
**list of objects that are somewhere in this building**, and most of a bulk
import lands with no location because the importer had nothing to go on.

That makes the unlocated set a lookup table. When something turns up on a bench
and nobody can name it, do not start from the object — start from the records:

```
StockItem.objects.filter(location__isnull=True,
    part__supplier_parts__supplier__name__icontains='<vendor>')
```

Then read the object against that list instead of against the whole catalogue.
A few dozen fully specified candidates beats a thousand parts and a guess.

This resolved two things in one pass on 2026-08-21, off the same table:

- An **eyebolt** nobody could name. Two were bought on one order. Measuring the
  shank at 16 mm picked the metric one — and independently, that was the record
  with no location while its twin was already filed. The homeless record was the
  homeless object.
- A **carbide bur**, which turned out to be the exact bur a shop-printed jig was
  built to hold. Neither record referenced the other; the jig was catalogued as
  a tool and the bur as consumable tooling from a hardware order, and nothing
  short of reading both lists on the same afternoon connects them.

Two properties make this work, and both are worth protecting:

**Leave imported stock unlocated rather than guessing.** A guessed location is
worse than none — it reads as knowledge, it sends someone to the wrong drawer,
and it silently removes the row from exactly this query. The 42 unlocated rows
here are not a defect in the import; they are what makes the import useful a
second time.

**A matched pair gets cross-linked on both records.** A tool and the consumable
it is built around are one thing functionally and two things in the database.
Link them in both directions and say why, or the pair survives only as long as
the person who assembled it remembers.

The general rule: **the catalogue can answer questions about physical objects
that the objects cannot answer about themselves.** A part with no markings has
no identity in the hand, and a complete one in a record nobody thought to open.

## Fetch through the page, not around it — driven Chrome defeats fingerprinting

The house rule has been "vendor sites that fingerprint you need a browser."
True, but it was applied as *"…so a human has to fetch it."* That last step is
wrong, and it cost real work before anyone tested it.

**A driven browser can fetch the bytes itself.** Run `fetch()` from inside a
page already on that origin, and the request carries the browser's real TLS
fingerprint, headers, cookies and session — everything curl cannot fake:

```js
const r = await fetch('https://vendor.example/file.pdf', {credentials: 'include'});
const blob = await r.blob();
const a = document.createElement('a');
a.href = URL.createObjectURL(blob);
a.download = 'thing.pdf';
document.body.appendChild(a); a.click(); a.remove();
```

The file lands in `~/Downloads` and is then an ordinary local file — verify it,
`itq push` it, attach it. **Proven end to end 2026-08-21** against `st.com`,
which kills curl's HTTP/2 stream outright: the scripted download produced md5
`dec39565…`, **identical to the same file downloaded by hand.**

Two details that make it work:

- **Navigate to the vendor's own origin first**, then fetch. A cross-origin
  fetch from a blank tab has none of the context that makes the request look
  legitimate, and may be blocked by CORS besides.
- **`credentials: 'include'`** so a logged-in session applies. This is what
  extends the technique to sites that require sign-in.

### What this obsoletes

Any conclusion of the form *"vendor X is unscrapeable"* that was reached with
curl, or with a headless fetch, is **not evidence about a driven browser** and
should be re-tested before it is believed. Specifically:

- **The product-image backlog.** It was declared effectively dead because
  "Amazon is bot-blocked from both the Mini and the laptop — two independent
  confirmations", leaving ~82% of images unreachable. Both confirmations were
  *curl from a shell*. Neither tested a driven browser holding a real Amazon
  session. That backlog deserves one honest re-test.
- **Remaining datasheets** from onsemi, Diodes Inc, Toshiba, SMC and Mouser,
  all of which refused a scripted fetch today.

### Where it stops

This defeats **fingerprinting**, not **authorisation**. It does not touch a
CAPTCHA, a login wall, or a rate limit, and it must not be used to try:
Octopart's PerimeterX interstitial is still a hard stop, and solving one is
never on the table. If a page challenges the browser, that is a refusal from a
human-facing system and it gets respected.

### Amazon images: the block was never real, and the docs already said so

Re-tested 2026-08-21. Product page via driven Chrome: loads fully, **no bot
challenge**, correct title, `"hiRes"` URLs extract clean. Image CDN
`m.media-amazon.com` via **plain curl**: 200, `image/jpeg`, 1500x1500, 0.07 s.
Proven end to end on part #14 — image attached, thumbnail generated.

**None of that mechanism is new, and it should not be written up as if it
were.** The overnight task file already carried it under "Amazon image trap
(verified)": hiRes lives in the `/dp/<ASIN>` page HTML, the LRD network is
challenged but **the laptop is not**, *"which is why the fetch happens on the
laptop and the bytes are scp'd over."* Correct, and on record for days.

**The real finding is a documentation conflict, not a networking one.**

| Source | Says |
|---|---|
| Task file, "Amazon image trap (verified)" | LRD blocked, **laptop fine** — fetch there |
| Overnight journal, most recent run | "bot-blocked from **both** the Mini and the laptop — two independent confirmations" |

They contradict. The journal is wrong, and **the wrong one won**: the image
queue was reported dead and stopped being worked, while a correct procedure sat
in the same file the job reads every night.

Two lessons, and the second is the sharp one:

- **"Two independent confirmations" was one experiment run twice.** Both were
  curl against the product page. Agreement between two runs of the same wrong
  method feels like corroboration and is not — it is the strongest way to make
  a wrong result stick.
- **A running journal outranks a static doc in practice, whatever the intent.**
  The journal is what the next run reads first and treats as current state. So
  when a run's conclusion contradicts the task file, that is not a note to
  file — it is a conflict to resolve *then*, in both places, or the fresher
  wrong answer silently wins.


## Find consumption forward from purchases, not backward from builds

Reconstructing what a finished project consumed, from the build record, does
not work here — those records were written up after the fact, so their dates
describe when someone typed them rather than when anything was soldered. See
the `completion_date` trap.

Scott's inversion is better, and it is what `scripts/unaccounted.py`
implements: **work forward from the two facts that are trustworthy.**

1. **What was bought** — purchase orders, with real received quantities.
2. **What is on the shelf** — a count taken just now.

The gap is consumption. And it can be asked about *while the part is in hand*,
which is the only moment anyone can answer it. Six months later the question is
unanswerable, and the drawer walk is exactly when the part is in hand — so the
question costs nothing extra to ask.

    itq run scripts/unaccounted.py --location B3

Three rules the tool enforces, each of which would otherwise produce fiction:

- **Only counted stock is compared.** Subtracting a purchase from an
  `[ESTIMATE]` produces a fictional shortfall that looks exactly like evidence.
- **Installed stock counts as accounted for.** A part with `belongs_to` set is
  inside something and the record says which — it is not missing. This is why
  installing beats deleting.
- **Prefer confirmation to recall.** Before asking an open question, it checks
  whether a build's BOM already explains the gap and asks *"was it BO-0013?"*
  instead of *"what used one of these?"* A yes/no is far more reliable than a
  memory test, and it fails safe: a wrong suggestion gets corrected, a blank
  prompt gets a shrug.

### Most consumption has no build order — so grow the vocabulary from answers

Scott's objection to the above, and it is the important one: **a BOM lookup
only helps when a build order exists, and usually there isn't one.** Repairs,
fixtures, one-offs and bodges consume most of a shop's small parts and none of
them get a BO. The red bins are no help either — every one of them maps to a
build that already exists.

So the candidate list has to be built from the answers themselves. Each answer
is written to the part as `CONSUMED BY: <project>`, and the report harvests
every such line to offer back next time. The vocabulary lives **on the parts**,
not in a side file, so it cannot drift away from the data it describes. After a
few sessions the open question becomes a menu, which is the same
recognition-over-recall trick applied to a problem with no BOM to lean on.

    itq run scripts/unaccounted.py --answer 291="pool controller wiring"
    itq run scripts/unaccounted.py --answer 291=?      # cannot recall

**Group parts that are short together.** Two KF301 terminal blocks, 2-position
and 3-position, came up short in the same pass — near-certainly one job. The
report groups by name stem and asks once. The grouping is itself the hint that
jogs the memory, and it turns several unanswerable questions into one
answerable one.

It validated itself on first run — flagged one missing Minisplit CN105 PCB and
independently matched it to BO-0013, which needs exactly one.

**Record "cannot remember" as an answer.** It is a real result, and writing it
down stops the same question being asked every time somebody re-counts that
drawer. An unanswered question that keeps reappearing trains people to ignore
the tool.

## A "Project" column in the parts table — via a parameter, not a plugin

Scott wanted a column in the parts list showing which project(s) have used a
part. Two things had to be established first, and one corrected an earlier
claim here:

- **There is no plugin hook for table columns.** `UserInterfaceMixin` offers
  `get_ui_panels`, `get_ui_dashboard_items`, navigation and actions — nothing
  for adding a column. A plugin can add a *panel* to a part's detail page, but
  not a column to the list.
- **Part parameters exist and the table can show them.** They were renamed and
  moved in 1.x — `part.PartParameter` became **`common.Parameter`** with
  `common.ParameterTemplate`, now generic (`model_type` is a ContentType FK,
  `model_id` the object id). An earlier note here said parameters did not exist
  in 1.5; that was a failed lookup under the old name, and this install already
  had 95 values across Body Size, Lead Pitch and Footprint.

`scripts/project_column.py` builds a `Project` parameter, re-runnably, from
three sources ranked by how much they actually prove:

| Source | Strength |
|---|---|
| `belongs_to` — physically installed in an assembly | **proof** — someone put it there and the record names the unit |
| `CONSUMED BY:` notes from `unaccounted.py` | testimony, from the one person who knows, captured while holding the part |
| Build BOM lines | a **plan** — a pending build has consumed nothing |

**Planned use is marked with a trailing `?`.** A column showing "inside a
finished device" and "some project intends to use this" identically is worse
than no column: it reads as fact and is half intention.

Two details worth keeping: split build titles on a **spaced** hyphen only, or
"Shrink-fit controller" becomes "Shrink"; and if a project appears as both
actual and planned, keep only the actual, or the column reads "Rat GDO, Rat
GDO?" and looks unreliable.

    itq run scripts/project_column.py            # dry run
    itq run scripts/project_column.py --commit

Re-run after any counting session — answers recorded by `unaccounted.py` feed
straight in, so the column improves exactly as the drawer walk progresses.

### Recording consumption AT COUNT TIME — inflate, allocate, consume

Scott's workflow, and it beats reasoning about history afterwards. While
counting a drawer, ask whether he remembers a project that used any. If he
does, push it through InvenTree's own machinery rather than writing prose
around it:

```
count says 27 on the shelf
"three went into the pool controller"
   -> inflate the stock row to 30     (you cannot allocate stock you do not have)
   -> allocate 3 to that project's build
   -> closing the build CONSUMES 3, and stock returns to 27
```

The count ends up correct **and** `consumed_by` carries the history — the
authoritative field that survives completion, so the Project column shows the
project as fact rather than as a `?`.

`scripts/consumed.py` does it in one command, creating the build and a
placeholder assembly part if the project has none:

    itq run scripts/consumed.py --part 291 --used 3 --project "Pool Controller" --commit
    itq run scripts/consumed.py --list
    itq run scripts/consumed.py --close "Pool Controller" --commit

**Leave the build OPEN during the walk.** A completed build locks — the same
trap as a completed purchase order — and three drawers later another part will
turn out to belong to the same project. Accumulate lines as they surface, close
once at the end.

**And then wait longer than that.** Scott's addition, and the better half of
the idea: there is a **14-day cooling-off period** before a reconstructed build
can be closed. Projects have a tail — a connector added late, a part that
failed and got swapped, something found in a drawer next week. A build closed
the moment the last drawer was counted misses all of it.

The asymmetry is what justifies the wait: closing **locks** the record, so
being early is expensive and being late costs nothing. `--list` shows each
build's quiet days and whether it is ripe; `--close` refuses inside the window
and explains why; `--force` overrides when you know it is genuinely finished.
Every addition restarts the clock, which is the behaviour you want — a project
still receiving parts is not finished by definition.

Tracked in `Build.metadata['last_addition']`, because `BuildItem` carries no
timestamp of its own and there is nothing else to read.

Each reconstructed build is tagged `[RECONSTRUCTED]` in its notes and records
that its **physical build date is unknown**, so nobody later compares stocktake
dates against its completion date — that comparison reads the wrong event.

## Telling stainless from plated steel with a magnet

Scott, 2026-08-22, on unidentified washers in B2-R3C3: *"I put a magnet up to
these, and they're slightly magnetic, but not nearly as magnetic as I would
think they would be if they were plain steel."*

That reading is the answer, and the nuance is the whole point:

| response to a magnet | material |
|---|---|
| none at all | 316 stainless, aluminium, brass, copper |
| **weak — noticeable but easily pulled off** | **18-8 / 304 stainless, cold-worked** |
| strong — snaps to the magnet | plain steel, zinc-plated steel, galvanised |

18-8 is austenitic and nominally non-magnetic, but **stamping, rolling or
thread-forming cold-works it and makes it weakly magnetic.** A punched washer, a
rolled thread, a formed clip: all slightly magnetic and all still stainless. So
"a bit magnetic" is not evidence of plated steel — it is close to positive
evidence of *worked* 18-8, because plain steel does not do "a bit".

**Do not use "it sticks" as a yes/no test.** The strength is the signal, and it
needs a comparison: hold a known plated screw in the other hand.

This settled an identification that two catalogue searches could not, and it
agreed with a caliper reading taken independently — 7.28 mm ID, which is a 1/4in
SAE flat washer at 7.14 mm and not an M6 at 6.60 mm. Two unrelated properties
pointing the same way is worth far more than either alone; either could be
explained away, both together cannot.

## Assortment kits: the box is a location, a size is a part only once counted

Four screw kits surfaced in one afternoon, none catalogued, and a correct query
had already answered "no M2 screws" while 4,252 of them sat in a drawer. The
scheme that fixed it, approved by Scott 2026-08-29:

**1. Each kit is a StockLocation**, nested under the drawer it lives in
(`L1-D2/NINDEJIN M2/M2.5 kit`). Its description lists every size the lid claims,
marked `LID CLAIMS - NOT COUNTED`.

**2. A size becomes a Part only when somebody has counted that bin**, with a
tallied stock row located in the kit. Nothing else gets a part.

**3. Sizes graduate through use.** Draw from a bin for a job, count what is
left, and that size becomes a part. The data gets accurate exactly where the
shop actually shops.

**Why not the alternatives.** Exploding all four kits is ~100 parts and needs
counts nobody has — inventing them is the failure this whole scheme exists to
prevent. Creating parts at quantity zero for uncounted sizes is worse than
nothing: a zero reads as *we have none*, which is the confident false negative
that nearly triggered a needless order.

### SPELL EVERY SIZE OUT IN FULL, or the search silently fails

The first version wrote contents as `M2 x 3, 4, 5, 6, 8, 10, 12`. Searching
`M2 x 5` then found **nothing** — only the first size in each list is literally
present, so every other size is invisible to a substring search. The scheme
looked like it worked because the counted parts still resolved.

Write `M2 x 3, M2 x 4, M2 x 5, ...`. Verbose, and the whole point.

**Test it by looping over every size on every lid** and asserting each resolves
to a box — 40/40 here. A description that reads correctly to a human can still
be unsearchable, and only the loop tells you which.

**What the scheme deliberately will not do:** give a number for an uncounted
size. The answer is *"the NINDEJIN kit in L1-D2 says it has some"*, which is
true and enough to walk to the drawer. Replacing a confident no with an honest
probably is the entire gain.

### When short one size, buy that size — not another assortment kit

Scott, 2026-08-29, needing M2 x 5: *"six fifty to seven fifty for fifty, or you
can buy a whole assortment again, another kit for ten bucks. I don't know what
the right thing to do is."*

**Buy the 50-pack.** Per-piece price is not value. The kit's extra 1,250 pieces
are M2 x 8 / 12 / 16 / 20 already sitting in four other boxes in the same
drawer, so the marginal gain over the single-size pack is roughly nothing, and
it costs a drawer slot in the constraint that actually binds this shop.

**The database argument points the same way**, which is what makes it a rule
rather than a preference. A single-size pack arrives as **one part with a real
count** — it makes the system more truthful. A kit arrives as another location
full of lid-claims nobody has counted, which is the state this whole convention
exists to dig out of.

**The rule:** an assortment kit is for a capability you do not have. A
single-size pack is for a shortage you have measured. Four kits deep, every
metric shortage is the second kind.

**Correction, same day — "duplication" was too strong.** Scott: *"none of them
are the same. They're not all the same head types. There's some socket heads,
there's some button heads."* He is right, and it changes the model: an M2 x 16
socket cap is NOT the M2 x 16 button head sitting one box over. Head height,
drive tool and clearance all differ, and behind a faceplate that decides
whether the part fits.

So a kit is only duplication when it repeats a size **in a head you already
have**. The buy-the-size rule survives — but the size you buy now has two
axes, and **the head has to be chosen deliberately, not accepted from
whatever the pack happens to be.**

**This forced a fix to the kit locations.** They were named for the brand, so a
search for `M2 x 8` returned three boxes with no way to tell they held three
different screws. Head type is now the FIRST thing in every location name
(`Socket cap - NINDEJIN`, `Button hex - HPGJLEE`) and is repeated against every
individual size in the description, so `M2 x 8 socket cap` resolves to exactly
one box. Head-first also survives label truncation, which eats the end of the
string.

## The weekly digest, and why it took three tries to aim

`scripts/digest.py` prints what needs a hand and ONE location's worth of
counting. Built 2026-09-06 when Scott asked whether email could carry anything
worth reading. It can: the first run found **both label rolls at zero** on a day
25 labels had been printed.

**It proposed the wrong job twice, and each wrong answer was instructive.**

**Try 1 — `SLN/Machine Shop`, 46 rows.** The location with the most uncounted
rows. Those rows are a Tormach 1100MX, a 15L lathe, operator consoles and
printed manuals. Capital equipment is qty 1 and stays qty 1; counting it is
theatre. **Fix: exclude the Equipment category, and require a real container
rather than a room** — a location one level under a site is a room you cannot
finish.

**Try 2 — a 30-value resistor kit**, about 840 resistors. That is exactly the
work rejected for the four screw kits days earlier, where the ruling was that a
kit is one unit and its sizes GRADUATE into parts as they get used. Proposing it
weekly would contradict a convention written the same week. **Fix: exclude
anything under a `Kit -` location.**

**Try 3 — `SLN/Bin Wall/B1`, the metric fastener cabinet.** Which is the B1/B2
walk the McMaster import notes have been deferring since August. It found the
shop's own outstanding job instead of inventing one.

**The general lesson: a nag that proposes work nobody will do trains you to skip
the message.** Both wrong answers were *correct queries* — most uncounted rows,
in a real container — and both would have been deleted unread. The filter that
matters is not "what is uncounted" but "what would a person actually stand in
front of and finish".

**Design choices worth keeping:**

- **A location, not N items.** A trip out costs about the same whatever you do
  when you arrive, so five items in five rooms is five trips.
- **Trends, not lists,** for the slow-moving checks. Printing 27 orphan rows
  every week teaches you to skip the section.
- **Every section prints even when clean**, with the number in the same column,
  so abnormal breaks a uniform shape — the instrument-panel principle.
- **It reports 310 never-counted AND 131 worth counting.** The big number is
  true and unusable; the small one is the job.

### The digest is HTML now, and every item links back

Scott, 2026-09-06: *"it lacks formatting and any links back to the items it
raises. It's really one big blob of text."* Correct — a digest naming a part
with no way to reach it makes you go and search for what it just told you about.

**Restructured from "print as you go" to gather-then-render**, which is what
lets one pass emit both a plain-text body and an HTML alternative
(`EmailMultiAlternatives`). The text version is not a fallback nobody sees — it
is what lands in any client with images or HTML off, so it stays readable on its
own.

**Every part, PO and location is a link** to `site_url` — 21 of them in the
current issue. This shop already has a rule that a bare pk is unlookupable and
things should be cited by link; an email is exactly where that bites.

**Email HTML is not web HTML.** Rules followed here, all learned from clients
rather than from taste: inline styles only (no stylesheet survives Gmail),
tables for layout, **no flex or grid** (Outlook's Word renderer drops them),
explicit colours on every element, and total size under Gmail's 102 KB clip
threshold — this one is 11 KB.

**Checked before sending, not after:** tag balance, that all 21 links are
absolute and well-formed, that no flex/grid crept in, and the byte size. A
broken table in an email cannot be corrected once sent, which makes it closer to
a printed label than to a web page.

## The backup job now emails on failure

`~/.inventree/backup_inventree.py` sends on any non-zero exit. It reads SMTP
settings out of InvenTree's `config.yaml` rather than keeping a second copy, and
parses them with a regex because that interpreter has no `yaml` module.

**Nothing in the alert may change the exit code.** Every path inside it is
swallowed and logged, because an alert that masks the fault it reports is worse
than no alert.

**Tested by extracting the real function and running it**, not by
reimplementing it — a bug in the live script fails the test. Then the success
path was re-run for real (prerun mode, 719 MB in 14 s, exit 0, no mail) because
the script that protects everything had just been edited.

**It still cannot cover the job never running.** That is what the digest's
verdict-age check is for, and it is the failure this install has actually had.

### No package? The grade is stamped on the head

A loose fastener with no bag is not an unknown fastener. Metric hex heads carry
their grade on the head, and it is a better source than packaging — the bag goes
in the bin and the stamp stays on the part for its whole life.

    A2-70    austenitic stainless, 18-8/304 family. 70 = 700 MPa tensile
    A4-80    316 stainless, molybdenum, marine
    8.8      carbon steel, 800 MPa tensile — STRONGER than A2-70
    10.9     alloy steel, 1040 MPa
    12.9     alloy steel, 1220 MPa, usually socket head

**Stainless is not an upgrade.** B1-R5C3 holds both an **A2-70 stainless** M8 and
a **Class 8.8 zinc-plated** M8. The stainless is the weaker of the two — 700 MPa
against 800 — and the corrosion resistance is what it buys. Swapping one for the
other because "stainless is better" gets it backwards on strength.

Recorded 2026-09-06 when 17 M8 x 25 stainless arrived with no packaging at all
and the head marking settled a grade that had been logged as unknown.

## Commuting tools — the ones that go to Florida and come back

2026-09-10. Scott: *"I'm trying to figure out how to keep track of tools that
may want to go back and forth rather than buying 2 of everything."*

**A tool at the wrong end is worse than a tool you do not own**, because you
think you have it, and that belief is what eventually buys the second one. So
the fact worth protecting is not *is it spoken for* but **where is it right
now**, answerable from Florida in January without walking the SLN shop.

`scripts/trip.py`. Deliberately NOT part of `florida.py`, which stays as it is:

| | `florida.py` | `trip.py` |
|---|---|---|
| what | consumables | tools |
| direction | one way — packed, used, gone | round trip, twice a year |
| Scott on it | *"don't need as much attention"* | the reason this exists |

    trip.py where <terms>       the buy-time check
    trip.py list                what commutes, and which end it is at
    trip.py mark <si> "why"     captures CURRENT location as the return address
    trip.py pack SLN|LRD        what to collect, leaving that site
    trip.py land <si> <loc>     record where it ACTUALLY went
    trip.py land <si> home      the April return

### The away home is learned on arrival, never assigned in advance

`land` is the only thing that sets an away location, and it is meant to be run
with the tool physically in your hand at the other end. **Do not pre-assign a
tool to an LRD cabinet from New Hampshire** — that is allocation-by-plan, the
same mistake that produced the two unlocated SHT31 rows in August, and it
produces a record that says a tool is somewhere nobody put it.

This is not a limitation to be designed around; as of 2026-09-10 the LRD bench
wall exists as locations (UCab1-4, LCab1-4; renamed Cab1-Cab8 on
2026-10-19 to the installer's numbers) and is **completely empty**. Scott:
*"both ends, probably but we need to set all that up down there still."* So the
first landings will be `LRD/Receiving` or a box, and that is the correct answer,
not a placeholder. The cabinet comes later, as another `land`.

### Why home lives on the stock row, not on Part.default_location

`default_location` already means *where a spare goes home* and is edited for
other reasons. The return address has to survive those edits, and it is a fact
about **this physical object**, not about the part. So it is captured into
`StockItem.metadata['commutes']['home']` when the tool is marked.

The payoff: `default_location` stays pinned to the SLN drawer all year, so an
empty MC-T2 reads *"in Florida"* and not *"lost"*.

### `where` refuses to claim the shop has none

A no-match prints what it searched and says so explicitly. It searched name,
description, keywords and IPN **in InvenTree only** — a tool nobody catalogued
is invisible to it. The PPK2 spent a day looking like it did not exist for
exactly this reason; see `docs/TRAPS.md`.

### Ambiguous location names are refused, not guessed

`land 797 Receiving` matches both `SLN/Receiving` and `LRD/Receiving` — it
prints both and exits. Getting this wrong writes "the tool is in Florida" while
the tool is in New Hampshire, which is worse than no record.

## B3 is out of small drawers — new small electronics go to A3

Measured 2026-09-19, whole bin wall, uncapped:

| Cabinet | What it is | Empty drawers | Empty **small** |
|---|---|---|---|
| A1 | largely available | 64 | 64 |
| A2 | imperial expansion for B2, divided drawers | 57 | 53 |
| **A3** | Akro-Mils 10164, **all small** | 34 | **34** |
| A0 / B0 | Akro-Mils 10124, **all large** | 24 / 18 | 0 |
| B1 / B2 | metric / imperial fasteners | 23 / 25 | 15 / 15 |
| **B3** | rows 1-4 small, 5-7 large | **1** | **0** |

**B3 — the electronics cabinet — has zero empty small drawers**, and its one
empty location is a kit sub-location, not a drawer. OPEN.md said "B3 is fully
allocated" on 2026-08-24 and it is still true, now with a number behind it.

So **A3 is where a new small electronics drawer comes from**, and it should be
chosen by ROW rather than by the first free index: A3 mirrors B3's themes
loosely, and putting a part next to its own kind is the only thing that makes a
64-drawer cabinet navigable. The 40 A automotive relay went to `A3-R6C5`
because `A3-R6C7` and `A3-R6C8` already hold the two smart relays — row 6 was
already the relay row.

**B1 and B2 have small drawers going spare and are the wrong answer.** They are
the metric and imperial fastener cabinets. A few electronics have drifted into
B2 already (instrument steppers, 775 motors); that is drift, and reading it as
precedent is how a fastener cabinet stops being one.

### And "the right drawer" is a claim about space, not just category

The relay's obvious home was `B3-R6C4`, the relay drawer — right category,
right size class, already holding a discrete power relay with its socket. Scott
looked at it: *"no room in that drawer."* Six parts in it.

Nothing in the database says a drawer is full. Fill is `COUNT(stock rows)`,
which is not volume: `B3-R6C4`'s six rows include a KNACRO 30 A dual module and
an MY2NJ with its socket, and a drawer elsewhere with six rows of SMD tape is
empty by comparison. **A category match plus a size-class match is a shortlist,
not an assignment** — the last step is a person looking in the drawer.

**It happened twice in the same hour.** The Cat5e keystone bag and the Cat6
plug jar were filed into `B-03`, the ETHERNET & PoE bin, on the reasoning that
they are Ethernet hardware. Scott, at the bin: *"wont fit in b3."* Right
category again, and a bag of 15 jacks plus a jar of 100 plugs is two rows and
a lot of volume. They became `B-04`.

So the working rule: **when a part is bulk — a bag, a jar, a reel, a boxed
assortment — treat the destination as unconfirmed until somebody looks**, and
say in the record that it is a proposal. Filing it and being told later costs a
re-parent, a notes correction and a reprinted label, which is three writes for
a question that costs one sentence.

## A room can be a location — installed gear is not "missing", it is in service

**Established 2026-09-20**, when a UniFi nanoHD access point (PO-0175) was
received already **installed in the SLN mechanical room**.

The location tree had modelled only places things are *stored*. An AP screwed to
a ceiling fits none of them, and every available answer was wrong in a different
way:

| option | what it says, falsely |
|---|---|
| book it to a bin | the AP is on a shelf and can be picked |
| leave it in `Receiving` | it is awaiting a drawer, and `Receiving` should trend to empty |
| don't stock it at all | the shop does not own a $62 access point |

So `SLN/Mechanical Room` (pk 620) was created as a sibling of `Garage`, `Machine
Shop` and the rest — **a room in the building, holding installed infrastructure
that is in service**. `SLN/Garage` had already set the precedent that a room is
a legitimate location; this only names what that means.

**The rule that comes with it: nothing in a room-location is ever a
`default_location`.** A default is where a *spare* goes home, and nothing that is
mounted and wired is spare. This is the same rule that keeps staging areas out of
`default_location`, arriving from the opposite direction — a staging area is too
temporary to be a home, an installed unit is too permanent to leave one.

The stock row carries the install date and "in service, not spare — do not pick
this row" in its notes, because the location name alone does not stop a picker
who is reading a parts list.

**Use this for the next one** — switches, NVRs, controllers, anything mounted.
Do not invent a second convention; add the room.

### …but a device that MOVES gets one in-service bucket, not a room

Same convention, one level coarser, and the distinction is not size or value —
**it is whether the thing moves without anyone doing paperwork.**

Established 2026-09-20, hours after the rule above, by the first case that did
not fit it: 16 Athom `PG03V2-US16A-ESP-2` ESPHome smart plugs across two orders.
Counts are Scott's, 2026-09-20, and they are measured, not derived:

| | pieces | where |
|---|---|---|
| `#54653`, received last month | 4 | **deployed, in service** |
| | 2 | spare |
| `#56290`, in transit | 10 | not yet received |

Note what the split already shows: **one order's 6 pieces are in two different
states**, so the order cannot be the unit of tracking and neither can the part
on its own. Two rows, two locations — which the one-row-per-part-per-location
invariant allows, because the locations differ.

| | nanoHD (the rule above) | Athom plug |
|---|---|---|
| how it is fixed | screwed to a ceiling | plugged into an outlet |
| moves | in years, with a ladder | in 30 seconds, on a whim |
| paperwork when it moves | there is none to do | **nobody will ever do it** |

Applied literally, the room rule would give `3 in Machine Shop, 2 in Garage`.
That is not tracking, it is a **snapshot that starts decaying the first time a
plug is moved from the tree lamp to the 3D printer** — and it decays silently,
because a stale row and a correct row look identical. It is the false precision
`row count is not the bin` warns about, arrived at from a new direction: there
the number was never measured, here it *was* measured and then quietly expired.

**So: one `<SITE>/In Service — HA devices` location per site, not per room.** It
answers the question inventory is actually asked — today, *"4 deployed, 2 spare,
do I order more?"* — and it is the finest granularity that stays true with no
upkeep.
The `default_location` clause carries over unchanged: the in-service bucket is
never a `default_location`; the spares row keeps one, because a spare does have
a home.

**What holds the per-device truth is Home Assistant, and it should stay there.**
Every one of these is an ESPHome device with a hostname Scott chose when he
adopted it, so HA already knows which plug runs the dust collector — live,
self-updating, no paperwork. An InvenTree room count is a hand-copy of that
registry which can only ever be more stale. Do not build the parallel map.

If per-device traceability is ever genuinely wanted, **the join key between the
two systems is the ESPHome hostname**, and the mechanism is serialisation, or
`belongs_to` where there is a real parent unit (that one carries proof — someone
put it there and the record names the unit). Both are worth it only for gear
that does not move, which is the same test as above.

Receiving trap that comes with this class: these arrive as **2-packs**, so
`pack_quantity` must be 2 before `receive_po.py` runs, or 5 ordered units book
5 pieces instead of 10.

### Test equipment: one at each site, bought over time (2026-12-06)

Scott, 2026-12-06: *"I'm going to slowly acquire this test equipment. Whatever I
have in one location, I'll have in the other, so I don't have to bring it back
and forth."* So for test gear, **commuting is the interim state, not the plan.**
When a second unit is bought, the old one stops commuting (`trip.py unmark`) and
each site keeps its own. First done the same day: the second PPK2 (Marketplace,
stock 1355) goes to SLN MC-T2, the Amazon one (797) stays at LRD. The TC1
component tester went north to stay at the same time, the counterpart of the
LCR-P1.

**Multimeters are already covered: one at each site** (Scott, 2026-12-06), but
LRD's is the Klein Tools CL220 clamp meter (part 1554, LRD BL-D3, entered
2026-12-06). SLN's is the KAIWEETS (part 248; confirmed by Scott 2026-12-06, drawer not recorded).

The gap list is `itq run scripts/test_gear_by_site.py`. `trip.py where` is still
the buy-time check, and when it says the only one is at the other site, that is
now a reason to buy one, not to carry it.
