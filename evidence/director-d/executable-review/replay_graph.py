"""Observe the pinned graph inspector on explicitly director-selected controls.

No model is called. Historical files stay unchanged. Graph counts are also
recomputed with a separate bitmask dynamic program; this is finite preflight.
"""
import argparse
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import uuid

PIN = "f3ba1065e2b6ccfc7c81d1ba2ea72ab5f58f872d"
BASE = "cases/unique-matching/executable-review/"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON key: " + key)
            result[key] = value
        return result
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs)


def independent_graph(query):
    if type(query) is not dict or set(query) != {"n", "edges"}:
        raise ValueError("Expected n and edges")
    n, edges = query["n"], query["edges"]
    if type(n) is not int or not 1 <= n <= 6 or type(edges) is not list or len(edges) > n*n:
        raise ValueError("Invalid size/list")
    adjacency = [set() for _ in range(n)]
    for edge in edges:
        if type(edge) is not list or len(edge) != 2 or any(type(i) is not int or not 0 <= i < n for i in edge):
            raise ValueError("Invalid endpoint")
        i, j = edge
        if j in adjacency[i]:
            raise ValueError("Duplicate edge")
        adjacency[i].add(j)

    @lru_cache(None)
    def count(left, used):
        if left == n:
            return 1
        return sum(count(left+1, used | (1 << right))
                   for right in adjacency[left] if not used & (1 << right))

    total, example, used = count(0, 0), [], 0
    if total:
        for left in range(n):
            for right in sorted(adjacency[left]):
                if not used & (1 << right) and count(left+1, used | (1 << right)):
                    example.append(right)
                    used |= 1 << right
                    break
    return dict(left_degrees=[len(row) for row in adjacency],
                right_degrees=[sum(j in row for row in adjacency) for j in range(n)],
                perfect_matching_count=total, example_matching=example if total else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--commit", default=PIN)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.commit) or args.output.exists():
        raise ValueError("Supply an exact commit and a new output directory")
    def blob(path):
        return subprocess.check_output(["git", "-C", str(args.repo), "show", args.commit + ":" + path])
    source = blob(BASE + "graph_tool.py")
    preflight_bytes = blob(BASE + "preflight.json")
    fixtures_bytes = blob(BASE + "fixtures.json")
    fixtures = json.loads(fixtures_bytes)
    if sha(source) != fixtures["tool"]["sha256"]:
        raise ValueError("Pinned source differs from frozen fixture digest")
    for key in ("candidate_x", "candidate_y"):
        if sha(blob(BASE + fixtures[key]["path"])) != fixtures[key]["sha256"]:
            raise ValueError("Candidate fixture mismatch")
    if sha(blob("cases/unique-matching/comparison/problem.tex")) != fixtures["problem"]["sha256"]:
        raise ValueError("Problem fixture mismatch")
    args.output.mkdir(parents=True)
    run_id = str(uuid.uuid4())
    encode = lambda q: (json.dumps(q, sort_keys=True, separators=(",", ":")) + "\n").encode()
    controls = [dict(name="g1-" + x["preflight"], raw=encode(x["query"]),
                     source="G1-deposited preflight, newly invoked by D",
                     expected_exit=x["exit"], expected_result=x["result"])
                for x in json.loads(preflight_bytes)]
    controls.extend([
        dict(name="valid-nondiscriminating", raw=encode({"n":2,"edges":[[0,0],[1,1]]}),
             expected_exit=0, source="D-selected: does not falsify the equal-halves claim when matching size is even"),
        dict(name="same-result-query-a", raw=encode({"n":3,"edges":[[0,0],[1,1],[2,2],[0,1],[1,2],[2,0]]}),
             expected_exit=0, source="D-selected input/attempt binding control"),
        dict(name="same-result-query-b", raw=encode({"n":3,"edges":[[0,0],[1,1],[2,2],[0,2],[1,0],[2,1]]}),
             expected_exit=0, source="D-selected input/attempt binding control"),
        dict(name="invalid-boolean-n", raw=encode({"n":True,"edges":[[0,0]]}),
             expected_exit=2, expected_result={"error":"Each part must have 1 through 6 vertices"},
             source="D-selected semantic invalid-input control"),
        dict(name="invalid-boolean-endpoint", raw=encode({"n":1,"edges":[[False,0]]}),
             expected_exit=2, expected_result={"error":"Invalid endpoint"},
             source="D-selected semantic invalid-input control"),
        dict(name="duplicate-json-key", raw=b'{"n":1,"n":2,"edges":[[0,0]]}\n',
             expected_exit=0, source="D-selected raw-parser ambiguity control; last n wins in the pinned tool"),
        dict(name="deep-json", raw=b"["*2000+b"0"+b"]"*2000+b"\n",
             expected_exit=2, expected_result={"error":"Expected exactly n and edges"},
             source="D-selected deep-array control; observed Python 3.12 parser accepts it and graph schema rejects it"),
        dict(name="oversize-whitespace", raw=b" "*5000+encode({"n":1,"edges":[[0,0]]}),
             expected_exit=0, source="D-selected demonstration that raw input has no 4096-byte cap")
    ])
    records = []
    with tempfile.TemporaryDirectory(prefix="director-d-graph-source-") as tmp:
        tool = Path(tmp) / "graph_tool.py"
        tool.write_bytes(source)
        for case in controls:
            out = args.output / case["name"]
            out.mkdir()
            raw = case["raw"]
            (out/"stdin.bin").write_bytes(raw)
            query, validated_query, reference, parse_error = None, None, None, None
            try:
                query = strict_json(raw)
                reference = independent_graph(query)
                validated_query = query
            except (ValueError, TypeError, RecursionError) as exc:
                parse_error = type(exc).__name__ + ": " + str(exc)
            command = [sys.executable, "-I", "-B", str(tool)]
            invocation_id = str(uuid.uuid4())
            started = datetime.now(timezone.utc).isoformat()
            clock = time.monotonic()
            timed_out, invoked, execution_error = False, True, None
            try:
                process = subprocess.run(command, input=raw, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5)
                stdout, stderr, exit_code = process.stdout, process.stderr, process.returncode
            except subprocess.TimeoutExpired as exc:
                stdout, stderr, exit_code = exc.stdout or b"", exc.stderr or b"", None
                timed_out = True
                execution_error = "TimeoutExpired: subprocess.run killed and waited; actual child exit unavailable"
            except OSError as exc:
                stdout, stderr, exit_code, invoked = b"", b"", None, False
                execution_error = type(exc).__name__ + ": " + str(exc)
            elapsed = time.monotonic() - clock
            (out/"stdout.bin").write_bytes(stdout)
            (out/"stderr.bin").write_bytes(stderr)
            try:
                result = strict_json(stdout)
            except (ValueError, UnicodeError, RecursionError):
                result = None
            expectation = invoked and not timed_out and exit_code == case["expected_exit"]
            if "expected_result" in case:
                expectation = expectation and result == case["expected_result"]
            if reference is not None:
                expectation = expectation and result == reference and exit_code == 0
            if case["name"] == "duplicate-json-key":
                expectation = expectation and result == independent_graph({"n":2,"edges":[[0,0]]})
            if case["name"] == "deep-json":
                expectation = expectation and not stderr
            receipt = dict(run_id=run_id, invocation_id=invocation_id, case=case["name"],
                           query_origin=case["source"], model_selected_query=False,
                           tool_commit=args.commit, tool_source_sha256=sha(source),
                           interpreter=sys.executable,
                           interpreter_sha256=sha(Path(sys.executable).resolve().read_bytes()),
                           argv=command, started_utc=started, elapsed_seconds=elapsed,
                           stdin_bytes=len(raw), stdin_sha256=sha(raw),
                           stdout_bytes=len(stdout), stdout_sha256=sha(stdout),
                           stderr_bytes=len(stderr), stderr_sha256=sha(stderr),
                           actual_process_invoked=invoked, exit=exit_code, timed_out=timed_out,
                           execution_error=execution_error,
                           parsed_input_type=type(query).__name__ if query is not None else None,
                           independently_validated_input=validated_query, reference_error=parse_error,
                           independently_computed_result=reference, observed_result=result,
                           expected_exit=case["expected_exit"], expectation_met=expectation,
                           scope="New local tool observation; not a historical or model-selected tool execution.")
            (out/"receipt.json").write_text(json.dumps(receipt, indent=2)+"\n")
            records.append(receipt)
    by_name = {x["case"]:x for x in records}
    a, b = by_name["same-result-query-a"], by_name["same-result-query-b"]
    collision = dict(distinct_input_hashes=a["stdin_sha256"] != b["stdin_sha256"],
                     identical_output_hashes=a["stdout_sha256"] == b["stdout_sha256"],
                     distinct_observed_invocations=a["invocation_id"] != b["invocation_id"],
                     implication="Result content alone cannot distinguish these queries or authenticate the attempt.")
    report = dict(target_commit=args.commit, run_id=run_id, python=sys.version,
                  replay_script_sha256=sha(Path(__file__).read_bytes()),
                  source_hashes={"graph_tool.py":sha(source),"preflight.json":sha(preflight_bytes),
                                 "fixtures.json":sha(fixtures_bytes)},
                  frozen_fixture_hashes_match=True, cases=records,
                  passed=sum(x["expectation_met"] for x in records), total=len(records),
                  equal_result_different_input_control=collision, inference_calls=0,
                  model_received_result_verified=False,
                  limitations=["No model run or final model request was supplied to this preflight.",
                               "Host receipts record this local execution; hashes do not authenticate a remote principal.",
                               "The raw inspector is characterized as supplied; A owns the strict host boundary.",
                               "No finite successful graph proves the universal theorem or the soundness of a proof."])
    (args.output/"report.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps({k:report[k] for k in ("target_commit","passed","total","equal_result_different_input_control","inference_calls","model_received_result_verified")},indent=2))
    raise SystemExit(0 if report["passed"] == report["total"] and all(collision[k] for k in ("distinct_input_hashes","identical_output_hashes","distinct_observed_invocations")) else 1)


if __name__ == "__main__":
    main()
