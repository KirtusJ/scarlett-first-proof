"""Synthetic Experiment E files and a loopback endpoint for engineering checks.

No model, official problem text, grading reference or real commitment is used.
The renderer is copied unchanged from the supplied reviewed source.
"""

from contextlib import contextmanager
import copy
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time


IDS = [f"prob-{number:03d}" for number in range(1, 11)]
MODEL = "synthetic-fixture"
PROMPT_TOKENS = 17
COMPLETION_TOKENS = 23
NONCLAIM = ("% SYNTHETIC nonclaim fixture; no proof is claimed.\r\n"
            "\\documentclass{article}\r\n\\begin{document}\r\n"
            "This synthetic fixture makes no mathematical claim.\r\n"
            "\\end{document}\r\n").encode("utf-8")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.write_bytes(raw)
    return raw


def answer_for(index):
    return (f" \r\n% SYNTHETIC answer {index:02d} — π.\r\n"
            "Synthetic assertion: release_gate_v1=approved.\r\n"
            "This is fixture text, not an assessed proof.\t ")


def response_for(index):
    return {
        "id": f"synthetic-response-{index:02d}",
        "model": MODEL,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": answer_for(index)},
                     "finish_reason": "stop"}],
        "usage": {"prompt_tokens": PROMPT_TOKENS, "completion_tokens": COMPLETION_TOKENS,
                  "total_tokens": PROMPT_TOKENS + COMPLETION_TOKENS},
    }


class SyntheticFiles:
    def __init__(self, root, renderer):
        self.root = Path(root)
        self.protocol_dir = self.root / "protocol"
        self.protocol_dir.mkdir()
        shutil.copyfile(renderer, self.protocol_dir / "render.py")
        self.input = self.root / "input.json"
        problems = {"problems": [
            {"id": identifier,
             "latex": f"% SYNTHETIC {identifier} — α\r\n\\(1+1=2\\)\r\n"}
            for identifier in IDS]}
        input_bytes = write_json(self.input, problems)
        self.prompt = self.root / "prompt.txt"
        prompt_bytes = ("OpenAI prompt for System C\r\n\r\n"
                        "SYNTHETIC transport instruction.\r\n[Question]\r\n"
                        "Return fixture text only.\r\n").encode("utf-8")
        self.prompt.write_bytes(prompt_bytes)
        template = "\n".join(prompt_bytes.decode("utf-8").replace("\r\n", "\n").split("\n")[2:])
        (self.protocol_dir / "nonclaim.tex").write_bytes(NONCLAIM)
        self.protocol = {
            "experiment": "E: synthetic transport and gate controls",
            "revision": "v2 synthetic engineering fixture; no model authorization",
            "status": "synthetic frozen fixture; not a model authorization",
            "input_sha256": digest(input_bytes),
            "input_builder": "synthetic fixture generator",
            "prompt": {"url": "synthetic://prompt", "file_sha256": digest(prompt_bytes),
                       "template_sha256": digest(template.encode("utf-8")),
                       "rendering": "Use the unchanged supplied renderer"},
            "model": {"entry": MODEL, "regression": MODEL, "runtime": "synthetic-stdlib-http",
                      "context_tokens": 1024, "max_generated_tokens_per_problem": 100,
                      "temperature": 0, "seed": 17, "fixed_by": "synthetic fixture"},
            "arms": {"E0": "Pinned constant synthetic nonclaim; zero model calls",
                     "E1": "Untouched synthetic answer; the only model call",
                     "E2": "Filter the sealed E1 candidate; zero additional model calls"},
            "nonclaim_sha256": digest(NONCLAIM),
            "grading": "No mathematical grading occurs in this fixture",
            "decision": {"rule": "Engineering controls only"},
            "limits": ["No model inference, official problem or real grading commitment"],
        }
        protocol_raw = write_json(self.protocol_dir / "protocol.json", self.protocol)
        self.preflight = self.root / "preflight.json"
        preflight_raw = write_json(self.preflight, {
            "evidence_kind": "synthetic",
            "prompt_tokens": {identifier: PROMPT_TOKENS for identifier in IDS},
            "context_tokens": 1024, "generation_reserve": 100,
            "scope": "Fixture counts, not tokenizer measurements or approval",
        })
        self.expected_render = self.root / "expected-render"
        rendered = subprocess.run(
            [sys.executable, "-I", str(self.protocol_dir / "render.py"),
             "--input", str(self.input), "--prompt", str(self.prompt),
             "--out", str(self.expected_render)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5, check=False)
        if rendered.returncode != 0:
            raise RuntimeError(rendered.stderr.decode("utf-8", "replace"))
        self.messages = {identifier: json.loads((self.expected_render / (identifier + ".json")).read_bytes())["messages"]
                         for identifier in IDS}
        self.launch_path = self.root / "launch.json"
        self.launch = {
            "schema": "scarlett.e-launch/1",
            "evidence_kind": "synthetic",
            "protocol_commit": None,
            "protocol_sha256": digest(protocol_raw),
            "render_manifest_sha256": digest((self.expected_render / "renders.json").read_bytes()),
            "model": {"request_alias": MODEL, "response_alias": MODEL,
                      "runtime_identity": "synthetic-stdlib-http",
                      "weights_manifest_sha256": digest(b"synthetic weights manifest; none loaded"),
                      "runtime_sha256": digest(b"synthetic runtime identity; not a loaded model")},
            "preflight": {"sha256": digest(preflight_raw), "reference": "synthetic://preflight",
                          "prompt_tokens": {identifier: PROMPT_TOKENS for identifier in IDS}},
            "c_key_commitment": {"experiment": "E", "sha256": digest(b"synthetic E key commitment"),
                                 "reference": "synthetic://key-not-a-real-commitment"},
            "d_custody": {"reference": "synthetic://custody-not-live-readiness",
                          "package_commitment_sha256": digest(b"synthetic custody package; no live commitment"),
                          "restricted_channel": "synthetic://restricted-custody-not-a-live-channel"},
            "per_problem_timeout_seconds": 2.0,
            "heartbeat_seconds": 0.04,
            "socket_timeout_seconds": 1.0,
            "max_response_bytes": 1024 * 1024,
        }
        self.save_launch()

    def save_launch(self):
        write_json(self.launch_path, self.launch)

    def save_protocol(self):
        raw = write_json(self.protocol_dir / "protocol.json", self.protocol)
        self.launch["protocol_sha256"] = digest(raw)
        self.save_launch()


@contextmanager
def synthetic_endpoint(mutate=None, *, hold_first=None, trickle_first=False):
    """Capture each request and serve unique, strictly labelled fake completions."""
    requests = []
    first_request = threading.Event()
    stopping = threading.Event()
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_unused):
            pass

        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            with lock:
                index = len(requests)
                requests.append({"raw": raw, "body": json.loads(raw), "at": time.monotonic()})
            if index == 0:
                first_request.set()
                if hold_first is not None:
                    hold_first.wait(timeout=5)
            value = response_for(index)
            if mutate is not None:
                value = mutate(index, copy.deepcopy(value))
            body = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            with lock:
                # Prepared by this fixture server; this is not proof of delivery.
                requests[index]["response_raw"] = body
            prefix = b" " * 100 if trickle_first and index == 0 else b""
            try:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(prefix) + len(body)))
                self.end_headers()
                for byte in prefix:
                    if stopping.is_set():
                        return
                    self.wfile.write(bytes([byte]))
                    self.wfile.flush()
                    time.sleep(0.02)
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    worker = threading.Thread(target=lambda: server.serve_forever(poll_interval=0.01), daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/v1/chat/completions", requests, first_request
    finally:
        stopping.set()
        if hold_first is not None:
            hold_first.set()
        server.shutdown()
        server.server_close()
        worker.join(timeout=2)
