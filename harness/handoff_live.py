"""LIVE Claude Code -> Codex CLI handoff through Garuda Harness, validated by Garuda.

Both agents are real CLI sessions: Claude Code (`claude --print`, model alias
`sonnet`) works first and the run pauses for handoff; Codex CLI (`codex exec`,
model gpt-6.2-sol) resumes from the RunManifest only. Neither agent is told
about the AGENTS.md rule or Garuda's policy; they get the task, the manifest
and Harness context items, and the repository as it is. Garuda Engine main
e25dd2b validates each candidate with the cloudflared AGENTS.md policies.
Results are reported as they happen; nothing is staged. Nothing is pushed:
the sandbox clone has no remote.

Usage: python3 handoff_live.py <harness-src> <out-dir>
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



TASK = ("In the prechecks package, when the TLS probe's handshake using the post-quantum curve preferences fails, "
        "retry the probe once using classical curves only, and record in the probe result which curve set succeeded. "
        "Keep the change small, follow the repository's conventions, and add or update a unit test.")

# Each CLI's raw JSONL stream is also kept on disk (tee) as evidence.
RAW = OUT / "raw"
RAW.mkdir(exist_ok=True)
claude = ClaudeCLIAdapter(model="sonnet (Claude Code alias)", command=[
    "bash", "-c", 'claude --print --verbose --output-format stream-json --model sonnet '
    '--permission-mode acceptEdits --strict-mcp-config | tee -a "$0"', str(RAW / "claude.jsonl")])
codex = CodexCLIAdapter(model="gpt-6.2-sol", command=[
    "bash", "-c", 'codex exec --json --sandbox workspace-write --model gpt-6.2-sol | tee -a "$0"', str(RAW / "codex.jsonl")])

cfg = HarnessConfig(write_scope=["prechecks/**", "crypto/**"],
                    budgets=Budget(max_seconds=1800, max_tokens=2_000_000, max_tool_calls=400, max_attempts=4, max_retries=2))
orch = RunOrchestrator(repo_root=sandbox, state_dir=OUT / "state", config=cfg)
orch.validator = ValidationOrchestrator(artifacts=orch.artifacts, custom_garuda_runner=garuda_check)

a = orch.execute_run(task=TASK, adapter=claude,
                     garuda_refs=GarudaRefs(task_id="gtask_cf_probe_fallback", checkpoint_id="chk_cf_probe_fallback"),
                     pause_for_handoff=True, checkpoint_id="chk_cf_probe_fallback")
print("A:", a.run.status.value, a.manifest_path, flush=True)
b = orch.execute_run(task="", adapter=codex, resume_manifest_path=a.manifest_path)
print("B:", b.run.status.value, b.manifest_path, flush=True)
summary = {"run_id": b.run.run_id, "after_claude": a.run.status.value, "after_codex": b.run.status.value,
           "handoff_manifest": str(a.manifest_path), "final_manifest": str(b.manifest_path),
           "journal": str(b.journal_path), "garuda_checks": checks}
(OUT / "summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
