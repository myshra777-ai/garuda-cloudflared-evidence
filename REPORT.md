# Garuda: technology partner request, evaluation report

**Prepared for:** Cloudflare Technology Partnerships
**Date:** 16 December 2026
**Integration type:** integrating our product with Cloudflare, Developer Platform (Workers)

## 1. What Garuda does

Garuda checks that code changes follow the architecture rules a team has already written down, such as `AGENTS.md`, ADRs and design docs. It does this on every pull request, with file-and-line evidence. Linters and security scanners don't cover this, and Garuda doesn't replace them.

| Product | Role | Status |
|---|---|---|
| Garuda Engine (open source) | Builds a code graph from Go type information, evaluates policies, and reports new vs pre-existing violations with file, line, impact and a verdict | v2.1.0: signed tag at `e8dc4e5`, with checksums and SLSA build provenance. The GitHub release is pending publication |
| Garuda Teams | PR Change Brief, code-owner routing, and approvals bound to the commit and the Garuda receipt. An approval goes stale when new commits arrive | v0.4.0 merged, not yet tagged |
| Garuda Harness | Runs coding agents in isolated worktrees and validates each candidate with Garuda. Hands work between agents, for example Claude to Codex, through a manifest instead of a transcript. Stops for human review | v0.5.0 merged; not tagged until two defects found in this evaluation are fixed |
| Garuda KB | Decisions, claims and prior attempts with citations, so the next engineer or agent starts with the context | In development, not shipped |

## 2. Evidence on a public Cloudflare repository

We replayed one public cloudflared pull request offline. It was TUN-10701, "Use curves for prechecks", commit `2206516c`. We used public source and local fixtures only. Nothing was pushed, filed or sent to Cloudflare.

- **Rule:** cloudflared's `AGENTS.md` (lines 83–88 and 208–214) says `crypto/` is the single source of truth for TLS curve selection, and that other packages call `cfdcrypto.TLSConfigWithCurvePreferences`.
- **Violating change (synthetic, local, never pushed):** hard-codes `[]tls.CurveID{tls.X25519MLKEM768, tls.CurveP256}` in `prechecks/probes.go`.

**What each check was actually run on:**

| Check | Real commit 2206516c | Synthetic violation |
|---|---|---|
| golangci-lint v2.16.0, cloudflared's `.golangci.yaml` (31 linters) | 5 pre-existing issues | the same 5; **nothing new** (run locally) |
| `go vet` / `go build` | pass | pass (run locally) |
| CodeQL (GitHub default setup) | analysis job succeeded (upstream run 29733534020); its alerts aren't public, so we don't report them | **not run** |
| Semgrep OSS 1.160.0 `scan --config=auto` (the command and version in cloudflared's `semgrep.yml`) | 45 findings (run locally) | the same 45; **nothing new**, although `prechecks/probes.go` was scanned (run locally) |

The upstream Semgrep job (run 29733534886) succeeded only in the sense of exiting 0: the workflow passes no `--error` flag, so findings don't fail it. We have no CodeQL result for the synthetic change and make no claim about what CodeQL would report. Neither tool's configuration encodes the AGENTS.md rule.

| Change | Garuda result |
|---|---|
| Real commit 2206516c | ALLOW: 0 new violations, at least 24 pre-existing logging violations reported as baseline (the count is capped by a query limit) |
| Synthetic violation | **BLOCK: 1 new violation at `prechecks/probes.go:134`**, citing the AGENTS.md rule |
| Comment-only control | ALLOW: 0 new violations |

So a change can pass every existing check and still break a written rule, and Garuda catches it. A clean change isn't blocked by old debt.

**Reproducible:** `rerun-one-pr.sh` clones public cloudflared, applies the two local patches, and runs Garuda against a throwaway database. One engineer can rerun it in a few minutes.

**Honest result:** our released v2.0.0 missed this violation. We kept that result on record, traced the miss to three defects in Garuda, and fixed each one with a regression test. The rule was never reworded. Merged main (`e25dd2b`) now produces the result above. The evaluation also produced:
- a fix for a crash on newer Go toolchains;
- a Harness fix that passes Garuda's reason for blocking a change to the next agent.

**What happened with real coding agents.** We also ran Claude Code and the Codex CLI live through Harness, on a natural task: retry the probe with classical curves if the post-quantum handshake fails. Neither agent was told about the rule.
- **Claude** wrote `var classicalCurvePreferences = []tls.CurveID{...}` in `prechecks/`. That breaks the same AGENTS.md rule.
- **Garuda v2.1.0 did not catch it:** ALLOW, 0 new. The fix above covers lists built inside functions; Claude's is a package-level variable.
- **A quick fix would have been wrong.** It found the reference but reported it as pre-existing debt, so we did not ship it. The defect is open, with a reproduction (garuda#239).
- **The handoff itself:** Codex resumed Claude's work from the run manifest, but edited a file outside the task's permitted scope. Harness stopped the run before validation. That is correct fail-closed behaviour, but it means this live run produced no Garuda verdict.

The live run also exposed two Harness defects:
- token over-counting, which blocked the first attempt;
- an unrecorded scope denial.

Both are fixed and in review.

We also found two documentation-drift candidates in cloudflared. Both are pinned to `2206516c`, were found during the evaluation rather than detected automatically by Garuda, and have not been filed:
1. `AGENTS.md:48` says "Run linter (38+ enabled linters)". But `golangci-lint linters` (v2.16.0) reports **31** enabled linters, plus 2 formatters, for `.golangci.yaml`.
2. `crypto/curves.go:12,21,23` and `crypto/doc.go:25,32` refer to `GetCurvePreferences`. The code defines the unexported `getCurvePreferences` (`curves.go:47`) and the exported `TLSConfigWithCurvePreferences` (`curves.go:67`).

## 3. Proposed integration with Cloudflare's Developer Platform

Today Garuda Teams runs as a Go service on a conventional host. Item 1 has a working **local prototype**; the rest is **planned, not built**.

1. **Edge ingest on Workers (prototype, local only, not deployed).** A Worker receives GitHub App webhooks and checks the `X-Hub-Signature-256` HMAC with WebCrypto, rejecting forgeries before anything is queued. It puts each verified delivery on a Cloudflare Queue and answers 202 at once. A queue consumer forwards the delivery to Garuda Teams, which verifies the signature again, and retries with backoff while Teams is unavailable. An end-to-end test under `wrangler dev --local` (6/6 passed) runs against the real Teams v0.4.0 server and Postgres:
   - a forged signature is rejected at the edge and never reaches Teams;
   - a signed installation event is queued, forwarded and connects the repository in Teams;
   - with Teams stopped, the Worker still accepts the delivery, retries twice, and delivers on the third attempt once Teams is back.

   **Next:** GitHub OIDC verification for CI brief uploads.
2. **State on Cloudflare.** D1, or Hyperdrive to Postgres, for briefs, approvals and Harness run records. R2 for receipts and evidence artifacts.
3. **Cloudflare Access** in front of the Teams dashboard and approval API, so approvers are identified by the customer's identity provider. That makes approvals verified by default.
4. **Workers-aware checks** (later). Garuda rules for Workers projects, such as bindings and `wrangler` configuration, so teams building on Workers can enforce their own architecture rules.

## 4. What we're asking for

1. A technical review: one Cloudflare engineer reruns Garuda on one cloudflared PR, using the script and evidence bundle.
2. Guidance on the architecture in section 3, especially the choice between Workers, Queues, D1 and Hyperdrive for an approval system that needs strong consistency.
3. If the rerun holds up, access to partner resources for building and listing the integration.

## 5. What we aren't claiming

- Garuda doesn't find more bugs than CodeQL or Semgrep. It enforces written architecture rules, which those tools don't express.
- The Cloudflare integration is a local prototype of one component, the webhook edge. It isn't deployed, and the rest isn't built.
- KB isn't shipped.
- That Garuda catches every phrasing of a rule. It caught the synthetic in-function violation, and missed a real agent's package-level one (garuda#239).
- That the live Claude-to-Codex run succeeded end to end. It handed off, then stopped on a scope violation. A separate scripted run shows the block-repair-allow loop, labelled as scripted.
- That handoff manifests carry agent reasoning. Live agents recorded no decisions, so Codex resumed from the task, the changed files and the repository.
- We have no mutual customers requesting this integration at this time.

*Evidence: https://github.com/myshra777-ai/garuda-cloudflared-evidence. It has pinned revisions, binary checksums, released vs patched results side by side, the negative results, and `rerun-one-pr.sh`.*
