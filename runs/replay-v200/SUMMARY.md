# Replay summary: replay-v200

binary: Garuda Runtime Engine v2.0.0 (linux/amd64) Build: commit 048e1e6a9903291695ce04341603d38ad2a8793b · go1.26.10 · linux/amd64 · sha256 da0170b36ff863854131f9ab6f6b76a6b0a012b3f6d111d014b4323e059d1939 
base: 8679787525edc8575b2948a7c4a50b6292c6d426

| Revision | Garuda outcome | Policy | Coverage | Net-new | Baseline | golangci-lint | go vet | go build |
|---|---|---|---|---|---|---|---|---|
| head | REVIEW | ALLOW | PARTIAL 4/6 | 0 | 0 | rc=1 (5 issues) | pass | pass |
| synthetic-violation | REVIEW | ALLOW | PARTIAL 4/6 | 0 | 0 | rc=1 (5 issues) | pass | pass |
| control | REVIEW | ALLOW | PARTIAL 4/6 | 0 | 0 | rc=1 (5 issues) | pass | pass |

## head

golangci-lint issues (first 5):
- carrier/websocket_test.go:81 Error return value is not checked (errcheck)
- carrier/websocket_test.go:90 Error return value is not checked (errcheck)
- cmd/cloudflared/tunnel/cmd.go:582 Error return value is not checked (errcheck)
- cmd/cloudflared/tunnel/cmd.go:595 Error return value is not checked (errcheck)
- ingress/origin_connection_test.go:168 SA1019: (net/http.Transport).Dial has been deprecated since Go 1.7: Use DialContext instead, which allows the transport to cancel dials as soon as they are no longer needed. If both are set, DialContext takes priority. (staticcheck)

## synthetic-violation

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
