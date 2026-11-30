#!/usr/bin/env bash
# Runs on the server as root: release.sh <release-id>   (<short-sha>-<timestamp>)
# Installs and builds /var/www/webtricker/releases/<id>, switches to it, rolls back if unhealthy.
set -euo pipefail

SHA="${1:?usage: release.sh <release-id>}"
BASE=/var/www/webtricker
REL="$BASE/releases/$SHA"
PORT=3100
HEALTH="http://127.0.0.1:$PORT/api/site-config"

install -d -o www-data -g www-data /var/lib/webtricker
chown -R www-data:www-data "$REL"

# Build steps run unprivileged, at low priority and with a memory cap.
run() {
  local dir="$1"; shift
  systemd-run --pipe --wait --quiet --collect \
    -p User=www-data -p Group=www-data -p WorkingDirectory="$dir" \
    -p MemoryMax=3G -p Nice=10 \
    -p EnvironmentFile=/etc/webtricker.env \
    -E HOME=/var/lib/webtricker -E CI=true "$@"
}

run "$REL" /usr/bin/pnpm install --frozen-lockfile

cleanup() {
  systemctl stop webtricker-bootstrap 2>/dev/null || true
  rm -rf "$BASE/bootstrap"
}
trap cleanup EXIT

# The build reads content from the app's own API. On the first release nothing is running yet,
# so serve the API from a temporary development copy.
if ! curl -fsS -m 20 -o /dev/null "$HEALTH"; then
  rm -rf "$BASE/bootstrap"
  cp -a "$REL" "$BASE/bootstrap"
  systemd-run --quiet --collect --unit=webtricker-bootstrap \
    -p User=www-data -p Group=www-data -p WorkingDirectory="$BASE/bootstrap" \
    -p MemoryMax=2500M -p EnvironmentFile=/etc/webtricker.env \
    -E HOME=/var/lib/webtricker \
    /usr/bin/node node_modules/next/dist/bin/next dev -H 127.0.0.1 -p "$PORT"
  for _ in $(seq 1 60); do
    curl -fsS -m 60 -o /dev/null "$HEALTH" && break
    sleep 3
  done
  curl -fsS -m 60 -o /dev/null "$HEALTH" || { journalctl -u webtricker-bootstrap -n 40 --no-pager; exit 1; }
fi

run "$REL" \
  -E "VERCEL_GIT_COMMIT_SHA=$SHA" \
  -E "INTERNAL_ORIGIN=http://127.0.0.1:$PORT" \
  -E "NODE_OPTIONS=--require=$REL/deploy/internal-fetch.cjs" \
  /usr/bin/node node_modules/next/dist/bin/next build

cleanup

PREVIOUS="$(readlink -f "$BASE/current" 2>/dev/null || true)"
ln -sfn "$REL" "$BASE/current"
systemctl restart webtricker

for _ in $(seq 1 30); do
  if curl -fsS -m 20 -o /dev/null "$HEALTH"; then
    echo "release $SHA is live"
    # Keep the three newest releases.
    ls -1dt "$BASE"/releases/* | tail -n +4 | xargs -r rm -rf
    exit 0
  fi
  sleep 2
done

echo "release $SHA failed the health check" >&2
journalctl -u webtricker -n 40 --no-pager >&2
if [ -n "$PREVIOUS" ] && [ -d "$PREVIOUS" ]; then
  ln -sfn "$PREVIOUS" "$BASE/current"
  systemctl restart webtricker
  echo "rolled back to $PREVIOUS" >&2
fi
exit 1
