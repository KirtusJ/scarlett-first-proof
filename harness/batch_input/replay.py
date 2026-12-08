#!/usr/bin/env python3
"""Replay a synthetic ten-file split and echo handoff through the Linux runner."""

import argparse
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time


ROOT = Path(__file__).resolve().parents[2]
SPLITTER = Path(__file__).with_name("split.py")
IDS = tuple(f"prob-{number:03d}" for number in range(1, 11))
USAGE = {"prompt_tokens": 17, "completion_tokens": 23, "total_tokens": 40}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2,
                                 allow_nan=False) + "\n").encode("utf-8"))


def relative(path):
    return os.path.relpath(path, ROOT)


def synthetic_problems():
    prefixes = ("", " \t", "\r\n", "\n ", "\t")
    suffixes = ("", "\r\n", " \t", "\n\n", "\r\n ")
    records = []
    for index, problem_id in enumerate(IDS):
        newline = "\r\n" if index % 2 == 0 else "\n"
        body = newline.join([
            f"% SYNTHETIC ECHO FIXTURE {problem_id}; no benchmark or model inference.",
            "% Unicode transport: café, α, π, →.",
            r"\documentclass{article}",
            r"\begin{document}",
            f"Record the bytes of synthetic fixture {index + 1}; no theorem is requested.",
            r"\end{document}",
        ])
        records.append({"id": problem_id,
                        "latex": prefixes[index % len(prefixes)] + body + suffixes[index % len(suffixes)]})
    return records


def execute(command, record_path):
    started = time.monotonic()
    try:
        result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=10, check=False)
        record = {"exit_code": result.returncode, "process_timeout": False,
                  "stdout": result.stdout.decode("utf-8", "replace"),
                  "stderr": result.stderr.decode("utf-8", "replace")}
    except subprocess.TimeoutExpired as exc:
        record = {"exit_code": None, "process_timeout": True,
                  "stdout": (exc.stdout or b"").decode("utf-8", "replace"),
                  "stderr": (exc.stderr or b"").decode("utf-8", "replace")}
    record.update(command=command, cwd="repository root",
                  elapsed_seconds=time.monotonic() - started)
    write_json(record_path, record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New replay directory")
    parser.add_argument("--runner", type=Path, default=ROOT / "harness/linux_runner/runner.py")
    args = parser.parse_args()
    if Path.cwd().resolve() != ROOT:
        parser.error("Run from the repository root")
    runner = args.runner.resolve()
    if not runner.is_file() or not SPLITTER.is_file():
        parser.error("Runner and splitter must exist before the replay can start")
    source_paths = {"runner": runner, "splitter": SPLITTER, "replay": Path(__file__)}
    source_before = {name: digest(path.read_bytes()) for name, path in source_paths.items()}
    out = args.out
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError:
        parser.error("Output directory must be new and writable; nothing was overwritten")

    report = {
        "schema": "scarlett.batch-input-synthetic-replay/1",
        "evidence_kind": "synthetic_echo",
        "scope": "Engineering fixture: JSON-to-file-to-HTTP-to-answer byte handoff; no model inference, theorem result, or timed batch-supervisor claim",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": sys.version,
        "runner_from_repository_root": relative(runner),
        "source_sha256_before": source_before,
        "usage_values_are_fixture_constants": True,
        "synthetic_usage": USAGE,
        "split_checks": {},
        "cases": [],
        "error": None,
        "passed": False,
    }
    server = None
    worker = None
    try:
        records = synthetic_problems()
        expected = {item["id"]: item["latex"].encode("utf-8") for item in records}
        raw_input = json.dumps({"problems": records}, ensure_ascii=False, indent=2).encode("utf-8")
        fixture = out / "fixture-input.json"
        fixture.write_bytes(raw_input)
        split_out = out / "split"
        split_command = [sys.executable, "-B", relative(SPLITTER), "--input", relative(fixture),
                         "--out", relative(split_out), "--expected-input-sha256", digest(raw_input)]
        split_execution = execute(split_command, out / "split-execution.json")
        if split_execution["exit_code"] != 0:
            raise RuntimeError("Splitter did not complete successfully")
        split_receipt = json.loads((split_out / "run.json").read_bytes())
        manifest = json.loads((split_out / "manifest.json").read_bytes())
        entries = manifest["problems"]
        report["split_checks"] = {
            "exit_code": split_execution["exit_code"] == split_receipt["exit_code"] == 0,
            "status": split_receipt["status"] == "COMPLETED",
            "ten_ordered_ids": [entry["id"] for entry in entries] == list(IDS),
            "input_bytes": (split_out / "input.json").read_bytes() == raw_input,
            "input_hash": manifest["input"]["sha256"] == digest(raw_input),
            "run_identity": manifest["run_id"] == split_receipt["run_id"],
            "file_count": split_receipt["problem_files_written"] == 10,
        }
        for entry in entries:
            problem_id = entry["id"]
            if problem_id not in expected or entry["path"] != f"problems/{problem_id}.tex":
                raise RuntimeError("Unexpected manifest ID or problem path")
            raw = (split_out / entry["path"]).read_bytes()
            report["split_checks"][problem_id] = (raw == expected[problem_id]
                and entry["bytes"] == len(raw) and entry["sha256"] == digest(raw))
        if not all(report["split_checks"].values()):
            raise RuntimeError("Split manifest or problem bytes failed their checks")

        calls = out / "calls"
        calls.mkdir()
        request_counts = {problem_id: 0 for problem_id in IDS}
        endpoint_errors = []
        lock = threading.Lock()

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *unused):
                pass

            def do_POST(self):
                problem_id = self.path.removeprefix("/")
                if problem_id not in expected:
                    self.send_error(404)
                    return
                try:
                    raw = self.rfile.read(int(self.headers["Content-Length"]))
                    with lock:
                        request_counts[problem_id] += 1
                        number = request_counts[problem_id]
                    suffix = "" if number == 1 else f"-{number:03d}"
                    case = calls / problem_id
                    (case / f"endpoint-request{suffix}.body").write_bytes(raw)
                    request = json.loads(raw.decode("utf-8"))
                    messages = request["messages"]
                    if len(messages) != 1 or messages[0]["role"] != "user" or not isinstance(messages[0]["content"], str):
                        raise ValueError("Unsupported synthetic request shape")
                    body = json.dumps({"id": "synthetic-echo-" + problem_id,
                        "fixture_kind": "synthetic_echo_no_model_inference",
                        "choices": [{"index": 0, "finish_reason": "stop",
                            "message": {"role": "assistant", "content": messages[0]["content"]}}],
                        "usage": USAGE}, ensure_ascii=False, indent=2).encode("utf-8")
                    (case / f"endpoint-response{suffix}.body").write_bytes(body)
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
                    with lock:
                        endpoint_errors.append({"id": problem_id, "error_type": type(exc).__name__})
                    try:
                        self.send_error(500, "Synthetic fixture failure")
                    except OSError:
                        pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.daemon_threads = True
        worker = threading.Thread(target=lambda: server.serve_forever(poll_interval=0.01), daemon=True)
        worker.start()
        for entry in entries:
            problem_id = entry["id"]
            case = calls / problem_id
            command = [sys.executable, "-B", relative(runner), "--problem", relative(split_out / entry["path"]),
                       "--endpoint", f"http://127.0.0.1:{server.server_port}/{problem_id}",
                       "--model", "synthetic-echo-fixture", "--out", relative(case),
                       "--evidence-kind", "synthetic", "--socket-timeout-seconds", "2",
                       "--max-tokens", "512", "--temperature", "0"]
            central_execution = out / f"{problem_id}-execution.json"
            execution = execute(command, central_execution)
            if case.is_dir():
                central_execution.rename(case / "execution.json")
            row = {"id": problem_id, "checks": {}, "passed": False, "error": None}
            try:
                receipt = json.loads((case / "run.json").read_bytes())
                request = json.loads((case / "endpoint-request.body").read_bytes())
                row["checks"] = {
                    "exit_code": execution["exit_code"] == receipt["exit_code"] == 0,
                    "status": receipt["status"] == "COMPLETED" and receipt["response_complete"],
                    "synthetic_label": receipt["evidence_kind"] == "synthetic",
                    "one_request": request_counts[problem_id] == 1,
                    "runner_input": (case / "problem.tex").read_bytes() == expected[problem_id],
                    "request_body": (case / "request.json").read_bytes() == (case / "endpoint-request.body").read_bytes(),
                    "request_content": request["messages"] == [{"role": "user", "content": expected[problem_id].decode("utf-8")}],
                    "raw_response": (case / "response.body").read_bytes() == (case / "endpoint-response.body").read_bytes(),
                    "untouched_echo_answer": (case / "answer.txt").read_bytes() == expected[problem_id],
                    "fixed_synthetic_usage": receipt["usage_present"] and json.loads((case / "usage.json").read_bytes()) == USAGE,
                    "artifact_hashes": all(digest((case / name).read_bytes()) == info["sha256"]
                        and len((case / name).read_bytes()) == info["bytes"] for name, info in receipt["artifacts"].items()),
                }
                row["passed"] = all(row["checks"].values())
            except (OSError, ValueError, KeyError, TypeError) as exc:
                row["error"] = type(exc).__name__ + ": missing or unsupported runner evidence"
            report["cases"].append(row)
        report["endpoint_errors"] = endpoint_errors
        report["passed"] = (len(report["cases"]) == 10 and all(row["passed"] for row in report["cases"])
                            and not endpoint_errors and all(report["split_checks"].values()))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        report["error"] = type(exc).__name__ + ": " + str(exc)
        report["passed"] = False
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
        if worker is not None:
            worker.join(timeout=2)
        try:
            source_after = {name: digest(path.read_bytes()) for name, path in source_paths.items()}
        except OSError:
            source_after = None
        report["source_sha256_after"] = source_after
        report["source_unchanged"] = source_before == source_after
        report["passed"] = report["passed"] and report["source_unchanged"]
        report["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(out / "replay-results.json", report)
    print(json.dumps({"passed": report["passed"], "problems": len(report["cases"]),
                      "evidence_kind": "synthetic_echo"}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
