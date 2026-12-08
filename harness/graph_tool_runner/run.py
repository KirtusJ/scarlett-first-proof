#!/usr/bin/env python3
"""Record one invocation of G1's pinned graph inspector, or an explicit skip."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid


ROOT = Path(__file__).resolve().parents[2]
INSPECTOR = ROOT / "cases/unique-matching/executable-review/graph_tool.py"
INSPECTOR_SHA256 = "934e7f4a17b40b831372e725a448caf952380753bbe848a888772077a9cdf8cd"
INSPECTOR_REVISION = "bac2d593b39386816e1ff9a1345ea353c201eabb"
MAX_QUERY_BYTES = 4096
MAX_JSON_DEPTH = 32
RESULT_FIELDS = {"left_degrees", "right_degrees", "perfect_matching_count", "example_matching"}


class HostRejected(ValueError):
    pass


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def unique_members(pairs):
    value = {}
    for key, member in pairs:
        if key in value:
            raise HostRejected("Duplicate JSON object member")
        value[key] = member
    return value


def reject_nonfinite(_value):
    raise HostRejected("Non-finite JSON number")


def finite_float(text):
    value = float(text)
    if not math.isfinite(value):
        raise HostRejected("Non-finite JSON number")
    return value


def parse_host_json(raw):
    """A transport policy, deliberately separate from G1's graph validation."""
    try:
        text = raw.decode("utf-8")
    except UnicodeError as exc:
        raise HostRejected("Query is not UTF-8") from exc
    depth, quoted, escaped = 0, False, False
    for character in text:
        if quoted:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                quoted = False
        elif character == '"':
            quoted = True
        elif character in "[{":
            depth += 1
            if depth > MAX_JSON_DEPTH:
                raise HostRejected("JSON nesting exceeds the host limit")
        elif character in "]}":
            depth -= 1
    try:
        return json.loads(text, object_pairs_hook=unique_members, parse_constant=reject_nonfinite,
                          parse_float=finite_float)
    except HostRejected:
        raise
    except (ValueError, RecursionError) as exc:
        raise HostRejected("Query is not supported JSON") from exc


def supported_result(value, query):
    """Check the result's wire shape; do not recompute graph measurements."""
    if not isinstance(value, dict) or set(value) != RESULT_FIELDS:
        return False
    n = query.get("n") if isinstance(query, dict) else None
    if type(n) is not int:
        return False
    for key in ("left_degrees", "right_degrees"):
        vector = value[key]
        if not isinstance(vector, list) or len(vector) != n or any(type(v) is not int or v < 0 for v in vector):
            return False
    if type(value["perfect_matching_count"]) is not int or value["perfect_matching_count"] < 0:
        return False
    example = value["example_matching"]
    return example is None or (isinstance(example, list) and len(example) == n
                               and all(type(v) is int and 0 <= v < n for v in example))


def run(args):
    try:
        args.out.mkdir(parents=True, exist_ok=False)
    except OSError:
        print("Output directory must be new and writable; nothing was overwritten.", file=sys.stderr)
        return 2
    out = args.out
    started = time.monotonic()
    receipt = {
        "schema": "scarlett.graph-tool-invocation/1",
        "run_id": str(uuid.uuid4()),
        "started_at_utc": utc_now(),
        "status": "HOST_REJECTED",
        "invoked": False,
        "tool_exit_code": None,
        "inspector_revision": INSPECTOR_REVISION,
        "inspector_expected_sha256": INSPECTOR_SHA256,
        "wrapper_sha256": digest(Path(__file__).read_bytes()),
        "python": sys.version,
        "host_policy": {"max_query_bytes": MAX_QUERY_BYTES, "max_json_depth": MAX_JSON_DEPTH,
                        "reject_duplicate_json_members": True, "reject_nonfinite_json": True},
        "raw_query_capture": None,
        "query_transform": "Validated JSON sorts object keys, preserves edge order; original bytes go to inspector stdin",
        "timeout_seconds": args.timeout_seconds if math.isfinite(args.timeout_seconds) else None,
        "timeout_scope": "Child communicate/wait limit; not a limit on all wrapper file I/O",
        "tool_elapsed_seconds": None,
        "termination": None,
        "artifacts": {},
        "error": None,
        "provenance_scope": "Local invocation record; not cryptographic authentication or independent graph recomputation",
    }
    exit_code = 2
    process = None
    try:
        if not math.isfinite(args.timeout_seconds) or args.timeout_seconds <= 0:
            raise HostRejected("Timeout must be positive and finite")
        if args.skip_reason is not None:
            if not args.skip_reason.strip():
                raise HostRejected("Skip reason must be nonempty")
            receipt["status"] = "SKIPPED"
            receipt["skip_reason"] = args.skip_reason
            exit_code = 3
        else:
            try:
                with args.query.open("rb") as source:
                    raw = source.read(MAX_QUERY_BYTES + 1)
            except OSError as exc:
                raise HostRejected("Query file cannot be read") from exc
            complete = len(raw) <= MAX_QUERY_BYTES
            (out / "query.raw").write_bytes(raw)
            receipt["raw_query_capture"] = {"capture_complete": complete, "bytes": len(raw),
                                             "sha256": digest(raw),
                                             "hash_scope": "complete captured input" if complete else "captured prefix only"}
            if not complete:
                raise HostRejected("Query exceeds the host byte limit; only a prefix was captured")
            query = parse_host_json(raw)
            try:
                inspector = args.inspector.read_bytes()
            except OSError as exc:
                raise HostRejected("Pinned inspector cannot be read") from exc
            receipt["inspector_observed_sha256"] = digest(inspector)
            if digest(inspector) != INSPECTOR_SHA256:
                raise HostRejected("Inspector source does not match the required pin")
            snapshot = out / "inspector.py"
            snapshot.write_bytes(inspector)
            command = [sys.executable, "-I", "-S", "-B", str(snapshot.resolve())]
            receipt["command"] = [sys.executable, "-I", "-S", "-B", "<output>/inspector.py"]
            receipt["command_path_note"] = "The final argument names the retained inspector snapshot in this output directory"
            receipt["stdin_sha256"] = digest(raw)
            receipt["tool_started_at_utc"] = utc_now()
            tool_started = time.monotonic()
            timed_out = False
            with tempfile.TemporaryDirectory(prefix="scarlett-graph-invocation-") as temporary:
                try:
                    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                               stderr=subprocess.PIPE, cwd=temporary)
                    receipt["invoked"] = True
                    try:
                        stdout, stderr = process.communicate(input=raw, timeout=args.timeout_seconds)
                    except subprocess.TimeoutExpired:
                        timed_out = True
                        try:
                            process.kill()
                        except ProcessLookupError:
                            pass
                        stdout, stderr = process.communicate()
                        receipt["termination"] = {"kill_requested": True, "wait_completed": True,
                                                  "returncode": process.returncode}
                finally:
                    if process is not None and process.poll() is None:
                        process.kill()
                        process.wait()
                    receipt["tool_elapsed_seconds"] = time.monotonic() - tool_started
                    receipt["tool_finished_at_utc"] = utc_now()
            receipt["tool_exit_code"] = process.returncode
            (out / "tool.stdout").write_bytes(stdout)
            (out / "tool.stderr").write_bytes(stderr)
            if timed_out:
                receipt["status"] = "TIMEOUT"
                receipt["error"] = {"kind": "TIMEOUT", "message": "Child exceeded the wait limit; no graph result released"}
                exit_code = 124
            else:
                try:
                    value = json.loads(stdout.decode("utf-8"), object_pairs_hook=unique_members,
                                       parse_constant=reject_nonfinite)
                except (ValueError, UnicodeError):
                    value = None
                if process.returncode == 0 and supported_result(value, query):
                    (out / "validated-query.json").write_bytes(json_bytes(query))
                    (out / "result.json").write_bytes(stdout)
                    receipt["status"] = "EXECUTED"
                    exit_code = 0
                elif (process.returncode == 2 and isinstance(value, dict)
                      and set(value) == {"error"} and isinstance(value["error"], str)):
                    receipt["status"] = "TOOL_REJECTED"
                    receipt["error"] = {"kind": "TOOL_REJECTED", "message": value["error"]}
                    exit_code = 2
                else:
                    receipt["status"] = "TOOL_ERROR"
                    receipt["error"] = {"kind": "TOOL_ERROR", "message": "Inspector exit or stdout does not satisfy its supported contract"}
                    exit_code = 4
    except HostRejected as exc:
        receipt["status"] = "HOST_REJECTED"
        receipt["error"] = {"kind": "HOST_REJECTED", "message": str(exc)}
    except OSError:
        receipt["status"] = "TOOL_ERROR"
        receipt["error"] = {"kind": "LOCAL_IO_ERROR", "message": "Local process or artifact I/O failed"}
        exit_code = 4
    finally:
        for name in ("query.raw", "inspector.py", "tool.stdout", "tool.stderr", "validated-query.json", "result.json"):
            path = out / name
            if path.is_file():
                data = path.read_bytes()
                receipt["artifacts"][name] = {"bytes": len(data), "sha256": digest(data)}
        receipt["finished_at_utc"] = utc_now()
        receipt["local_elapsed_seconds"] = time.monotonic() - started
        receipt["exit_code"] = exit_code
        (out / "run.json").write_bytes(json_bytes(receipt))
    print(json.dumps({"status": receipt["status"], "receipt": str(out / "run.json")}))
    return exit_code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--query", type=Path)
    mode.add_argument("--skip-reason")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--timeout-seconds", type=float, default=2.0)
    parser.add_argument("--inspector", type=Path, default=INSPECTOR,
                        help="Optional source location; it must match the pinned bytes")
    return run(parser.parse_args())


if __name__ == "__main__":
    sys.exit(main())
