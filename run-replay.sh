#!/usr/bin/env bash
# Replay: cloudflare/cloudflared TUN-10701 (2206516c) against its parent, plus a
# synthetic violation and a comment-only control built on top of it.
#   GARUDA_BIN   Garuda binary under test (default: released v2.0.0 archive binary)
#   LABEL        output label (default: v200)
# Each revision gets a fresh, disposable PostgreSQL database and workspace, an
# isolated Garuda cache and --no-cache. Native checks use cloudflared's own config.
set -uo pipefail
EV=$(cd -- "$(dirname -- "$0")" && pwd)
BIN=${GARUDA_BIN:-$EV/bin/garuda-v2.0.0-linux-amd64/bin/garuda}
LABEL=${LABEL:-v200}
OUT=$EV/runs/replay-$LABEL
BASE=$(git -C "$EV/repos/cloudflared" rev-parse 2206516c^)
export TMPDIR=$HOME/.cache/gotmp GOPROXY=https://proxy.golang.org,direct GARUDA_TENANT_ID=00000000-0000-0000-0000-000000000001
unset DATABASE_URL GARUDA_TEST_DATABASE_URL
mkdir -p "$OUT"

pw=$(python3 -c 'import secrets;print(secrets.token_hex(12))')
cid=$(docker run --pull=never --rm -d --publish 127.0.0.1::5432 -e POSTGRES_USER=demo -e POSTGRES_DB=postgres -e POSTGRES_PASSWORD="$pw" postgres:16-alpine)
trap 'docker stop "$cid" >/dev/null 2>&1' EXIT
port=$(docker port "$cid" 5432/tcp | sed 's/.*://')
for i in $(seq 30); do PGPASSWORD=$pw psql -X -At -h 127.0.0.1 -p "$port" -U demo postgres -c 'select 1' >/dev/null 2>&1 && break; sleep 1; done

{
echo "binary: $("$BIN" --version | tr '\n' ' ')"
echo "base: $BASE"
} > "$OUT/meta.txt"

for rev in head synthetic-violation control; do
  dir=$EV/repos/cf-$rev
  sha=$(git -C "$dir" rev-parse HEAD)
  db="replay_${rev//-/_}"
  PGPASSWORD=$pw psql -X -q -h 127.0.0.1 -p "$port" -U demo postgres -c "CREATE DATABASE $db"
  export DATABASE_URL="postgres://demo:$pw@127.0.0.1:$port/$db?sslmode=disable"
  "${MIGRATE:-$EV/bin/migrate-v200}" > "$OUT/$rev-migrate.log" 2>&1
  cache=$(mktemp -d -p "$TMPDIR" gcache.XXXX)
  ( cd "$dir" &&
    GARUDA_CACHE_DIR=$cache "$BIN" analyze . --save --workspace "cf-$rev" --target linux/amd64 --cgo=false --no-cache > "$OUT/$rev-analyze.log" 2>&1
    GARUDA_CACHE_DIR=$cache "$BIN" check . --workspace "cf-$rev" --diff "$BASE...$sha" --coverage-gate strict \
      --target linux/amd64 --cgo=false --policy "$EV/policies" --json > "$OUT/$rev-check.json" 2> "$OUT/$rev-check.err"
    echo "check rc=$?" >> "$OUT/$rev-check.err"
    "$EV/bin/golangci-lint" run ./... > "$OUT/$rev-golangci.txt" 2>&1; echo "golangci-lint rc=$?" >> "$OUT/$rev-golangci.txt"
    go vet ./... > "$OUT/$rev-govet.txt" 2>&1; echo "go vet rc=$?" >> "$OUT/$rev-govet.txt"
    go build ./... > "$OUT/$rev-build.txt" 2>&1; echo "go build rc=$?" >> "$OUT/$rev-build.txt" )
  echo "$rev $sha done"
done
python3 "$EV/summarize.py" "$OUT" | tee "$OUT/SUMMARY.md"
