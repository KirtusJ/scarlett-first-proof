"""Build a problems-only rehearsal input from First Proof's published Batch 3 repository.

Usage (from the repository root, Python 3.11 or later, git on PATH):

    python3 rehearsal/batch3/build_input.py --source work/batch-3 --out work/rehearsal-batch3

--source is a directory outside this repository. If it does not exist, the script runs
a shallow clone of https://github.com/1stproof/batch-3 into it. In either case the
checked-out commit must equal the pinned commit in manifest.json. The source is
untrusted data: this script only reads bytes from it and never executes anything in it.

Fixed before the first run:

P1. Pin. The source checkout's HEAD equals manifest["source"]["commit"].
P2. Digests. Every file listed in the manifest (problems, human solutions, AI solutions,
    reviews) exists and has the listed SHA-256 and size. Each problem digest also equals
    First Proof's own KEY.md entry, which is recorded in the manifest as "key_sha256".
P3. Separation. input.json is built only from the ten files whose role is
    "model_input". Grader-only files are read for two purposes only: to verify their
    digests (P2) and to search the finished input for their text. Every grader-only file whose text is long enough to search for (at least 2,000
    bytes) is checked not to appear verbatim in input.json. Some short problem files
    occur verbatim inside their human solutions, so the reverse direction is not checked.
P4. Format. input.json is {"problems": [{"id": "prob-001", "latex": <problem.tex text>}, ...]}
    with ids prob-001 to prob-010 in KEY.md order. This is the schema of First Proof's
    published Batch 3 protocol. It is Batch 3 implementation, not a confirmed Batch 4
    requirement, and will follow A's runner contract once that settles.
P5. No overwrite. --out must not already exist. The script writes input.json and
    receipt.json there (the receipt holds the digest of input.json and the checks passed).
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
URL = "https://github.com/1stproof/batch-3"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    commit = manifest["source"]["commit"]
    source = args.source.resolve()
    repo_root = HERE.parents[1]
    if source == repo_root or repo_root in source.parents:
        raise SystemExit("--source must lie outside this repository")
    out = args.out.resolve()
    if out.exists():
        raise SystemExit(f"refusing to overwrite {out}")

    if not source.exists():
        subprocess.run(["git", "clone", "--quiet", "--depth", "1", URL, str(source)], check=True,
                       env={**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"})
    head = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"], check=True,
                          capture_output=True, text=True).stdout.strip()
    if head != commit:
        raise SystemExit(f"P1 failed: source HEAD {head} is not the pinned commit {commit}")

    files = manifest["files"]
    for entry in files:
        path = source / entry["path"]
        if not path.is_file():
            raise SystemExit(f"P2 failed: missing {entry['path']}")
        if path.stat().st_size != entry["bytes"] or sha256(path) != entry["sha256"]:
            raise SystemExit(f"P2 failed: digest or size differs for {entry['path']}")
        if "key_sha256" in entry and entry["key_sha256"] != entry["sha256"]:
            raise SystemExit(f"P2 failed: manifest disagrees with KEY.md for {entry['path']}")

    inputs = [e for e in files if e["role"] == "model_input"]
    if [e["id"] for e in inputs] != [f"prob-{n:03d}" for n in range(1, 11)]:
        raise SystemExit("P4 failed: expected prob-001 to prob-010 in order")
    if any(not e["path"].startswith("batch-3-problems/") for e in inputs):
        raise SystemExit("P3 failed: a model input lies outside batch-3-problems/")
    problems = [dict(id=e["id"], latex=(source / e["path"]).read_text(encoding="utf-8")) for e in inputs]
    payload = json.dumps(dict(problems=problems), ensure_ascii=False, indent=1).encode("utf-8")

    leaks = []
    for entry in files:
        if entry["role"] != "grader_only" or entry["bytes"] < 2000:
            continue
        data = (source / entry["path"]).read_bytes()
        try:
            text = data.decode("utf-8").strip()
        except UnicodeDecodeError:
            continue
        if text and text in payload.decode("utf-8"):
            leaks.append(entry["path"])
    if leaks:
        raise SystemExit(f"P3 failed: grader-only text appears in the input: {leaks}")

    out.mkdir(parents=True)
    (out / "input.json").write_bytes(payload)
    receipt = dict(source=URL, commit=commit, input_sha256=hashlib.sha256(payload).hexdigest(),
                   problems=len(problems), files_verified=len(files),
                   grader_only_files=sum(e["role"] == "grader_only" for e in files),
                   checks=["P1 pin", "P2 digests and sizes", "P3 separation", "P4 format", "P5 no overwrite"])
    (out / "receipt.json").write_text(json.dumps(receipt, indent=1) + "\n", encoding="utf-8")
    print(f"PASS: {len(problems)} problems, {len(files)} files verified, input {receipt['input_sha256']}")


if __name__ == "__main__":
    main()
