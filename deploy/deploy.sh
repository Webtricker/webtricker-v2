#!/usr/bin/env bash
# Run from a local checkout (Git Bash): bash deploy/deploy.sh [git-ref]
# With no argument it deploys origin/main. Any other ref must already be contained in origin/main,
# so a stale or unmerged branch can never be shipped by accident.
# Sends the committed code over SSH, so the server needs no GitHub credentials.
set -euo pipefail

HOST="${DEPLOY_HOST:-srv727331.hstgr.cloud}"
REF="${1:-origin/main}"
cd "$(git rev-parse --show-toplevel)"
git fetch --quiet origin main
if ! git merge-base --is-ancestor "$REF" origin/main; then
  echo "Refusing to deploy: '$REF' is not an ancestor of origin/main (stale or unmerged branch)." >&2
  echo "Merge it into main first, or deploy origin/main." >&2
  exit 1
fi
SHA="$(git rev-parse --short=7 "$REF")"
# A new directory every time, so redeploying a commit never touches the running release.
ID="$SHA-$(date -u +%Y%m%d%H%M%S)"
REL="/var/www/webtricker/releases/$ID"

# A build is quiet for minutes at a time; keep-alives stop the connection being dropped as idle.
SSH=(ssh -o ServerAliveInterval=30 -o ServerAliveCountMax=10)

git -c core.autocrlf=false archive --format=tar "$REF" | "${SSH[@]}" "$HOST" "mkdir -p '$REL' && tar -x -C '$REL'"
"${SSH[@]}" "$HOST" "bash '$REL/deploy/release.sh' '$ID'"
