#!/usr/bin/env python3
"""Build or privately verify the fixed ten-item calibration package.

No proof grading or model call occurs. The mapping is never written in plaintext.
Verification accepts private PEM bytes over an echo-disabled terminal or stdin.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys

PROTOCOL = "2f8e22ed075a0cde62fd52d932b2c21b43711203"
PREVIOUS = "0dd77f1b7b3b81713ba69e98a73e666f3f87807c"
UPSTREAM = "5908aab1a1067d0e858294950537d0c471d7bb7f"
C_KEY = "f9e138a9922fef5ad8a47aeb898ff1be3777b036"
C_KEY_SHA = "0561f4539e0600f6db4e5677243d7d37e9d4de478d85d8efea2e43046af77443"
C_MANIFEST_SHA = "401cebb3b39bdba6b7b46fc1bd877146f7e9509610a2a122b013d610e5040839"
CALIBRATION_SHA = "ba1f1f4944a8cee575b651aa062f7c85a82b178f6309006ba9e1fdeeacb3a4af"
HELPER_SHA = "a1f6af508eb8509042e1f7554cd63c3a9880fd63d07d6a2579c47c66a1098ce9"
KEY_ID = "fd1a5f90bd444529c6f09f4c251222337712be87a1e1f57c79053e7cb2143664"
DOMAIN = b"director-d-calibration-map-v1\x00"
SYSTEM_TITLES = {"astra": b"GPT-6 Astra", "siege": b"Siege", "humanize": b"Humanize",
                 "proofcouncil": b"ProofCouncil", "merlean": b"MerLean"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def pretty(value):
    return json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False,
                      allow_nan=False).encode("utf-8") + b"\n"


def blob(repo, pin, path):
    return subprocess.check_output(["git", "-C", str(repo), "show", pin + ":" + path])


def helper(directory):
    path = directory / "custody.py"
    if sha(path.read_bytes()) != HELPER_SHA:
        raise ValueError("Custody helper differs from the tested source")
    spec = importlib.util.spec_from_file_location("d_custody", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    public = (directory / "recipient-public-key.pem").read_bytes()
    if module.recipient_key_id(public) != KEY_ID:
        raise ValueError("Wrong recipient public key")
    return module, public


def title_transform(raw, system, code):
    if re.fullmatch(r"C-[0-9a-f]{24}", code) is None:
        raise ValueError("Invalid opaque code")
    matches = list(re.finditer(rb"(?m)^\\title\{[^\r\n]*\}\r?$", raw))
    if len(matches) != 1:
        raise ValueError("Expected one simple title line")
    match = matches[0]
    title = match.group()
    token = SYSTEM_TITLES[system]
    if title.count(token) != 1:
        raise ValueError("Expected one known system token in title")
    replacement = title.replace(token, code.encode("ascii"), 1)
    transformed = raw[:match.start()] + replacement + raw[match.end():]
    # This exact splice preserves every byte outside the system token, including
    # mathematical qualifiers in the title and all original line endings.
    if transformed.replace(code.encode("ascii"), token, 1) != raw:
        raise ValueError("Title replacement is not exactly reversible")
    remaining = []
    for name, marker in SYSTEM_TITLES.items():
        if marker.lower() in transformed.lower():
            remaining.append(name)
    return transformed, title.decode("utf-8"), replacement.decode("utf-8"), remaining


def c_seal(repo):
    prefix = "grading/director-c/e-batch3-v1/"
    key = blob(repo, C_KEY, prefix + "key.json")
    manifest = blob(repo, C_KEY, prefix + "SHA256SUMS")
    if sha(key) != C_KEY_SHA or sha(manifest) != C_MANIFEST_SHA:
        raise ValueError("C key or manifest differs from the public commitment")
    checked = 0
    for line in manifest.decode().splitlines():
        digest, path = line.split(maxsplit=1)
        path = path.lstrip("*")
        if path.startswith(prefix):
            full = path
        elif "/" not in path or path.startswith("problems/"):
            full = prefix + path
        else:
            raise ValueError("Unexpected C manifest path")
        if ".." in Path(full).parts or sha(blob(repo, C_KEY, full)) != digest:
            raise ValueError("C seal manifest mismatch")
        checked += 1
    if checked != 19:
        raise ValueError("Unexpected C manifest count")
    return {"commit": C_KEY, "key_sha256": C_KEY_SHA,
            "manifest_sha256": C_MANIFEST_SHA, "manifest_files_checked": checked,
            "access_order_scope": "Public immutable commitment preceded this package; C's prior exposure remains self-reported."}


def build(args):
    if args.out.exists():
        raise ValueError("Use a new package directory")
    crypto, public = helper(args.helper)
    calibrated = blob(args.repo, PROTOCOL, "experiments/e-batch3/calibration.json")
    if sha(calibrated) != CALIBRATION_SHA:
        raise ValueError("Calibration source digest mismatch")
    calibration = json.loads(calibrated)
    previous = json.loads(blob(args.repo, PREVIOUS, "experiments/e-batch3/calibration.json"))
    if calibration["items"] != previous["items"]:
        raise ValueError("Selected items changed since the numeric audit")
    expected = [f"prob-{i:03d}" for i in range(1, 11)]
    if [item["problem"] for item in calibration["items"]] != expected:
        raise ValueError("Expected the fixed ten-problem selection")
    audit_raw = args.numeric_report.read_bytes()
    independent_raw = args.independent_report.read_bytes()
    audit = json.loads(audit_raw)
    if sha(audit_raw) != "f48e890e1c1d2bea873b218d792be64bea16b58926e628a38888913bf2153fbe":
        raise ValueError("Unexpected root numeric audit")
    if sha(independent_raw) != "36ca4176f04e27ae80288b5955a5ee7f7ba176a7ad3e5867a6d4c4952650b159":
        raise ValueError("Unexpected independent numeric audit")
    audited = {item["problem"]: item for item in audit["items"]}
    sealed_key = c_seal(args.repo)
    entries, mapping_rows, files = [], [], {}
    codes = set()
    for item in calibration["items"]:
        p = int(item["problem"].split("-")[1])
        path = f"batch-3-AI-solutions/problem-{p:02d}/{item['system']}.tex"
        if item["path"] != path:
            raise ValueError("Noncanonical submission path")
        source = blob(args.source, UPSTREAM, path)
        if sha(source) != item["sha256"] or audited[item["problem"]]["submission_sha256"] != sha(source):
            raise ValueError("Submission disagrees with source/audit")
        code = "C-" + secrets.token_hex(12)
        while code in codes:
            code = "C-" + secrets.token_hex(12)
        codes.add(code)
        blinded, before, after, residual = title_transform(source, item["system"], code)
        problem_path = f"batch-3-problems/problem-{p:02d}/problem.tex"
        problem = blob(args.source, UPSTREAM, problem_path)
        problem_name = f"items/{code}/problem.tex"
        submission_name = f"items/{code}/submission.tex"
        files[problem_name], files[submission_name] = problem, blinded
        entries.append({"code": code, "problem": item["problem"],
                        "problem_file": problem_name, "problem_sha256": sha(problem),
                        "submission_file": submission_name, "submission_sha256": sha(blinded),
                        "residual_literal_identity_marker_count": len(residual)})
        mapping_rows.append({"code": code, "problem": item["problem"],
                             "source": item, "source_problem_path": problem_path,
                             "source_problem_sha256": sha(problem),
                             "original_submission_sha256": sha(source),
                             "blinded_submission_sha256": sha(blinded),
                             "original_title": before, "blinded_title": after,
                             "residual_literal_markers": residual,
                             "numeric_audit": audited[item["problem"]]})
    secrets.SystemRandom().shuffle(entries)
    manifest = {"schema": "director-d-blind-calibration-payload/1", "item_count": 10,
                "presentation_order": [item["code"] for item in entries],
                "evaluator_key_commit": C_KEY, "evaluator_key_sha256": C_KEY_SHA,
                "items": entries,
                "grading_scope": "Score each candidate independently using the sealed E key. No expected grades or system/source identities are included.",
                "blindness_limit": "Public source bodies may be recognized. Do not search them or open the source selection/mapping/referee reports before committing all ten grades; disclose recognition or prior exposure."}
    manifest_bytes = pretty(manifest)
    mapping = {"schema": "director-d-calibration-mapping/1", "source_commit": UPSTREAM,
               "selection_commit": PROTOCOL, "selection_sha256": CALIBRATION_SHA,
               "payload_manifest_sha256": sha(manifest_bytes),
               "items": sorted(mapping_rows, key=lambda item: item["code"])}
    salt = secrets.token_bytes(32)
    commitment = sha(DOMAIN + salt + canonical(mapping))
    private = {"schema": "director-d-calibration-private-custody/1",
               "salt_hex": salt.hex(), "mapping": mapping,
               "numeric_audit_report_b64": base64.b64encode(audit_raw).decode("ascii"),
               "independent_numeric_audit_report_b64": base64.b64encode(independent_raw).decode("ascii")}
    envelope = crypto.seal_bytes(canonical(private), public,
                                {"purpose": "calibration mapping and numeric provenance; reveal after all ten blind grades are committed"})
    receipt = {"schema": "director-d-blind-calibration-receipt/1",
               "created_utc": datetime.now(timezone.utc).isoformat(),
               "source_commit": UPSTREAM, "selection_commit": PROTOCOL,
               "selection_sha256": CALIBRATION_SHA,
               "selection_items_unchanged_from_v2": True, "item_count": 10,
               "payload_manifest_sha256": sha(manifest_bytes),
               "mapping_commitment_sha256": commitment,
               "commitment_rule": "SHA256(ASCII('director-d-calibration-map-v1') || NUL || 32-byte salt || canonical mapping JSON UTF-8)",
               "mapping_canonicalization": "sorted object keys, separators comma/colon, ensure_ascii=False, finite JSON only, no final newline",
               "encrypted_custody_sha256": sha(envelope), "recipient_key_id": KEY_ID,
               "custody_helper_sha256": HELPER_SHA,
               "builder_sha256": sha(Path(__file__).read_bytes()),
               "c_key_readback": sealed_key,
               "title_only_transforms": 10,
               "all_bytes_outside_system_title_token_preserved": True,
               "literal_identity_scan": {"systems_checked": sorted(SYSTEM_TITLES),
                                          "remaining_marker_count": sum(len(x["residual_literal_markers"]) for x in mapping_rows),
                                          "scope": "Case-insensitive literal names only; no claim of semantic anonymity."},
               "private_mapping_written_to_files": False,
               "recipient_private_key_used_by_builder": False,
               "new_model_calls": 0, "e_candidates_used": 0,
               "c_grades_observed": 0}
    args.out.mkdir(parents=True)
    # Seal first; any later interrupted filesystem write leaves recoverable
    # encrypted mapping, never a plaintext mapping or an invented complete receipt.
    (args.out / "mapping.custody.json").write_bytes(envelope)
    payload = args.out / "payload"
    for name, raw in files.items():
        target = payload / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    (payload / "manifest.json").write_bytes(manifest_bytes)
    license_dir = args.out / "source-licenses"
    license_dir.mkdir()
    for name in ("LICENSE-DOCS", "NOTICE", "DATA-LICENSE.md"):
        (license_dir / name).write_bytes(blob(args.source, UPSTREAM, name))
    receipt["source_license_sha256"] = {p.name: sha(p.read_bytes()) for p in sorted(license_dir.iterdir())}
    (args.out / "receipt.json").write_bytes(pretty(receipt))
    print(json.dumps({"passed": True, "items": 10, "title_only_transforms": 10,
                      "manifest_sha256": sha(manifest_bytes), "mapping_commitment_sha256": commitment,
                      "encrypted_custody_sha256": sha(envelope), "private_mapping_file_created": False}))


def read_private_key():
    """Read one JSON line, without echo when run on a terminal; never log it."""
    state = None
    if sys.stdin.isatty():
        import termios
        state = termios.tcgetattr(sys.stdin.fileno())
        changed = list(state)
        changed[3] &= ~termios.ECHO
        termios.tcsetattr(sys.stdin.fileno(), termios.TCSANOW, changed)
    print("READY_PRIVATE_KEY_INPUT", flush=True)
    try:
        line = sys.stdin.readline(65537)
        data = json.loads(line)
        if set(data) != {"private_key_pem"} or type(data["private_key_pem"]) is not str:
            raise ValueError("Invalid private key input")
        return data["private_key_pem"].encode("ascii")
    finally:
        if state is not None:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSANOW, state)


def verify(args):
    crypto, _ = helper(args.helper)
    receipt = json.loads((args.out / "receipt.json").read_bytes())
    envelope = (args.out / "mapping.custody.json").read_bytes()
    manifest_bytes = (args.out / "payload/manifest.json").read_bytes()
    if sha(envelope) != receipt["encrypted_custody_sha256"] or sha(manifest_bytes) != receipt["payload_manifest_sha256"]:
        raise ValueError("Public artifact digest mismatch")
    private_key = read_private_key()
    plain, metadata = crypto.open_bytes(envelope, private_key)
    private = json.loads(plain)
    mapping = private["mapping"]
    salt = bytes.fromhex(private["salt_hex"])
    if len(salt) != 32 or sha(DOMAIN + salt + canonical(mapping)) != receipt["mapping_commitment_sha256"]:
        raise ValueError("Mapping commitment mismatch")
    if mapping["payload_manifest_sha256"] != sha(manifest_bytes):
        raise ValueError("Private/public package mismatch")
    manifest = json.loads(manifest_bytes)
    public = {item["code"]: item for item in manifest["items"]}
    if len(public) != 10 or set(public) != set(manifest["presentation_order"]):
        raise ValueError("Invalid package inventory")
    expected_files = {"manifest.json"}
    count = 0
    for row in mapping["items"]:
        code = row["code"]
        entry = public[code]
        original = blob(args.source, UPSTREAM, row["source"]["path"])
        problem = blob(args.source, UPSTREAM, row["source_problem_path"])
        blinded, before, after, residual = title_transform(original, row["source"]["system"], code)
        if before != row["original_title"] or after != row["blinded_title"] or residual != row["residual_literal_markers"]:
            raise ValueError("Private title record mismatch")
        for field, exact in (("problem", problem), ("submission", blinded)):
            name = entry[field + "_file"]
            required = f"items/{code}/{field}.tex"
            if name != required:
                raise ValueError("Unexpected payload path")
            target = args.out / "payload" / name
            if target.is_symlink() or target.read_bytes() != exact or sha(exact) != entry[field + "_sha256"]:
                raise ValueError("Payload differs from pinned source/title-only transform")
            expected_files.add(name)
        if sha(original) != row["original_submission_sha256"] or sha(blinded) != row["blinded_submission_sha256"]:
            raise ValueError("Private source digest mismatch")
        count += 1
    actual_files = {str(p.relative_to(args.out / "payload")) for p in (args.out / "payload").rglob("*") if p.is_file()}
    if count != 10 or actual_files != expected_files:
        raise ValueError("Payload inventory mismatch")
    audit_hashes = [sha(base64.b64decode(private[name], validate=True)) for name in
                   ("numeric_audit_report_b64", "independent_numeric_audit_report_b64")]
    if audit_hashes != ["f48e890e1c1d2bea873b218d792be64bea16b58926e628a38888913bf2153fbe",
                        "36ca4176f04e27ae80288b5955a5ee7f7ba176a7ad3e5867a6d4c4952650b159"]:
        raise ValueError("Encrypted numeric audit changed")
    report = {"schema": "director-d-calibration-private-readback/1", "verified_utc": datetime.now(timezone.utc).isoformat(),
              "passed": True, "decryption_authenticated": True, "salted_commitment_recomputed": True,
              "exact_problem_and_title_only_submission_pairs": count, "payload_files": len(actual_files),
              "embedded_numeric_reports_verified": 2, "private_key_file_created": False,
              "private_mapping_file_created": False, "private_input_channel": "echo-disabled terminal stdin",
              "private_material_printed": False, "new_model_calls": 0,
              "builder_sha256": sha(Path(__file__).read_bytes()),
              "receipt_sha256": sha((args.out / "receipt.json").read_bytes()),
              "manifest_sha256": sha(manifest_bytes), "encrypted_custody_sha256": sha(envelope)}
    with args.report.open("xb") as stream:
        stream.write(pretty(report))
    print(json.dumps(report), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "verify"))
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--helper", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--numeric-report", type=Path)
    parser.add_argument("--independent-report", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.command == "build":
        build(args)
    else:
        verify(args)


if __name__ == "__main__":
    main()
