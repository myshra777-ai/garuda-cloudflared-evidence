# Baseline pins (frozen 2026-12-16T03:30:35Z)

| Component | Status | Revision | Artifact |
|---|---|---|---|
| Garuda Engine v2.0.0 | **released** (GitHub latest) | 048e1e6a9903291695ce04341603d38ad2a8793b | garuda-v2.0.0-linux-amd64.tar.gz, sha256 d41d1fc46824e2332ba0b0bf8a6a83ee07584cddd3dc7b6805acf6e49c5c42de (verified against the release SHA256SUMS.txt) |
| Garuda Engine v2.1.0 | merged to main, **not tagged or released** | 9eeaf0a609de42122ad91b695c99bce412c87b18 | built locally from source, CGO_ENABLED=0 |
| Garuda Teams v0.4.0 | merged (garuda-teams#19), **not tagged** | 9cbeb4915b07772ee1ab010b1f1f38114b42cd36 | built locally |
| Garuda Harness v0.5.0 | merged (garuda-harness#13), **not tagged** (last tag v0.3.0) | 3c455ffee0d31a95143692c2137bf374ea6684df | local editable install |
| (executable) | v2.0.0 garuda binary | | sha256 da0170b36ff863854131f9ab6f6b76a6b0a012b3f6d111d014b4323e059d1939 (reported by garuda --version) |

## Added during the evaluation (2026-12-16)

These are not part of the frozen baseline. They are the builds the released-vs-patched comparison used. All Garuda builds used Go 1.26.10 with `-trimpath` and `CGO_ENABLED=0`, matching the release toolchain.

| Binary | Source | sha256 |
|---|---|---|
| garuda-main-ec609bb | garuda main ec609bb: v2.1.0 plus #236, **unpatched** control | 86a99ca97fd428b446bb6816ba8383b64b83463fcf5c27e2b86a52c5c98178ea |
| garuda-patched3 | garuda `fix/policy-qualified-names` 0d8f9f4 (PR #237, **not merged**) | 499073b3db40904457c1a596fb5397e4c7f4abdcb15b533919047afbd6be2736 |
| migrate-main | garuda main ec609bb `cmd/migrate` | 6a04fc9096d5fa8e775f88eabe5cf13cd0726f51a41f36835b181df046013f0d |
| golangci-lint v2.16.0 | upstream, built with go1.27.4 | a0754f357c7d38ce19baeec2ce1007c69f4d809df3b3b19aaf18fd7ccfc1948a |
| teams-server | garuda-teams 9cbeb49 | 72705931057fd556ebd4caf39f78d7fb340120c7773bcbf28cd040d55cafd1ee |
| teams-brief-render | garuda-teams 9cbeb49 `internal/brief`, plus the untracked `teams/render/main.go` | ab05721eb4306da49e6528c7b2ce8f3b386d9139ee28b7d7a25fb46e546ed0fb |
| Harness, patched | garuda-harness `fix/keep-check-violations` dd32ab8 (PR #14, **not merged**) | source tree |

cloudflared revisions: base 8679787525edc8575b2948a7c4a50b6292c6d426, head 2206516c3b693357d101b9a4b7a1e39c11cc265c, synthetic-violation b161c587ca40ae4387397e31b24c26a595e35252 (local), control a0033afd62156f6d75a965d17f84b55a06e9f518 (local).

Policies were unchanged across every run. They were last modified at 09:16:05, before the first replay at 09:17:55.
- `policies/cf-crypto-single-source.yaml`: sha256 85e37f0e9b9d0366a421eab074dfa3982dcfca90c7e6689d42cf5dc577f34b4c
- `policies/cf-structured-logging.yaml`: sha256 bfab10825a3f916ce4022571dae7ecf1b2339dceb1060e2e0b1628b3b82c9840
- `fixtures/synthetic-violation.patch`: sha256 59f0093d59a548f70997bd50d5b5bb7650ac96690ce146ca7b6b30a1559a8141
- `fixtures/control.patch`: sha256 607470d5972548d2587984bafeffd0096e0834c7f58195030cc4f1660952387c

## After merge (2026-12-16)
- garuda#237 merged as e25dd2b27eb5fb6f532918a6d667e968ec6e1b26. A rebuild with the release toolchain (Go 1.26.10, -trimpath, CGO_ENABLED=0) gives sha256 499073b3db40904457c1a596fb5397e4c7f4abdcb15b533919047afbd6be2736, identical to the patched build. `rerun-one-pr.sh` output: `runs/rerun-one-pr-main-e25dd2b.txt` (head ALLOW 0, synthetic BLOCK 1, control ALLOW 0).
- garuda-harness#14 merged as 6478c3e4f7973ab7af836d37306e9b4d79730552.
