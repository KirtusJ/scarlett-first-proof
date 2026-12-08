"""Run every offline check in this repository and report each result.

Usage, from the repository root:

    python3 tests/check_all.py

Optional environment variables enable checks that need external material:
- REHEARSAL_SOURCE: a checkout of 1stproof/batch-3 at the pinned commit (also enables C's sealed E-key verification);
- E_INPUT and E_PROMPT: a built input.json and First Proof's one-shot prompt file.

A check passes only if it exits 0 and prints its expected success text. The exit code is
the number of failed checks. These are offline consistency checks of deposited
observations and controls. They do not rerun inference or establish any model capability.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def checks(scratch):
    yield "pilot audit", [PY, "-I", "harness/audit.py", "evidence/pilot"], "PASS: 3 dispositions"
    yield "proof binding", [PY, "-I", "tests/test_proof_binding.py"], "OK"
    yield "matching census", [PY, "-I", "cases/unique-matching/check.py", "--verify"], "Verified the complete census"
    # audit_trace.py imports its sibling compare.py, so it runs without -I.
    yield "comparison trace", [PY, "cases/unique-matching/comparison/audit_trace.py"], "PASS: three arms"
    yield "comparison accounting", [PY, "tests/test_comparison_accounting.py"], "OK"
    yield "linux runner", [PY, "-B", "harness/linux_runner/test_runner.py"], "OK"
    yield "graph tool runner", [PY, "-B", "harness/graph_tool_runner/test_runner.py"], "OK"
    yield "batch input split", [PY, "-B", "harness/batch_input/test_split.py"], "OK"
    yield "model feasibility audit", [PY, "-B", "evidence/model-feasibility/audit.py"], "qwen-7b: PASS"
    yield "comparison audit (D)", [PY, "-B", "evidence/director-d/audit_comparison.py", "--repo", ".", "--commit",
                                   "7453be60a3c38e43b75c3498638d4382cf05ab71", "--output", str(scratch / "d.json")], ""
    yield "executable-review key (C)", [PY, "-B", "grading/director-c/executable-review-v1/verify_key.py",
                                        "--out", str(scratch / "c.json")], '"status": "passed"'
    sums = ("import hashlib,pathlib,sys;d=pathlib.Path('grading/director-c/e-batch3-v1');"
            "rows=[l.split(None,1) for l in (d/'SHA256SUMS').read_text().splitlines() if l.strip()];"
            "bad=[n for h,n in rows if hashlib.sha256((d/n.strip().lstrip('*')).read_bytes()).hexdigest()!=h];"
            "print('E key digests:',len(rows),'files,',len(bad),'mismatched');sys.exit(bool(bad) or len(rows)<19)")
    yield "E grading key digests (C)", [PY, "-I", "-c", sums], "0 mismatched"
    if os.environ.get("REHEARSAL_SOURCE"):
        yield "E grading key sealed verification (C)", [PY, "-I", "grading/director-c/e-batch3-v1/verify_key.py",
              "--source", os.environ["REHEARSAL_SOURCE"], "--out", str(scratch / "ce")], '"status": "pass"'
    yield "E batch supervisor (A)", [PY, "-B", "harness/e_batch_runner/test_run.py"], "OK"
    yield "rehearsal builder controls", [PY, "-I", "tests/test_rehearsal_input.py"], "OK"
    yield "E renderer controls", [PY, "-I", "tests/test_e_render.py"], "OK"


def main():
    failures = 0
    with tempfile.TemporaryDirectory() as temp:
        scratch = Path(temp)
        for name, command, expected in checks(scratch):
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, env=os.environ)
            output = result.stdout + result.stderr
            ok = result.returncode == 0 and expected in output
            if name == "comparison audit (D)" and ok:
                deposited = (ROOT / "evidence/director-d/comparison-audit.json").read_bytes()
                ok = (scratch / "d.json").read_bytes() == deposited
            skipped = " (skipped tests: set the environment variables)" if "skipped=" in output else ""
            print(f"{'PASS' if ok else 'FAIL'}  {name}{skipped}")
            failures += not ok
    print(f"{failures} failed")
    sys.exit(failures)


if __name__ == "__main__":
    main()
