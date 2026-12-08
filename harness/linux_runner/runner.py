#!/usr/bin/env python3
"""One recorded, non-streaming request to a configurable chat-completions endpoint."""

import argparse
from datetime import datetime, timezone
import hashlib
from http.client import HTTPException, IncompleteRead
import json
import math
import os
from pathlib import Path
import socket
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
import uuid


class RunFailure(Exception):
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2,
                                 allow_nan=False) + "\n").encode("utf-8"))


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON object member")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("Non-finite JSON constant")


def validate_response_framing(framing, count):
    lengths = framing["content_length"]
    encodings = framing["transfer_encoding"]
    if lengths and encodings:
        raise RunFailure("TRANSPORT_ERROR", "Response has both Transfer-Encoding and Content-Length")
    # This client deliberately refuses even identical repeated lengths instead
    # of relying on one parser's choice of the first or joined header value.
    if len(lengths) > 1:
        raise RunFailure("TRANSPORT_ERROR", "Response has repeated Content-Length headers")
    if encodings and (len(encodings) != 1 or encodings[0].strip(" \t").lower() != "chunked"):
        raise RunFailure("TRANSPORT_ERROR", "Response has unsupported or repeated Transfer-Encoding")
    if lengths:
        value = lengths[0].strip(" \t")
        if not value or any(char < "0" or char > "9" for char in value):
            raise RunFailure("TRANSPORT_ERROR", "Content-Length must be one ASCII decimal integer")
        try:
            expected = int(value)
        except ValueError as exc:
            raise RunFailure("TRANSPORT_ERROR", "Content-Length is outside the supported decimal range") from exc
        if count != expected:
            raise RunFailure("TRANSPORT_ERROR", "HTTP response body does not match its declared length")


def validate(args):
    try:
        url = urlsplit(args.endpoint)
        port = url.port
    except ValueError as exc:
        raise RunFailure("INPUT_ERROR", "Invalid endpoint URL") from exc
    if (url.scheme not in ("http", "https") or not url.hostname
            or url.username is not None or url.password is not None
            or url.query or url.fragment or (port is not None and port < 1)):
        raise RunFailure("INPUT_ERROR", "Use an HTTP(S) endpoint without credentials, query or fragment")
    if not args.model.strip():
        raise RunFailure("INPUT_ERROR", "Model name must be nonempty")
    if not math.isfinite(args.socket_timeout_seconds) or args.socket_timeout_seconds <= 0:
        raise RunFailure("INPUT_ERROR", "Socket timeout must be positive and finite")
    if not math.isfinite(args.temperature) or args.temperature < 0:
        raise RunFailure("INPUT_ERROR", "Temperature must be nonnegative and finite")
    if args.max_tokens < 1 or args.max_response_bytes < 1:
        raise RunFailure("INPUT_ERROR", "Token and response-byte limits must be positive")
    if args.seed is not None and (type(args.seed) is not int or not 0 <= args.seed <= 2147483647):
        raise RunFailure("INPUT_ERROR", "Seed must be an integer from 0 through 2147483647")


def run(args):
    out = args.out
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError:
        print("Output directory must be new and writable; nothing was overwritten.", file=sys.stderr)
        return 2

    started = time.monotonic()
    receipt = {
        "schema": "scarlett.first-proof.linux-runner/1",
        "run_id": str(uuid.uuid4()),
        "started_at_utc": utc_now(),
        "evidence_kind": args.evidence_kind,
        "evidence_kind_origin": "operator-declared; not authenticated",
        "status": "INPUT_ERROR",
        "http_status": None,
        "response_framing": None,
        "finish_reason": None,
        "usage_present": False,
        "usage_origin": "endpoint-reported; not independently measured",
        "request_elapsed_seconds": None,
        "request_timing_scope": "local monotonic time for HTTP open and response read",
        "socket_timeout_seconds": args.socket_timeout_seconds if math.isfinite(args.socket_timeout_seconds) else None,
        "timeout_scope": "per blocking socket operation, not a total wall-clock deadline",
        "response_complete": False,
        "attempts": 0,
        "automatic_retries": 0,
        "server_completion": "not independently observed",
        "python": sys.version,
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "artifacts": {},
        "error": None,
        "mathematical_correctness": "NOT_ASSESSED",
    }
    stage = "input"
    exit_code = 2
    try:
        validate(args)
        # Only the validated credential-free URL is written to the record.
        receipt["endpoint"] = args.endpoint
        receipt["model"] = args.model
        problem_bytes = args.problem.read_bytes()
        problem = problem_bytes.decode("utf-8")
        if not problem.strip():
            raise RunFailure("INPUT_ERROR", "Problem must be nonempty UTF-8 text")
        (out / "problem.tex").write_bytes(problem_bytes)

        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if args.token_env:
            token = os.environ.get(args.token_env)
            if not token or "\r" in token or "\n" in token:
                raise RunFailure("INPUT_ERROR", "Token environment variable is missing or invalid")
            headers["Authorization"] = "Bearer " + token
            receipt["authentication"] = {"kind": "bearer-environment", "variable": args.token_env}
        else:
            receipt["authentication"] = {"kind": "none"}
        request_payload = {
            "model": args.model,
            "messages": [{"role": "user", "content": problem}],
            "stream": False,
            "n": 1,
            "max_tokens": args.max_tokens,
            "temperature": args.temperature,
        }
        if args.seed is not None:
            request_payload["seed"] = args.seed
        request_body = json.dumps(request_payload, ensure_ascii=False, allow_nan=False,
                                  separators=(",", ":")).encode("utf-8")
        (out / "request.json").write_bytes(request_body)
        request = Request(args.endpoint, data=request_body, headers=headers, method="POST")
        # No implicit environment proxy, redirect, or automatic retry.
        opener = build_opener(ProxyHandler({}), NoRedirects())
        stage = "http"
        receipt["attempts"] = 1
        receipt["request_started_at_utc"] = utc_now()
        http_started = time.monotonic()
        try:
            try:
                response = opener.open(request, timeout=args.socket_timeout_seconds)
            except HTTPError as exc:
                response = exc
            try:
                receipt["http_status"] = response.code
                receipt["response_framing"] = {
                    "content_length": response.headers.get_all("Content-Length", []),
                    "transfer_encoding": response.headers.get_all("Transfer-Encoding", []),
                }
                count = 0
                with (out / "response.body").open("wb") as response_file:
                    while True:
                        try:
                            chunk = response.read(min(65536, args.max_response_bytes - count + 1))
                        except IncompleteRead as exc:
                            response_file.write(exc.partial)
                            raise RunFailure("TRANSPORT_ERROR", "HTTP response ended before its framing completed") from exc
                        if not chunk:
                            break
                        response_file.write(chunk)
                        count += len(chunk)
                        if count > args.max_response_bytes:
                            raise RunFailure("RESPONSE_TOO_LARGE", "Response exceeded the configured byte limit")
                # Preserve the bytes exposed by the HTTP decoder before rejecting
                # ambiguous framing. They are not claimed to be a complete body.
                validate_response_framing(receipt["response_framing"], count)
                receipt["response_complete"] = True
            finally:
                response.close()
            if receipt["http_status"] != 200:
                raise RunFailure("HTTP_ERROR", f"Endpoint returned HTTP {receipt['http_status']}")
        finally:
            receipt["request_elapsed_seconds"] = time.monotonic() - http_started
            receipt["request_finished_at_utc"] = utc_now()

        stage = "response"
        try:
            payload = json.loads((out / "response.body").read_bytes().decode("utf-8"),
                                 object_pairs_hook=unique_object, parse_constant=reject_constant)
            if not isinstance(payload, dict):
                raise ValueError("Response must be a JSON object")
            receipt["usage_present"] = "usage" in payload
            write_json(out / "usage.json", payload.get("usage"))
            choices = payload["choices"]
            if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
                raise ValueError("Expected exactly one choice")
            choice = choices[0]
            if "index" in choice and (type(choice["index"]) is not int or choice["index"] != 0):
                raise ValueError("Unexpected choice index")
            content = choice["message"]["content"]
            if not isinstance(content, str):
                raise ValueError("Expected string message content")
            finish_reason = choice.get("finish_reason")
            if finish_reason is not None and not isinstance(finish_reason, str):
                raise ValueError("Invalid finish reason")
            # No strip, newline append, newline translation, or template wrapping.
            (out / "answer.txt").write_bytes(content.encode("utf-8"))
            receipt["finish_reason"] = finish_reason
            receipt["answer_empty"] = content == ""
        except (ValueError, KeyError, TypeError, UnicodeError) as exc:
            raise RunFailure("INVALID_RESPONSE", "Response is not a supported non-streaming chat completion") from exc
        receipt["status"] = "COMPLETED" if finish_reason == "stop" else "INCOMPLETE"
        exit_code = 0 if finish_reason == "stop" else 3
    except RunFailure as exc:
        receipt["status"] = exc.kind
        receipt["error"] = {"kind": exc.kind, "message": str(exc)}
    except (TimeoutError, socket.timeout):
        receipt["status"] = "TIMEOUT"
        receipt["error"] = {"kind": "TIMEOUT", "message": "A blocking socket operation timed out"}
        receipt["server_completion"] = "UNKNOWN; client timeout does not establish server cancellation"
    except URLError as exc:
        timed_out = isinstance(exc.reason, (TimeoutError, socket.timeout))
        kind = "TIMEOUT" if timed_out else "TRANSPORT_ERROR"
        receipt["status"] = kind
        receipt["error"] = {"kind": kind, "message": "HTTP transport failed; no automatic retry"}
        receipt["server_completion"] = "UNKNOWN"
    except HTTPException:
        receipt["status"] = "TRANSPORT_ERROR"
        receipt["error"] = {"kind": "TRANSPORT_ERROR", "message": "HTTP response framing failed"}
    except (OSError, UnicodeError, ValueError):
        kind = "INPUT_ERROR" if stage == "input" else "TRANSPORT_ERROR"
        receipt["status"] = kind
        receipt["error"] = {"kind": kind, "message": "Input or local I/O failed"}
    finally:
        for name in ("problem.tex", "request.json", "response.body", "answer.txt", "usage.json"):
            path = out / name
            if path.is_file():
                data = path.read_bytes()
                receipt["artifacts"][name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        receipt["finished_at_utc"] = utc_now()
        receipt["local_elapsed_seconds"] = time.monotonic() - started
        receipt["exit_code"] = exit_code
        write_json(out / "run.json", receipt)
    print(json.dumps({"status": receipt["status"], "run_id": receipt["run_id"],
                      "receipt": str(out / "run.json")}, ensure_ascii=False))
    return exit_code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--problem", required=True, type=Path)
    parser.add_argument("--endpoint", required=True, help="Full HTTP(S) chat-completions URL")
    parser.add_argument("--model", required=True)
    parser.add_argument("--out", required=True, type=Path, help="New output directory")
    parser.add_argument("--evidence-kind", required=True, choices=("synthetic", "model"))
    parser.add_argument("--socket-timeout-seconds", type=float, default=30.0)
    parser.add_argument("--max-tokens", type=int, default=1024)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--seed", type=int, help="Optional endpoint seed, an integer from 0 through 2147483647; omitted by default")
    parser.add_argument("--max-response-bytes", type=int, default=8 * 1024 * 1024)
    parser.add_argument("--token-env", help="Bearer-token environment variable; Authorization is omitted from request metadata, raw replies are retained")
    return run(parser.parse_args())


if __name__ == "__main__":
    sys.exit(main())
