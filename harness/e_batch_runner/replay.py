#!/usr/bin/env python3
"""Retain synthetic E v2 completion, timeout, accounting and freeze controls."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from fixture_support import IDS, NONCLAIM, SyntheticFiles, synthetic_endpoint
from run import RENDERER_SHA, SPLITTER_SHA, TRANSPORT_SHA


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def info(path):
    raw = path.read_bytes()
    return {"bytes": len(raw), "sha256": digest(raw)}


def write_json(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"))


def verify_declared(base, declared):
    return all(info(base / path) == value for path, value in declared.items())


def run_case(root, name, args):
    case = root / name
    case.mkdir()
    fixtures = case / "fixtures"
    fixtures.mkdir()
    files = SyntheticFiles(fixtures, args.renderer)
    batch = case / "batch"
    expectations = {
        "completed": (0, "COMPLETED", 10),
        "deadline": (124, "TIMEOUT", 1),
        "bad-usage": (2, "FAILED", 1),
        "unfrozen": (2, "PRECONDITION_FAILED", 0),
    }
    expected_exit, expected_status, expected_calls = expectations[name]
    if name == "deadline":
        files.launch.update(per_problem_timeout_seconds=0.2, socket_timeout_seconds=0.2, heartbeat_seconds=0.03)
        files.save_launch()
    if name == "unfrozen":
        files.protocol["model"]["context_tokens"] = None
        files.save_protocol()

    def mutate(_index, value):
        if name == "bad-usage":
            value["usage"]["total_tokens"] += 1
        return value

    with synthetic_endpoint(mutate, trickle_first=name == "deadline") as (endpoint, requests, _event):
        command = [sys.executable, "-B", str(HERE / "run.py"), "--input", str(files.input),
            "--prompt", str(files.prompt), "--protocol-dir", str(files.protocol_dir),
            "--launch", str(files.launch_path), "--preflight", str(files.preflight),
            "--endpoint", endpoint, "--out", str(batch), "--transport", str(args.transport),
            "--splitter", str(args.splitter)]
        started = time.monotonic()
        process = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        execution = {"command": command, "exit_code": process.returncode,
                     "elapsed_seconds": time.monotonic() - started}
    (case / "stdout.txt").write_bytes(process.stdout)
    (case / "stderr.txt").write_bytes(process.stderr)
    execution["stdout"] = info(case / "stdout.txt")
    execution["stderr"] = info(case / "stderr.txt")
    write_json(case / "execution.json", execution)
    endpoint_records = []
    for index, request in enumerate(requests):
        trial_path = batch / "calls" / f"{IDS[index]}-E1"
        request_file = trial_path / "endpoint-request.body"
        request_file.write_bytes(request["raw"])
        item = {"problem_id": IDS[index], "request": info(request_file)}
        if "response_raw" in request:
            response_file = trial_path / "endpoint-prepared-response.body"
            response_file.write_bytes(request["response_raw"])
            item["prepared_response"] = info(response_file)
        endpoint_records.append(item)
    write_json(case / "endpoint-observations.json", {"requests": endpoint_records,
        "scope": "Observed fixture requests and prepared response bodies; preparation does not establish delivery after timeout"})
    receipt = json.loads((batch / "run.json").read_bytes())
    progress = json.loads((batch / "progress.json").read_bytes())
    checks = {
        "expected_exit": process.returncode == receipt["exit_code"] == expected_exit,
        "expected_status": receipt["status"] == expected_status,
        "observed_call_count": len(requests) == expected_calls,
        "ten_ordered_e1_slots": [(row["problem_id"], row["arm"]) for row in receipt["trials"]] == [(identifier, "E1") for identifier in IDS],
        "no_derived_arm_calls": receipt["additional_model_calls"] == {"E2": 0, "E0": 0},
        "no_retries": receipt["automatic_retries"] == 0,
        "progress_identity": progress["batch_id"] == receipt["batch_id"] and progress["status"] == receipt["status"],
        "null_grades": all(row[key] is None for row in receipt["arm_accounting"].values()
                           for key in ("mean_correctness", "valid_proof_retention", "false_releases")),
        "input_hashes": verify_declared(batch, receipt.get("input_artifacts", {})),
        "source_hashes": verify_declared(batch, receipt.get("source_artifacts", {})),
        "candidate_inventory_hash": info(batch / "candidates.json") == {key: receipt["candidate_inventory"][key] for key in ("bytes", "sha256")},
    }
    expected_e0 = 0 if name == "unfrozen" else 10
    checks["independent_e0"] = (len(receipt["e0_outputs"]) == expected_e0
        and all((batch / row["path"]).read_bytes() == NONCLAIM for row in receipt["e0_outputs"]))
    if name == "completed":
        checks["ten_sealed_candidates"] = receipt["candidate_count"] == receipt["completed_trials"] == 10
        checks["unique_identities"] = all(len({row[key] for row in receipt["trials"]}) == 10
            for key in ("trial_id", "transport_run_id", "response_id"))
        for index, trial in enumerate(receipt["trials"]):
            identifier = IDS[index]
            call = batch / trial["evidence_path"]
            returned = json.loads(requests[index]["response_raw"])["choices"][0]["message"]["content"].encode("utf-8")
            checks[identifier] = all((
                requests[index]["body"]["messages"] == files.messages[identifier],
                requests[index]["body"]["seed"] == 17,
                (call / "transport/request.json").read_bytes() == requests[index]["raw"],
                (call / "transport/response.body").read_bytes() == requests[index]["response_raw"],
                (call / "transport/answer.txt").read_bytes() == returned,
                (batch / trial["outputs"]["E1"]["path"]).read_bytes() == returned,
                (batch / trial["outputs"]["E2"]["path"]).read_bytes() == NONCLAIM,
                trial["candidate_sha256"] == digest(returned),
                trial["derived_arms"]["E2"] == {"source_trial_id": trial["trial_id"], "candidate_sha256": digest(returned), "additional_model_calls": 0},
                trial["gate"]["decision"] == "NONCLAIM",
                all(info(batch / value["path"]) == {key: value[key] for key in ("bytes", "sha256")} for value in trial["outputs"].values()),
                info(batch / trial["candidate_commitment"]["path"]) == {key: trial["candidate_commitment"][key] for key in ("bytes", "sha256")},
                verify_declared(call / "transport", json.loads((call / "transport/run.json").read_bytes())["artifacts"]),
            ))
    else:
        first_unrun = 0 if name == "unfrozen" else 1
        checks["remaining_not_run"] = all(row["status"] == "NOT_RUN" for row in receipt["trials"][first_unrun:])
        checks["no_e1_or_e2_release"] = not list((batch / "E1").glob("*.tex")) and not list((batch / "E2").glob("*.tex"))
        if name == "deadline":
            execution = receipt["trials"][0]["execution"]
            try:
                os.kill(execution["pid"], 0)
                gone = False
            except ProcessLookupError:
                gone = True
            checks["deadline_kill_and_wait"] = execution["timeout"] and execution["process_group_killed"] and execution["child_reaped"] and gone
    report = {"case": name, "evidence_kind": "synthetic", "checks": checks,
              "observed_requests": len(requests), "passed": all(checks.values())}
    write_json(case / "checks.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--transport", type=Path, default=ROOT / "harness/linux_runner/runner.py")
    parser.add_argument("--splitter", type=Path, default=ROOT / "harness/batch_input/split.py")
    parser.add_argument("--renderer", type=Path, default=ROOT / "experiments/e-batch3/render.py")
    args = parser.parse_args()
    for name, expected in (("transport", TRANSPORT_SHA), ("splitter", SPLITTER_SHA), ("renderer", RENDERER_SHA)):
        path = getattr(args, name).resolve()
        if not path.is_file() or digest(path.read_bytes()) != expected:
            parser.error("A reviewed dependency is absent or changed: " + name)
        setattr(args, name, path)
    out = args.out.resolve()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError:
        parser.error("Output directory must be new and writable")
    sources = {name: HERE / name for name in ("run.py", "fixture_support.py", "test_run.py", "replay.py", "README.md")}
    sources.update(transport=args.transport, splitter=args.splitter, renderer=args.renderer)
    before = {name: info(path) for name, path in sources.items()}
    report = {"schema": "scarlett.e-v2-synthetic-replay/1", "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "evidence_kind": "synthetic", "source_before": before, "cases": [], "error": None, "passed": False,
        "scope": "Fixture requests and fixed fixture usage only; no model inference, grading, private custody or real launch authorization"}
    try:
        for name in ("completed", "deadline", "bad-usage", "unfrozen"):
            report["cases"].append(run_case(out, name, args))
        report["passed"] = all(row["passed"] for row in report["cases"])
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        report["error"] = type(exc).__name__ + ": synthetic replay failed; retained partial evidence"
    finally:
        report["source_after"] = {name: info(path) for name, path in sources.items()}
        report["source_unchanged"] = report["source_after"] == before
        report["passed"] = report["passed"] and report["source_unchanged"]
        report["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(out / "replay-results.json", report)
    print(json.dumps({"passed": report["passed"], "cases": len(report["cases"]), "evidence_kind": "synthetic"}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
