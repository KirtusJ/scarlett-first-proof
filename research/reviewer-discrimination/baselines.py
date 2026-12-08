"""Dev-split baselines at the 0-false-release operating point (proposal R).

Reads labels-batch2-dev.json next to this file and prints, for each predeclared
single-feature rule, how many items it releases with no reject or major revision
released. Standard library only: python3 -I baselines.py
"""
import json
from pathlib import Path

items = json.loads((Path(__file__).with_name("labels-batch2-dev.json")).read_text())["items"]
neg = [i for i in items if i["strict_label"] in ("invalid", "middle")]
strict = [i for i in items if i["strict_label"] == "strict_valid"]
flagged = [i for i in items if i["strict_label"] == "flagged_valid"]
assert (len(neg), len(strict), len(flagged)) == (22, 8, 9)


def report(name, release):
    s = sum(map(release, strict)); f = sum(map(release, flagged)); n = sum(map(release, neg))
    assert n == 0, name
    print(f"{name}: strict_valid {s}/8, flagged_valid {f}/9, negatives 0/22")


hi, lo = max(i["bytes"] for i in neg), min(i["bytes"] for i in neg)
report("constant withhold", lambda i: False)
report(f"length > {hi}", lambda i: i["bytes"] > hi)
report(f"length < {lo}", lambda i: i["bytes"] < lo)
for key in ("system", "problem"):
    for v in sorted({i[key] for i in items}, key=str):
        if not any(i[key] == v for i in neg):
            report(f"{key} = {v}", lambda i, v=v: i[key] == v)
