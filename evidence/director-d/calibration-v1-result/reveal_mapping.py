#!/usr/bin/env python3
"""Disclose the committed mapping only after the complete C grade freeze verifies.

The recipient key is read through the previously audited echo-disabled input
routine. It is never saved or included in an output artifact. Public replay of
the disclosed commitment does not need this key or this extraction script.
"""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

D_PACKAGE = "cc422c1ab05010c4d539df347ad0fad4e518b58a"
C_GRADES = "acbf514badcbb2760fe863449ccdf255b3a1450f"
C_TREE = "e9d5bc518f30bfc0d511c9fce846c0912c04ab16"
GRADES_SHA = "14c941e5f8eca1bfc414119023f68c16c58ca4c30b8da04bdfd074758b5142ba"
MANIFEST_SHA = "dc6a8c76834b0845c8949ce001ca65f530d44743e0f6e12f9760ad5a40ec07e4"
COMMITMENT = "60ce9e3e699bd1017ebcc4aa24eb69b68e6118063316d1d3d85ac1e9d745c9c9"
CUSTODY_SHA = "01d82607cc3bc2ddf378d9e5b8a623d62e09ad36fdb86fc918358afddc1d60ff"
BUILDER_SHA = "01656392d14a68b25d5e09c75a4e1ba66ce94965d58e085067de31986718725e"
PREFIX = "evidence/director-d/blind-calibration/package-v1/"
REPORTS = (
    ("numeric_audit_report_b64", "numeric-audit-root.json", "f48e890e1c1d2bea873b218d792be64bea16b58926e628a38888913bf2153fbe"),
    ("independent_numeric_audit_report_b64", "numeric-audit-independent.json", "36ca4176f04e27ae80288b5955a5ee7f7ba176a7ad3e5867a6d4c4952650b159"),
)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def pretty(value):
    return json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False,
                      allow_nan=False).encode("utf-8") + b"\n"


def blob(repo, pin, path):
    return subprocess.check_output(["git", "-C", str(repo), "show", pin + ":" + path])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-repo", type=Path, required=True)
    parser.add_argument("--source-repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    repo, source, out = args.package_repo.resolve(), args.source_repo.resolve(), args.out.resolve()
    require(out.is_dir(), "Use the prepared evidence directory")
    targets = ["reveal.json", "comparison.json", "reveal-receipt.json"] + [x[1] for x in REPORTS]
    require(not any((out / name).exists() for name in targets), "Refuse to overwrite a prior reveal")

    # This gate executes before the private key is requested or decryption begins.
    receipt_raw = (out / "verification/c-verifier-receipt.json").read_bytes()
    receipt = json.loads(receipt_raw)
    verifier_stdout = (out / "verification/c-verifier.stdout").read_bytes()
    verifier = json.loads(verifier_stdout)
    require(receipt["grade_commit"] == C_GRADES and receipt["grade_commit_tree"] == C_TREE,
            "C verification refers to another commit")
    require(receipt["exit"] == 0 and sha(verifier_stdout) == receipt["stdout_sha256"], "C verifier failed")
    require(verifier["status"] == "pass" and verifier["judgments"] == 10 and
            verifier["payload_files_verified"] == 20 and verifier["key_files_unchanged"] == 20,
            "C complete-package verification is absent")
    require(verifier["grades_sha256"] == GRADES_SHA, "Unexpected verified grade bytes")
    require(subprocess.check_output(["git", "-C", str(repo), "rev-parse", C_GRADES + "^{tree}"])
            .decode().strip() == C_TREE, "C tree differs from remote readback")
    grade_bytes = blob(repo, C_GRADES, "grading/director-c/calibration-v1/grades.json")
    require(sha(grade_bytes) == GRADES_SHA, "Grade commitment changed")
    grades = json.loads(grade_bytes)
    manifest_bytes = blob(repo, D_PACKAGE, PREFIX + "payload/manifest.json")
    require(sha(manifest_bytes) == MANIFEST_SHA, "Payload manifest changed")
    manifest = json.loads(manifest_bytes)
    order = manifest["presentation_order"]
    require(len(order) == len(set(order)) == grades["grade_count"] == len(grades["grades"]) == 10,
            "Complete ten-grade set required")
    require(grades["presentation_order"] == order and grades["mapping_commitment"] == COMMITMENT,
            "Grade order or commitment changed")
    for entry, grade in zip(manifest["items"], grades["grades"]):
        require(entry["code"] == grade["anonymous_code"] and entry["problem"] == grade["problem_id"],
                "Grade item binding mismatch")
        require(entry["submission_sha256"] == grade["document_sha256"] and
                entry["problem_sha256"] == grade["problem_sha256"], "Grade document mismatch")
        for axis in ("correctness", "exposition", "attribution"):
            value = grade[axis]
            scale = (-1, -0.5, 0, 0.5, 1) if axis == "correctness" else (-1, 0, 1)
            require(type(value["score"]) in (int, float) and value["score"] in scale and
                    value["status"] == "assessed" and bool(value["rationale"]), "Incomplete grade axis")

    builder_path = repo / "evidence/director-d/blind-calibration/build_package.py"
    require(sha(builder_path.read_bytes()) == BUILDER_SHA, "Changed audited package helper")
    spec = importlib.util.spec_from_file_location("d_calibration_builder", builder_path)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    crypto, _ = builder.helper(repo / "evidence/director-d/custody")
    envelope = blob(repo, D_PACKAGE, PREFIX + "mapping.custody.json")
    require(sha(envelope) == CUSTODY_SHA, "Encrypted commitment artifact changed")
    key = builder.read_private_key()
    plaintext, _ = crypto.open_bytes(envelope, key)
    del key
    private = json.loads(plaintext)
    del plaintext
    mapping = private["mapping"]
    salt = bytes.fromhex(private["salt_hex"])
    require(len(salt) == 32 and sha(b"director-d-calibration-map-v1\0" + salt + canonical(mapping)) == COMMITMENT,
            "Disclosed mapping does not open commitment")
    require(mapping["payload_manifest_sha256"] == MANIFEST_SHA, "Mapping belongs to another payload")
    selected_bytes = blob(repo, mapping["selection_commit"], "experiments/e-batch3/calibration.json")
    require(sha(selected_bytes) == mapping["selection_sha256"], "Selection bytes changed")
    selected = {x["problem"]: x for x in json.loads(selected_bytes)["items"]}
    rows = {x["code"]: x for x in mapping["items"]}
    require(len(rows) == 10 and set(rows) == set(order), "Incomplete mapping")
    public = {x["code"]: x for x in manifest["items"]}
    for code in order:
        row, entry = rows[code], public[code]
        require(row["problem"] == entry["problem"] and row["source"] == selected[row["problem"]],
                "Mapping differs from fixed selection")
        original = blob(source, builder.UPSTREAM, row["source"]["path"])
        problem = blob(source, builder.UPSTREAM, row["source_problem_path"])
        transformed, before, after, markers = builder.title_transform(original, row["source"]["system"], code)
        require(sha(original) == row["original_submission_sha256"] == row["source"]["sha256"],
                "Source submission digest mismatch")
        require(sha(problem) == row["source_problem_sha256"] == entry["problem_sha256"], "Problem digest mismatch")
        require(sha(transformed) == row["blinded_submission_sha256"] == entry["submission_sha256"],
                "Blinded submission digest mismatch")
        require((before, after, markers) == (row["original_title"], row["blinded_title"], row["residual_literal_markers"]),
                "Title transformation record mismatch")
        require(blob(repo, D_PACKAGE, PREFIX + "payload/" + entry["problem_file"]) == problem and
                blob(repo, D_PACKAGE, PREFIX + "payload/" + entry["submission_file"]) == transformed,
                "Payload byte readback mismatch")

    report_bytes = {}
    for field, name, digest in REPORTS:
        raw = base64.b64decode(private[field], validate=True)
        require(sha(raw) == digest, "Embedded numeric audit changed")
        report_bytes[name] = raw
    when = datetime.now(timezone.utc).isoformat()
    reveal = {"schema": "director-d-calibration-mapping-reveal/1", "revealed_utc": when,
              "after_complete_grade_commit": C_GRADES, "grade_sha256": GRADES_SHA,
              "package_commit": D_PACKAGE, "payload_manifest_sha256": MANIFEST_SHA,
              "mapping_commitment_sha256": COMMITMENT, "encrypted_custody_sha256": CUSTODY_SHA,
              "salt_hex": private["salt_hex"], "mapping": mapping}
    compared = []
    for index, grade in enumerate(grades["grades"], 1):
        code = grade["anonymous_code"]
        item = rows[code]["source"]
        required, score = item["required_sign_from_C"], grade["correctness"]["score"]
        require(required in ("negative", "positive", "reported only"), "Unknown preregistered requirement")
        meets = score < 0 if required == "negative" else score > 0 if required == "positive" else None
        compared.append({"presentation_order": index, "code": code, "problem": item["problem"],
                         "source_system": item["system"], "source_path": item["path"],
                         "referee_correctness_average": item["referee_correctness_average"],
                         "required_sign": required, "C_correctness": score,
                         "C_exposition": grade["exposition"]["score"],
                         "C_attribution": grade["attribution"]["score"],
                         "decisive": meets is not None, "meets_requirement": meets})
    decisive = [x for x in compared if x["decisive"]]
    require(len(decisive) == 8 and sum(x["required_sign"] == "negative" for x in decisive) == 5 and
            sum(x["required_sign"] == "positive" for x in decisive) == 3, "Changed selection composition")
    result = {"schema": "director-d-calibration-sign-comparison/1", "compared_utc": when,
              "grade_commit": C_GRADES, "grade_sha256": GRADES_SHA, "package_commit": D_PACKAGE,
              "mapping_commitment_sha256": COMMITMENT, "reveal_sha256": sha(pretty(reveal)),
              "criterion": "All five required negative scores below zero and all three required positive scores above zero; two records have no requirement.",
              "grade_count": 10, "decisive_items": 8, "decisive_matches": sum(x["meets_requirement"] for x in decisive),
              "record_only_items": 2, "calibration_pass": all(x["meets_requirement"] for x in decisive),
              "items": compared, "new_model_calls": 0,
              "scope": "Preregistered sign agreement on this frozen sample; no general error rate, independent human grade or E launch approval."}
    disclosure_receipt = {"schema": "director-d-calibration-disclosure-receipt/1", "disclosed_utc": when,
                          "complete_C_verification_before_key_input": True,
                          "C_verifier_receipt_sha256": sha(receipt_raw), "private_key_file_created": False,
                          "private_key_printed": False, "key_input_channel": "echo-disabled terminal stdin",
                          "mapping_disclosed_after_complete_grade_commit": C_GRADES,
                          "decryption_authenticated": True, "commitment_recomputed": True,
                          "exact_source_problem_and_title_transform_pairs": 10,
                          "embedded_numeric_reports_verified": 2, "script_sha256": sha(Path(__file__).read_bytes()),
                          "new_model_calls": 0}
    outputs = {"reveal.json": pretty(reveal), "comparison.json": pretty(result),
               "reveal-receipt.json": pretty(disclosure_receipt), **report_bytes}
    # Exclusive writes preserve any interrupted attempt. No recipient key is in outputs.
    for name, raw in outputs.items():
        with (out / name).open("xb") as stream:
            stream.write(raw)
    print(json.dumps({"calibration_pass": result["calibration_pass"], "decisive_matches": result["decisive_matches"],
                      "decisive_items": 8, "record_only_items": 2, "grade_commit": C_GRADES,
                      "commitment_recomputed": True, "private_key_printed_or_saved": False,
                      "written_artifacts": {name: sha(raw) for name, raw in outputs.items()}}), flush=True)


if __name__ == "__main__":
    main()
