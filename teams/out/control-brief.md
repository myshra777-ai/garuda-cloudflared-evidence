CHECK RUN  title="Needs review, partly analyzed" conclusion=neutral

## Verdict

**Needs review.** One or more rules ask for a human review before merging.

Coverage: **PARTIAL**. 4 of 6 changed files analyzed (go).

- 2 changed source file(s) have no indexed evidence; re-index expected graph files and review files excluded by the active analyzer

## Who this affects

| Owner | Changed files they own | Affected entities in their code | Most severe |
|---|---|---|---|
| `@garuda-sandbox/connectivity` | 3 | 1 | HIGH |
| `@garuda-sandbox/tunnel-maintainers` | 3 | 20 | HIGH |

## What it can affect

21 entities can be affected: 7 HIGH, 4 MEDIUM, 10 LOW.

| Severity | Entity | File | Owner | Hops |
|---|---|---|---|---|
| HIGH | `prechecks.Run` | `prechecks/checker.go` | `@garuda-sandbox/connectivity` | 1 |
| HIGH | `tunnel.RunQuickTunnel` | `cmd/cloudflared/tunnel/quick_tunnel.go` | `@garuda-sandbox/tunnel-maintainers` | 1 |
| HIGH | `tunnel.StartServer` | `cmd/cloudflared/tunnel/cmd.go` | `@garuda-sandbox/tunnel-maintainers` | 1 |
| HIGH | `diagnostic.collectPrechecks` | `diagnostic/diagnostic.go` | `@garuda-sandbox/tunnel-maintainers` | 1 |
| HIGH | `diagnostic.createJobs` | `diagnostic/diagnostic.go` | `@garuda-sandbox/tunnel-maintainers` | 1 |
| HIGH | `tunnel.runPrechecks` | `cmd/cloudflared/tunnel/cmd.go` | `@garuda-sandbox/tunnel-maintainers` | 1 |
| HIGH | `tunnel.runWithCredentials` | `cmd/cloudflared/tunnel/subcommand_context.go` | `@garuda-sandbox/tunnel-maintainers` | 1 |
| MEDIUM | `diagnostic.RunDiagnostic` | `diagnostic/diagnostic.go` | `@garuda-sandbox/tunnel-maintainers` | 2 |
| MEDIUM | `tunnel.TunnelCommand` | `cmd/cloudflared/tunnel/cmd.go` | `@garuda-sandbox/tunnel-maintainers` | 2 |
| MEDIUM | `tunnel.run` | `cmd/cloudflared/tunnel/subcommand_context.go` | `@garuda-sandbox/tunnel-maintainers` | 2 |

Showing the 10 most severe of 21.

## Your rules

2 policies checked. 0 new violations in this change, 24 already present before it.

---
Garuda engine `v2.1.0-patched.0d8f9f4`, receipt `7dd74364108de645`. Built from metadata your CI sent. No source code left your CI.


---- PR COMMENT ----
<!-- garuda-teams:brief -->
### Garuda change brief

**Needs review.** Part of the change could not be analyzed.

No other team's code is affected any more.

[Full brief]((local run: no check URL))

