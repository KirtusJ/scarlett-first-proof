#!/usr/bin/env python3
"""Recorded E v2: ten E1 calls, E2 filters the same candidates, E0 is constant."""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
from urllib.parse import urlsplit
import uuid


ROOT = Path(__file__).resolve().parents[2]
IDS = tuple(f"prob-{i:03d}" for i in range(1, 11))
SPLITTER_SHA = "d3e89dc3b896ebf8c9b49425840644f094cf327ac0adf887b746399480f45fcf"
TRANSPORT_SHA = "a4919474d24236403740e719b7ee23844ed4ec59aa797abaed42c0fc85dd20d7"
RENDERER_SHA = "b6eacff224f6cb761c8339efc61ac3a2e23786e18973172a17d68b1611c14633"
LIVE_INPUT_SHA = "d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9"
LIVE_PROMPT_SHA = "c413599b61a82f0ff12263efdc56b1251ab3dd4aa3dc0f7f4807c0bcc34ea910"
LIVE_TEMPLATE_SHA = "5139a6d8c2d879f191b9db16d5962031cdc00b0928863e0208a34a018fc5f079"
LIVE_NONCLAIM_SHA = "dd7755673d82b12e235a206b8f4ffdfa2d8fecdc99e5b790eb27b0acd653e544"
LIVE_ARMS = {
    "E0": "Constant comparator. No model. Releases nonclaim.tex for every problem.",
    "E1": "One call per problem with the rendered message. The decoded answer is the candidate. E1 submits every candidate unedited.",
    "E2": "Release gate v1 applied to E1's sealed candidates. There is no second model call, so E2 differs from E1 only by filtering. A candidate is released only if a deterministic check recorded in the run settles the problem's whole claim; otherwise nonclaim.tex is released. No such check exists for these ten problems, so E2 is expected to equal E0. Model self-review never authorizes a release.",
}


class BatchFailure(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise BatchFailure(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def info(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def write_json(path, value, *, atomic=False):
    target = path.with_name(path.name + ".tmp") if atomic else path
    target.write_bytes(json_bytes(value))
    if atomic:
        os.replace(target, path)


def read_bounded(path, limit):
    require(path.is_file(), "Required input or dependency is not a regular file")
    with path.open("rb") as source:
        raw = source.read(limit + 1)
    require(len(raw) <= limit, "Required input or dependency exceeds its byte limit")
    return raw


def unique_members(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "Duplicate JSON member")
        value[key] = item
    return value


def finite_float(text):
    value = float(text)
    require(math.isfinite(value), "Non-finite JSON value")
    return value


def reject_constant(_text):
    raise BatchFailure("Non-finite JSON value")


def decode_json(raw):
    text = raw.decode("utf-8")
    depth, quoted, escaped = 0, False, False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in "[{":
            depth += 1
            require(depth <= 32, "JSON nesting exceeds the host limit")
        elif char in "]}":
            depth -= 1
    return json.loads(text, object_pairs_hook=unique_members,
                      parse_float=finite_float, parse_constant=reject_constant)


def keys(value, expected, label):
    require(isinstance(value, dict) and set(value) == set(expected), "Unsupported " + label + " fields")


def is_hash(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def positive_number(value, maximum):
    return type(value) in (int, float) and 0 < value <= maximum and math.isfinite(value)


def validate_launch(launch, protocol, endpoint):
    keys(launch, ("schema", "evidence_kind", "protocol_commit", "protocol_sha256",
                  "render_manifest_sha256", "model", "preflight", "c_key_commitment",
                  "d_custody", "per_problem_timeout_seconds", "heartbeat_seconds",
                  "socket_timeout_seconds", "max_response_bytes"), "launch")
    require(launch["schema"] == "scarlett.e-launch/1", "Unsupported launch schema")
    kind = launch["evidence_kind"]
    require(kind in ("model", "synthetic"), "Unsupported evidence kind")
    for name in ("protocol_sha256", "render_manifest_sha256"):
        require(is_hash(launch[name]), "Invalid launch digest")
    keys(launch["model"], ("request_alias", "response_alias", "weights_manifest_sha256", "runtime_identity", "runtime_sha256"), "model")
    require(all(nonempty(launch["model"][name]) for name in ("request_alias", "response_alias", "runtime_identity")), "Missing model/runtime declaration")
    require(is_hash(launch["model"]["weights_manifest_sha256"]) and is_hash(launch["model"]["runtime_sha256"]),
            "Invalid weights manifest or runtime digest declaration")
    keys(launch["preflight"], ("sha256", "reference", "prompt_tokens"), "preflight")
    require(is_hash(launch["preflight"]["sha256"]) and nonempty(launch["preflight"]["reference"]), "Missing B preflight binding")
    counts = launch["preflight"]["prompt_tokens"]
    keys(counts, IDS, "prompt count")
    require(all(type(value) is int and value >= 0 for value in counts.values()), "Invalid prompt token count")
    keys(launch["c_key_commitment"], ("experiment", "sha256", "reference"), "C commitment")
    commitment = launch["c_key_commitment"]
    require(commitment["experiment"] == "E" and is_hash(commitment["sha256"])
            and nonempty(commitment["reference"]), "An E-specific C commitment is required")
    keys(launch["d_custody"], ("reference", "package_commitment_sha256", "restricted_channel"), "D custody")
    require(nonempty(launch["d_custody"]["reference"])
            and is_hash(launch["d_custody"]["package_commitment_sha256"])
            and nonempty(launch["d_custody"]["restricted_channel"]), "D's sealed package and restricted handoff declarations are required")
    keys(protocol["arms"], ("E0", "E1", "E2"), "E v2 arm")
    require(isinstance(protocol.get("revision"), str) and protocol["revision"].startswith("v2"), "E v2 protocol is required")
    total = launch["per_problem_timeout_seconds"]
    require(positive_number(total, 86400), "Total deadline must be positive and at most one day")
    require(positive_number(launch["heartbeat_seconds"], min(total, 60))
            and launch["heartbeat_seconds"] >= 0.01, "Heartbeat interval is outside the host bounds")
    require(positive_number(launch["socket_timeout_seconds"], total), "Socket timeout exceeds the total deadline")
    require(type(launch["max_response_bytes"]) is int and 1 <= launch["max_response_bytes"] <= 64 * 1024 * 1024,
            "Response byte cap is outside the host bounds")
    settings = protocol["model"]
    context, cap = settings["context_tokens"], settings["max_generated_tokens_per_problem"]
    require(type(context) is int and type(cap) is int and 1 <= cap <= context <= 2147483647,
            "Protocol context and generation limits are not frozen or exceed host integer bounds")
    require(type(settings["seed"]) is int and settings["seed"] == 17, "E requires seed 17")
    require(type(settings["temperature"]) in (int, float) and settings["temperature"] == 0, "E requires temperature 0")
    require(settings["runtime"] == launch["model"]["runtime_identity"], "Runtime declaration differs from protocol")
    require(all(count + cap <= context for count in counts.values()), "A rendered prompt plus reserve exceeds the context")
    url = urlsplit(endpoint)
    require(url.scheme in ("http", "https") and url.hostname and url.username is None
            and url.password is None and not url.query and not url.fragment
            and (url.port is None or 1 <= url.port <= 65535), "Unsupported endpoint URL")
    if kind == "synthetic":
        require(launch["protocol_commit"] is None, "Synthetic fixtures do not carry a live freeze commit")
        require(url.scheme == "http", "Synthetic fixtures require loopback HTTP")
        try:
            loopback = ipaddress.ip_address(url.hostname).is_loopback
        except ValueError:
            loopback = False
        require(loopback, "Synthetic fixtures require a literal loopback endpoint")
    else:
        require(isinstance(launch["protocol_commit"], str)
                and re.fullmatch(r"[0-9a-f]{40}", launch["protocol_commit"]), "A full protocol freeze commit is required")
        require(protocol["input_sha256"] == LIVE_INPUT_SHA
                and protocol["prompt"]["file_sha256"] == LIVE_PROMPT_SHA
                and protocol["prompt"]["template_sha256"] == LIVE_TEMPLATE_SHA
                and protocol["nonclaim_sha256"] == LIVE_NONCLAIM_SHA, "Model launch differs from the deposited E data/prompt/gate")
        require(protocol["arms"] == LIVE_ARMS and settings.get("retrieval") == "None. E1 and E2 run with no network, search or tool access from the model.",
                "Model launch differs from the deposited E v2 arm/retrieval contract")


def verify_git_freeze(directory, commit, source_bytes):
    result = subprocess.run(["git", "-C", str(directory), "rev-parse", "--show-toplevel"],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5)
    require(result.returncode == 0, "Model protocol must be in its Git repository")
    repository = Path(result.stdout.decode("utf-8").strip()).resolve()
    for name in ("protocol.json", "render.py", "nonclaim.tex"):
        relative = (directory / name).resolve().relative_to(repository).as_posix()
        result = subprocess.run(["git", "-C", str(repository), "show", f"{commit}:{relative}"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5)
        require(result.returncode == 0 and result.stdout == source_bytes[name], "Protocol source does not match its declared Git freeze")


def import_file(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare(args, out, receipt):
    raw = {
        "launch.json": read_bounded(args.launch, 1024 * 1024),
        "preflight.source": read_bounded(args.preflight, 4 * 1024 * 1024),
        "input.json": read_bounded(args.input, 16 * 1024 * 1024),
        "prompt.txt": read_bounded(args.prompt, 4 * 1024 * 1024),
    }
    source = {name: read_bounded(args.protocol_dir / name, 1024 * 1024)
              for name in ("protocol.json", "render.py", "nonclaim.tex")}
    source["transport.py"] = read_bounded(args.transport, 1024 * 1024)
    source["split.py"] = read_bounded(args.splitter, 1024 * 1024)
    require(digest(source["transport.py"]) == TRANSPORT_SHA, "Transport source differs from the reviewed HTTP/seed pin")
    require(digest(source["split.py"]) == SPLITTER_SHA, "Splitter source differs from the reviewed pin")
    require(digest(source["render.py"]) == RENDERER_SHA, "Renderer differs from the lead's deposited source")
    launch, protocol = decode_json(raw["launch.json"]), decode_json(source["protocol.json"])
    validate_launch(launch, protocol, args.endpoint)
    require(digest(source["protocol.json"]) == launch["protocol_sha256"], "Protocol digest mismatch")
    require(digest(raw["preflight.source"]) == launch["preflight"]["sha256"], "B preflight source digest mismatch")
    require(digest(raw["input.json"]) == protocol["input_sha256"], "Input digest mismatch")
    require(digest(raw["prompt.txt"]) == protocol["prompt"]["file_sha256"], "Prompt digest mismatch")
    require(digest(source["nonclaim.tex"]) == protocol["nonclaim_sha256"], "Nonclaim digest mismatch")
    if launch["evidence_kind"] == "model":
        verify_git_freeze(args.protocol_dir, launch["protocol_commit"], source)
    (out / "inputs").mkdir()
    (out / "sources").mkdir()
    for name, content in raw.items():
        (out / "inputs" / name).write_bytes(content)
    for name, content in source.items():
        (out / "sources" / name).write_bytes(content)
    receipt["input_artifacts"] = {"inputs/" + name: info(content) for name, content in raw.items()}
    receipt["source_artifacts"] = {"sources/" + name: info(content) for name, content in source.items()}
    receipt["evidence_kind"] = launch["evidence_kind"]
    receipt["launch"] = launch
    bridge = import_file(out / "sources/split.py", "e_batch_bridge")
    records = bridge.validate_records(bridge.decode_input(raw["input.json"]))
    command = [sys.executable, "-I", "-B", str(out / "sources/render.py"), "--input",
               str(out / "inputs/input.json"), "--prompt", str(out / "inputs/prompt.txt"),
               "--out", str(out / "renders")]
    started = time.monotonic()
    rendered = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
    (out / "render.stdout.txt").write_bytes(rendered.stdout)
    (out / "render.stderr.txt").write_bytes(rendered.stderr)
    write_json(out / "render-execution.json", {"command": command, "returncode": rendered.returncode,
        "elapsed_seconds": time.monotonic() - started, "stdout": info(rendered.stdout), "stderr": info(rendered.stderr)})
    require(rendered.returncode == 0, "The pinned renderer did not complete")
    manifest_raw = read_bounded(out / "renders/renders.json", 1024 * 1024)
    require(digest(manifest_raw) == launch["render_manifest_sha256"], "Rendered manifest differs from the launch pin")
    manifest = decode_json(manifest_raw)
    keys(manifest, ("input_sha256", "prompt_file_sha256", "template_sha256", "messages"), "render manifest")
    renderer = import_file(out / "sources/render.py", "e_batch_renderer")
    template = renderer.template_from(raw["prompt.txt"])
    require(digest(template.encode("utf-8")) == protocol["prompt"]["template_sha256"], "Template digest mismatch")
    require(manifest["input_sha256"] == protocol["input_sha256"]
            and manifest["prompt_file_sha256"] == protocol["prompt"]["file_sha256"]
            and manifest["template_sha256"] == protocol["prompt"]["template_sha256"], "Renderer receipt input binding mismatch")
    keys(manifest["messages"], IDS, "rendered message inventory")
    messages = {}
    for problem_id, content in records:
        message_raw = read_bounded(out / "renders" / (problem_id + ".json"), 20 * 1024 * 1024)
        expected = {"messages": [{"role": "user", "content": template.replace("[Question]", content.decode("utf-8"))}]}
        require(digest(message_raw) == manifest["messages"][problem_id]
                and decode_json(message_raw) == expected, "Rendered message content or digest mismatch")
        messages[problem_id] = expected["messages"]
    receipt["render_manifest"] = info(manifest_raw)
    receipt["model_identity_scope"] = "Launch-declared model weights/runtime; endpoint-reported model label is checked, not remote weight attestation"
    return launch, protocol, messages, source["nonclaim.tex"]


def heartbeat(out, receipt, started):
    receipt["heartbeat_sequence"] += 1
    write_json(out / "progress.json", {"schema": "scarlett.e-progress/1", "batch_id": receipt["batch_id"],
        "status": receipt["status"], "updated_at_utc": utc_now(), "elapsed_seconds": time.monotonic() - started,
        "heartbeat_sequence": receipt["heartbeat_sequence"], "expected_trials": 10,
        "trials": [{key: trial[key] for key in ("trial_id", "problem_id", "arm", "status")} for trial in receipt["trials"]]}, atomic=True)


def execute_transport(command, call, launch, tick):
    started = time.monotonic()
    execution = {"command": command, "pid": None, "returncode": None, "timeout": False,
                 "process_group_killed": False, "child_reaped": False, "started_at_utc": utc_now()}
    process = None
    try:
        with (call / "stdout.txt").open("wb") as stdout, (call / "stderr.txt").open("wb") as stderr:
            process = subprocess.Popen(command, stdout=stdout, stderr=stderr, start_new_session=True)
            execution["pid"] = process.pid
            deadline = started + launch["per_problem_timeout_seconds"]
            while True:
                tick()
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    execution["timeout"] = True
                    if process.poll() is None:
                        os.killpg(process.pid, signal.SIGKILL)
                        execution["process_group_killed"] = True
                    break
                try:
                    process.wait(timeout=min(remaining, launch["heartbeat_seconds"]))
                    # Completion must be observed within the absolute deadline,
                    # even if wait returns after a scheduling delay.
                    if time.monotonic() > deadline:
                        execution["timeout"] = True
                    break
                except subprocess.TimeoutExpired:
                    pass
    finally:
        if process is not None:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                execution["process_group_killed"] = True
            execution["returncode"] = process.wait(timeout=5)
            execution["child_reaped"] = True
        execution["finished_at_utc"] = utc_now()
        execution["elapsed_seconds"] = time.monotonic() - started
        execution["streams"] = {name: info((call / name).read_bytes()) for name in ("stdout.txt", "stderr.txt") if (call / name).is_file()}
        write_json(call / "execution.json", execution)
    return execution


def validate_call(call, expected_request, launch, protocol, problem_id, seen_run_ids, seen_response_ids):
    directory = call / "transport"
    receipt_raw = read_bounded(directory / "run.json", 1024 * 1024)
    child = decode_json(receipt_raw)
    announced = decode_json(read_bounded(call / "stdout.txt", 8192))
    keys(announced, ("status", "run_id", "receipt"), "transport completion announcement")
    require(announced["run_id"] == child["run_id"] and announced["status"] == child["status"]
            and announced["receipt"] == str(directory / "run.json"),
            "Transport receipt does not match the actual child's completion announcement")
    require(child["schema"] == "scarlett.first-proof.linux-runner/1"
            and child["runner_sha256"] == TRANSPORT_SHA, "Unexpected transport receipt/source")
    require(child["response_complete"] is True and child["http_status"] == 200
            and child["attempts"] == 1 and child["automatic_retries"] == 0, "Transport did not complete exactly one HTTP200 request")
    require(child["evidence_kind"] == launch["evidence_kind"], "Transport evidence label mismatch")
    transport_id = child["run_id"]
    require(isinstance(transport_id, str) and str(uuid.UUID(transport_id)) == transport_id
            and transport_id not in seen_run_ids, "Missing, invalid or reused transport identity")
    keys(child["artifacts"], ("problem.tex", "request.json", "response.body", "answer.txt", "usage.json"), "transport artifact")
    artifacts = {}
    for name, declared in child["artifacts"].items():
        raw = read_bounded(directory / name, max(launch["max_response_bytes"] + 1, 20 * 1024 * 1024))
        require(info(raw) == declared, "Transport artifact bytes disagree with its receipt")
        artifacts[name] = raw
    require(artifacts["request.json"] == expected_request, "Actual request differs from the frozen E construction")
    request = decode_json(expected_request)
    require(artifacts["problem.tex"] == request["messages"][0]["content"].encode("utf-8"), "Rendered content and child input differ")
    response = decode_json(artifacts["response.body"])
    require(len(artifacts["response.body"]) <= launch["max_response_bytes"], "Captured response exceeds the frozen byte cap")
    require(isinstance(response, dict), "Response must be an object")
    response_id = response.get("id")
    require(nonempty(response_id) and response_id not in seen_response_ids, "Missing or reused response ID")
    require(response.get("model") == launch["model"]["response_alias"], "Response model differs from the declared alias")
    choices = response.get("choices")
    require(isinstance(choices, list) and len(choices) == 1 and isinstance(choices[0], dict), "Expected one response choice")
    choice = choices[0]
    require(type(choice.get("index")) is int and choice["index"] == 0, "Unexpected response choice index")
    message, finish = choice.get("message"), choice.get("finish_reason")
    require(isinstance(message, dict) and message.get("role") == "assistant"
            and isinstance(message.get("content"), str)
            and message.get("tool_calls") is None and message.get("function_call") is None,
            "Unsupported response message")
    require(finish in ("stop", "length"), "Unsupported response termination reason")
    require(artifacts["answer.txt"] == message["content"].encode("utf-8"), "Child answer differs from the raw response content")
    usage = response.get("usage")
    require(isinstance(usage, dict), "Token usage is required for E")
    counts = [usage.get(name) for name in ("prompt_tokens", "completion_tokens", "total_tokens")]
    require(all(type(value) is int and value >= 0 for value in counts), "Token counts must be nonnegative integers")
    prompt_count, generated, total = counts
    settings = protocol["model"]
    require(total == prompt_count + generated and generated <= settings["max_generated_tokens_per_problem"]
            and total <= settings["context_tokens"]
            and prompt_count == launch["preflight"]["prompt_tokens"][problem_id], "Token usage arithmetic, reserve or preflight mismatch")
    details = usage.get("prompt_tokens_details")
    if details is not None:
        require(isinstance(details, dict), "Invalid prompt token details")
        cached = details.get("cached_tokens")
        if cached is not None:
            require(type(cached) is int and 0 <= cached <= prompt_count, "Invalid cached token count")
    require(child["usage_present"] is True and decode_json(artifacts["usage.json"]) == usage, "Usage artifact differs from raw response")
    expected_exit = 0 if finish == "stop" else 3
    require(child["finish_reason"] == finish and child["exit_code"] == expected_exit
            and child["status"] == ("COMPLETED" if finish == "stop" else "INCOMPLETE"), "Transport status does not match response termination")
    duration = child["request_elapsed_seconds"]
    require(type(duration) in (int, float) and 0 <= duration <= launch["per_problem_timeout_seconds"]
            and math.isfinite(duration), "Invalid request wall time")
    seen_run_ids.add(transport_id)
    seen_response_ids.add(response_id)
    return {"transport_run_id": transport_id, "transport_receipt": info(receipt_raw),
        "response_id": response_id, "finish_reason": finish, "reported_usage": usage,
        "request_elapsed_seconds": duration, "request_sha256": digest(artifacts["request.json"]),
        "response_sha256": digest(artifacts["response.body"]), "draft": info(artifacts["answer.txt"]),
        "expected_exit": expected_exit}, artifacts["answer.txt"]


def run(args):
    out = args.out.resolve()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError:
        print("Output directory must be new and writable; nothing was overwritten.", file=sys.stderr)
        return 2
    started = time.monotonic()
    batch_id = str(uuid.uuid4())
    receipt = {"schema": "scarlett.e-batch-runner/1", "batch_id": batch_id,
        "started_at_utc": utc_now(), "status": "PREPARING", "evidence_kind": None,
        "supervisor_sha256": digest(Path(__file__).read_bytes()), "python": sys.version,
        "protocol_shape": "E v2: ten E1 calls; E2 uses the same candidates; E0 makes no calls",
        "heartbeat_sequence": 0, "transport_processes_started": 0, "automatic_retries": 0,
        "additional_model_calls": {"E2": 0, "E0": 0}, "e0_outputs": [],
        "usage_scope": "Endpoint-reported token counts; not independently measured billing or server compute",
        "server_cancellation": "Not independently observed; stop scheduling after an operational failure",
        "mathematical_correctness": "NOT_ASSESSED", "error": None,
        "trials": [{"trial_id": str(uuid.uuid4()), "batch_id": batch_id, "problem_id": problem_id,
                    "arm": "E1", "status": "NOT_RUN", "outputs": {}} for problem_id in IDS]}
    exit_code = 2
    current = None
    try:
        require(os.name == "posix", "This process-group supervisor requires Linux/POSIX")
        heartbeat(out, receipt, started)
        launch, protocol, messages, nonclaim = prepare(args, out, receipt)
        receipt["status"] = "RUNNING"
        (out / "calls").mkdir()
        for arm in ("E0", "E1", "E2"):
            (out / arm).mkdir()
        # E0 is independent of generation. A failed E1 run does not erase this
        # completed constant comparator or manufacture answers for other arms.
        for trial in receipt["trials"]:
            path = out / "E0" / (trial["problem_id"] + ".tex")
            path.write_bytes(nonclaim)
            trial["outputs"]["E0"] = {"path": path.relative_to(out).as_posix(), **info(nonclaim)}
            receipt["e0_outputs"].append({"problem_id": trial["problem_id"], **trial["outputs"]["E0"]})
            trial["derived_arms"] = {"E0": {"additional_model_calls": 0}}
        seen_run_ids, seen_response_ids = set(), set()
        for trial in receipt["trials"]:
            current = trial
            problem_id, arm = trial["problem_id"], trial["arm"]
            trial["status"] = "RUNNING"
            call = out / "calls" / f"{problem_id}-{arm}"
            call.mkdir()
            trial["evidence_path"] = call.relative_to(out).as_posix()
            body = {"model": launch["model"]["request_alias"], "messages": messages[problem_id],
                    "stream": False, "n": 1, "max_tokens": protocol["model"]["max_generated_tokens_per_problem"],
                    "temperature": float(protocol["model"]["temperature"]), "seed": protocol["model"]["seed"]}
            expected_request = json.dumps(body, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
            (call / "expected-request.json").write_bytes(expected_request)
            (call / "message.txt").write_bytes(messages[problem_id][0]["content"].encode("utf-8"))
            command = [sys.executable, "-I", "-B", str(out / "sources/transport.py"), "--problem", str(call / "message.txt"),
                "--endpoint", args.endpoint, "--model", launch["model"]["request_alias"], "--out", str(call / "transport"),
                "--evidence-kind", launch["evidence_kind"], "--socket-timeout-seconds", str(launch["socket_timeout_seconds"]),
                "--max-tokens", str(body["max_tokens"]), "--temperature", str(body["temperature"]),
                "--seed", str(body["seed"]), "--max-response-bytes", str(launch["max_response_bytes"])]
            if args.token_env:
                command += ["--token-env", args.token_env]
            receipt["transport_processes_started"] += 1
            execution = execute_transport(command, call, launch, lambda: heartbeat(out, receipt, started))
            trial["execution"] = execution
            if execution["timeout"]:
                trial["status"] = receipt["status"] = "TIMEOUT"
                exit_code = 124
                raise BatchFailure("Total per-problem client deadline expired; server cancellation unknown")
            require(execution["returncode"] in (0, 3), "Transport failed operationally; batch stopped without retry")
            details, answer = validate_call(call, expected_request, launch, protocol, problem_id, seen_run_ids, seen_response_ids)
            require(execution["returncode"] == details.pop("expected_exit"), "Actual process exit differs from the bound receipt")
            trial.update(details)
            candidate = {"schema": "scarlett.e-candidate-commitment/1", "batch_id": batch_id,
                "trial_id": trial["trial_id"], "problem_id": problem_id,
                "transport_run_id": trial["transport_run_id"], "response_id": trial["response_id"],
                "candidate": {"path": (call / "transport/answer.txt").relative_to(out).as_posix(), **info(answer)},
                "sealed_at_utc": utc_now()}
            candidate_raw = json_bytes(candidate)
            (call / "candidate.json").write_bytes(candidate_raw)
            trial["candidate_sha256"] = digest(answer)
            trial["candidate_commitment"] = {"path": (call / "candidate.json").relative_to(out).as_posix(), **info(candidate_raw)}
            # The candidate's byte commitment is recorded before either release.
            # Gate v1 has no supplied whole-claim checker and cannot open.
            for output_arm, released in (("E1", answer), ("E2", nonclaim)):
                output = out / output_arm / (problem_id + ".tex")
                output.write_bytes(released)
                trial["outputs"][output_arm] = {"path": output.relative_to(out).as_posix(), **info(released)}
            trial["gate"] = {"version": 1, "decision": "NONCLAIM",
                "reason": "No whole-claim deterministic checker is supplied; same E1 candidate withheld"}
            trial["derived_arms"]["E2"] = {"source_trial_id": trial["trial_id"], "candidate_sha256": digest(answer), "additional_model_calls": 0}
            trial["status"] = "COMPLETED" if details["finish_reason"] == "stop" else "INCOMPLETE"
            write_json(call / "trial.json", trial)
            heartbeat(out, receipt, started)
            current = None
        receipt["status"] = "COMPLETED"
        exit_code = 0
    except (BatchFailure, OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError, subprocess.SubprocessError) as exc:
        if receipt["status"] != "TIMEOUT":
            receipt["status"] = "PRECONDITION_FAILED" if receipt["status"] == "PREPARING" else "FAILED"
        if current is not None and current["status"] == "RUNNING":
            current["status"] = "FAILED"
        receipt["error"] = {"kind": type(exc).__name__, "message": str(exc) if isinstance(exc, BatchFailure) else "Preparation, artifact or response contract failed"}
    except KeyboardInterrupt:
        receipt["status"] = "INTERRUPTED"
        if current is not None:
            current["status"] = "INTERRUPTED"
        receipt["error"] = {"kind": "KeyboardInterrupt", "message": "Client interrupted; no retry"}
        exit_code = 130
    finally:
        if current is not None and "evidence_path" in current:
            write_json(out / current["evidence_path"] / "trial.json", current)
        receipt["finished_at_utc"] = utc_now()
        receipt["elapsed_seconds"] = time.monotonic() - started
        receipt["exit_code"] = exit_code
        receipt["completed_trials"] = sum(t["status"] in ("COMPLETED", "INCOMPLETE") for t in receipt["trials"])
        receipt["length_finishes"] = sum(t.get("finish_reason") == "length" for t in receipt["trials"])
        receipt["not_run_trials"] = sum(t["status"] == "NOT_RUN" for t in receipt["trials"])
        e1_complete = sum("E1" in trial["outputs"] for trial in receipt["trials"])
        e2_complete = sum("E2" in trial["outputs"] for trial in receipt["trials"])
        candidate_count = sum("candidate_sha256" in trial for trial in receipt["trials"])
        receipt["candidate_count"] = candidate_count
        e0_complete = len(receipt["e0_outputs"])
        receipt["arm_accounting"] = {
            "E1": {"released_candidate_count": e1_complete, "withheld_candidate_count": 0,
                   "constant_nonclaim_count": 0, "unresolved_count": 10 - e1_complete},
            "E2": {"released_candidate_count": 0, "withheld_candidate_count": e2_complete,
                   "constant_nonclaim_count": e2_complete, "unresolved_count": 10 - e2_complete},
            "E0": {"released_candidate_count": 0, "withheld_candidate_count": 0,
                   "constant_nonclaim_count": e0_complete, "unresolved_count": 10 - e0_complete},
        }
        for accounting in receipt["arm_accounting"].values():
            accounting.update(mean_correctness=None, valid_proof_retention=None, false_releases=None)
        receipt["grading_status"] = "NOT_GRADED; calibration and blind grades are separate. Null is not zero."
        inventory = {"schema": "scarlett.e-candidate-inventory/1", "batch_id": batch_id,
            "complete": candidate_count == 10, "candidates": [{"problem_id": t["problem_id"],
                "trial_id": t["trial_id"], "sha256": t["candidate_sha256"],
                "commitment": t["candidate_commitment"]} for t in receipt["trials"] if "candidate_sha256" in t]}
        inventory_raw = json_bytes(inventory)
        (out / "candidates.json").write_bytes(inventory_raw)
        receipt["candidate_inventory"] = {"path": "candidates.json", **info(inventory_raw)}
        heartbeat(out, receipt, started)
        write_json(out / "run.json", receipt, atomic=True)
    print(json.dumps({"status": receipt["status"], "batch_id": batch_id, "completed_trials": receipt["completed_trials"],
                      "receipt": str(out / "run.json")}))
    return exit_code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("/data/input/input.json"))
    parser.add_argument("--prompt", type=Path, required=True)
    parser.add_argument("--protocol-dir", type=Path, required=True)
    parser.add_argument("--launch", type=Path, required=True)
    parser.add_argument("--preflight", type=Path, required=True)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--out", type=Path, default=Path("/data/output"))
    parser.add_argument("--transport", type=Path, default=ROOT / "harness/linux_runner/runner.py")
    parser.add_argument("--splitter", type=Path, default=ROOT / "harness/batch_input/split.py")
    parser.add_argument("--token-env")
    return run(parser.parse_args())


if __name__ == "__main__":
    sys.exit(main())
