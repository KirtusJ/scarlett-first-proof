"""Regenerate manifest.json from First Proof's Batch 3 repository at one commit.

Usage: python3 -I rehearsal/batch3/make_manifest.py --source <git directory> --commit <full SHA-1>

All bytes are read from the commit's Git objects (gitsource.py). The manifest is a closed
inventory: every file under the four Batch 3 directories at that commit is listed, with
one role each.
- model_input: the ten problem.tex files named by KEY.md, in KEY.md order;
- not_model_input: every other file under batch-3-problems/ (README, problem PDFs);
- grader_only: every file under the human-solution, AI-solution and review directories.
Only digests, sizes, paths and KEY.md's subject and author lines are recorded; no text.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gitsource  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    gitsource.check_commit(args.source, args.commit)
    entries = gitsource.tree(args.source, args.commit)
    keys = gitsource.key_rows(args.source, args.commit)
    key_paths = {row["path"]: row for row in keys}

    def entry(path, **extra):
        mode, kind, blob_id = entries[path]
        if kind != "blob" or mode not in gitsource.REGULAR_MODES:
            raise SystemExit(f"{path}: mode {mode} {kind} is not a regular file")
        data = gitsource.blob(args.source, blob_id)
        return dict(path=path, bytes=len(data), sha256=gitsource.sha256(data), git_blob=blob_id, **extra)

    files = []
    for row in keys:
        files.append(entry(row["path"], role="model_input", id=row["id"], subject=row["subject"],
                           authors=row["authors"], key_sha256=row["key_sha256"]))
        if files[-1]["sha256"] != row["key_sha256"]:
            raise SystemExit(f"{row['path']}: digest differs from KEY.md")
    for path in sorted(entries):
        if path in key_paths:
            continue
        role = "not_model_input" if path.startswith("batch-3-problems/") else "grader_only"
        files.append(entry(path, role=role))

    manifest = dict(
        source=dict(repository=gitsource.URL, commit=args.commit,
                    report="https://hexagonmath.org/pdf/2610.00244v1",
                    directories=list(gitsource.DIRECTORIES)),
        terms=dict(
            problems_solutions_outputs_reviews="CC-BY-SA-4.0 (LICENSE-DOCS), per the source NOTICE and DATA-LICENSE.md",
            first_proof_code="AGPL-3.0 (LICENSE)",
            submitted_code="Not licensed by First Proof; copyright remains with its authors",
            legend="Use, duplication, or disclosure is subject to the restrictions as stated in Agreement HR0011263E126 between the Government and the Performer.",
            attribution="First Proof Foundation, Inc., First Proof Batch 3; problem authors as listed per problem",
        ),
        roles=dict(model_input="Problem statement named by KEY.md; the only text a model under test may receive",
                   not_model_input="Other file under batch-3-problems/ (README, problem PDFs); not placed in any model message",
                   grader_only="Reference for grading and calibration; never placed in any model message"),
        files=files,
    )
    out = Path(__file__).resolve().with_name("manifest.json")
    out.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = {role: sum(f["role"] == role for f in files) for role in manifest["roles"]}
    print(f"{len(files)} files from {args.commit}: {counts}")


if __name__ == "__main__":
    main()
