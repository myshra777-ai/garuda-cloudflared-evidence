#!/usr/bin/env bash
# Rerun Garuda on one cloudflared PR (TUN-10701, 2206516c) offline.
#
#   ./rerun-one-pr.sh /path/to/garuda [/path/to/migrate]
#
# It clones public cloudflared, applies two local changes that are never
# pushed (a documented-rule violation and a comment-only control), and runs
# `garuda check --diff` on each against a throwaway PostgreSQL in Docker.
# Nothing leaves the machine except the git clone and Go module downloads.
#
# Expected with a build containing garuda PR #237:
#   head (2206516c)       policy ALLOW  net-new 0
#   synthetic-violation   policy BLOCK  net-new 1  (prechecks/probes.go:134)
#   control               policy ALLOW  net-new 0
# Released v2.0.0 reports ALLOW for all three (see FINDINGS.md F3, F4).
set -euo pipefail
GARUDA=$(realpath "${1:?usage: rerun-one-pr.sh /path/to/garuda [/path/to/migrate]}")
MIGRATE=$(realpath "${2:-$(dirname "$GARUDA")/migrate}")
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
WORK=$(mktemp -d)
HEAD=2206516c3b693357d101b9a4b7a1e39c11cc265c
export GARUDA_TENANT_ID=00000000-0000-0000-0000-000000000001

git clone -q https://github.com/cloudflare/cloudflared "$WORK/cloudflared"
git -C "$WORK/cloudflared" checkout -q "$HEAD"
BASE=$(git -C "$WORK/cloudflared" rev-parse "$HEAD^")
for name in synthetic-violation control; do
  git -C "$WORK/cloudflared" worktree add -q --detach "$WORK/$name" "$HEAD"
  git -C "$WORK/$name" -c user.name=demo -c user.email=demo@invalid am -q "$HERE/fixtures/$name.patch"
done

pw=$(openssl rand -hex 12)
cid=$(docker run --rm -d -p 127.0.0.1::5432 -e POSTGRES_USER=demo -e POSTGRES_PASSWORD="$pw" postgres:16-alpine)
trap 'docker stop "$cid" >/dev/null' EXIT
port=$(docker port "$cid" 5432/tcp | sed 's/.*://')
until docker exec "$cid" pg_isready -U demo >/dev/null 2>&1; do sleep 1; done

printf '%-22s %-8s %-8s %-8s %s\n' revision outcome policy net-new violations
for rev in head synthetic-violation control; do
  dir=$WORK/$rev; [ "$rev" = head ] && dir=$WORK/cloudflared
  db=r_${rev//-/_}
  docker exec "$cid" psql -q -U demo -c "CREATE DATABASE $db" postgres
  export DATABASE_URL="postgres://demo:$pw@127.0.0.1:$port/$db?sslmode=disable"
  "$MIGRATE" >/dev/null 2>&1
  sha=$(git -C "$dir" rev-parse HEAD)
  ( cd "$dir"
    GARUDA_CACHE_DIR=$WORK/cache-$rev "$GARUDA" analyze . --save --workspace "$rev" --target linux/amd64 --cgo=false --no-cache >/dev/null 2>&1
    GARUDA_CACHE_DIR=$WORK/cache-$rev "$GARUDA" check . --workspace "$rev" --diff "$BASE...$sha" --coverage-gate strict \
      --target linux/amd64 --cgo=false --policy "$HERE/policies" --json 2>/dev/null > "$WORK/$rev.json" || true )
  python3 - "$rev" "$WORK/$rev.json" <<'EOF'
import json, sys
t = open(sys.argv[2]).read()
d = json.loads(t[t.find("{"):])
print(f"{sys.argv[1]:<22} {d['governance_outcome']:<8} {d['policy_outcome']:<8} {d['net_new_violations']:<8} {d.get('violations') or ''}")
EOF
done
echo "full JSON: $WORK/*.json"
