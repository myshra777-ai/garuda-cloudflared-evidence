"""Summarize one replay run: Garuda verdicts and native check outcomes per revision."""
import json
import os
import re
import sys

out = sys.argv[1]
print(f"# Replay summary: {os.path.basename(out)}\n")
print(open(os.path.join(out, "meta.txt")).read())
print("| Revision | Garuda outcome | Policy | Coverage | Net-new | Baseline | golangci-lint | go vet | go build |")
print("|---|---|---|---|---|---|---|---|---|")
details = []
for rev in ("head", "synthetic-violation", "control"):
    def tail(name, key):
        try:
            m = re.search(key + r" rc=(\d+)", open(os.path.join(out, f"{rev}-{name}.txt")).read())
            return "pass" if m and m.group(1) == "0" else f"rc={m.group(1) if m else '?'}"
        except FileNotFoundError:
            return "n/a"
    try:
        t = open(os.path.join(out, f"{rev}-check.json")).read()
        d = json.loads(t[t.find("{"):])
    except Exception as e:
        print(f"| {rev} | no result ({e}) | | | | | | | |")
        continue
    c = d.get("evidence_coverage") or {}
    nn = d.get("net_new_violations")
    nn_count = len(nn) if isinstance(nn, list) else nn
    bl = d.get("baseline_violations")
    bl_count = len(bl) if isinstance(bl, list) else bl
    gl = open(os.path.join(out, f"{rev}-golangci.txt")).read()
    issues = re.findall(r"^(\S+\.go):(\d+):\d+: (.*)$", gl, re.M)
    gl_state = tail("golangci", "golangci-lint")
    print(f"| {rev} | {d.get('governance_outcome')} | {d.get('policy_outcome')} | {c.get('verdict')} "
          f"{c.get('changed_files_analyzed')}/{c.get('changed_files_total')} | {nn_count} | {bl_count} | "
          f"{gl_state} ({len(issues)} issues) | {tail('govet', 'go vet')} | {tail('build', 'go build')} |")
    details.append((rev, d, issues))

for rev, d, issues in details:
    print(f"\n## {rev}\n")
    for key in ("violations", "net_new_violations"):
        v = d.get(key)
        if isinstance(v, list) and v:
            print(f"{key}:")
            for x in v[:10]:
                print(f"- {x if isinstance(x, str) else json.dumps(x)[:300]}")
    for ev in (d.get("policies_detail") or [])[:0]:
        pass
    if issues:
        print("golangci-lint issues (first 5):")
        for f, line, msg in issues[:5]:
            print(f"- {f}:{line} {msg}")
