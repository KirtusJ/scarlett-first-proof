#!/usr/bin/env python3
"""Measure local model/runtime bytes against explicitly pinned B manifests."""

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import sys
import time
import uuid


MAX_MANIFEST_BYTES = 4 * 1024 * 1024
CHUNK_BYTES = 1024 * 1024
MAX_FILE_BYTES = (1 << 63) - 2
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,254}\Z")
HASH = re.compile(r"[0-9a-fA-F]{64}\Z")


class CheckFailure(ValueError):
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind


def require(condition, kind, message):
    if not condition:
        raise CheckFailure(kind, message)


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def file_info(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def write_json(path, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(raw)
    os.replace(temporary, path)


def unique_members(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "INVALID_MANIFEST", "Duplicate JSON member")
        value[key] = item
    return value


def finite_float(text):
    value = float(text)
    require(math.isfinite(value), "INVALID_MANIFEST", "Non-finite JSON number")
    return value


def reject_constant(_text):
    raise CheckFailure("INVALID_MANIFEST", "Non-finite JSON number")


def parse_json(raw):
    try:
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
                require(depth <= 32, "INVALID_MANIFEST", "JSON nesting exceeds the host limit")
            elif char in "]}":
                depth -= 1
        return json.loads(text, object_pairs_hook=unique_members,
                          parse_float=finite_float, parse_constant=reject_constant)
    except CheckFailure:
        raise
    except (UnicodeError, ValueError, RecursionError, OverflowError) as exc:
        raise CheckFailure("INVALID_MANIFEST", "Manifest is not supported UTF-8 JSON") from exc


def valid_hash(value):
    return isinstance(value, str) and HASH.fullmatch(value) is not None


@dataclass(frozen=True)
class FileSnapshot:
    device: int
    inode: int
    size: int
    mode: int
    mtime_ns: int
    ctime_ns: int


def snapshot(value):
    # Access time is intentionally excluded: reading a file can change atime.
    return asdict(FileSnapshot(value.st_dev, value.st_ino, value.st_size,
                               value.st_mode, value.st_mtime_ns, value.st_ctime_ns))


def identity(value):
    return value["device"], value["inode"], value["mode"]


def capture_manifest(path, expected, out, kind, receipt):
    require(valid_hash(expected), "INVALID_MANIFEST", "Expected manifest digest must be 64 hexadecimal characters")
    expected = expected.lower()
    path_before = snapshot(path.lstat())
    require(stat.S_ISREG(path_before["mode"]), "INVALID_MANIFEST", "Manifest must be a regular file, not a symlink")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        before = snapshot(os.fstat(fd))
        require(stat.S_ISREG(before["mode"]), "INVALID_MANIFEST", "Opened manifest is not a regular file")
        require(path_before == before, "IDENTITY_CHANGED", "Manifest path changed before opening")
        chunks, remaining = [], MAX_MANIFEST_BYTES + 1
        while remaining:
            block = os.read(fd, min(CHUNK_BYTES, remaining))
            if not block:
                break
            chunks.append(block)
            remaining -= len(block)
        raw = b"".join(chunks)
        after = snapshot(os.fstat(fd))
    finally:
        os.close(fd)
    target = kind + "-manifest.json"
    (out / target).write_bytes(raw)
    complete = len(raw) <= MAX_MANIFEST_BYTES
    record = {"path": target, **file_info(raw), "complete": complete,
              "hash_scope": "complete manifest" if complete else "captured prefix only",
              "expected_sha256": expected, "matched": complete and digest(raw) == expected,
              "stat_before": before, "stat_after": after,
              "path_stat_before": path_before, "path_stat_after": None,
              "identity_stable": False}
    receipt["manifests"][kind] = record
    record["path_stat_after"] = snapshot(path.lstat())
    record["identity_stable"] = (path_before == before == after == record["path_stat_after"])
    require(complete, "INVALID_MANIFEST", "Manifest exceeds the byte limit; only a prefix was captured")
    require(record["identity_stable"], "IDENTITY_CHANGED", "Manifest changed while it was captured")
    require(record["matched"], "MANIFEST_DIGEST_MISMATCH", "Manifest bytes differ from the supplied pin")
    return parse_json(raw)


def expected_record(name, value):
    require(isinstance(name, str) and NAME.fullmatch(name) is not None,
            "INVALID_MANIFEST", "File names must be portable ASCII basenames without path aliases")
    require(isinstance(value, dict) and "bytes" in value and "sha256" in value,
            "INVALID_MANIFEST", "File declaration requires bytes and sha256")
    size = value["bytes"]
    require(type(size) is int and 0 <= size <= MAX_FILE_BYTES,
            "INVALID_MANIFEST", "Declared size must be a nonnegative bounded integer")
    require(valid_hash(value["sha256"]), "INVALID_MANIFEST", "Invalid file digest declaration")
    return {"file": name, "expected": {"bytes": size, "sha256": value["sha256"].lower()}}


def validate_inventories(weights, runtime):
    require(isinstance(weights, dict) and isinstance(runtime, dict), "INVALID_MANIFEST", "Manifest roots must be objects")
    require(all(isinstance(weights.get(key), str) and weights[key].strip() for key in ("model_id", "revision")),
            "INVALID_MANIFEST", "Weights require model_id and revision declarations")
    downloads = weights.get("downloads")
    require(isinstance(downloads, list) and 1 <= len(downloads) <= 128,
            "INVALID_MANIFEST", "Weights require a bounded nonempty downloads list")
    weight_records, names = [], set()
    for entry in downloads:
        require(isinstance(entry, dict) and "file" in entry, "INVALID_MANIFEST", "Weight declaration requires file")
        record = expected_record(entry["file"], entry)
        require(record["file"] not in names, "INVALID_MANIFEST", "Duplicate weight file declaration")
        names.add(record["file"])
        weight_records.append(record)
    runtime_files = runtime.get("runtime_files")
    require(isinstance(runtime_files, dict) and 1 <= len(runtime_files) <= 1024,
            "INVALID_MANIFEST", "Runtime requires a bounded nonempty runtime_files object")
    runtime_records = [expected_record(name, entry) for name, entry in runtime_files.items()]
    return weight_records, runtime_records


def open_contained(root_fd, relative):
    """Open the resolved target beneath a pinned root; do not follow raced links."""
    current = os.dup(root_fd)
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        for part in relative.parts[:-1]:
            next_fd = os.open(part, directory_flags, dir_fd=current)
            os.close(current)
            current = next_fd
        return os.open(relative.parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
                       dir_fd=current)
    finally:
        os.close(current)


def empty_result(record):
    return {**record, "status": "REJECTED", "observed": None,
            "path": {"symlink": None, "link_target": None, "resolved_relative": None},
            "stat_before": None, "stat_after": None, "target_path_stat_after": None,
            "identity_stable": False, "error": None}


def measure_file(root, root_fd, record, kind, seen_weight_objects):
    row = empty_result(record)
    fd = None
    try:
        candidate = root / record["file"]
        path_before = os.stat(record["file"], dir_fd=root_fd, follow_symlinks=False)
        row["path_stat_before"] = snapshot(path_before)
        symlink = stat.S_ISLNK(path_before.st_mode)
        row["path"]["symlink"] = symlink
        if symlink:
            row["path"]["link_target"] = os.readlink(record["file"], dir_fd=root_fd)
        require(kind != "weights" or not symlink, "PATH_REJECTED", "Weight symlinks are not accepted")
        require(symlink or stat.S_ISREG(path_before.st_mode), "PATH_REJECTED", "Declared path is not a regular file or allowed runtime alias")
        resolved = candidate.resolve(strict=True)
        require(resolved.is_relative_to(root) and resolved != root, "PATH_REJECTED", "Runtime alias escapes its declared directory")
        relative = resolved.relative_to(root)
        row["path"]["resolved_relative"] = relative.as_posix()
        fd = open_contained(root_fd, relative)
        before = os.fstat(fd)
        row["stat_before"] = snapshot(before)
        require(stat.S_ISREG(before.st_mode), "PATH_REJECTED", "Resolved target is not a regular file")
        if not symlink:
            require(snapshot(path_before) == snapshot(before), "IDENTITY_CHANGED", "Declared path changed before opening")
        if kind == "weights":
            object_id = (before.st_dev, before.st_ino)
            require(object_id not in seen_weight_objects, "PATH_REJECTED", "Distinct weight declarations alias one filesystem object")
            seen_weight_objects.add(object_id)
        hasher, count, complete = hashlib.sha256(), 0, False
        # At most one extra byte is hashed to detect an oversized/growing file.
        limit = record["expected"]["bytes"] + 1
        while count < limit:
            block = os.read(fd, min(CHUNK_BYTES, limit - count))
            if not block:
                complete = True
                break
            hasher.update(block)
            count += len(block)
        row["observed"] = {"bytes": count, "sha256": hasher.hexdigest(), "complete": complete,
                           "hash_scope": "complete file" if complete else "prefix only"}
        after = os.fstat(fd)
        row["stat_after"] = snapshot(after)
        path_after = os.stat(record["file"], dir_fd=root_fd, follow_symlinks=False)
        row["path_stat_after"] = snapshot(path_after)
        link_after = os.readlink(record["file"], dir_fd=root_fd) if stat.S_ISLNK(path_after.st_mode) else None
        resolved_after = candidate.resolve(strict=True)
        # A stable alias string must also still name the object that was read.
        target_fd = open_contained(root_fd, relative)
        try:
            row["target_path_stat_after"] = snapshot(os.fstat(target_fd))
        finally:
            os.close(target_fd)
        row["identity_stable"] = (row["stat_before"] == row["stat_after"]
            and row["target_path_stat_after"] == row["stat_after"]
            and row["path_stat_before"] == row["path_stat_after"]
            and row["path"]["link_target"] == link_after and resolved_after == resolved)
        require(row["identity_stable"], "IDENTITY_CHANGED", "File or alias changed during the observation")
        require(complete and count == record["expected"]["bytes"]
                and before.st_size == after.st_size == count
                and hasher.hexdigest() == record["expected"]["sha256"],
                "BYTE_MISMATCH", "Observed local bytes do not match the pinned declaration")
        row["status"] = "VERIFIED"
    except CheckFailure as exc:
        row["error"] = {"kind": exc.kind, "message": str(exc)}
    except (OSError, RuntimeError, ValueError) as exc:
        row["error"] = {"kind": "FILE_ERROR", "message": "Local path or file observation failed", "exception_type": type(exc).__name__}
    finally:
        if fd is not None:
            os.close(fd)
    return row


def measure_group(directory, records, kind):
    group = {"requested_path": str(directory), "resolved_path": None,
             "stat_before": None, "stat_after": None, "identity_stable": False, "error": None}
    fd, results = None, []
    try:
        root = directory.resolve(strict=True)
        group["resolved_path"] = str(root)
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        group["stat_before"] = snapshot(os.fstat(fd))
        seen_weight_objects = set()
        for record in records:
            results.append(measure_file(root, fd, record, kind, seen_weight_objects))
        group["stat_after"] = snapshot(os.fstat(fd))
        current = snapshot(root.stat())
        group["identity_stable"] = (identity(group["stat_before"]) == identity(group["stat_after"]) == identity(current)
                                    and directory.resolve(strict=True) == root)
        require(group["identity_stable"], "IDENTITY_CHANGED", "Directory identity changed during observation")
    except (CheckFailure, OSError, RuntimeError, ValueError) as exc:
        group["error"] = {"kind": exc.kind if isinstance(exc, CheckFailure) else "DIRECTORY_ERROR",
                          "message": str(exc) if isinstance(exc, CheckFailure) else "Declared local directory could not be observed"}
        if not results:
            for record in records:
                row = empty_result(record)
                row["error"] = group["error"]
                results.append(row)
    finally:
        if fd is not None:
            os.close(fd)
    return group, results


def host_observation(out):
    observation = {"platform": platform.platform(), "machine": platform.machine(),
                   "python": sys.version, "pid": os.getpid(), "cpu_count": os.cpu_count(),
                   "resource_scope": "Current shared host observations, not guaranteed allocation or measured inference capacity"}
    if hasattr(os, "sched_getaffinity"):
        observation["cpu_affinity"] = sorted(os.sched_getaffinity(0))
    try:
        fields = ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree")
        observation["memory"] = {line.split(":", 1)[0]: line.split(":", 1)[1].strip()
            for line in Path("/proc/meminfo").read_text().splitlines() if line.split(":", 1)[0] in fields}
    except OSError:
        observation["memory"] = None
    usage = shutil.disk_usage(out)
    observation["output_filesystem"] = {"total_bytes": usage.total, "free_bytes": usage.free, "used_bytes": usage.used}
    return observation


def run(args):
    out = args.out.resolve()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError:
        print("Output directory must be new and writable; nothing was overwritten.", file=sys.stderr)
        return 2
    started = time.monotonic()
    source = Path(__file__).resolve()
    before_source = digest(source.read_bytes())
    receipt = {"schema": "scarlett.e-host-preflight/1", "run_id": str(uuid.uuid4()),
        "started_at_utc": now(), "status": "REJECTED", "exit_code": 2,
        "checker_sha256_before": before_source, "manifests": {}, "directories": {},
        "weights": [], "runtime": [], "errors": [], "host": None,
        "scope": "Measured local listed files only; not remote attestation, evidence that a process loaded them, mathematical validation or a model invocation",
        "inventory_scope": "Every declared record is checked; unlisted directory entries are not assessed",
        "model_loaded_or_called": False, "network_requests": 0}
    try:
        require(os.name == "posix" and all(hasattr(os, key) for key in ("O_NOFOLLOW", "O_DIRECTORY", "O_CLOEXEC", "O_NONBLOCK")),
                "UNSUPPORTED_HOST", "Descriptor-relative no-follow checks require the supported POSIX host")
        receipt["host"] = host_observation(out)
        parsed = {}
        for kind, path, expected in (("weights", args.weights_manifest, args.expected_weights_manifest_sha256),
                                     ("runtime", args.runtime_manifest, args.expected_runtime_manifest_sha256)):
            try:
                parsed[kind] = capture_manifest(path, expected, out, kind, receipt)
            except (CheckFailure, OSError, ValueError) as exc:
                receipt["errors"].append({"stage": kind + " manifest", "kind": exc.kind if isinstance(exc, CheckFailure) else "MANIFEST_IO_ERROR",
                                          "message": str(exc) if isinstance(exc, CheckFailure) else "Manifest capture failed"})
        require(not receipt["errors"], "PRECONDITION_FAILED", "Manifest checks failed before local binaries were opened")
        weights, runtime = validate_inventories(parsed["weights"], parsed["runtime"])
        receipt["model_declaration"] = {key: parsed["weights"][key] for key in ("model_id", "revision")}
        receipt["declared_counts"] = {"weights": len(weights), "runtime": len(runtime)}
        for kind, directory, records in (("weights", args.weights_dir, weights), ("runtime", args.runtime_dir, runtime)):
            group, results = measure_group(directory, records, kind)
            receipt["directories"][kind], receipt[kind] = group, results
        if all(group["identity_stable"] and group["error"] is None for group in receipt["directories"].values()) and all(
                row["status"] == "VERIFIED" for kind in ("weights", "runtime") for row in receipt[kind]):
            receipt["status"], receipt["exit_code"] = "VERIFIED", 0
    except (CheckFailure, OSError, ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
        receipt["errors"].append({"stage": "preflight", "kind": exc.kind if isinstance(exc, CheckFailure) else "PREFLIGHT_ERROR",
                                  "message": str(exc) if isinstance(exc, CheckFailure) else "Preflight could not complete"})
    finally:
        receipt["checker_sha256_after"] = digest(source.read_bytes())
        receipt["source_unchanged"] = receipt["checker_sha256_before"] == receipt["checker_sha256_after"]
        if not receipt["source_unchanged"]:
            receipt["status"], receipt["exit_code"] = "REJECTED", 2
            receipt["errors"].append({"stage": "source", "kind": "SOURCE_CHANGED", "message": "Checker source changed during observation"})
        receipt["verified_counts"] = {kind: sum(row["status"] == "VERIFIED" for row in receipt[kind]) for kind in ("weights", "runtime")}
        receipt["finished_at_utc"] = now()
        receipt["elapsed_seconds"] = time.monotonic() - started
        write_json(out / "run.json", receipt)
    print(json.dumps({"status": receipt["status"], "run_id": receipt["run_id"], "receipt": str(out / "run.json")}))
    return receipt["exit_code"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights-dir", required=True, type=Path)
    parser.add_argument("--weights-manifest", required=True, type=Path)
    parser.add_argument("--expected-weights-manifest-sha256", required=True)
    parser.add_argument("--runtime-dir", required=True, type=Path)
    parser.add_argument("--runtime-manifest", required=True, type=Path)
    parser.add_argument("--expected-runtime-manifest-sha256", required=True)
    parser.add_argument("--out", required=True, type=Path)
    return run(parser.parse_args())


if __name__ == "__main__":
    sys.exit(main())
