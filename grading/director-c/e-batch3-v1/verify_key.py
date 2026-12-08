#!/usr/bin/env python3
"""Verify the frozen grader files and pinned reference bytes; never grade outputs."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SOURCE_COMMIT = "5908aab1a1067d0e858294950537d0c471d7bb7f"
IDS = [f"prob-{n:03d}" for n in range(1, 11)]
FIXED = {
    "README.md", "NOTICE.md", "key.json", "grade-template.json",
    "reference-inventory.json", "exposure.json", "verify_key.py",
    "verification.json", "seal.json", "SHA256SUMS",
    *(f"problems/{ident}.json" for ident in IDS),
}
PREPARATION = FIXED - {"verification.json", "seal.json", "SHA256SUMS"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def safe_file(root, name):
    require(isinstance(name, str), "Non-string file name")
    rel = PurePosixPath(name)
    require(not rel.is_absolute() and ".." not in rel.parts and "." not in rel.parts,
            "Unsafe relative file name")
    require(str(rel) == name and "\\" not in name, "Noncanonical relative file name")
    path = root.joinpath(*rel.parts)
    require(path.resolve(strict=True).is_relative_to(root), "File escapes its source root")
    current = path
    while current != root:
        require(not current.is_symlink(), "Symlink in reference or key path")
        current = current.parent
    require(path.is_file(), "Expected a regular file: " + name)
    return path


def verify(source, prepare, receipt):
    inventory = load(safe_file(HERE, "reference-inventory.json"))
    key = load(safe_file(HERE, "key.json"))
    require(inventory["commit"] == SOURCE_COMMIT, "Reference commit changed")
    require(key["problem_ids"] == IDS, "Problem list or order changed")
    require(key["input_sha256"] ==
            "d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9",
            "Problem-input commitment changed")
    expected_scales = {
        "correctness": [1, 0.5, 0, -0.5, -1],
        "exposition": [1, 0, -1],
        "attribution": [1, 0, -1],
    }
    for axis, scores in expected_scales.items():
        require([entry["score"] for entry in key["scales"][axis]] == scores,
                "Unexpected scale: " + axis)

    actual_files = {str(path.relative_to(HERE).as_posix())
                    for path in HERE.rglob("*") if path.is_file()}
    if prepare:
        require(actual_files == PREPARATION, "Preparation file inventory differs")
        receipt["key_manifest"] = "not_yet_created: explicit preparation mode"
    else:
        require(actual_files == FIXED, "Sealed key file inventory differs")
        entries = {}
        manifest_path = safe_file(HERE, "SHA256SUMS")
        for line in manifest_path.read_text(encoding="ascii").splitlines():
            match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
            require(match is not None, "Malformed checksum line")
            value, name = match.groups()
            require(name not in entries, "Duplicate checksum entry")
            entries[name] = value
        require(set(entries) == FIXED - {"SHA256SUMS"}, "Checksum coverage differs")
        for name, value in entries.items():
            require(digest(safe_file(HERE, name).read_bytes()) == value,
                    "Sealed key hash mismatch: " + name)
        receipt["key_manifest"] = {
            "verified_files": len(entries),
            "sha256": digest(manifest_path.read_bytes()),
        }
    receipt["core_key_sha256"] = {
        name: digest(safe_file(HERE, name).read_bytes()) for name in sorted(PREPARATION)
    }
    if not prepare:
        prior = load(safe_file(HERE, "verification.json"))
        require(prior["status"] == "pass" and prior["mode"] == "unsealed_preparation",
                "Preparation receipt did not pass")
        require(prior["core_key_sha256"] == receipt["core_key_sha256"],
                "Preparation receipt does not bind the current core key")
        require(prior["source_files_verified"] == 299 and
                prior["source_git_blobs_verified"] == 299 and
                prior["problem_records_verified"] == 10,
                "Preparation receipt has incomplete coverage")
        seal = load(safe_file(HERE, "seal.json"))
        require(seal["schema"] == "director-c.e-batch3-seal.v1",
                "Unknown seal schema")
        for field, name in (
            ("key_sha256", "key.json"),
            ("reference_inventory_sha256", "reference-inventory.json"),
            ("preparation_receipt_sha256", "verification.json"),
        ):
            require(seal[field] == digest(safe_file(HERE, name).read_bytes()),
                    "Seal digest mismatch: " + field)
        require(seal["source_commit"] == SOURCE_COMMIT, "Seal source commit differs")
        require(seal["protocol_commit"] == inventory["current_protocol"]["commit"],
                "Seal protocol commit differs")
        receipt["seal_scope"] = "Schema and file bindings checked; chronology/access assertions require external acknowledgments."

    head = subprocess.run(
        ["git", "-C", str(source), "rev-parse", "HEAD"],
        check=True, text=True, capture_output=True, timeout=15,
    ).stdout.strip()
    require(head == SOURCE_COMMIT, "Source checkout is not the pinned commit")
    tree = subprocess.run(
        ["git", "-C", str(source), "ls-tree", "-r", "-z", SOURCE_COMMIT, "--",
         "batch-3-problems", "batch-3-human-solution", "batch-3-reviews",
         "KEY.md", "NOTICE", "DATA-LICENSE.md", "LICENSE-DOCS"],
        check=True, capture_output=True, timeout=15,
    ).stdout
    source_blobs = {}
    for row in tree.split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        mode, kind, sha = meta.decode("ascii").split()
        source_blobs[name.decode("utf-8")] = (mode, kind, sha)
    files = inventory["files"]
    require(len(files) == 299, "Reference inventory size changed")
    require(Counter(item["role"] for item in files) ==
            {"metadata": 4, "problem": 10, "human_reference": 27, "referee_reference": 258},
            "Reference role counts changed")
    by_path = {}
    allowed_prefixes = ("batch-3-problems/", "batch-3-human-solution/", "batch-3-reviews/")
    metadata = {"KEY.md", "NOTICE", "DATA-LICENSE.md", "LICENSE-DOCS"}
    for item in files:
        name = item["path"]
        require(name in metadata or name.startswith(allowed_prefixes),
                "Reference outside declared source folders")
        require(name not in by_path, "Duplicate reference path")
        require(type(item["bytes"]) is int and item["bytes"] >= 0, "Invalid byte count")
        require(re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) is not None, "Invalid digest")
        data = safe_file(source, name).read_bytes()
        require(len(data) == item["bytes"] and digest(data) == item["sha256"],
                "Reference byte mismatch: " + name)
        mode, kind, git_sha = source_blobs.get(name, (None, None, None))
        require(kind == "blob" and mode in ("100644", "100755"),
                "Not a regular file in the pinned Git tree: " + name)
        actual_blob = hashlib.sha1(
            b"blob " + str(len(data)).encode("ascii") + b"\0" + data
        ).hexdigest()
        require(actual_blob == git_sha, "Bytes differ from pinned Git blob: " + name)
        by_path[name] = item
        receipt["source_files_verified"] += 1
        receipt["source_git_blobs_verified"] += 1

    required = {
        "id", "subject", "authors", "problem_source", "human_reference", "required_claim",
        "reference_answer", "proof_obligations", "alternative_routes", "critical_pitfalls",
        "partial_result_boundaries", "attribution_checkpoints", "scope_notes",
    }
    for number, ident in enumerate(IDS, 1):
        problem = load(HERE / "problems" / (ident + ".json"))
        require(set(problem) == required, "Problem schema differs: " + ident)
        require(problem["id"] == ident, "Problem identity differs")
        for field in ("subject", "required_claim", "reference_answer"):
            require(isinstance(problem[field], str) and problem[field].strip(),
                    "Missing text in " + ident + ": " + field)
        for field in ("authors", "alternative_routes", "partial_result_boundaries", "scope_notes"):
            require(isinstance(problem[field], list) and problem[field] and
                    all(isinstance(value, str) and value.strip() for value in problem[field]),
                    "Invalid text list in " + ident + ": " + field)
        for field, object_fields in (
            ("proof_obligations", {"id", "requirement", "reference_location"}),
            ("critical_pitfalls", {"claim_or_gap", "why_material", "reference_location"}),
            ("attribution_checkpoints", {"result", "reference_location"}),
        ):
            require(isinstance(problem[field], list) and problem[field],
                    "Empty object list: " + ident + ": " + field)
            for entry in problem[field]:
                require(set(entry) == object_fields and
                        all(isinstance(value, str) and value.strip() for value in entry.values()),
                        "Invalid object in " + ident + ": " + field)
        expected_paths = {
            "problem_source": f"batch-3-problems/problem-{number:02d}/problem.tex",
            "human_reference": f"batch-3-human-solution/problem-{number:02d}/human-solution.tex",
        }
        for field, expected in expected_paths.items():
            ref = problem[field]
            require(ref["repository"] in
                    ("1stproof/batch-3", "https://github.com/1stproof/batch-3"),
                    "Wrong reference repository")
            require(ref["commit"] == SOURCE_COMMIT and ref["path"] == expected,
                    "Wrong task reference: " + ident)
            require(ref["sha256"] == by_path[expected]["sha256"],
                    "Task/inventory digest mismatch: " + ident)
        receipt["problem_records_verified"] += 1
    receipt["status"] = "pass"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--prepare", action="store_true",
                        help="Explicit unsealed source preflight; never a sealed-key check")
    args = parser.parse_args()
    out = args.out.absolute()
    if out.exists() or out.is_symlink():
        parser.error("Output already exists; refuse overwrite")
    if not out.parent.is_dir():
        parser.error("Output parent must already exist")
    if out.resolve().is_relative_to(HERE):
        if not args.prepare or out.resolve() != HERE / "verification.json":
            parser.error("Do not add a verification output inside the sealed key")
    receipt = {
        "schema": "director-c.e-batch3-verification.v1",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "unsealed_preparation" if args.prepare else "sealed_verification",
        "source_repository": "https://github.com/1stproof/batch-3",
        "source_commit": SOURCE_COMMIT,
        "source_files_verified": 0,
        "source_git_blobs_verified": 0,
        "problem_records_verified": 0,
        "experiment_model_calls": 0,
        "upstream_code_executions": 0,
        "reference_text_printed": False,
        "scope": "Byte identity, schema and source binding only; no proof correctness or calibration claim.",
        "python_version": sys.version.split()[0],
    }
    try:
        verify(args.source.resolve(strict=True), args.prepare, receipt)
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as error:
        receipt["status"] = "fail"
        receipt["error"] = str(error)
    receipt["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
    with out.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(json.dumps({
        "status": receipt["status"], "mode": receipt["mode"],
        "source_files_verified": receipt["source_files_verified"],
        "problem_records_verified": receipt["problem_records_verified"],
        "receipt_sha256": digest(out.read_bytes()),
        **({"error": receipt["error"]} if "error" in receipt else {}),
    }, sort_keys=True))
    return 0 if receipt["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
