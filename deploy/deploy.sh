#!/usr/bin/env bash
# Run from a local checkout (Git Bash): bash deploy/deploy.sh [git-ref]
# Sends the committed code over SSH, so the server needs no GitHub credentials.
set -euo pipefail

HOST="${DEPLOY_HOST:-srv727331.hstgr.cloud}"
REF="${1:-HEAD}"
cd "$(git rev-parse --show-toplevel)"
SHA="$(git rev-parse --short=7 "$REF")"
# A new directory every time, so redeploying a commit never touches the running release.
ID="$SHA-$(date -u +%Y%m%d%H%M%S)"
REL="/var/www/webtricker/releases/$ID"

# A build is quiet for minutes at a time; keep-alives stop the connection being dropped as idle.
SSH=(ssh -o ServerAliveInterval=30 -o ServerAliveCountMax=10)

git -c core.autocrlf=false archive --format=tar "$REF" | "${SSH[@]}" "$HOST" "mkdir -p '$REL' && tar -x -C '$REL'"
"${SSH[@]}" "$HOST" "bash '$REL/deploy/release.sh' '$ID'"
