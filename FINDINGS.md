# Findings

All runs are offline. They use public source and local fixtures only. Nothing was pushed to Cloudflare, and no live service was contacted.

Every cloudflared link below is pinned to commit `2206516c3b693357d101b9a4b7a1e39c11cc265c`, which is TUN-10701, "Use curves for prechecks". The base is its parent, `8679787525edc8575b2948a7c4a50b6292c6d426` (Release 2026.7.2).

Each rule is labelled:
- **Documented**: quoted from Cloudflare's own `AGENTS.md`.
- **Demo**: written by Garuda for this run.

Binaries are identified by sha256; see `baseline/PINS.md`.

---

## F1. A documented architecture violation that passes every existing check

| | |
|---|---|
| Rule | **Documented.** [AGENTS.md:83-88](https://github.com/cloudflare/cloudflared/blob/2206516c3b693357d101b9a4b7a1e39c11cc265c/AGENTS.md#L83-L88) and [208-214](https://github.com/cloudflare/cloudflared/blob/2206516c3b693357d101b9a4b7a1e39c11cc265c/AGENTS.md#L208-L214): `crypto/` is the single source of truth for curve and cipher selection, and other packages use `cfdcrypto.TLSConfigWithCurvePreferences`. Encoded as `policies/cf-crypto-single-source.yaml`. The policy file is Garuda's; the rule text is Cloudflare's. |
| Change | **SYNTHETIC.** Local branch `garuda-demo/synthetic-violation` (`b161c587`), on top of 2206516c and never pushed. In `probeTLSConfig`, it replaces the `cfdcrypto` call with `cfg.CurvePreferences = []tls.CurveID{tls.X25519MLKEM768, tls.CurveP256}` at `prechecks/probes.go:134`. |
| Expected | Rejected, because curve selection is duplicated outside `crypto/`. |
| Comparators | golangci-lint v2.16.0 with cloudflared's `.golangci.yaml` (31 linters): the same 5 issues on head, synthetic and control, with nothing new. `go vet`: pass. `go build`: pass. |
| Released Garuda v2.0.0 | **ALLOW**, 0 net-new. A miss. See F3 and F4 for the cause. `runs/replay-v200/SUMMARY.md` |
| Garuda main ec609bb (unpatched) | **ALLOW**, 0 net-new. Same miss. `runs/replay-main-ec609bb/SUMMARY.md` |
| Garuda patched (PR #237) | **BLOCK**, 1 net-new: `[cf-crypto-single-source-of-truth:BLOCK] claim REFERENCES: probeTLSConfig -> CurveID`, evidence `prechecks/probes.go:134` (AST_EXACT, confidence 0.9). `runs/replay-patched/SUMMARY.md` |
| Confidence and limitations | High for this pattern. The rule is matched by name: a `REFERENCES` edge from any non-`crypto/` cloudflared package to `crypto/tls.{CurveID, CipherSuite, X25519*, CurveP*, TLS_*}`. Field writes such as `cfg.CurvePreferences = existingSlice`, where no type or constant from that set is named, are **not** detected. Package-level constants used directly are also not emitted as edges. |

## F2. A clean change Garuda leaves alone despite old debt

| | |
|---|---|
| Rule | **Documented.** [AGENTS.md:245](https://github.com/cloudflare/cloudflared/blob/2206516c3b693357d101b9a4b7a1e39c11cc265c/AGENTS.md#L245), "Use zerolog for all logging", and [AGENTS.md:267](https://github.com/cloudflare/cloudflared/blob/2206516c3b693357d101b9a4b7a1e39c11cc265c/AGENTS.md#L267), never "Use fmt.Print* instead of structured logging". Encoded as `policies/cf-structured-logging.yaml`. |
| Changes | The real commit 2206516c, plus a **SYNTHETIC** comment-only control (`a0033afd`). |
| Expected | Pre-existing `fmt.Print*` calls are recognised as debt and do not block an unrelated clean change. |
| Patched Garuda | Policy **ALLOW**, 0 net-new, **24 baseline findings suppressed** on head, synthetic and control. |
| Overall verdict | **REVIEW**, not ALLOW. The strict coverage gate is PARTIAL (4 of 6 changed files): `cmd/cloudflared/macos_service.go` is outside `linux/amd64`, and `prechecks/checker_test.go` is test evidence, not graph evidence. That is the gate doing its job, not a rule finding. |
| Limitation | The baseline count is capped by the `claim_exists` evidence limit (default 25), so 24 is a floor, not a census. Some `fmt.Print*` calls are CLI user output, which AGENTS.md may not intend to forbid. The rule is applied as written. |

## F3. Garuda defect: `claim_exists` never matched package-qualified patterns (fixed in PR #237)

- **Expected:** `to_name_pattern: '^fmt\.(Print|Printf|Println)$'` matches calls to `fmt.Println`. Garuda's own `PLAYBOOK.md`, `docs/API.md` and shipped `policies/financial-no-direct-sql.yaml` use qualified patterns like this.
- **Observed:** entities store the short name (`Println`) and the package (`fmt`) separately, and the predicate compared the short name only. Every qualified pattern silently matched nothing. The result was ALLOW, with no warning.
- **Fix:** match the short name **or** `package.name`. This is a superset, so existing short-name policies are unchanged.
- **Regression test:** `internal/policy/claim_exists_qualified_test.go`. It fails on main for the 2 qualified cases and passes on the branch.
- **Also affected, not yet fixed:** `transitive_claim_exists`.

## F4. Garuda defect: slice and array literals emitted no REFERENCES edge (fixed in PR #237)

- **Expected:** `[]tls.CurveID{...}` references `crypto/tls.CurveID`, just as `tls.Config{}` references `crypto/tls.Config`.
- **Observed:** only named struct literals produced an edge.
- **Fix:** unwrap the slice or array element type.
- **Regression test:** `internal/analyzer/composite_slice_ref_test.go`.

## F5. Garuda defect: `check` dropped an explicit `--cgo=false` on re-index (fixed in PR #237)

- **Expected:** `check --cgo=false` evaluates a graph built with CGO off.
- **Observed:** the diff re-index passed the CGO value but not that it was set, so the graph was rebuilt with CGO on. The verdict then reported a CRITICAL "CGO mismatch" drift with a `CGO_ENABLED=1` reproduce line. The analyze receipt said `cgo=off`, with graph fingerprint `80c0930d…`. The check's "recorded" context said `cgo=true`, with fingerprint `22e42ad5…`.
- **Fix:** add `setAnalyzeBuildFlags`, used by `check` and `talon`.
- **Test:** `cmd/garuda/analyze_cgo_handoff_test.go`.
- **After the fix:** `drift_detected: false`.

## F6. Garuda defect: v2.0.0 panics on cloudflared HEAD (fixed in PR #236, merged)

- **Observed:** `panic: cannot decode "context", export data version 5 is greater than maximum supported version 2`. The release binary, built `-trimpath` with Go 1.26.10, loads stdlib export data from the `go` on PATH. cloudflared HEAD (`a7753e7d`) requires go 1.27.4. The original log is preserved at `runs/ORIGINAL-v200-panic.log`.
- **Fix:** fail closed with an actionable error, and mark the analysis incomplete.
- **Follow-up:** add a source-import fallback, or per-Go-version builds, plus a release acceptance job that runs with a newer Go.
- **Note:** the replay commits require go 1.26, so they do not hit this.

## F7. Garuda Harness defect: repair context lost the reason for a block (fixed in harness PR #14)

- **Released Harness v0.5.0 (3c455ff):** after Garuda blocked the change, the resumed agent's retry context said only `garuda_check=BLOCK`. `parse_garuda_check_json` dropped `violations` and `self_repair_instructions`. The scripted Codex stand-in therefore never saw the rule, retried twice unchanged, and the run ended **BLOCKED**. See `harness/run/`.
- **Patched (dd32ab8):** the same script and the same Garuda build. The run went claude-cli **PAUSED**, then codex-cli resumed from RunManifest v1 (no transcript field). Garuda returned **BLOCK** on candidate `3c9bf682`, with the rule now present in the repair context. The stand-in delegated curve selection back to `cfdcrypto`. Garuda then returned **ALLOW** on `543651c6`: 0 net-new, coverage COMPLETE 1/1, 24 baseline. The run stopped at `PR_OPEN`, meaning "validated for a PR": nothing was pushed, the sandbox has no remote, and merge needs a human approval in Teams. See `harness/run-patched/summary.json` and `inspect.txt`.
- **Regression test:** `tests/test_check_repair_context.py`. The full suite passes, 126 tests.

## F8. Garuda Teams findings (v0.4.0, 9cbeb49; not fixed here)

- **Shipped smoke script fails against v0.4.0.** `scripts/e2e_teams_smoke.sh` expects `/api/v1/repos` to answer without auth (it now returns 401). It also expects an approval on an unconnected repo `smoke/test` (it now returns 403 `repo_not_connected`). See `teams/out/teams-smoke-v040.txt`.
- **REVIEW is misattributed to rules.** For the clean control, both policies returned ALLOW, yet the brief says "One or more rules ask for a human review before merging." The REVIEW came from the strict coverage gate. `internal/brief/render.go:127` explains every REVIEW the same way, and the workflow payload in `garuda-teams.yml` does not forward `policy_outcome`. See `teams/out/control-brief.md`.
- **Routing gap:** Teams routes by changed-file owners. The rule owner, `@garuda-sandbox/crypto-owners`, is not asked to review a change that breaks the crypto rule. That is a product decision to make, not a bug.
- **Shipped behaviour, working as intended:** an approval bound to head `a0033afd` flips to **STALE** once the PR head becomes `b161c587`. See `teams/out/approval-staleness.txt`. In this local run, approvals are `UNVERIFIED`: they used the shared admin token, without a signed receipt attestation or approver signature.

## F9. cloudflared documentation drift

The drift class is documentation vs code. Both citations are pinned. Garuda did not detect these automatically; they were found during the evaluation and are reported as candidates, not filed upstream.

1. [AGENTS.md:48](https://github.com/cloudflare/cloudflared/blob/2206516c3b693357d101b9a4b7a1e39c11cc265c/AGENTS.md#L48) says "Run linter (38+ enabled linters)". But [.golangci.yaml](https://github.com/cloudflare/cloudflared/blob/2206516c3b693357d101b9a4b7a1e39c11cc265c/.golangci.yaml) enables **31** linters plus 2 formatters, as reported by `golangci-lint linters` v2.16.0. Confidence: high. The only possible explanation is a historical count.
2. [crypto/curves.go:12](https://github.com/cloudflare/cloudflared/blob/2206516c3b693357d101b9a4b7a1e39c11cc265c/crypto/curves.go#L12), lines 21 and 23, and [crypto/doc.go:25](https://github.com/cloudflare/cloudflared/blob/2206516c3b693357d101b9a4b7a1e39c11cc265c/crypto/doc.go#L25) and line 32 refer to `GetCurvePreferences`. The code defines unexported `getCurvePreferences` ([curves.go:47](https://github.com/cloudflare/cloudflared/blob/2206516c3b693357d101b9a4b7a1e39c11cc265c/crypto/curves.go#L47)) and exported `TLSConfigWithCurvePreferences` ([curves.go:67](https://github.com/cloudflare/cloudflared/blob/2206516c3b693357d101b9a4b7a1e39c11cc265c/crypto/curves.go#L67)). Confidence: high.

## External comparators (upstream head only)

- **CodeQL** (GitHub default setup, "Analyze (go)"): success on 2206516c. [run 29733534020](https://github.com/cloudflare/cloudflared/actions/runs/29733534020)
- **Semgrep OSS** (`--config=auto`): success on 2206516c. [run 29733534886](https://github.com/cloudflare/cloudflared/actions/runs/29733534886)
- **Public "Check" workflow:** the ubuntu job, Go 1.22.x, ended in `failure`. Its logs have expired (HTTP 410), so the cause is **not verifiable**. [run 29733534902](https://github.com/cloudflare/cloudflared/actions/runs/29733534902)
- **Semgrep 1.160.0 `scan --config=auto`, run locally on all three revisions** (the same version and command as cloudflared's `semgrep.yml`): 45 findings on each, identical sets, with **nothing new on the synthetic violation**, although `prechecks/probes.go` was scanned. There were 3 partial-parse errors, in `Dockerfile`, `management/events.go` and `release/index.html`. The upstream job's "success" means exit 0: the workflow passes no `--error`, so findings don't fail it. Outputs: `runs/semgrep/`.
- **CodeQL:** not run against the synthetic change. Its result on that change is **not reported in this run**.
- **Scope of the comparison:** none of these tools encodes the AGENTS.md crypto rule. This compares overlapping capability only. The claim is not "Garuda finds more bugs". It is that Garuda enforces a written architecture rule that the existing checks do not express.

## F10. A live coding agent broke the documented rule, and Garuda v2.1.0 missed it (open: garuda#239)

**Most important negative result.**

- **Set-up:** Claude Code (`claude --print`, model alias `sonnet`) got a natural task through Harness on a local cloudflared sandbox: "retry the TLS probe once with classical curves only, if the post-quantum handshake fails". It was **not** told about AGENTS.md or the policy.
- **What it wrote (candidate `160e7919`, never pushed):** `var classicalCurvePreferences = []tls.CurveID{tls.X25519, tls.CurveP256, tls.CurveP384}` in `prechecks/probes.go`. That is curve selection outside `crypto/`, the exact pattern AGENTS.md forbids. It ran 155 turns at a Claude Code-reported cost of $4.30. Patch: `fixtures/live-claude-candidate.patch`.
- **Garuda v2.1.0 (e8dc4e5):** **ALLOW, 0 net-new.** The composite-literal pass from #237 covers literals inside function bodies; this one is a package-level `var`. Output: `harness/run-live/claude-candidate-check.json`.
- **Attempted fix, rejected:** walking package-level declarations found the edge, but classified it as **baseline** (24 → 25), because the package entity isn't a touched symbol. Reporting new code as old debt is worse than missing it, so that change was discarded.
- **What a real fix needs:** entities for Go package vars, or net-new decided by changed hunks. Tracked in garuda#239.
- **What this means:** the synthetic case (F1) shows the rule *can* be enforced. This live case shows how real agents phrase the same violation, and that Garuda v2.1.0 doesn't yet catch that phrasing.

## F11. Live Claude → Codex handoff through Harness: what actually happened

| Run | Harness | Outcome |
|---|---|---|
| 1 | v0.5.0 (main 10c8fc3) | Claude finished, editing 3 files, then the run was **BLOCKED** for "Token budget exceeded (16,503,676 > 2,000,000)". Claude's edits were lost with the worktree. |
| 2 | PR #16, token fix | Claude finished; counted at **345,065** tokens; **PAUSED** for handoff. Codex CLI (`gpt-6.2-sol`) resumed from the RunManifest and implemented the same feature. Along the way it edited `edgediscovery/dial.go`, outside the task scope. The broker **denied** it and the run failed closed, so Garuda never validated a candidate. |

**Token accounting, measured on run 2's raw stream** (240 frames, 84 messages):
- old accounting: 32,301,043;
- deduplicated, with cache reads: 11.6M;
- PR #16: 345,065.

**Harness defects found and fixed (PR #16, not merged; v0.5.0 is not tagged until it is):**
- token double counting;
- a write-scope denial left the manifest `RUNNING`, with no journal record.

**Observed, not fixed:**
- live agents emit no `decision` or `pending_work` frames, so the handoff manifest carried no decisions. Codex resumed from the task, the changed files and the repository, not from Claude's reasoning;
- the scripted demo (F7) overstates what live handoffs carry today.

Raw streams are in `harness/run-live/raw/`.

## F12. Garuda Engine v2.1.0 release verification

- **Tag:** v2.1.0, signed (ED25519), at e8dc4e5. `release.yml` succeeded.
- **Checksum:** the linux-amd64 archive matches `SHA256SUMS.txt`.
- **Provenance:** `release-provenance.json` gives the source commit, go1.26.10, `-trimpath` and CGO off.
- **Attestation:** a SLSA v1 provenance record exists for 11 artifacts, bound to `refs/tags/v2.1.0` and e8dc4e5. It was fetched through the GitHub API; the Sigstore signature was **not** verified locally, because the local `gh` predates `gh attestation`.
- **Installation:** the released binary reproduces the one-PR replay. Output: `runs/rerun-one-pr-v210-release.txt`.
- **Status:** the release is still a **draft**.
