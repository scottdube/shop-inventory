# Shop Apps homepage

One page that lists everything hanging off InvenTree on the LRD Mini, with a
live lamp per app. Built 2026-12-03 because Scott could find BinScan and
nothing else.

| | |
|---|---|
| use it | **`http://inventory.internal/apps`** (also `192.168.50.10/apps`) |
| from BinScan | **Apps** pill in the header, beside **?** (full `http://` link). Added 2026-12-03 because typing the address on Scott's iPhone failed while BinScan opened; cause not pinned down (DNS was ruled out: every LRD resolver, IoT included, answers 192.168.50.10, the same address and port as BinScan). |
| inside InvenTree | dashboard widget **Shop Apps** (shopstatus plugin): links plus "live status →" |
| source | `homepage/index.html`, `homepage/Caddyfile` |
| deploy | `homepage/deploy.sh`: validates the Caddyfile on the Mini, backs up the live one (`~/.inventree/Caddyfile.bak-<stamp>`), copies, reloads Caddy, prints md5 of served vs local |
| live files | `~/.inventree/homepage/index.html`, `~/.inventree/Caddyfile` (LaunchAgent `com.caddy.proxy`) |

## How the lamps work

Each lamp is a same-origin `fetch` of `/apps/probe/<name>`, a Caddy route that
rewrites to that app's cheapest page (BinScan `/`, `/receive`, orb feed
`/orbs.json`, photo frame `/healthz`, Open WebUI `/health`). InvenTree is probed
at `/api/`, the status page at `/status/`. Green = 2xx/3xx, red = anything else
or no answer in 6 s; the red row shows the code. Refreshes every 60 s.

## Adding an app

1. Add a row to `homepage/index.html` (and a probe route in `homepage/Caddyfile`
   if it is on another port).
2. Add the link to the `shop-status-apps` item in
   `plugins/shop_status/__init__.py` (the two lists are kept in step by hand).
3. `homepage/deploy.sh`; for the plugin, copy it and `kickstart` InvenTree
   (see `plugins/README.md`).

## Ruled out

- **An InvenTree top-bar tab.** The plugin `navigation` hook exists on 1.6.1,
  but the header follows it with react-router `navigate(url)`, so it can only
  reach routes inside `/web/`; an `http://` URL becomes a broken relative path.
  Hence the dashboard widget instead.
- **Lamps in the dashboard widget.** From InvenTree opened as `:8001` the probe
  routes are cross-origin and every lamp would read red. The widget links to
  the page that has them.
- **`status.internal`.** Caddy routes it, but there is no DNS record for it in
  UniFi (`binscan.internal` and `inventory.internal` have one); the status page
  is reached at `inventory.internal/status` instead. `mini.internal` has no
  record either.
