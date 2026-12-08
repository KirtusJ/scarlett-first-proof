#!/usr/bin/env python3
"""Execute a labelled synthetic endpoint rehearsal; no model is loaded or called."""

import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import threading
import time


ROOT = Path(__file__).resolve().parents[2]
RUNNER = Path("harness/linux_runner/runner.py")
PROBLEM = "% SYNTHETIC transport fixture — no benchmark input.\r\n\\documentclass{article}\r\n\\begin{document}\r\nRecord this input exactly.\r\n\\end{document}\r\n"
ANSWER = "\r\n  SYNTHETIC answer — π ≠ 0.\r\nNo model inference or proof assessment occurred.\t\n"
USAGE = {"prompt_tokens": 17, "completion_tokens": 23, "total_tokens": 40}


def write_json(path, value):
    path.write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def fixture_body(reason):
    return json.dumps({"id": "synthetic-fixture", "choices": [
        {"index": 0, "message": {"role": "assistant", "content": ANSWER}, "finish_reason": reason}
    ], "usage": USAGE}, ensure_ascii=False, indent=2).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New directory; run from the repository root")
    args = parser.parse_args()
    if Path.cwd().resolve() != ROOT:
        parser.error("Run from the repository root")
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    (out / "fixture-problem.tex").write_bytes(PROBLEM.encode("utf-8"))
    fixtures = {
        "success": (200, fixture_body("stop"), 0.0, "COMPLETED", 0),
        "incomplete": (200, fixture_body("length"), 0.0, "INCOMPLETE", 3),
        "http-error": (429, b'{"error":{"message":"SYNTHETIC rate limit"}}', 0.0, "HTTP_ERROR", 2),
        "timeout": (200, fixture_body("stop"), 0.25, "TIMEOUT", 2),
    }
    request_counts = {name: 0 for name in fixtures}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *unused):
            pass

        def do_POST(self):
            name = self.path.removeprefix("/")
            if name not in fixtures:
                self.send_error(404)
                return
            request_counts[name] += 1
            request = self.rfile.read(int(self.headers["Content-Length"]))
            (out / name / "endpoint-request.body").write_bytes(request)
            code, body, delay, _, _ = fixtures[name]
            time.sleep(delay)
            try:
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    records = []
    try:
        for name, (_, expected_body, _, status, code) in fixtures.items():
            case = out / name
            command = [sys.executable, "-B", str(RUNNER), "--problem", str(out / "fixture-problem.tex"),
                       "--endpoint", f"http://127.0.0.1:{server.server_port}/{name}",
                       "--model", "synthetic-fixture", "--out", str(case),
                       "--evidence-kind", "synthetic", "--socket-timeout-seconds", "0.05",
                       "--max-tokens", "512", "--temperature", "0"]
            result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
            write_json(case / "execution.json", {"cwd": "repository root", "command": command,
                       "exit_code": result.returncode, "stdout": result.stdout.decode("utf-8"),
                       "stderr": result.stderr.decode("utf-8")})
            receipt = json.loads((case / "run.json").read_bytes())
            checks = {"status": receipt["status"] == status, "exit_code": result.returncode == code,
                      "synthetic_label": receipt["evidence_kind"] == "synthetic",
                      "single_request": request_counts[name] == 1,
                      "wire_request": (case / "endpoint-request.body").read_bytes() == (case / "request.json").read_bytes(),
                      "problem_bytes": (case / "problem.tex").read_bytes() == PROBLEM.encode("utf-8")}
            if name != "timeout":
                checks["raw_response"] = (case / "response.body").read_bytes() == expected_body
            if name in ("success", "incomplete"):
                checks["untouched_answer"] = (case / "answer.txt").read_bytes() == ANSWER.encode("utf-8")
                checks["reported_usage"] = json.loads((case / "usage.json").read_bytes()) == USAGE
            else:
                checks["no_invented_answer"] = not (case / "answer.txt").exists()
            checks["artifact_hashes"] = all(
                hashlib.sha256((case / file).read_bytes()).hexdigest() == info["sha256"]
                and len((case / file).read_bytes()) == info["bytes"]
                for file, info in receipt["artifacts"].items())
            records.append({"case": name, "observed_status": receipt["status"],
                            "observed_exit_code": result.returncode, "checks": checks,
                            "passed": all(checks.values())})
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
    report = {"schema": "scarlett.first-proof.synthetic-replay/1", "evidence_kind": "synthetic",
              "scope": "Local HTTP and artifact handling; no model inference, proof result, or model performance measurement",
              "python": sys.version, "source_sha256": {
                  str(RUNNER): hashlib.sha256(RUNNER.read_bytes()).hexdigest(),
                  "harness/linux_runner/replay.py": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
              "cases": records, "passed": all(row["passed"] for row in records)}
    write_json(out / "replay-results.json", report)
    print(json.dumps({"passed": report["passed"], "cases": len(records), "evidence_kind": "synthetic"}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
