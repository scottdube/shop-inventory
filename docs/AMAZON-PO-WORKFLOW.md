# Amazon orders → purchase orders

About 90% of shop purchases go through Amazon, so this is the main way POs get
into InvenTree. This page is the flow as it ran **from 2026-08-21 until
2026-12-05**, what broke, and what stands in for it now.

## The original flow (unattended, overnight)

It was "Queue C" of the overnight task `inventree-overnight-enrich` (about
02:00; the wake chain is in `~/projects/docs/UNATTENDED-RUNS.md`). Nobody touched it
until the box arrived. Scott's reason for it, 2026-08-18: *"the less times I
have to touch it the more likely it is to be accurate-ish."*

1. **Mail sweep.** Search the order-confirmation emails newer than the last
   sweep date (kept in the progress file), with one day of overlap.
   `scripts/po_sweep.py` on the Mini never makes a second PO for an order: the
   Amazon order number lives in `supplier_reference`, which is the idempotency
   key (InvenTree forces references to `PO-nnnn`).
2. **Classify each order.** Amazon is mixed shop and household:
   - **in**: an ASIN already on a supplier part (a reorder), or clearly
     electronics, tooling or shop supplies;
   - **out, silently**: household goods;
   - **out, but listed** in the decision queue: anything uncertain, so it can be
     flipped with one message;
   - **out, title never written**: medical and personal items.
3. **Create the PO**, status **Placed**, never received. Amazon's newer emails
   ("Ordered: 1 Electronics item") carry no line items and no item prices, only
   a grand total, so a new order starts as a **stub**: order number, date, a
   note, no lines.
4. **Read the order page in the browser.** The overnight agent opened
   `amazon.com/gp/your-account/order-details?orderID=<order>` in the signed-in
   Chrome and read each line: ASIN, full title, quantity, **per-item price**.
   This is the only sanctioned source of an Amazon item price. The email's grand
   total is cash after rewards points and gift cards: a $10.99 item once read
   $4.10, two $9.99 orders read $0.00. A grand total is never a price, and a
   multi-item total is never split. Page won't load, session expired or a
   CAPTCHA: stop, leave the price null, note it, end the run.
5. **Fill the PO.** Each line matched an existing Amazon supplier part by ASIN
   (SKU = ASIN). A new item got a part (canonical name, category, plain-English
   keywords, duplicate check first) and a supplier part with its **pack size**
   (line quantity counts packs, line price is per pack). The product image came
   from the `/dp/<ASIN>` page in Chrome; the Mini itself is bot-challenged by
   Amazon (TRAPS.md, Amazon image trap).
6. **Morning.** POs waiting under Purchasing; anything undecided in the
   decision queue (`pending_decisions.md` on the Mini). When the box arrives it
   is received through BinScan (`http://binscan.internal/receive`) or
   `scripts/receive_po.py`, which applies the pack size, merges into the
   existing stock row and closes the order. Goods bound for LRD that land at
   SLN get a `florida.py` earmark at receipt.

Never, on any vendor site: buying, reordering, cancelling, returning, changing
an address, or submitting a form. It read order history that already existed.

## What broke (2026-12-05)

Claude's browser tools now refuse amazon.com, in Chrome and in the desktop
app's built-in browser alike. The account is not signed out; the tool itself
declines the site. That removes step 4 and the images in step 5. Steps 1–3
still run, but they can only make stubs with no lines or prices, so the
overnight task now holds each new Amazon order as a rider under
`chrome-ext-blocks-amazon-1205` in the decision queue.

Ruled out: routing around the block with a third-party browser plugin or
another browser. It is a safety restriction, and an unvetted plugin would drive
a browser that holds saved payment details.

The case for lifting it is written up as the Claude Doc "Amazon order history
and our InvenTree workflow".

## The stand-in since 2026-12-14

Amazon's own data export (Account → Request Your Information → Your Orders)
carries the same per-item facts as the order page. Every week or two:

1. Download the export into `~/Downloads`. It holds addresses and payment
   types, so it never enters this repo. **The scheduled task "Amazon export
   watch" (08:20 and 17:20) emails a reminder once no export has come in for 14
   days.**
2. **Automatic since 2026-12-14:** the same task runs
   `scripts/amazon_export_watch.py check`, which spots a new `Your Orders*`
   folder or zip, copies just its orders folder to
   `~/Documents/amazon-exports/export-<stamp>/`, runs
   `amazon_export.py candidates` with the right `--since` (newest order in the
   last export minus 7 days), marks orders declined in an earlier decisions file
   as out, and emails a count with the decisions file's name. State:
   `~/Documents/amazon-exports/watch-state.json`. By hand it is still
   `python3 -I scripts/amazon_export.py candidates "<export dir>" --since <date>`.
   Not automated on purpose: requesting and downloading the export (driving
   amazon.com is what the block stops; Playwright or IFTTT would be the same
   thing outside Claude, on an account holding payment methods), and the
   decisions and `--commit` below (judgment, done with Scott).
3. Fill in the decisions: each order in/out; each new part a name, category,
   pack size, and a `dup_ok` reason on any duplicate hit.
4. `itq push` it to `/tmp/amazon_decisions.json`, then
   `itq run scripts/amazon_po_create.py /tmp/amazon_decisions.json` (dry run),
   then `--commit`. On "database is locked", re-run.
5. Receive as in step 6 above.

Details and traps: `docs/TRAPS.md`, "The importer (built and first run
2026-12-14)" and "Stand-in SKUs swapped for ASINs".

## Amazon Business account: opened 2026-12-14 (trial)

**Business order confirmations carry the lines (measured 2026-12-14).** The
first business order's `auto-confirm@amazon.com` mail (subject `Ordered:
"<title>..."`, order 113-8680195-2318639) has, in the plain-text body, the
full title, `Quantity:` and a per-line price in USD, plus `On behalf of
<business name>` after the ship-to line. The ASIN is in the HTML only, inside
the tracking-wrapped title link (`U=https://business.amazon.com/abredir/dp/<ASIN>`):
read it out of the mail text, never fetch the link. The personal confirmation
the day before (order 113-4610439-5117010, "Ordered 1 item: Electronic
Components") had only a grand total. So for business orders the mail alone
gives what step 4 used to read off the order page, and "On behalf of" settles
shop vs household without guessing. Still unknown: whether the line price is
per unit or the line total when quantity > 1, and how a multi-item order
lays out. The product image URL is in the mail too, but fetching it is
fetching a URL from an Amazon email: not done.

**Built 2026-12-14: `scripts/amazon_biz_mail.py`.** It takes Gmail `get_thread`
FULL_CONTENT JSON (the connector saves the ~120 KB result to a file) and writes
the same decisions file `amazon_po_create.py` already executes, with
`"source"` naming the email so the PO note says where the prices came from.
A line with quantity > 1 goes in unpriced (`price_null_ok`) until the price
basis is measured; then set `PRICE_BASIS` in the script. **The plain text drops
trailing zeros** ($3.30 prints as `3.3 USD`, order 113-3457531-9211427,
2026-12-22): the parser demanded two decimals and skipped that order with "no
item lines found (layout changed?)"; cents are now optional. First PO from it:
**PO-0331** (UV curing lamp, part #1567, sp #944, $28.49). Both sweep tasks
(`inventree-overnight-enrich`, `inventree-daytime-sweep`) now run it for
`"On behalf of"` confirmations instead of holding a rider; in a scheduled run
the decisions file goes to the scratchpad, because the unattended gate refuses
writes under `~/Documents`.

Scott opened it the same day, on his current email, so business shipping and
delivery mail lands in the same Gmail the watch reads. **Not yet checked:** whether
business orders' mail comes from the same senders (check on the first business
order), and whether the 5% shows on a statement.

**Two ways to stop exporting by hand, in the order to try them:**
1. *Business Analytics, scheduled report.* **Not available** (Amazon's own
   business help, pasted by Scott 2026-12-14): Orders, Reconciliation, Returns,
   Refunds and Shipments reports are generated and downloaded by hand as CSV;
   there is no scheduled delivery. Gemini's "automated CSV schedules" was wrong.
   What's left is the Amazon Business APIs (the help points there too). A script
   that *pulls* orders over an official API needs no exposed endpoint.
   **Private app: it exists (checked 2026-12-14, docs.business.amazon.com FAQ,
   onboarding, roles, Reporting API, refresh-token pages).** The FAQ defines a
   private app as one "available only to your organization and is self-authorized".
   The path, all of it Scott's to do:
   - register on the Solution Provider Portal. At "Solution Type Setup", tick
     only **Build applications that use SP APIs**. Amazon's register page says
     to avoid "Offer services", which registers a Service Provider account for
     firms that serve sellers. (Scott reached this screen 2026-12-14.)
   - **Trap, 2026-12-14:** the profile form's Roles list holds only *seller*
     roles (Product Listing, Pricing, Inventory and Order Tracking...). There
     is no Amazon Business Analytics role in it, and none in the
     restricted list at the bottom either (checked to the end of the form).
     The form's header, though, calls it the general "Solution Provider
     Profile" for "Amazon Services APIs", and says submitting opens "a case
     with next steps". So submitting it is reasonable if no seller role is
     ticked and the Use Cases box asks outright for the Amazon Business
     Analytics role (Reporting API). The questionnaire is the second route.
     **Measured 2026-12-14: Register refuses with no role ("Please select at
     least one role").** So the form cannot carry the request; saved as a
     draft, and the request goes through the questionnaire and an SPP Support
     case instead.
     "Add new app client" offers API Type **SP API only** (no Amazon Business
     API), Production greyed out. Not created: an SP API app cannot reach the
     Reporting API. Support case opened 2026-12-14 asking how to get the
     Amazon Business Analytics role; waiting on Amazon.
   - The profile's security questions ask for a written incident response
     plan (roles, review every 6 months, Amazon told within 24 h). One was
     written 2026-12-14 as a private Claude Doc, kept out of this public repo.
     Its review recurs every 6 months on Scott's calendar from 2027-06-14
     (email reminder the day before). Tick none of them: a buyer
     asking for seller roles misdescribes the app. The docs say Business roles
     are assigned by the Amazon Business team after the onboarding
     questionnaire (pulse.amazon, linked from docs.business.amazon.com
     onboarding-overview); "You cannot self-select Amazon Business API roles".
     Also from the register page: in Amazon Business settings, give the
     developer's email the **Tech** user role (an account role, not an API role).
   - verify identity with a photo ID, proof of address, and a live video call
     with an Amazon associate;
   - submit the developer profile and the access form (DRAF), asking for the
     **Amazon Business Analytics** role. Roles are assigned, not self-selected.
     Amazon approves or denies, with **no stated timeline**, and a denied
     profile can be resubmitted.
   Then the account admin consents once (OAuth code, good for 5 minutes),
   which gives a refresh token. Access tokens last 1 hour. Up to 10 apps;
   no fee or minimum spend is stated anywhere read.
   The Reporting API orders data (`getOrdersByOrderDate` v2021-01-08,
   `getOrderLineItemReports` v2025-06-09) has order ID, order date, and per
   line ASIN, title, quantity and unit price. Delivery status is on the
   shipment, not the line. 100 rows a page, a window of at most 366 days.
   That is more than the personal export gives (ASIN and line price), with
   no download. It covers **business-account orders only**, so personal
   orders still need the export.
   **Not known:** whether a one-shop private app gets approved (the
   questionnaire asks about "the customers you serve"), and how long review
   takes.
   The Business Analytics Orders CSV is not the personal "Your Orders" export:
   the watcher matches only `Your Orders*`, and the importer has never seen the
   business columns. It needs one real file before either can read it.
2. *E-invoicing* (Business settings > System integrations). Amazon sends each
   invoice to a URL of ours. The setup page asks for testing and production
   URLs, recipient credentials and an invoice data standard, so it needs an
   endpoint Amazon can reach from the internet; the Mini is not exposed. Parked
   behind (1), not rejected.

### Research before opening (2026-12-14)

From web search on 2026-12-14, not tried on an account; recheck the sign-up
page before relying on any of it.

- **A separate business account, not a conversion.** Amazon keeps prompting to
  convert the personal account. Don't: the Business Acceptable Use Policy says
  business purposes only, no personal or household buying, and converting would
  carry the household history across. The free route is a NEW business account
  under a different email, with the existing Prime membership linked to it,
  which gives **Business Prime Duo free** (one user, Prime shipping).
- **Catalog:** the same physical goods. Digital content (Kindle, Prime Video,
  Audible, music, software), gift cards and some services are limited on
  business payment methods; none of that is shop stock.
- **Rewards (unverified, 2026-12-14 search):** the personal Prime Visa's 5%
  is listed for Amazon.com, Whole Foods, Fresh and Chase Travel; no source
  puts Amazon Business purchases in that list. The business equivalents that
  name Amazon Business at 5% are the Prime Business Card (U.S. Bank) and the
  Amazon Business American Express Card, Prime membership on a linked account
  counting. Shop with Points (paying with card points) on a business account:
  nothing found either way. Shop is a state-registered business (Scott,
  2026-12-14), so eligibility is not the question.
- **What it would fix:** Business Analytics → Reports → Orders downloads a CSV
  on demand, at line level (Order ID, ASIN, item quantity, item net total, about
  70 selectable columns). No day-long wait like Request Your Information, and
  only shop orders in it, so the in/out classification mostly goes away.
  Scheduled or emailed delivery of that report: not found. Gemini (relayed by
  Scott 2026-12-14) says Order History Reports have "automated CSV schedules";
  a second search found only the fixed monthly spend-summary email, so this is
  unverified. Check the Reports screen for a Schedule option if the account is
  ever opened. If it emails a CSV, the export watch can take it from Gmail and
  the manual download goes away.
- **The API is not a fit.** The Reporting API returns line items with ASIN and
  unit price, but access means developer registration with identity documents
  and approval, built for procurement-system vendors. Rejected as far too much
  for one buyer when the CSV carries the same fields.
- **If adopted:** `amazon_export.py` would need a second loader for the
  Business Analytics column names; check the ASIN column comes through as text.

## Ruled out: `inventree-amazon-plugin` (checked 2026-12-14)

The only InvenTree plugin for Amazon (Jackymancs4/inventree-amazon-plugin,
PyPI, 2 stars, 16 commits written over 2024-04-22..25, untouched since) imports
the same personal data export as `amazon_export.py`, not live Amazon data.
Rejected: it reads columns by position from the 2024 export layout, imports
`SupplierPart` from `part.models` (it lives in `company.models` on our v1.6.1,
so it would not load), keeps no pack size, does no in/out classification, no
duplicate check and no personal-item filter, and creates POs straight from
every row. Our importer already does each of those. InvenTree's own
`SupplierMixin` (PR #9761, 1.0) is a framework for supplier-API plugins and
ships no supplier, Amazon included.

## What else the block took (audit 2026-12-14)

Read from the scheduled tasks' prompts and the BinScan doc, after Scott asked
whether returns and arrival sensing still work.

| Process | Source | Since 2026-12-05 |
|---|---|---|
| New Amazon orders → POs with lines and prices | order-details page in Chrome | **Lost**; export stand-in (above) |
| Returns and refunds (`amazon-refund-watch`) | Gmail, `return@amazon.com`, by order number | **Unaffected** |
| Arrival / receiving | a person, BinScan `/receive` | **Unaffected**; never automated |
| Overdue check (BinScan Pending: > 3 days past `target_date`, nothing received) | `target_date` on the PO | Was blind for Amazon (export POs have no `target_date`). **Fixed 2026-12-14:** the export watch reads Amazon's shipped mail in Gmail and sets `target_date` from "Arriving ..." (`scripts/amazon_ship_events.py`) |
| "Delivered, not received" | Amazon's delivered mail in Gmail | **New 2026-12-14:** one email per PO whose box was delivered while the PO is still open; remembered in PO metadata `amazon_mail`, so never repeated |
| Product images (overnight enrich) | `amazon.com/dp/<ASIN>` in Chrome, then curl the image CDN | **Lost** for new Amazon parts. Not in the mail either (checked 2026-12-14): the shipped mail has no item picture, and the one picture in the delivered mail is the porch photo of the box (a presigned link that expires in 3 days, no ASIN). The export has no image column |
| Listing facts for part notes (specs, pack sizes from the title) | product page | **Lost**; the export title is all that is left |

Gift cards: a balance belongs to the one account it was redeemed on, and
nothing found says a personal balance can pay on an Amazon Business account.
Redeem gift cards on the personal account until that is tested.
