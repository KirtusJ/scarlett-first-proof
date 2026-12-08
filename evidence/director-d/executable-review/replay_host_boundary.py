"""Replay Director D controls through Director A's exact host wrapper.

This is an independent receipt check, not a replacement host or graph oracle.
No model is called and none of these queries is attributed to a model.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from replay_graph import independent_graph, sha, strict_json

HOST_PIN = "da9d7e17c9d9e6239245ec252a9b08fe22a45fb7"
TOOL_PIN = "f3ba1065e2b6ccfc7c81d1ba2ea72ab5f58f872d"
HOST_PATH = "harness/graph_tool_runner/run.py"
TOOL_PATH = "cases/unique-matching/executable-review/graph_tool.py"
HOST_SHA = "db896018422d32aeda4513f5cf844e17bee409bb6b81330754ba19a826ab7339"
TOOL_SHA = "934e7f4a17b40b831372e725a448caf952380753bbe848a888772077a9cdf8cd"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)

    def blob(commit, path):
        return subprocess.check_output(["git", "-C", str(args.repo), "show", commit+":"+path])

    host, inspector = blob(HOST_PIN, HOST_PATH), blob(TOOL_PIN, TOOL_PATH)
    if sha(host) != HOST_SHA or sha(inspector) != TOOL_SHA:
        raise ValueError("Pinned host or inspector bytes differ")
    states = [
        ("g1-unique", "EXECUTED", 0), ("g1-multiple", "EXECUTED", 0),
        ("g1-no-matching", "EXECUTED", 0), ("g1-invalid-duplicate", "TOOL_REJECTED", 2),
        ("valid-nondiscriminating", "EXECUTED", 0),
        ("same-result-query-a", "EXECUTED", 0), ("same-result-query-b", "EXECUTED", 0),
        ("invalid-boolean-n", "TOOL_REJECTED", 2),
        ("invalid-boolean-endpoint", "TOOL_REJECTED", 2),
        ("duplicate-json-key", "HOST_REJECTED", 2), ("deep-json", "HOST_REJECTED", 2),
        ("oversize-whitespace", "HOST_REJECTED", 2),
        ("explicit-skip", "SKIPPED", 3), ("forced-timeout", "TIMEOUT", 124),
    ]
    rows = []
    with tempfile.TemporaryDirectory(prefix="director-d-pinned-host-") as tmp:
        root = Path(tmp)
        runner = root / HOST_PATH
        runner.parent.mkdir(parents=True)
        runner.write_bytes(host)
        tool = root / TOOL_PATH
        tool.parent.mkdir(parents=True)
        tool.write_bytes(inspector)
        for name, expected_status, expected_exit in states:
            case = output / name
            command = [sys.executable, "-B", str(runner), "--out", str(case),
                       "--inspector", str(tool), "--timeout-seconds",
                       "0.000000001" if name == "forced-timeout" else "2"]
            raw = None
            if name == "explicit-skip":
                command += ["--skip-reason", "Director D control: no query selected; no model was invoked"]
            else:
                source_name = "g1-unique" if name == "forced-timeout" else name
                query_path = (args.inputs/source_name/"stdin.bin").resolve()
                raw = query_path.read_bytes()
                command += ["--query", str(query_path)]
            started, clock = datetime.now(timezone.utc).isoformat(), time.monotonic()
            process = subprocess.run(command, capture_output=True, timeout=15)
            elapsed = time.monotonic() - clock
            (case/"wrapper.stdout").write_bytes(process.stdout)
            (case/"wrapper.stderr").write_bytes(process.stderr)
            execution = dict(argv=command, started_utc=started, elapsed_seconds=elapsed,
                             exit=process.returncode, wrapper_sha256=sha(host),
                             interpreter=sys.executable,
                             interpreter_sha256=sha(Path(sys.executable).resolve().read_bytes()),
                             stdout_sha256=sha(process.stdout), stderr_sha256=sha(process.stderr),
                             query_origin="Director-selected preflight; no model query")
            (case/"execution.json").write_text(json.dumps(execution, indent=2)+"\n")
            receipt = strict_json((case/"run.json").read_bytes())
            invoked = expected_status in {"EXECUTED", "TOOL_REJECTED", "TIMEOUT"}
            checks = {
                "expected_status": receipt["status"] == expected_status,
                "wrapper_exit": process.returncode == receipt["exit_code"] == expected_exit,
                "invocation_state": receipt["invoked"] is invoked,
                "wrapper_pin": receipt["wrapper_sha256"] == sha(host),
                "tool_expected_pin": receipt["inspector_expected_sha256"] == sha(inspector),
                "finite_nonnegative_elapsed": type(receipt["local_elapsed_seconds"]) in (int, float)
                    and 0 <= receipt["local_elapsed_seconds"] < float("inf"),
                "all_declared_artifact_hashes": all(
                    (case/path).stat().st_size == info["bytes"]
                    and sha((case/path).read_bytes()) == info["sha256"]
                    for path, info in receipt["artifacts"].items()),
            }
            if raw is not None:
                captured = (case/"query.raw").read_bytes()
                capture = receipt["raw_query_capture"]
                complete = len(raw) <= 4096
                checks["captured_input_bytes"] = captured == raw[:4097]
                checks["capture_scope"] = (capture["capture_complete"] is complete
                    and capture["bytes"] == len(captured) and capture["sha256"] == sha(captured)
                    and capture["hash_scope"] == ("complete captured input" if complete else "captured prefix only"))
            if invoked:
                checks["actual_stdin_binding"] = receipt["stdin_sha256"] == sha(raw)
                checks["actual_tool_snapshot"] = (case/"inspector.py").read_bytes() == inspector
                checks["tool_observed_pin"] = receipt["inspector_observed_sha256"] == sha(inspector)
                checks["streams_exist"] = (case/"tool.stdout").is_file() and (case/"tool.stderr").is_file()
            else:
                checks["no_tool_output_fabricated"] = not (case/"tool.stdout").exists() and not (case/"tool.stderr").exists()
                checks["no_tool_exit_fabricated"] = receipt["tool_exit_code"] is None
            reference = None
            if expected_status == "EXECUTED":
                query = strict_json(raw)
                reference = independent_graph(query)
                result = (case/"result.json").read_bytes()
                checks["result_equals_observed_stdout"] = result == (case/"tool.stdout").read_bytes()
                checks["independent_graph_result"] = strict_json(result) == reference
                canonical = (json.dumps(query,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)+"\n").encode()
                checks["canonical_query_exact_bytes"] = (case/"validated-query.json").read_bytes() == canonical
                checks["successful_child_exit"] = receipt["tool_exit_code"] == 0
            else:
                checks["no_graph_result_released"] = not (case/"result.json").exists()
                checks["no_validated_graph_fabricated"] = not (case/"validated-query.json").exists()
            if expected_status == "TOOL_REJECTED":
                checks["actual_rejection_matches_raw_replay"] = ((case/"tool.stdout").read_bytes()
                    == (args.inputs/name/"stdout.bin").read_bytes() and receipt["tool_exit_code"] == 2)
            if expected_status == "TIMEOUT":
                termination = receipt["termination"]
                checks["termination_observed"] = (termination["kill_requested"] is True
                    and termination["wait_completed"] is True
                    and termination["returncode"] == receipt["tool_exit_code"])
            rows.append(dict(case=name, expected_status=expected_status, observed_status=receipt["status"],
                             host_run_id=receipt["run_id"], invoked=receipt["invoked"],
                             checks=checks, passed=all(checks.values()), independently_computed_result=reference))
    ids = [row["host_run_id"] for row in rows]
    binding = dict(
        different_raw_queries=(output/"same-result-query-a/query.raw").read_bytes()
            != (output/"same-result-query-b/query.raw").read_bytes(),
        equal_result_bytes=(output/"same-result-query-a/result.json").read_bytes()
            == (output/"same-result-query-b/result.json").read_bytes(),
        all_host_invocation_ids_distinct=len(ids) == len(set(ids)))
    report = dict(schema="director-d-host-boundary-preflight/1",
                  wrapper_commit=HOST_PIN, wrapper_sha256=sha(host),
                  inspector_fixture_commit=TOOL_PIN, inspector_sha256=sha(inspector),
                  script_sha256=sha(Path(__file__).read_bytes()), cases=rows,
                  passed=sum(row["passed"] for row in rows), total=len(rows),
                  actual_inspector_invocations=sum(row["invoked"] for row in rows),
                  binding_control=binding, new_model_inference_calls=0,
                  model_received_result_verified=False,
                  scope="Director-selected host receipts and independent finite graph replay; no model-message construction or proof grading")
    (output/"report.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps({key:report[key] for key in ("passed","total","actual_inspector_invocations","binding_control","new_model_inference_calls","model_received_result_verified")},indent=2))
    return 0 if report["passed"] == report["total"] and all(binding.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
