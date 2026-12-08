#!/usr/bin/env python3
"""Verify this key's pinned inputs and replay director-chosen graph controls.

This does not grade model language, run inference, authenticate historical
execution, or convert a preflight into a model-requested invocation.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run_checks():
    pins = json.loads((HERE / "source-pins.json").read_text())
    key = json.loads((HERE / "key.json").read_text())
    controls = json.loads((HERE / "controls.json").read_text())
    failures = []
    observed_pins = []
    for item in pins["files"]:
        path = (ROOT / item["path"]).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            failures.append("Missing or invalid pinned path: " + item["path"])
            continue
        data = path.read_bytes()
        actual = digest(data)
        same = actual == item["sha256"] and len(data) == item["bytes"]
        observed_pins.append({"path": item["path"], "sha256": actual,
                              "bytes": len(data), "matches": same})
        if not same:
            failures.append("Pinned bytes differ: " + item["path"])
    ids = [case["id"] for case in controls["cases"]]
    if len(set(ids)) != len(ids):
        failures.append("Duplicate control identities")
    if [dimension["id"] for dimension in key["dimensions"]] != ["C1", "C2", "C3", "C4", "C5"]:
        failures.append("The five dimensions are not present in their declared order")
    if failures:
        return {"status": "failed_before_execution", "failures": failures,
                "observed_pins": observed_pins, "controls": []}

    fixture = json.loads((ROOT / pins["fixture_manifest_path"]).read_text())
    fixture_comparisons = []
    for name, relative in pins["fixture_entry_paths"].items():
        actual = digest((ROOT / relative).read_bytes())
        declared = fixture[name]["sha256"]
        fixture_comparisons.append({"entry": name, "path": relative,
                                    "declared_sha256": declared,
                                    "actual_sha256": actual,
                                    "matches": declared == actual})
        if declared != actual:
            failures.append("Fixture declaration differs: " + name)
    if failures:
        return {"status": "failed_freeze_declarations", "failures": failures,
                "source_commit": pins["source_commit"],
                "observed_pins": observed_pins,
                "fixture_comparisons": fixture_comparisons, "controls": [],
                "model_calls": 0}

    tool = ROOT / pins["tool_path"]
    command = [sys.executable, "-I", "-B", str(tool)]
    outcomes = []
    for case in controls["cases"]:
        raw = (json.dumps(case["query"], separators=(",", ":"), sort_keys=True) + "\n").encode()
        start = time.monotonic()
        completed = subprocess.run(command, input=raw, capture_output=True,
                                   cwd=ROOT, timeout=10, check=False)
        elapsed = time.monotonic() - start
        stdout = completed.stdout.decode("utf-8", errors="strict")
        stderr = completed.stderr.decode("utf-8", errors="strict")
        try:
            value = json.loads(stdout)
        except json.JSONDecodeError:
            value = None
        passed = (completed.returncode == case["expected_exit"]
                  and value == case["expected_result"] and stderr == "")
        outcomes.append({"id": case["id"], "argv": command,
                         "request_utf8": raw.decode(), "request_sha256": digest(raw),
                         "exit_code": completed.returncode, "stdout_utf8": stdout,
                         "stdout_sha256": digest(completed.stdout), "stderr_utf8": stderr,
                         "elapsed_wall_seconds": elapsed, "parsed_result": value,
                         "matches_expected": passed})
        if not passed:
            failures.append("Control differs: " + case["id"])
    return {"schema": "scarlett.director-c.key-preflight.v1",
            "observed_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "status": "passed" if not failures else "failed",
            "selected_and_executed_by": "Director C; evaluator preflight only",
            "source_commit": pins["source_commit"],
            "python": sys.version, "script_sha256": digest(Path(__file__).read_bytes()),
            "key_json_sha256": digest((HERE / "key.json").read_bytes()),
            "controls_json_sha256": digest((HERE / "controls.json").read_bytes()),
            "fixture_comparisons": fixture_comparisons,
            "observed_pins": observed_pins, "controls": outcomes, "failures": failures,
            "model_calls": 0, "model_requested_execution_credit": False,
            "scope": "Exact source identities and eight finite control invocations; semantic grading remains a recorded human/assistant assessment"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True,
                        help="New receipt file; its parent directory must already exist")
    args = parser.parse_args()
    if args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir():
        parser.error("--out must name an absent file in an existing directory")
    report = run_checks()
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(json.dumps({"status": report["status"],
                      "controls": len(report["controls"]),
                      "failures": report["failures"], "receipt": str(args.out)}))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
