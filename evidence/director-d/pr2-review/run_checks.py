"""Observe PR2 checks on a prepared fresh-main integration; never run a model."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import time


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "source", "prompt", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--head", required=True)
    a = p.parse_args()
    a.repo, a.source, a.prompt, a.out = [x.resolve() for x in (a.repo, a.source, a.prompt, a.out)]
    a.out.mkdir(parents=True)
    os.chdir(a.repo)
    tree = subprocess.check_output(["git", "write-tree"]).decode().strip()
    assert tree == subprocess.check_output(["git", "rev-parse", a.head + "^{tree}"]).decode().strip()
    assert subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip() == "294d401a055e4ff9121d6bcc1d9b5c9098e329be"
    assert not subprocess.check_output(["git", "diff", "--name-only"])
    assert sha(a.prompt.read_bytes()) == "c413599b61a82f0ff12263efdc56b1251ab3dd4aa3dc0f7f4807c0bcc34ea910"
    for name in ("PYTHONPATH", "PYTHONHOME", "E_RENDERER", "E_PROTOCOL", "E_NONCLAIM"):
        os.environ.pop(name, None)
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    build_command = [sys.executable, "-I", "-B", "rehearsal/batch3/build_input.py", "--source", str(a.source), "--out", str(a.out / "authentic-input")]
    build = subprocess.run(build_command, capture_output=True, timeout=60)
    (a.out / "builder.stdout").write_bytes(build.stdout)
    (a.out / "builder.stderr").write_bytes(build.stderr)
    assert build.returncode == 0
    input_path = a.out / "authentic-input/input.json"
    input_sha = sha(input_path.read_bytes())
    assert input_sha == "d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9"
    save(a.out / "builder-receipt.json", {"argv": build_command, "exit": build.returncode, "input_sha256": input_sha,
                                         "stdout_sha256": sha(build.stdout), "stderr_sha256": sha(build.stderr)})
    os.environ.update(REHEARSAL_SOURCE=str(a.source), E_INPUT=str(input_path), E_PROMPT=str(a.prompt))
    original = subprocess.run
    calls = []

    def observed(*args, **kwargs):
        index = len(calls) + 1
        folder = a.out / "checks" / f"call-{index:02d}"
        folder.mkdir(parents=True)
        begin = time.monotonic()
        when = datetime.now(timezone.utc).isoformat()
        kwargs.setdefault("timeout", 60)
        try:
            result = original(*args, **kwargs)
        except subprocess.TimeoutExpired:
            record = {"index": index, "argv": args[0], "started_utc": when,
                      "elapsed_seconds": time.monotonic()-begin, "timed_out": True, "exit": None}
            calls.append(record)
            save(folder / "receipt.json", record)
            raise
        streams = {}
        for name in ("stdout", "stderr"):
            value = getattr(result, name)
            raw = value if isinstance(value, bytes) else (value or "").encode()
            (folder / (name + ".txt")).write_bytes(raw)
            streams[name + "_sha256"] = sha(raw)
        record = {"index": index, "argv": args[0], "started_utc": when,
                  "elapsed_seconds": time.monotonic()-begin, "exit": result.returncode, "timed_out": False,
                  "stream_representation": "text-mode parent capture re-encoded as UTF-8", **streams}
        for flag in ("--out", "--output"):
            if flag in args[0]:
                output = Path(args[0][args[0].index(flag)+1])
                target = folder / "produced"
                if output.is_file():
                    target.mkdir()
                    shutil.copyfile(output, target/output.name)
                elif output.is_dir():
                    shutil.copytree(output, target)
        calls.append(record)
        save(folder / "receipt.json", record)
        return result

    subprocess.run = observed
    begin = time.monotonic()
    when = datetime.now(timezone.utc).isoformat()
    exit_code = 0
    check_all_count = 0
    try:
        try:
            runpy.run_path(str(a.repo / "tests/check_all.py"), run_name="__main__")
        except SystemExit as error:
            exit_code = error.code if isinstance(error.code, int) else 1
        check_all_count = len(calls)
        for name in ("e-7b-context-01", "e-7b-context-02"):
            run = Path("evidence/model-feasibility") / name
            result = observed([sys.executable, "-B", "evidence/model-feasibility/audit_e_context.py",
                               "--run", str(run), "--driver", str(run / "driver_snapshot.py")],
                              capture_output=True, text=True)
            print(result.stdout.strip(), flush=True)
            if result.returncode:
                exit_code += 1
    finally:
        subprocess.run = original
        summary = {"schema": "director-d-pr2-current-integration/1",
                   "base_main": "294d401a055e4ff9121d6bcc1d9b5c9098e329be", "reviewed_pr2_head": a.head,
                   "integration_tree": tree, "started_utc": when, "elapsed_seconds": time.monotonic()-begin,
                   "check_all_children": check_all_count, "additional_offline_audits": len(calls)-check_all_count,
                   "overall_exit": exit_code, "child_exit_codes": [x["exit"] for x in calls],
                   "input_sha256": input_sha, "prompt_sha256": sha(a.prompt.read_bytes()),
                   "observer_source_sha256": sha(Path(__file__).read_bytes()),
                   "check_all_source_sha256": sha((a.repo/"tests/check_all.py").read_bytes()),
                   "other_unmerged_PR_code_present": any((a.repo/x).exists() for x in
                       ("harness/e_host_preflight", "evidence/director-d/blind-calibration", "grading/director-c/e-batch3-handoff-v1")),
                   "method": "Unchanged check_all via runpy; observer retains parent captures and adds a 60-second child deadline. Pinned external source/input/prompt supplied; no other PR checkout overlaid.",
                   "new_model_calls": 0}
        save(a.out / "report.json", summary)
        print(json.dumps(summary), flush=True)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
