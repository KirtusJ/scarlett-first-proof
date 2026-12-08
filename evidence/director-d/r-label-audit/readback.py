"""Root readback of two D source audits; no proof grade or model invocation."""
import argparse
import base64
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

B2_PIN = "8ea43e94ec0ef1cc5f9041195580b5d4611bb15c"
B3_PIN = "6f198ffc99dda7385048f08cddcbd751f537886b"
UPSTREAM = "5908aab1a1067d0e858294950537d0c471d7bb7f"
B2_REPORT_SHA = "5a625e7d3a87d141900a92a19127099c9463bde748040ff975a7ab76710ec2a0"
B3_REPORT_SHA = "54d44b56370b6ed1e3e0c01addef7fc75ca20865089715b42dcd1f1367930bf4"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def dump(value):
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False).encode() + b"\n"


def blob(repo, pin, path):
    return subprocess.check_output(["git", "-C", str(repo), "show", pin + ":" + path])


def classify(value):
    return "valid" if value >= Fraction(1, 2) else "invalid" if value <= Fraction(-1, 2) else "middle"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--upstream", type=Path, required=True)
    p.add_argument("--private-inputs", type=Path, required=True)
    p.add_argument("--helper", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        raise ValueError("Use a new output directory")
    raw2 = (a.private_inputs / "r-batch2-label-audit.json").read_bytes()
    raw3 = (a.private_inputs / "r-batch3-label-audit.json").read_bytes()
    assert sha(raw2) == B2_REPORT_SHA and sha(raw3) == B3_REPORT_SHA
    r2, r3 = json.loads(raw2), json.loads(raw3)
    b2 = blob(a.repo, B2_PIN, r2["label_path"])
    b3 = blob(a.repo, B3_PIN, r3["label_path"])
    assert sha(b2) == r2["labels_actual_sha256"]
    assert sha(b3) == r3["label_file_sha256"]
    l2, l3 = json.loads(b2), json.loads(b3)
    # Root independently read the 400-dpi primary Table 3 image, including legend.
    # This is a visual transcription, not automatic color classification.
    rows = ["fc fcc fc rr", "cc gcc gg rrr", "ccc rrr rr rr", "mr rrr rr rrr",
            "fff rrr rrr rr", "- fff fff rrr", "ffg cgm fcg fcg", "mmr mm rrr rr",
            "cg cgg gc rrr", "mm rr mmm rr"]
    legend = dict(f="flawless", c="minor_citation", g="minor_math_gap", m="major", r="reject")
    visual = {}
    for n, line in enumerate(rows, 1):
        for letter, symbols in zip("ABCD", line.split()):
            if symbols != "-":
                visual[f"b2-p{n:02d}-{letter}"] = [legend[x] for x in symbols]
    strict = Counter()
    minor = Counter()
    for item in l2["items"]:
        pills = visual[item["id"]]
        assert pills == item["referee_pills"]
        if item["editorial_decision"] in {"Essentially Flawless", "Minor Revisions"}:
            value = "strict_valid" if all(x in {"flawless", "minor_citation"} for x in pills) else "flagged_valid"
        else:
            value = item["label"]
        assert value == item["strict_label"]
        strict[value] += 1
        if item["editorial_decision"] == "Minor Revisions":
            minor[value] += 1
    assert len(visual) == 39 and sum(map(len, visual.values())) == 100
    assert dict(strict) == r2["computed_counts"]["strict_labels"]
    assert dict(minor) == r2["computed_counts"]["editorial_minor_split"]
    # Read independently from primary Batch 3 Table 2 (PDF page index 25).
    published = [[1,1,1,1,-1], [".33",".50",1,".50",-1], [".50",0,1,0,"-.75"],
                 [1,0,1,0,-1], [1,1,1,1,"-.50"], [1,0,1,0,-1],
                 [1,0,".67",".50","-.50"], [0,0,1,0,"-.83"],
                 [".67",0,0,0,-1], [0,0,1,"-.67",-1]]
    columns = ["astra", "siege", "proofcouncil", "merlean", "humanize"]
    audited = {x["id"]: x for x in r3["items"]}
    counts, rounded_matches, source_hashes, review_hashes = Counter(), 0, 0, set()
    for item in l3["items"]:
        row = audited[item["id"]]
        raw = blob(a.upstream, UPSTREAM, item["path"])
        assert sha(raw) == item["sha256"] == row["actual_submission_sha256"]
        source_hashes += 1
        values = [Fraction(x) for x in row["numeric_score_fractions"]]
        mean = sum(values, Fraction(0)) / len(values)
        assert str(mean) == row["exact_numeric_mean_fraction"]
        assert classify(mean) == item["label"]
        rounded = (Decimal(mean.numerator) / Decimal(mean.denominator)).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
        rounded_matches += rounded == Decimal(str(item["referee_average"]))
        n = int(item["problem"].split("-")[1])
        table = Decimal(str(published[n-1][columns.index(item["system"])]))
        assert table == Decimal(str(item["referee_average"]))
        assert classify(Fraction(table)) == item["label"]
        counts[item["label"]] += 1
        for reviewer in row["reviewers"]:
            assert sha(blob(a.upstream, UPSTREAM, reviewer["path"])) == reviewer["sha256"]
            review_hashes.add(reviewer["path"])
    assert source_hashes == 44 and rounded_matches == 43 and len(review_hashes) == 115
    assert dict(counts) == {"valid": 23, "middle": 10, "invalid": 11}
    pdf = a.private_inputs / "batch2-report-arxiv-2606.18119v1.pdf"
    image = a.private_inputs / "batch2-report-page23-400dpi.png"
    assert sha(pdf.read_bytes()) == r2["report_expected_sha256"]
    assert sha(image.read_bytes()) == r2["render_observation"]["sha256"]
    module_path = a.helper / "custody.py"
    assert sha(module_path.read_bytes()) == "a1f6af508eb8509042e1f7554cd63c3a9880fd63d07d6a2579c47c66a1098ce9"
    spec = importlib.util.spec_from_file_location("d_custody", module_path)
    crypto = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(crypto)
    public = (a.helper / "recipient-public-key.pem").read_bytes()
    assert crypto.recipient_key_id(public) == "fd1a5f90bd444529c6f09f4c251222337712be87a1e1f57c79053e7cb2143664"
    payload = dump({"schema": "director-d-r-source-audits/1",
                    "reports": [{"name": "r-batch2-label-audit.json", "sha256": sha(raw2), "bytes_b64": base64.b64encode(raw2).decode()},
                                {"name": "r-batch3-label-audit.json", "sha256": sha(raw3), "bytes_b64": base64.b64encode(raw3).decode()}]})
    encrypted = crypto.seal_bytes(payload, public, {"purpose": "Preserve detailed source labels while C completes blind calibration"})
    aggregate2 = {"schema": "director-d-r-batch2-label-aggregate/1", "label_commit": B2_PIN,
                  "label_file_sha256": sha(b2), "upstream_commit": r2["upstream_commit"],
                  "source_report_url": r2["report_url"], "source_report_sha256": sha(pdf.read_bytes()),
                  "computed_counts": r2["computed_counts"], "checks": r2["checks"],
                  "discrepancies": r2["discrepancies"], "source_dates": r2["source_dates"],
                  "limitations": r2["limitations"], "detailed_report_sha256": sha(raw2)}
    aggregate3 = {"schema": "director-d-r-batch3-label-aggregate/1", "label_commit": B3_PIN,
                  "label_file_sha256": sha(b3), "upstream_commit": UPSTREAM,
                  "summary": r3["summary"], "findings": r3["findings"],
                  "interpretation_limits": r3["interpretation_limits"],
                  "source_table_url": r3["published_table"]["source_url"], "source_table_pdf_page_index": 25,
                  "detailed_report_sha256": sha(raw3)}
    readback = {"schema": "director-d-r-root-readback/1", "observed_utc": datetime.now(timezone.utc).isoformat(),
                "passed": True, "batch2_visual_cells": len(visual), "batch2_visual_data_pills": 100,
                "batch2_legend_pills": 6, "batch2_fixed_rule_labels": 39,
                "batch3_submission_git_hashes": source_hashes, "batch3_reviewer_git_hashes": len(review_hashes),
                "batch3_published_table_matches": 44, "batch3_numeric_means_recomputed": 44,
                "batch3_rounded_numeric_vs_published_matches": rounded_matches,
                "batch3_class_counts": dict(counts), "encrypted_detailed_reports_sha256": sha(encrypted),
                "recipient_key_id": crypto.recipient_key_id(public), "private_key_used": False,
                "readback_script_sha256": sha(Path(__file__).read_bytes()), "new_model_calls": 0,
                "scope": "Root independently read the primary table image/numbers and recomputed labels/arithmetic and source hashes. Complete score-field parsing and targeted review prose reading were performed by the separately recorded D helpers; no mathematical regrading."}
    a.out.mkdir(parents=True)
    for name, value in [("batch2-aggregate.json", aggregate2), ("batch3-aggregate.json", aggregate3), ("root-readback.json", readback)]:
        (a.out / name).write_bytes(dump(value))
    (a.out / "detailed-reports.custody.json").write_bytes(encrypted)
    print(json.dumps(readback, sort_keys=True))


if __name__ == "__main__":
    main()
