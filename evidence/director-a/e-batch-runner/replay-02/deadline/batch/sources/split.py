#!/usr/bin/env python3
"""Split the declared Batch 3 JSON shape into ten byte-preserving LaTeX files."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import time
import uuid


IDS = tuple(f"prob-{number:03d}" for number in range(1, 11))
MAX_DEPTH = 32


class InvalidInput(ValueError):
    pass


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2,
                                 allow_nan=False) + "\n").encode("utf-8"))


def unique_members(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidInput("Duplicate JSON object member")
        result[key] = value
    return result


def reject_nonfinite(_value):
    raise InvalidInput("Non-finite JSON number")


def finite_float(text):
    value = float(text)
    if not math.isfinite(value):
        raise InvalidInput("Non-finite JSON number")
    return value


def decode_input(raw):
    try:
        text = raw.decode("utf-8")
    except UnicodeError as exc:
        raise InvalidInput("Input is not UTF-8") from exc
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
            if depth > MAX_DEPTH:
                raise InvalidInput("JSON nesting exceeds the host limit")
        elif character in "]}":
            depth -= 1
    try:
        return json.loads(text, object_pairs_hook=unique_members,
                          parse_constant=reject_nonfinite, parse_float=finite_float)
    except InvalidInput:
        raise
    except (ValueError, RecursionError) as exc:
        raise InvalidInput("Input is not supported JSON") from exc


def validate_records(value):
    if not isinstance(value, dict) or set(value) != {"problems"}:
        raise InvalidInput("Expected only a top-level problems field")
    problems = value["problems"]
    if not isinstance(problems, list) or len(problems) != len(IDS):
        raise InvalidInput("Expected exactly ten ordered problem records")
    records = []
    for index, (expected_id, entry) in enumerate(zip(IDS, problems, strict=True), start=1):
        if not isinstance(entry, dict) or set(entry) != {"id", "latex"}:
            raise InvalidInput(f"Record {index} must contain only id and latex")
        if type(entry["id"]) is not str or entry["id"] != expected_id:
            raise InvalidInput(f"Record {index} must use the ordered ID {expected_id}")
        latex = entry["latex"]
        if not isinstance(latex, str) or not latex.strip():
            raise InvalidInput(f"Record {index} must have nonempty string latex")
        try:
            content = latex.encode("utf-8")
        except UnicodeError as exc:
            raise InvalidInput(f"Record {index} latex is not UTF-8 encodable") from exc
        records.append((expected_id, content))
    return records


def run(args):
    try:
        args.out.mkdir(parents=True, exist_ok=False)
    except OSError:
        print("Output directory must be new and writable; nothing was overwritten.", file=sys.stderr)
        return 2
    out = args.out
    started = time.monotonic()
    receipt = {
        "schema": "scarlett.batch-input-split/1",
        "run_id": str(uuid.uuid4()),
        "started_at_utc": utc_now(),
        "status": "INVALID_INPUT",
        "expected_input_sha256": None,
        "input_capture": None,
        "max_input_bytes": args.max_input_bytes,
        "max_json_depth": MAX_DEPTH,
        "representation": "UTF-8 bytes of each decoded JSON latex string; no stripping, wrapping or newline conversion",
        "provenance_scope": "Caller-supplied JSON; schema and optional byte-identity check do not authenticate origin or exclude grader content",
        "format_scope": "Batch 3 compatibility shape; not a confirmed Batch 4 input requirement",
        "splitter_sha256": digest(Path(__file__).read_bytes()),
        "python": sys.version,
        "artifacts": {},
        "error": None,
    }
    exit_code = 2
    outputs = []
    try:
        if not 1 <= args.max_input_bytes <= 256 * 1024 * 1024:
            raise InvalidInput("Input byte limit must be between 1 byte and 256 MiB")
        expected = args.expected_input_sha256
        if expected is not None:
            if not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
                raise InvalidInput("Expected input digest must contain exactly 64 hexadecimal characters")
            expected = expected.lower()
            receipt["expected_input_sha256"] = expected
        try:
            with args.input.open("rb") as source:
                raw = source.read(args.max_input_bytes + 1)
        except OSError as exc:
            raise InvalidInput("Input file cannot be read") from exc
        complete = len(raw) <= args.max_input_bytes
        (out / "input.json").write_bytes(raw)
        receipt["input_capture"] = {"complete": complete, "bytes": len(raw), "sha256": digest(raw),
                                     "hash_scope": "complete input" if complete else "captured prefix only"}
        if not complete:
            raise InvalidInput("Input exceeds the byte limit; only a prefix was captured")
        if expected is not None and digest(raw) != expected:
            raise InvalidInput("Input digest differs from the supplied expected digest")
        records = validate_records(decode_input(raw))
        # Validate every record before creating any problem file.
        (out / "problems").mkdir()
        for problem_id, content in records:
            relative = f"problems/{problem_id}.tex"
            (out / relative).write_bytes(content)
            outputs.append({"id": problem_id, "path": relative, "bytes": len(content), "sha256": digest(content)})
        manifest = {
            "schema": "scarlett.batch-input-manifest/1",
            "run_id": receipt["run_id"],
            "input": {"path": "input.json", **receipt["input_capture"], "expected_sha256": expected},
            "problems": outputs,
            "representation": receipt["representation"],
            "scope": receipt["provenance_scope"],
        }
        write_json(out / "manifest.json", manifest)
        receipt["status"] = "COMPLETED"
        exit_code = 0
    except InvalidInput as exc:
        receipt["error"] = {"kind": "INVALID_INPUT", "message": str(exc)}
    except OSError:
        receipt["status"] = "IO_ERROR"
        receipt["error"] = {"kind": "IO_ERROR", "message": "Local artifact write failed; this is not a complete split"}
    finally:
        for name in ["input.json", "manifest.json"] + [f"problems/{problem_id}.tex" for problem_id in IDS]:
            path = out / name
            if path.is_file():
                content = path.read_bytes()
                receipt["artifacts"][name] = {"bytes": len(content), "sha256": digest(content)}
        receipt["problem_files_written"] = len(outputs)
        receipt["finished_at_utc"] = utc_now()
        receipt["local_elapsed_seconds"] = time.monotonic() - started
        receipt["exit_code"] = exit_code
        write_json(out / "run.json", receipt)
    print(json.dumps({"status": receipt["status"], "problems_written": len(outputs), "receipt": str(out / "run.json")}))
    return exit_code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--expected-input-sha256")
    parser.add_argument("--max-input-bytes", type=int, default=16 * 1024 * 1024)
    return run(parser.parse_args())


if __name__ == "__main__":
    sys.exit(main())
