"""Claude -> Codex handoff through Garuda Harness, validated by the real Garuda check.

SYNTHETIC: the two agents are scripted stand-ins that speak Harness's JSONL
adapter protocol under the claude-cli and codex-cli adapter classes. They are
not live Claude or Codex sessions. Everything else is real and pinned: Harness
v0.5.0 (3c455ff) RunOrchestrator, worktrees, ToolBroker, RunManifest v1 and
retry logic; Garuda Engine patched build (fix/policy-qualified-names 0d8f9f4)
running `analyze --save` and `check --diff` against a disposable PostgreSQL
database with the cloudflared AGENTS.md policy. Nothing is pushed: the sandbox
clone has no remote.

Usage: python3 handoff_demo.py <harness-src> <out-dir>
Env: GARUDA_BIN, MIGRATE, PG (postgres://user:pw@host:port), EV
"""
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

HARNESS_SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(HARNESS_SRC))

from harness.adapters.cli_adapter import ClaudeCLIAdapter  # noqa: E402
from harness.adapters.codex_adapter import CodexCLIAdapter  # noqa: E402
from harness.config import HarnessConfig  # noqa: E402
from harness.models import Budget, GarudaRefs  # noqa: E402
from harness.runner import RunOrchestrator  # noqa: E402
from harness.validation import ValidationOrchestrator  # noqa: E402

EV = Path(os.environ["EV"])
GARUDA, MIGRATE, PG = os.environ["GARUDA_BIN"], os.environ["MIGRATE"], os.environ["PG"]
HEAD = "2206516c3b693357d101b9a4b7a1e39c11cc265c"
OUT.mkdir(parents=True, exist_ok=True)

# Garuda-owned sandbox: a local clone at the real TUN-10701 commit, with no remote.
sandbox = OUT / "sandbox-cloudflared"
if not sandbox.exists():
    subprocess.run(["git", "clone", "-q", str(EV / "repos/cloudflared"), str(sandbox)], check=True)
    subprocess.run(["git", "-C", str(sandbox), "checkout", "-q", "-B", "master", HEAD], check=True)
    subprocess.run(["git", "-C", str(sandbox), "remote", "remove", "origin"], check=True)

checks = []


def garuda_check(workdir: Path, base: str, candidate: str):
    """Real Garuda: fresh database, analyze --save, check --diff with the cloudflared policy."""
    db = "harness_" + uuid.uuid4().hex[:10]
    admin = PG + "/postgres?sslmode=disable"
    subprocess.run(["psql", "-X", "-q", admin, "-c", f"CREATE DATABASE {db}"], check=True)
    env = dict(os.environ, DATABASE_URL=f"{PG}/{db}?sslmode=disable",
               GARUDA_CACHE_DIR=str(OUT / f"cache-{db}"), GARUDA_TENANT_ID="00000000-0000-0000-0000-000000000001")
    subprocess.run([MIGRATE], env=env, check=True, capture_output=True)
    flags = ["--target", "linux/amd64", "--cgo=false"]
    a = subprocess.run([GARUDA, "analyze", ".", "--save", "--workspace", "harness", "--no-cache", *flags],
                       cwd=workdir, env=env, capture_output=True, text=True)
    c = subprocess.run([GARUDA, "check", ".", "--workspace", "harness", "--diff", f"{base}...{candidate}",
                        "--coverage-gate", "strict", "--policy", str(EV / "policies"), "--json", *flags],
                       cwd=workdir, env=env, capture_output=True, text=True)
    out = c.stdout[c.stdout.find("{"):] if "{" in c.stdout else c.stdout
    n = len(checks) + 1
    (OUT / f"check-{n}.json").write_text(out)
    (OUT / f"check-{n}.log").write_text(a.stdout[-4000:] + a.stderr[-4000:] + c.stderr[-4000:])
    try:
        d = json.loads(out)
        checks.append({"candidate": candidate, "outcome": d.get("governance_outcome"),
                       "policy": d.get("policy_outcome"), "net_new": d.get("net_new_violations"),
                       "baseline": d.get("baseline_violations"), "violations": d.get("violations")})
    except json.JSONDecodeError:
        checks.append({"candidate": candidate, "outcome": None, "rc": c.returncode})
    return c.returncode, out


violating = (EV / "repos/cf-synthetic-violation/prechecks/probes.go").read_text()
compliant = (EV / "repos/cf-head/prechecks/probes.go").read_text().replace(
    "\tcfg, err = cfdcrypto.TLSConfigWithCurvePreferences(cfg, pqMode)",
    "\t// Curve selection stays in crypto/ (AGENTS.md); probes reuse it.\n"
    "\tcfg, err = cfdcrypto.TLSConfigWithCurvePreferences(cfg, pqMode)", 1)
assert compliant != violating and "Curve selection stays" in compliant

# SYNTHETIC stand-in for Claude: makes the change, records its decision and hands off.
CLAUDE = r"""
import json, sys
req = json.loads(sys.stdin.read())
print(json.dumps({"type": "message", "text": "claude-cli (scripted stand-in): probe now prefers the hybrid PQ curve", "tokens": 420}))
print(json.dumps({"type": "write_file", "path": "prechecks/probes.go", "content": open(sys.argv[1]).read()}))
print(json.dumps({"type": "decision", "text": "Prechecks probe offers X25519MLKEM768 first and falls back to P-256; strict PQ mode offers only X25519MLKEM768."}))
print(json.dumps({"type": "pending_work", "text": "Get the probe change through Garuda validation and leave it ready for human review."}))
print(json.dumps({"type": "paused", "reason": "handoff_to_codex"}))
"""

# SYNTHETIC stand-in for Codex: works only from the RunManifest and Harness context items.
CODEX = r"""
import json, sys
req = json.loads(sys.stdin.read())
m = req["manifest"]
assert "transcript" not in m, "manifest must not carry a transcript"
repair = [c for c in req.get("context_items", []) if c.get("kind") == "validation_failure"]
print(json.dumps({"type": "message", "tokens": 300, "text":
    "codex-cli (scripted stand-in) resumed from RunManifest v1 only. Inherited decisions: "
    + " | ".join(d.get("text", str(d)) if isinstance(d, dict) else str(d) for d in m.get("decisions", []))
    + ". Pending: " + " | ".join(map(str, m.get("pending_work", [])))}))
if any("cf-crypto-single-source-of-truth" in json.dumps(c) for c in repair):
    print(json.dumps({"type": "message", "tokens": 200, "text": "Garuda blocked the hard-coded curve list (cf-crypto-single-source-of-truth); routing curve selection back through cfdcrypto.TLSConfigWithCurvePreferences."}))
    print(json.dumps({"type": "write_file", "path": "prechecks/probes.go", "content": open(sys.argv[2]).read()}))
    print(json.dumps({"type": "decision", "text": "Curve selection is delegated to crypto/ per cloudflared AGENTS.md; the PQ preference comes from crypto/, not prechecks/."}))
else:
    print(json.dumps({"type": "decision", "text": "Kept the inherited curve order; submitting for validation."}))
"""

(OUT / "violating.go.txt").write_text(violating)
(OUT / "compliant.go.txt").write_text(compliant)
cfg = HarnessConfig(write_scope=["prechecks/**"], budgets=Budget(max_seconds=3600, max_attempts=4, max_retries=2))
orch = RunOrchestrator(repo_root=sandbox, state_dir=OUT / "state", config=cfg)
orch.validator = ValidationOrchestrator(artifacts=orch.artifacts, custom_garuda_runner=garuda_check)

a = orch.execute_run(
    task="Make the prechecks TLS probe prefer the hybrid post-quantum curve",
    adapter=ClaudeCLIAdapter(command=[sys.executable, "-c", CLAUDE, str(OUT / "violating.go.txt")]),
    garuda_refs=GarudaRefs(task_id="gtask_cf_pq_probe", checkpoint_id="chk_cf_pq_probe"),
    pause_for_handoff=True,
    checkpoint_id="chk_cf_pq_probe",
)
print("A:", a.run.status.value, a.manifest_path)
b = orch.execute_run(
    task="",
    adapter=CodexCLIAdapter(command=[sys.executable, "-c", CODEX, str(OUT / "violating.go.txt"), str(OUT / "compliant.go.txt")]),
    resume_manifest_path=a.manifest_path,
)
print("B:", b.run.status.value, b.manifest_path)
summary = {"run_id": b.run.run_id, "after_claude": a.run.status.value, "after_codex": b.run.status.value,
           "handoff_manifest": str(a.manifest_path), "final_manifest": str(b.manifest_path),
           "journal": str(b.journal_path), "garuda_checks": checks}
(OUT / "summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
