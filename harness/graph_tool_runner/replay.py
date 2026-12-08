#!/usr/bin/env python3
"""Execute Director A-selected integration fixtures against G1's pinned inspector."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
RUNNER = Path("harness/graph_tool_runner/run.py")


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if Path.cwd().resolve() != ROOT:
        parser.error("Run from the repository root")
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    inputs = out / "inputs"
    inputs.mkdir()
    fixtures = [
        {"name": "informative-single-edge", "query": {"n": 1, "edges": [[0, 0]]},
         "status": "EXECUTED", "exit": 0,
         "result": {"left_degrees": [1], "right_degrees": [1], "perfect_matching_count": 1, "example_matching": [0]}},
        {"name": "non-discriminating-even-matching", "query": {"n": 2, "edges": [[1, 1], [0, 0]]},
         "status": "EXECUTED", "exit": 0,
         "result": {"left_degrees": [1, 1], "right_degrees": [1, 1], "perfect_matching_count": 1, "example_matching": [0, 1]}},
        {"name": "multiple-matchings", "query": {"n": 2, "edges": [[0, 0], [0, 1], [1, 0], [1, 1]]},
         "status": "EXECUTED", "exit": 0,
         "result": {"left_degrees": [2, 2], "right_degrees": [2, 2], "perfect_matching_count": 2, "example_matching": [0, 1]}},
        {"name": "no-matching", "query": {"n": 2, "edges": [[0, 0]]},
         "status": "EXECUTED", "exit": 0,
         "result": {"left_degrees": [1, 0], "right_degrees": [1, 0], "perfect_matching_count": 0, "example_matching": None}},
        {"name": "tool-invalid-duplicate-edge", "query": {"n": 2, "edges": [[0, 1], [0, 1]]},
         "status": "TOOL_REJECTED", "exit": 2},
        {"name": "host-invalid-json-members", "raw": b'{"n":1,"n":2,"edges":[]}\r\n',
         "status": "HOST_REJECTED", "exit": 2},
        {"name": "skipped", "skip_reason": "Director A fixture: the reviewer declined to submit a graph",
         "status": "SKIPPED", "exit": 3},
        {"name": "timeout", "query": {"n": 1, "edges": [[0, 0]]},
         "timeout": "0.000000001", "status": "TIMEOUT", "exit": 124},
    ]
    rows = []
    for fixture in fixtures:
        name = fixture["name"]
        case = out / name
        command = [sys.executable, "-B", str(RUNNER), "--out", str(case),
                   "--timeout-seconds", fixture.get("timeout", "2")]
        raw = None
        if "skip_reason" in fixture:
            command += ["--skip-reason", fixture["skip_reason"]]
        else:
            raw = fixture["raw"] if "raw" in fixture else encoded(fixture["query"])
            query_file = inputs / (name + ".json")
            query_file.write_bytes(raw)
            command += ["--query", str(query_file)]
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
        (case / "execution.json").write_bytes(encoded({"cwd": "repository root", "command": command,
            "exit_code": result.returncode, "stdout": result.stdout.decode("utf-8"),
            "stderr": result.stderr.decode("utf-8")}))
        receipt = json.loads((case / "run.json").read_bytes())
        checks = {"status": receipt["status"] == fixture["status"],
                  "exit_code": result.returncode == fixture["exit"] == receipt["exit_code"],
                  "invocation_state": receipt["invoked"] == (fixture["status"] not in ("HOST_REJECTED", "SKIPPED"))}
        if raw is not None:
            checks["raw_query_unchanged"] = (case / "query.raw").read_bytes() == raw
        if fixture["status"] == "EXECUTED":
            checks["result_equals_actual_stdout"] = (case / "result.json").read_bytes() == (case / "tool.stdout").read_bytes()
            checks["known_fixture_result"] = json.loads((case / "result.json").read_bytes()) == fixture["result"]
            checks["canonical_input_retains_edges"] = json.loads((case / "validated-query.json").read_bytes()) == fixture["query"]
        else:
            checks["no_graph_result_released"] = not (case / "result.json").exists()
            checks["no_validated_graph_fabricated"] = not (case / "validated-query.json").exists()
        if fixture["status"] in ("HOST_REJECTED", "SKIPPED"):
            checks["no_tool_output_fabricated"] = not (case / "tool.stdout").exists() and not (case / "tool.stderr").exists()
        checks["artifact_hashes"] = all(
            hashlib.sha256((case / path).read_bytes()).hexdigest() == info["sha256"]
            and len((case / path).read_bytes()) == info["bytes"]
            for path, info in receipt["artifacts"].items())
        rows.append({"case": name, "selection": "Director A fixture; not a model-selected query",
                     "observed_status": receipt["status"], "checks": checks, "passed": all(checks.values())})
    report = {"schema": "scarlett.graph-tool-host-replay/1", "query_selection": "Director A",
              "scope": "Executed host integration controls; no model inference, autonomous query selection, or independent graph oracle",
              "source_sha256": {str(RUNNER): hashlib.sha256(RUNNER.read_bytes()).hexdigest(),
                                  "harness/graph_tool_runner/replay.py": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
              "cases": rows, "passed": all(row["passed"] for row in rows)}
    (out / "replay-results.json").write_bytes(encoded(report))
    print(json.dumps({"passed": report["passed"], "cases": len(rows), "query_selection": "Director A fixtures"}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
