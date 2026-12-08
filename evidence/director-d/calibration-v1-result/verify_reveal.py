#!/usr/bin/env python3
"""Public replay of the disclosed mapping and frozen ten-grade sign comparison.

No private key, decryption, model, grading or source-body execution is needed.
The named Git objects must already be available in --repo.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def load(raw):
    return json.loads(raw, object_pairs_hook=object_pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("Nonfinite JSON")))


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--result", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    result = args.result.resolve()

    def blob(pin, path):
        return subprocess.check_output(["git", "-C", str(args.repo), "show", pin + ":" + path])

    reveal_raw = (result / "reveal.json").read_bytes()
    reveal = load(reveal_raw)
    comparison = load((result / "comparison.json").read_bytes())
    require(reveal["after_complete_grade_commit"] == "acbf514badcbb2760fe863449ccdf255b3a1450f", "Grade pin")
    require(reveal["package_commit"] == "cc422c1ab05010c4d539df347ad0fad4e518b58a", "Package pin")
    prefix = "evidence/director-d/blind-calibration/package-v1/"
    package_receipt = load(blob(reveal["package_commit"], prefix + "receipt.json"))
    require(re.fullmatch(r"[0-9a-f]{64}", reveal["salt_hex"]) is not None, "Salt encoding")
    commitment = sha(b"director-d-calibration-map-v1" + b"\0" +
                     bytes.fromhex(reveal["salt_hex"]) + canonical(reveal["mapping"]))
    require(commitment == reveal["mapping_commitment_sha256"] == package_receipt["mapping_commitment_sha256"] ==
            "60ce9e3e699bd1017ebcc4aa24eb69b68e6118063316d1d3d85ac1e9d745c9c9", "Commitment opening")
    envelope = blob(reveal["package_commit"], prefix + "mapping.custody.json")
    require(sha(envelope) == reveal["encrypted_custody_sha256"] == package_receipt["encrypted_custody_sha256"],
            "Original encrypted artifact binding")
    manifest_raw = blob(reveal["package_commit"], prefix + "payload/manifest.json")
    manifest = load(manifest_raw)
    require(sha(manifest_raw) == reveal["payload_manifest_sha256"] == reveal["mapping"]["payload_manifest_sha256"] ==
            package_receipt["payload_manifest_sha256"], "Manifest binding")
    grades_raw = blob(reveal["after_complete_grade_commit"], "grading/director-c/calibration-v1/grades.json")
    grades = load(grades_raw)
    require(sha(grades_raw) == reveal["grade_sha256"] == "14c941e5f8eca1bfc414119023f68c16c58ca4c30b8da04bdfd074758b5142ba",
            "Frozen grades changed")
    require(grades["key_commit"] == manifest["evaluator_key_commit"] == "f9e138a9922fef5ad8a47aeb898ff1be3777b036",
            "Frozen evaluator key mismatch")
    require(grades["package_commit"] == reveal["package_commit"] and grades["mapping_commitment"] == commitment,
            "Grade package binding")
    order = manifest["presentation_order"]
    require(len(order) == len(set(order)) == grades["grade_count"] == len(grades["grades"]) == 10, "Ten grades")
    require(grades["presentation_order"] == order, "Frozen presentation order")
    mapping = reveal["mapping"]
    selection_raw = blob(mapping["selection_commit"], "experiments/e-batch3/calibration.json")
    require(sha(selection_raw) == mapping["selection_sha256"] == package_receipt["selection_sha256"], "Selection binding")
    selection = load(selection_raw)
    selected = {item["problem"]: item for item in selection["items"]}
    rows = {item["code"]: item for item in mapping["items"]}
    require(len(mapping["items"]) == len(rows) == 10 and set(rows) == set(order), "Mapping inventory")
    computed = []
    for position, (code, grade, entry) in enumerate(zip(order, grades["grades"], manifest["items"]), 1):
        row = rows[code]
        require(code == grade["anonymous_code"] == entry["code"], "Code join")
        require(row["problem"] == grade["problem_id"] == entry["problem"] and grade["presentation_order"] == position,
                "Problem/order join")
        require(row["source"] == selected[row["problem"]], "Fixed selection changed")
        require(row["blinded_submission_sha256"] == grade["document_sha256"] == entry["submission_sha256"] and
                row["source_problem_sha256"] == grade["problem_sha256"] == entry["problem_sha256"], "Payload hashes")
        item = selected[row["problem"]]
        requirement = item["required_sign_from_C"]
        score = grade["correctness"]["score"]
        require(type(score) in (int, float) and score in (-1, -0.5, 0, 0.5, 1), "Numeric score scale")
        if requirement == "negative":
            match = score < 0
        elif requirement == "positive":
            match = score > 0
        else:
            require(requirement == "reported only", "Unknown sign requirement")
            match = None
        computed.append({"presentation_order": position, "code": code, "problem": item["problem"],
                         "source_system": item["system"], "source_path": item["path"],
                         "referee_correctness_average": item["referee_correctness_average"],
                         "required_sign": requirement, "C_correctness": score,
                         "C_exposition": grade["exposition"]["score"], "C_attribution": grade["attribution"]["score"],
                         "decisive": match is not None, "meets_requirement": match})
    require(computed == comparison["items"], "Published comparison rows differ from independent recomputation")
    decisive = [x for x in computed if x["decisive"]]
    require(len(decisive) == 8 and sum(x["required_sign"] == "negative" for x in decisive) == 5 and
            sum(x["required_sign"] == "positive" for x in decisive) == 3, "Preregistered composition")
    passing = all(x["meets_requirement"] for x in decisive)
    require(comparison["calibration_pass"] is passing and comparison["decisive_matches"] ==
            sum(x["meets_requirement"] for x in decisive), "Reported disposition mismatch")
    require(comparison["reveal_sha256"] == sha(reveal_raw), "Comparison/reveal binding")
    for name, digest in (("numeric-audit-root.json", "f48e890e1c1d2bea873b218d792be64bea16b58926e628a38888913bf2153fbe"),
                         ("numeric-audit-independent.json", "36ca4176f04e27ae80288b5955a5ee7f7ba176a7ad3e5867a6d4c4952650b159")):
        require(sha((result / name).read_bytes()) == digest, "Numeric report bytes changed")
    print(json.dumps({"status": "pass", "salted_commitment_verified": True, "frozen_grade_set_verified": 10,
                      "decisive_matches": sum(x["meets_requirement"] for x in decisive), "decisive_items": 8,
                      "record_only_items": 2, "calibration_pass": passing, "private_key_required": False,
                      "new_model_calls": 0, "scope": "Public byte commitments and preregistered signs; no independent mathematical regrading or blinding attestation."}, indent=2))


if __name__ == "__main__":
    main()
