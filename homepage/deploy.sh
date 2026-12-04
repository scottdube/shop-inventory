#!/usr/bin/env bash
# Deploy the Shop Apps homepage + Caddyfile to the LRD Mini.
#   homepage/deploy.sh            copy, validate, back up the live Caddyfile, reload
# Caddy reload is graceful (admin API); a config that fails validation is never
# swapped in, so the live routes keep serving.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
HOST=mini
STAMP=$(date +%Y%m%d-%H%M%S)

ssh -o ConnectTimeout=8 "$HOST" 'mkdir -p ~/.inventree/homepage /tmp/homepage-deploy'
scp -q "$HERE/index.html" "$HERE/Caddyfile" "$HOST:/tmp/homepage-deploy/"

ssh -o ConnectTimeout=8 "$HOST" "STAMP=$STAMP bash -s" <<'REMOTE'
set -euo pipefail
CADDY=/opt/homebrew/bin/caddy
NEW=/tmp/homepage-deploy/Caddyfile
LIVE=~/.inventree/Caddyfile
$CADDY validate --config "$NEW" --adapter caddyfile >/dev/null
cp /tmp/homepage-deploy/index.html ~/.inventree/homepage/index.html
if ! cmp -s "$NEW" "$LIVE"; then
  cp "$LIVE" "$LIVE.bak-$STAMP"
  cp "$NEW" "$LIVE"
  $CADDY reload --config "$LIVE" --adapter caddyfile
  echo "caddy reloaded (old config: $LIVE.bak-$STAMP)"
else
  echo "Caddyfile unchanged"
fi
md5 -q ~/.inventree/homepage/index.html
REMOTE
md5 -q "$HERE/index.html"
