"""Regenerate manifest.json from a checkout of https://github.com/1stproof/batch-3.

Usage: python3 rehearsal/batch3/make_manifest.py --source work/batch-3

The checkout is read as untrusted data. Problems are taken in the order of First Proof's
KEY.md, and each problem's digest there is copied to "key_sha256" so that
build_input.py can check the two agree. Human solutions, AI solutions and referee
reports are listed as grader-only references. Their text is never copied into this
repository.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

GRADER_DIRS = ("batch-3-human-solution", "batch-3-AI-solutions", "batch-3-reviews")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, required=True)
    source = parser.parse_args().source.resolve()
    commit = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"], check=True,
                            capture_output=True, text=True).stdout.strip()
    key = (source / "KEY.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d+) \| (.+?) \| (.+?) \| \w+ \| \[`(.+?)`\].*?`([0-9a-f]{64})` \|$", key, re.M)
    if len(rows) != 10:
        raise SystemExit(f"expected 10 KEY.md rows, found {len(rows)}")

    def entry(path, **extra):
        data = (source / path).read_bytes()
        return dict(path=path, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), **extra)

    files = [entry(path, role="model_input", id=f"prob-{int(n):03d}", subject=subject,
                   authors=authors, key_sha256=digest)
             for n, authors, subject, path, digest in rows]
    for directory in GRADER_DIRS:
        for path in sorted(p for p in (source / directory).rglob("*") if p.is_file()):
            files.append(entry(path.relative_to(source).as_posix(), role="grader_only"))
    manifest = dict(
        source=dict(repository="https://github.com/1stproof/batch-3", commit=commit,
                    report="https://hexagonmath.org/pdf/2610.00244v1"),
        terms=dict(
            problems_solutions_outputs_reviews="CC-BY-SA-4.0 (LICENSE-DOCS), per the source NOTICE and DATA-LICENSE.md",
            first_proof_code="AGPL-3.0 (LICENSE)",
            submitted_code="Not licensed by First Proof; copyright remains with its authors",
            legend="Use, duplication, or disclosure is subject to the restrictions as stated in Agreement HR0011263E126 between the Government and the Performer.",
            attribution="First Proof Foundation, Inc., First Proof Batch 3; problem authors as listed per problem",
        ),
        roles=dict(model_input="Problem statement; the only text a model under test may receive",
                   grader_only="Reference for grading and calibration; never placed in any model message"),
        files=files,
    )
    out = Path(__file__).resolve().with_name("manifest.json")
    out.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(files)} files from {commit}")


if __name__ == "__main__":
    main()
