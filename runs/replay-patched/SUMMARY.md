# Replay summary: replay-patched

binary: Garuda Runtime Engine v2.1.0 (linux/amd64) Build: commit unknown (modified) · go1.26.10 · linux/amd64 · sha256 499073b3db40904457c1a596fb5397e4c7f4abdcb15b533919047afbd6be2736 
base: 8679787525edc8575b2948a7c4a50b6292c6d426

| Revision | Garuda outcome | Policy | Coverage | Net-new | Baseline | golangci-lint | go vet | go build |
|---|---|---|---|---|---|---|---|---|
| head | REVIEW | ALLOW | PARTIAL 4/6 | 0 | 24 | rc=1 (5 issues) | pass | pass |
| synthetic-violation | BLOCK | BLOCK | PARTIAL 4/6 | 1 | 24 | rc=1 (5 issues) | pass | pass |
| control | REVIEW | ALLOW | PARTIAL 4/6 | 0 | 24 | rc=1 (5 issues) | pass | pass |

## head

golangci-lint issues (first 5):
- carrier/websocket_test.go:81 Error return value is not checked (errcheck)
- carrier/websocket_test.go:90 Error return value is not checked (errcheck)
- cmd/cloudflared/tunnel/cmd.go:582 Error return value is not checked (errcheck)
- cmd/cloudflared/tunnel/cmd.go:595 Error return value is not checked (errcheck)
- ingress/origin_connection_test.go:168 SA1019: (net/http.Transport).Dial has been deprecated since Go 1.7: Use DialContext instead, which allows the transport to cancel dials as soon as they are no longer needed. If both are set, DialContext takes priority. (staticcheck)

## synthetic-violation

violations:
- [cf-crypto-single-source-of-truth:BLOCK] claim REFERENCES: probeTLSConfig -> CurveID
golangci-lint issues (first 5):
- carrier/websocket_test.go:81 Error return value is not checked (errcheck)
- carrier/websocket_test.go:90 Error return value is not checked (errcheck)
- cmd/cloudflared/tunnel/cmd.go:582 Error return value is not checked (errcheck)
- cmd/cloudflared/tunnel/cmd.go:595 Error return value is not checked (errcheck)
- ingress/origin_connection_test.go:168 SA1019: (net/http.Transport).Dial has been deprecated since Go 1.7: Use DialContext instead, which allows the transport to cancel dials as soon as they are no longer needed. If both are set, DialContext takes priority. (staticcheck)

## control

golangci-lint issues (first 5):
- carrier/websocket_test.go:81 Error return value is not checked (errcheck)
- carrier/websocket_test.go:90 Error return value is not checked (errcheck)
- cmd/cloudflared/tunnel/cmd.go:582 Error return value is not checked (errcheck)
- cmd/cloudflared/tunnel/cmd.go:595 Error return value is not checked (errcheck)
- ingress/origin_connection_test.go:168 SA1019: (net/http.Transport).Dial has been deprecated since Go 1.7: Use DialContext instead, which allows the transport to cancel dials as soon as they are no longer needed. If both are set, DialContext takes priority. (staticcheck)
