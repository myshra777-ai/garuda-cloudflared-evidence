#!/usr/bin/env bash
# Local end-to-end test: GitHub-style webhook -> Worker (wrangler dev --local,
# Queues simulated) -> Garuda Teams v0.4.0 (local teams-server) -> Postgres.
# All throwaway: a random secret, a Docker Postgres, and 127.0.0.1 only. Nothing is deployed.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd); EV=$(dirname "$HERE")
for p in 8787 18080; do if ss -ltn | grep -q "127.0.0.1:$p "; then echo "port $p is already in use; stop that process first" >&2; exit 1; fi; done
S=$(mktemp -d)
cleanup() {
  [ -f "$S/worker.pid" ] && kill -- -"$(cat "$S/worker.pid")" 2>/dev/null || true
  [ -f "$S/teams.pid" ] && kill "$(cat "$S/teams.pid")" 2>/dev/null || true
  docker stop "$cid" >/dev/null 2>&1 || true; rm -f "$HERE/.dev.vars"
}
trap cleanup EXIT
secret=$(openssl rand -hex 32); token=$(openssl rand -hex 24); pw=$(openssl rand -hex 12)
cid=$(docker run --pull=never --rm -d -p 127.0.0.1::5432 -e POSTGRES_USER=t -e POSTGRES_PASSWORD="$pw" -e POSTGRES_DB=teams postgres:16-alpine)
port=$(docker port "$cid" 5432/tcp | sed 's/.*://'); until docker exec "$cid" pg_isready -U t >/dev/null 2>&1; do sleep 1; done; sleep 1
openssl genrsa -out "$S/app.pem" 2048 2>/dev/null
start_teams() {
  ADDR=127.0.0.1:18080 PUBLIC_URL=http://127.0.0.1:18080 DATABASE_URL="postgres://t:$pw@127.0.0.1:$port/teams?sslmode=disable" \
  GITHUB_APP_ID=1 GITHUB_APP_PRIVATE_KEY_FILE="$S/app.pem" GITHUB_WEBHOOK_SECRET="$secret" DASHBOARD_TOKEN="$token" \
  STRICT_TENANT_ISOLATION=true SETUP_PR=false "$EV/bin/teams-server" >> "$S/teams.log" 2>&1 & echo $! > "$S/teams.pid"
  until curl -fsS http://127.0.0.1:18080/healthz >/dev/null 2>&1; do sleep 0.5; done
}
printf 'GITHUB_WEBHOOK_SECRET=%s\n' "$secret" > "$HERE/.dev.vars"
start_teams
# Own process group, so cleanup also stops wrangler's workerd children.
setsid bash -c 'echo $$ > "$1/worker.pid"; cd "$2" && exec ./node_modules/.bin/wrangler dev --local --port 8787' _ "$S" "$HERE" > "$S/worker.log" 2>&1 &
until curl -fsS http://127.0.0.1:8787/healthz >/dev/null 2>&1; do sleep 0.5; done

send() { # $1 delivery id, $2 body, $3 signature
  curl -s -o /dev/null -w '%{http_code}' -X POST http://127.0.0.1:8787/webhooks/github \
    -H "X-GitHub-Event: installation" -H "X-GitHub-Delivery: $1" -H "X-Hub-Signature-256: $3" -H 'Content-Type: application/json' -d "$2"; }
sign() { printf '%s' "$1" | openssl dgst -sha256 -hmac "$secret" | sed 's/.* /sha256=/'; }
repos() { curl -fsS http://127.0.0.1:18080/api/v1/repos -H "Authorization: Bearer $token" | python3 -c 'import json,sys;print(sorted((r.get("full_name") or r.get("FullName")) for r in json.load(sys.stdin)["repos"]))'; }
body() { printf '{"action":"created","installation":{"id":%s,"account":{"login":"garuda-sandbox","type":"Organization"}},"repositories":[{"id":%s,"full_name":"garuda-sandbox/%s"}]}' "$1" "$2" "$3"; }

pass=0; fail=0; check() { if [ "$2" = "$3" ]; then echo "  PASS $1 ($2)"; pass=$((pass+1)); else echo "  FAIL $1: got $2, want $3"; fail=$((fail+1)); fi; }

echo "1. Forged signature is rejected at the edge and never queued"
b=$(body 1 101 forged); check "worker status" "$(send d-forged "$b" "sha256=$(printf '0%.0s' {1..64})")" 401

echo "2. Valid signed delivery is queued, forwarded and recorded by Teams"
b=$(body 2 102 edge-demo); check "worker status" "$(send d-valid "$b" "$(sign "$b")")" 202
for i in $(seq 40); do repos | grep -q edge-demo && break; sleep 0.5; done
check "repo connected in Teams" "$(repos)" "['garuda-sandbox/edge-demo']"

echo "3. Teams is down: the Worker still accepts, retries, and delivers when Teams returns"
kill "$(cat "$S/teams.pid")"; sleep 1
b=$(body 3 103 after-outage); check "worker status while Teams down" "$(send d-outage "$b" "$(sign "$b")")" 202
sleep 4; start_teams
for i in $(seq 120); do repos | grep -q after-outage && break; sleep 0.5; done
check "repo connected after recovery" "$(repos)" "['garuda-sandbox/after-outage', 'garuda-sandbox/edge-demo']"
check "forged delivery never reached Teams" "$(grep -c forged "$S/teams.log" || true)" 0

echo; echo "Worker queue log:"; grep -E '"(forwarded|retry|dropped)"' "$S/worker.log" | sed 's/^/  /'
echo "RESULT: $pass passed, $fail failed"; [ "$fail" = 0 ]
