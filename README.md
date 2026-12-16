# Garuda × cloudflared: evidence bundle

This is an offline evaluation, frozen 2026-12-16. It is written for one question: **can a Cloudflare engineer rerun Garuda on one PR and see it catch a documented architecture violation that existing checks pass, while leaving a clean change alone despite old debt?**

The evaluation stayed inside these limits:
- Public source and local fixtures only.
- No live service was probed.
- Nothing was pushed to, filed with or sent to Cloudflare.
- Synthetic changes, synthetic owners and scripted agents are labelled wherever they appear.

## Rerun it

```bash
./rerun-one-pr.sh /path/to/garuda /path/to/migrate   # needs git, docker, go, python3
```

This uses `fixtures/*.patch` on top of cloudflared 2206516c, with `policies/` and a throwaway Postgres. The verified output is in `runs/rerun-one-pr-patched.txt`. For the full frozen replay, with native checks, run `run-replay.sh` with `GARUDA_BIN`, `MIGRATE` and `LABEL` set.

## Released vs patched results

The PR is cloudflared TUN-10701 `2206516c`, against base `8679787`. The flags are `--coverage-gate strict --target linux/amd64 --cgo=false`. Policies come from `policies/`; both are Cloudflare's documented rules.

| Revision | golangci-lint (Cloudflare config) · vet · build | v2.0.0 released | main ec609bb | **patched (PR #237)** |
|---|---|---|---|---|
| head 2206516c (real, clean) | 5 pre-existing issues · pass · pass | ALLOW · 0 new · 0 baseline | same | **ALLOW · 0 new · 24 baseline** |
| synthetic violation (local) | the same 5 · pass · pass | ALLOW · 0 new | same | **BLOCK · 1 new** `prechecks/probes.go:134` |
| control, comment only (local) | the same 5 · pass · pass | ALLOW · 0 new | same | **ALLOW · 0 new · 24 baseline** |

"Policy" outcomes are shown. The overall verdict for ALLOW rows is REVIEW, because coverage is PARTIAL (4/6). One changed file is macOS-only and outside `linux/amd64`, and one is a test file. Sources: `runs/replay-v200`, `runs/replay-main-ec609bb`, `runs/replay-patched`.

The released and unpatched builds miss the violation because of three Garuda defects: F3, F4 and F5 in `FINDINGS.md`. Each is fixed with a regression test in garuda PR #237, which is open and not merged. The goalposts did not move: the policy files are byte-identical across all three runs.

## One flow across the products

| Step | Product | Evidence | Shipped? |
|---|---|---|---|
| Rule finding with file, line, impact and verdict | Engine | `runs/replay-patched/synthetic-violation-check.json` | Engine v2.0.0 shipped; the fix is in PR #237 |
| PR Change Brief with owner routing | Teams v0.4.0 `internal/brief` | `teams/out/synthetic-violation-brief.md`, `control-brief.md` | Renderer shipped; run offline through `teams/render/main.go` and **synthetic** `CODEOWNERS.sandbox` |
| Approval goes STALE when the head changes | Teams v0.4.0 `/api/v1/approvals` | `teams/out/approval-staleness.txt` | Shipped; ran on a local server with a **synthetic** install |
| Claude → Codex handoff, Garuda block, repair, stop | Harness v0.5.0 | `harness/run/` (released: ends BLOCKED), `harness/run-patched/` (PR #14: BLOCK → repair → ALLOW → PR_OPEN, not pushed) | Orchestrator shipped; **agents are scripted stand-ins** |
| **Live** Claude Code → Codex CLI handoff | Harness (PR #16 build) | `harness/run-live/`: Claude finished and handed off; Codex wrote outside scope and the run failed closed before validation. Claude's candidate broke the rule, and **Garuda v2.1.0 missed it** (FINDINGS F10, garuda#239) | Live agents, real result |
| Decision, claims and prior attempt for the next agent | KB | `kb/kb-preview.json` | **Preview only.** Hand-assembled to the K0 contract; no KB service exists |

## Files

- `REPORT.md`: the evaluation report submitted with the partner request.
- `FINDINGS.md`: every finding, with the pinned link and line, expected vs observed, rule class, comparator output, and confidence or limitation.
- `baseline/PINS.md`: the revisions and sha256 of every binary used.
- `runs/semgrep/summary.json`: Semgrep 1.160.0 `--config=auto` on all three revisions.
- `workers-ingest/`: prototype GitHub webhook ingest on Cloudflare Workers and Queues (local only, not deployed), with an end-to-end test against Garuda Teams.
- `runs/ORIGINAL-v200-panic.log`: the preserved v2.0.0 crash on cloudflared HEAD (fixed in PR #236).
