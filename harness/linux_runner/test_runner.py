"""Independent, loopback-only controls for the Linux transport/artifact contract.

Every endpoint in this file is synthetic. These tests do not measure a model,
validate a mathematical answer, or authenticate a historical execution.
"""

from contextlib import contextmanager
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest


RUNNER = Path(__file__).with_name("runner.py")
PROBLEM = (
    "% Synthetic transport fixture: alpha α; preserve CRLF.\r\n"
    "\\documentclass{article}\r\n"
    "\\begin{document}\r\n"
    "For every integer $n$, prove that $n(n-1)$ is even.\r\n"
    "\\end{document}\r\n"
).encode("utf-8")
ANSWER = " \r\n\\text{Synthetic answer: café — α}\r\n\ttrailing space  \n"
USAGE = {
    "prompt_tokens": 31,
    "completion_tokens": 17,
    "total_tokens": 48,
    "prompt_tokens_details": {"cached_tokens": 7},
    "fixture_extension": {"reported": True},
}
TOKEN = "synthetic-test-token-not-a-real-credential"


def response_bytes(content=ANSWER, finish_reason="stop", usage=USAGE):
    """Use deliberate outer whitespace; raw-body preservation is observable."""
    value = {
        "id": "synthetic-fixture",
        "object": "chat.completion",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": content},
                     "finish_reason": finish_reason}],
    }
    if usage is not MISSING:
        value["usage"] = usage
    return (" \n" + json.dumps(value, ensure_ascii=False, indent=2) + "\r\n").encode("utf-8")


MISSING = object()


@contextmanager
def synthetic_endpoint(body=None, status=200, delay=0.0, redirect=False, wire_response=None):
    """Capture sent bytes and emulate a single local HTTP service."""
    if body is None:
        body = response_bytes()
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            requests.append({"path": self.path, "body": raw,
                             "authorization": self.headers.get("Authorization")})
            if delay:
                time.sleep(delay)
            if wire_response is not None:
                # Send deliberately invalid framing without HTTPServer repairing it.
                self.wfile.write(wire_response)
                self.wfile.flush()
                self.close_connection = True
                return
            code = 302 if redirect and self.path == "/redirect" else status
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            if code == 302:
                self.send_header("Location", "/capture")
            self.send_header("Content-Length", str(len(body)))
            try:
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                # A timed-out client has legitimately stopped receiving.
                pass

        def do_GET(self):
            # urllib's default 302 handling would change POST into GET.
            requests.append({"path": self.path, "body": b"",
                             "authorization": self.headers.get("Authorization")})
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    worker = threading.Thread(target=lambda: server.serve_forever(poll_interval=0.01),
                              daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}", requests
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=2)


class LinuxRunnerContract(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="scarlett-linux-runner-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.problem = self.root / "input.tex"
        self.problem.write_bytes(PROBLEM)
        self.output = self.root / "run"

    def invoke(self, endpoint, *, timeout=2.0, output=None, token=False, seed=None):
        command = [sys.executable, "-B", str(RUNNER), "--problem", str(self.problem),
                   "--endpoint", endpoint, "--model", "fixture", "--out",
                   str(output or self.output), "--evidence-kind", "synthetic",
                   "--socket-timeout-seconds", str(timeout), "--max-tokens", "512",
                   "--temperature", "0"]
        if seed is not None:
            command += ["--seed", str(seed)]
        environment = os.environ.copy()
        if token:
            command += ["--token-env", "SCARLETT_SYNTHETIC_TEST_TOKEN"]
            environment["SCARLETT_SYNTHETIC_TEST_TOKEN"] = TOKEN
        return subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              env=environment, timeout=10, check=False)

    def receipt(self, output=None):
        return json.loads(((output or self.output) / "run.json").read_text("utf-8"))

    def assert_error(self, result, kind, output=None):
        self.assertEqual(result.returncode, 2, result.stderr.decode("utf-8", "replace"))
        receipt = self.receipt(output)
        self.assertEqual(receipt["status"], kind)
        self.assertEqual(receipt["error"]["kind"], kind)
        self.assertFalse(((output or self.output) / "answer.txt").exists())
        return receipt

    def test_exact_input_answer_usage_and_raw_http_bytes(self):
        raw = response_bytes()
        with synthetic_endpoint(raw) as (endpoint, requests):
            result = self.invoke(endpoint + "/complete")
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        receipt = self.receipt()
        self.assertEqual(receipt["status"], "COMPLETED")
        self.assertEqual(receipt["evidence_kind"], "synthetic")
        self.assertEqual(receipt["http_status"], 200)
        self.assertEqual(receipt["finish_reason"], "stop")
        self.assertIs(receipt["usage_present"], True)
        self.assertGreaterEqual(receipt["request_elapsed_seconds"], 0)
        self.assertEqual(len(requests), 1)
        self.assertEqual((self.output / "problem.tex").read_bytes(), PROBLEM)
        self.assertEqual((self.output / "request.json").read_bytes(), requests[0]["body"])
        request = json.loads(requests[0]["body"])
        self.assertEqual(request["messages"], [{"role": "user", "content": PROBLEM.decode("utf-8")}])
        self.assertEqual(request["model"], "fixture")
        self.assertEqual(request["max_tokens"], 512)
        self.assertEqual(request["temperature"], 0)
        self.assertEqual(request["n"], 1)
        self.assertIs(request["stream"], False)
        self.assertNotIn("seed", request)
        self.assertEqual((self.output / "response.body").read_bytes(), raw)
        self.assertEqual((self.output / "answer.txt").read_bytes(), ANSWER.encode("utf-8"))
        self.assertEqual(json.loads((self.output / "usage.json").read_text("utf-8")), USAGE)
        for name in ("problem.tex", "request.json", "response.body", "answer.txt", "usage.json"):
            with self.subTest(artifact=name):
                data = (self.output / name).read_bytes()
                self.assertEqual(receipt["artifacts"][name]["bytes"], len(data))
                self.assertEqual(receipt["artifacts"][name]["sha256"], hashlib.sha256(data).hexdigest())

    def test_explicit_seed_is_preserved_in_request(self):
        with synthetic_endpoint() as (endpoint, requests):
            result = self.invoke(endpoint + "/seeded", seed=17)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(len(requests), 1)
        request = json.loads(requests[0]["body"])
        self.assertEqual(request["seed"], 17)
        self.assertIs(type(request["seed"]), int)
        self.assertEqual((self.output / "request.json").read_bytes(), requests[0]["body"])

    def test_invalid_seed_stops_before_http(self):
        for index, seed in enumerate((-1, 2147483648)):
            with self.subTest(seed=seed):
                output = self.root / f"invalid-seed-{index}"
                with synthetic_endpoint() as (endpoint, requests):
                    result = self.invoke(endpoint + "/unused", seed=seed, output=output)
                self.assert_error(result, "INPUT_ERROR", output)
                self.assertEqual(requests, [])

    def test_length_cutoff_preserves_answer_as_incomplete(self):
        raw = response_bytes(finish_reason="length")
        with synthetic_endpoint(raw) as (endpoint, requests):
            result = self.invoke(endpoint + "/length")
        self.assertEqual(result.returncode, 3, result.stderr.decode("utf-8", "replace"))
        receipt = self.receipt()
        self.assertEqual(receipt["status"], "INCOMPLETE")
        self.assertEqual(receipt["finish_reason"], "length")
        self.assertEqual((self.output / "response.body").read_bytes(), raw)
        self.assertEqual((self.output / "answer.txt").read_bytes(), ANSWER.encode("utf-8"))
        self.assertEqual(len(requests), 1)

    def test_http_error_is_recorded_without_retry(self):
        raw = b'{"error":{"type":"synthetic_rate_limit","message":"fixture only"}}\r\n'
        with synthetic_endpoint(raw, status=429) as (endpoint, requests):
            result = self.invoke(endpoint + "/error")
        receipt = self.assert_error(result, "HTTP_ERROR")
        self.assertEqual(receipt["http_status"], 429)
        self.assertEqual((self.output / "response.body").read_bytes(), raw)
        self.assertEqual(len(requests), 1)

    def test_partial_or_other_success_status_is_not_completion(self):
        raw = response_bytes()
        for code in (206, 201):
            with self.subTest(status=code):
                output = self.root / f"http-{code}"
                with synthetic_endpoint(raw, status=code) as (endpoint, requests):
                    result = self.invoke(endpoint + "/unexpected-status", output=output)
                receipt = self.assert_error(result, "HTTP_ERROR", output)
                self.assertEqual(receipt["http_status"], code)
                self.assertEqual((output / "response.body").read_bytes(), raw)
                self.assertEqual(len(requests), 1)

    def test_socket_timeout_is_recorded(self):
        with synthetic_endpoint(delay=0.4) as (endpoint, requests):
            result = self.invoke(endpoint + "/delay", timeout=0.05)
        receipt = self.assert_error(result, "TIMEOUT")
        self.assertGreaterEqual(receipt["request_elapsed_seconds"], 0)
        self.assertEqual(len(requests), 1)

    def test_malformed_json_preserves_received_body(self):
        raw = b'This is a synthetic non-JSON response.\r\n'
        with synthetic_endpoint(raw) as (endpoint, requests):
            result = self.invoke(endpoint + "/malformed")
        self.assert_error(result, "INVALID_RESPONSE")
        self.assertEqual((self.output / "response.body").read_bytes(), raw)
        self.assertEqual(len(requests), 1)

    def test_missing_or_nonstring_answer_is_not_invented(self):
        cases = [
            {"choices": []},
            {"choices": [{"finish_reason": "stop", "message": {}}]},
            {"choices": [{"finish_reason": "stop", "message": {"content": ["wrong type"]}}]},
        ]
        for index, value in enumerate(cases):
            with self.subTest(case=index):
                raw = json.dumps(value).encode("utf-8")
                output = self.root / f"bad-answer-{index}"
                with synthetic_endpoint(raw) as (endpoint, requests):
                    result = self.invoke(endpoint + "/wrong-answer", output=output)
                self.assert_error(result, "INVALID_RESPONSE", output)
                self.assertEqual((output / "response.body").read_bytes(), raw)
                self.assertEqual(len(requests), 1)

    def test_missing_usage_remains_unavailable(self):
        raw = response_bytes(usage=MISSING)
        with synthetic_endpoint(raw) as (endpoint, _requests):
            result = self.invoke(endpoint + "/missing-usage")
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertIs(self.receipt()["usage_present"], False)
        self.assertIsNone(json.loads((self.output / "usage.json").read_text("utf-8")))
        self.assertEqual((self.output / "response.body").read_bytes(), raw)

    def test_existing_output_is_unchanged_and_no_request_is_sent(self):
        self.output.mkdir()
        sentinel = self.output / "sentinel.bin"
        sentinel.write_bytes(b"existing output must survive\x00\xff")
        before = {p.name: p.read_bytes() for p in self.output.iterdir()}
        with synthetic_endpoint() as (endpoint, requests):
            result = self.invoke(endpoint + "/unused")
        self.assertEqual(result.returncode, 2)
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, before)
        self.assertEqual(requests, [])

    def test_bearer_token_is_sent_but_not_persisted(self):
        with synthetic_endpoint() as (endpoint, requests):
            result = self.invoke(endpoint + "/authenticated", token=True)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0]["authorization"], "Bearer " + TOKEN)
        for file in self.output.rglob("*"):
            if file.is_file():
                self.assertNotIn(TOKEN.encode(), file.read_bytes(), str(file))
        self.assertNotIn(TOKEN.encode(), result.stdout + result.stderr)

    def test_redirect_does_not_forward_request_or_token(self):
        with synthetic_endpoint(redirect=True) as (endpoint, requests):
            result = self.invoke(endpoint + "/redirect", token=True)
        receipt = self.assert_error(result, "HTTP_ERROR")
        self.assertEqual(receipt["http_status"], 302)
        self.assertEqual([r["path"] for r in requests], ["/redirect"])
        self.assertEqual(requests[0]["authorization"], "Bearer " + TOKEN)

    def test_connection_failure_is_recorded(self):
        # Keep a port bound but not listening, avoiding a race with another server.
        with socket.socket() as unavailable:
            unavailable.bind(("127.0.0.1", 0))
            endpoint = f"http://127.0.0.1:{unavailable.getsockname()[1]}/unavailable"
            result = self.invoke(endpoint)
        self.assert_error(result, "TRANSPORT_ERROR")

    def test_malformed_chunk_preserves_observable_partial_body(self):
        partial = b"hello"
        wire = (b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n"
                b"Connection: close\r\n\r\n5\r\n" + partial + b"\r\nZZ\r\n")
        with synthetic_endpoint(wire_response=wire) as (endpoint, requests):
            result = self.invoke(endpoint + "/bad-chunk")
        receipt = self.assert_error(result, "TRANSPORT_ERROR")
        self.assertEqual(receipt["exit_code"], result.returncode)
        self.assertIs(receipt["response_complete"], False)
        self.assertEqual(receipt["http_status"], 200)
        self.assertEqual((self.output / "response.body").read_bytes(), partial)
        self.assertEqual(receipt["artifacts"]["response.body"]["bytes"], len(partial))
        self.assertEqual(receipt["artifacts"]["response.body"]["sha256"],
                         hashlib.sha256(partial).hexdigest())
        self.assertEqual(len(requests), 1)

    def test_premature_content_length_eof_is_not_a_complete_response(self):
        valid_json_body = response_bytes()
        cases = [
            ("plain-length", b'{"partial":true}', b"99"),
            # The HTTP parser accepts surrounding optional whitespace. A valid
            # JSON payload must still fail if the declared body is incomplete.
            ("whitespace-length", valid_json_body,
             b" \t" + str(len(valid_json_body) + 20).encode("ascii") + b" \t"),
        ]
        for name, partial, declared_length in cases:
            with self.subTest(case=name):
                output = self.root / name
                wire = (b"HTTP/1.1 200 OK\r\nContent-Length: " + declared_length +
                        b"\r\nConnection: close\r\n\r\n" + partial)
                with synthetic_endpoint(wire_response=wire) as (endpoint, requests):
                    result = self.invoke(endpoint + "/short-body", output=output)
                receipt = self.assert_error(result, "TRANSPORT_ERROR", output)
                self.assertEqual(receipt["exit_code"], result.returncode)
                self.assertIs(receipt["response_complete"], False)
                self.assertEqual(receipt["http_status"], 200)
                self.assertEqual((output / "response.body").read_bytes(), partial)
                self.assertEqual(receipt["artifacts"]["response.body"]["bytes"], len(partial))
                self.assertEqual(receipt["artifacts"]["response.body"]["sha256"],
                                 hashlib.sha256(partial).hexdigest())
                self.assertEqual(len(requests), 1)

    def test_duplicate_or_comma_content_lengths_are_rejected(self):
        raw = response_bytes()
        length = str(len(raw)).encode("ascii")
        larger = str(len(raw) + 1).encode("ascii")
        cases = [
            ("conflicting", b"Content-Length: " + length + b"\r\ncontent-length: " + larger),
            ("identical", b"Content-Length: " + length + b"\r\nContent-Length: " + length),
            ("joined-conflict", b"Content-Length: " + length + b", " + larger),
            ("joined-identical", b"Content-Length: " + length + b", " + length),
        ]
        for name, headers in cases:
            with self.subTest(case=name):
                output = self.root / name
                wire = b"HTTP/1.1 200 OK\r\n" + headers + b"\r\nConnection: close\r\n\r\n" + raw
                with synthetic_endpoint(wire_response=wire) as (endpoint, requests):
                    result = self.invoke(endpoint + "/ambiguous-length", output=output)
                receipt = self.assert_error(result, "TRANSPORT_ERROR", output)
                self.assertIs(receipt["response_complete"], False)
                self.assertEqual((output / "response.body").read_bytes(), raw)
                self.assertEqual(len(requests), 1)

    def test_invalid_content_length_is_rejected(self):
        raw = response_bytes()
        for index, value in enumerate((b"", b"+" + str(len(raw)).encode("ascii"),
                                       b"-1", b"NaN", b"1.0", b"0x10", b"\xb2")):
            with self.subTest(value=value):
                output = self.root / f"invalid-length-{index}"
                wire = (b"HTTP/1.1 200 OK\r\nContent-Length: " + value +
                        b"\r\nConnection: close\r\n\r\n" + raw)
                with synthetic_endpoint(wire_response=wire) as (endpoint, requests):
                    result = self.invoke(endpoint + "/invalid-length", output=output)
                receipt = self.assert_error(result, "TRANSPORT_ERROR", output)
                self.assertIs(receipt["response_complete"], False)
                self.assertEqual((output / "response.body").read_bytes(), raw)
                self.assertEqual(len(requests), 1)

    def test_transfer_encoding_conflicts_or_unsupported_codings_are_rejected(self):
        raw = response_bytes()
        chunked = f"{len(raw):x}\r\n".encode("ascii") + raw + b"\r\n0\r\n\r\n"
        cases = [
            ("te-and-length", b"Transfer-Encoding: chunked\r\nContent-Length: " +
             str(len(raw)).encode("ascii"), chunked),
            ("duplicate-te", b"Transfer-Encoding: chunked\r\nTransfer-Encoding: chunked", chunked),
            ("combined-te", b"Transfer-Encoding: gzip, chunked", raw),
            ("unsupported-te", b"Transfer-Encoding: gzip", raw),
        ]
        for name, headers, body in cases:
            with self.subTest(case=name):
                output = self.root / name
                wire = b"HTTP/1.1 200 OK\r\n" + headers + b"\r\nConnection: close\r\n\r\n" + body
                with synthetic_endpoint(wire_response=wire) as (endpoint, requests):
                    result = self.invoke(endpoint + "/ambiguous-framing", output=output)
                receipt = self.assert_error(result, "TRANSPORT_ERROR", output)
                self.assertIs(receipt["response_complete"], False)
                self.assertEqual((output / "response.body").read_bytes(), raw)
                self.assertEqual(len(requests), 1)

    def test_supported_success_framing_preserves_complete_body(self):
        raw = response_bytes()
        cases = [
            ("whitespace-length", b"Content-Length: \t000" + str(len(raw)).encode("ascii") + b" \t\r\n", raw),
            ("chunked", b"Transfer-Encoding: chunked\r\n",
             f"{len(raw):x}\r\n".encode("ascii") + raw + b"\r\n0\r\n\r\n"),
            ("close-delimited", b"", raw),
        ]
        for name, headers, body in cases:
            with self.subTest(case=name):
                output = self.root / name
                wire = b"HTTP/1.1 200 OK\r\n" + headers + b"Connection: close\r\n\r\n" + body
                with synthetic_endpoint(wire_response=wire) as (endpoint, requests):
                    result = self.invoke(endpoint + "/valid-framing", output=output)
                self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
                receipt = self.receipt(output)
                self.assertEqual(receipt["status"], "COMPLETED")
                self.assertIs(receipt["response_complete"], True)
                self.assertEqual((output / "response.body").read_bytes(), raw)
                self.assertEqual((output / "answer.txt").read_bytes(), ANSWER.encode("utf-8"))
                self.assertEqual(len(requests), 1)

    def test_invalid_http_status_line_is_recorded(self):
        wire = b"NOT-HTTP synthetic-status\r\nContent-Length: 3\r\n\r\nbad"
        with synthetic_endpoint(wire_response=wire) as (endpoint, requests):
            result = self.invoke(endpoint + "/bad-status")
        receipt = self.assert_error(result, "TRANSPORT_ERROR")
        self.assertEqual(receipt["exit_code"], result.returncode)
        self.assertIs(receipt["response_complete"], False)
        self.assertIsNone(receipt["http_status"])
        # http.client rejects the status line before exposing an HTTP body.
        self.assertFalse((self.output / "response.body").exists())
        self.assertEqual(len(requests), 1)

    def test_invalid_utf8_input_stops_before_http(self):
        self.problem.write_bytes(b"\xff\xfe not UTF-8")
        with synthetic_endpoint() as (endpoint, requests):
            result = self.invoke(endpoint + "/unused")
        self.assert_error(result, "INPUT_ERROR")
        self.assertEqual(requests, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
