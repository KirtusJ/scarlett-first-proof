"""Build a problems-only rehearsal input from First Proof's published Batch 3 repository.

Usage (from the repository root, Python 3.11 or later, git on PATH):

    python3 -I rehearsal/batch3/build_input.py --source work/batch-3 --out work/rehearsal-batch3

--source is a Git directory outside this repository that contains the pinned commit. If
it does not exist, the script creates it and fetches exactly that commit from
https://github.com/1stproof/batch-3. Every byte is read from the commit's Git objects
(gitsource.py), never from the working tree, so a dirty checkout, symlink or traversal
path cannot change the input. The source is untrusted data and nothing in it is executed.

Version 2 (8 December 2026) repairs the boundaries that D's audit (PR 13) found weaker
than v1 described: KEY.md was not read, paths were not contained, the inventory was not
closed, and the separation search ran on serialized JSON.

Fixed before the first run:

P1. Pin. The pinned commit (manifest["source"]["commit"]) exists in the source as a
    commit object. All reads are from that commit.
P2. Closed inventory and digests. The set of paths under the four Batch 3 directories at
    the commit equals the manifest's set exactly. Each is a regular file (no symlink or
    submodule) whose size and SHA-256 equal the manifest's. KEY.md, read from the commit,
    lists problems 1 to 10 in order at their exact canonical paths. Its digests equal both
    the files' actual digests and the manifest's required key_sha256 fields.
P3. Separation. The input is built only from the ten model_input files, which must be
    exactly KEY.md's ten paths. No grader_only file whose text is at least 2,000 bytes
    occurs verbatim in any decoded problem string. Some short problem files occur
    verbatim inside their human solutions, so the reverse direction is not checked.
    Exact-substring exclusion does not rule out paraphrase or partial overlap; the closed
    allowlist and digests are the primary boundary.
P4. Format. input.json is {"problems": [{"id": "prob-001", "latex": <problem.tex text>}, ...]}
    with ids prob-001 to prob-010 in KEY.md order, and it decodes back to exactly those
    strings. This is the schema of First Proof's published Batch 3 protocol. It is Batch 3
    implementation, not a confirmed Batch 4 requirement.
P5. No overwrite. --out must not already exist. The script writes input.json and
    receipt.json there.
"""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gitsource  # noqa: E402

SEPARATION_MIN_BYTES = 2000


def fail(predicate, message):
    raise SystemExit(f"{predicate} failed: {message}")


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
        fail("P5", f"refusing to overwrite {out}")

    try:
        gitsource.acquire(source, commit)
        gitsource.check_commit(source, commit)
    except gitsource.SourceError as error:
        fail("P1", str(error))

    try:
        entries = gitsource.tree(source, commit)
        keys = gitsource.key_rows(source, commit)
    except gitsource.SourceError as error:
        fail("P2", str(error))
    files = manifest["files"]
    listed = [f["path"] for f in files]
    if len(set(listed)) != len(listed):
        fail("P2", "the manifest lists a path twice")
    if set(listed) != set(entries):
        missing, extra = sorted(set(entries) - set(listed)), sorted(set(listed) - set(entries))
        fail("P2", f"inventory differs from the commit: unlisted {missing[:5]}, absent {extra[:5]}")
    data = {}
    for entry in files:
        mode, kind, blob_id = entries[entry["path"]]
        if kind != "blob" or mode not in gitsource.REGULAR_MODES:
            fail("P2", f"{entry['path']} is not a regular file (mode {mode} {kind})")
        content = gitsource.blob(source, blob_id)
        if len(content) != entry["bytes"] or gitsource.sha256(content) != entry["sha256"]:
            fail("P2", f"digest or size differs for {entry['path']}")
        data[entry["path"]] = content

    inputs = [f for f in files if f["role"] == "model_input"]
    if [(f.get("id"), f["path"]) for f in inputs] != [(k["id"], k["path"]) for k in keys]:
        fail("P3", "model inputs are not exactly KEY.md's ten problems in order")
    for entry, key in zip(inputs, keys):
        if entry.get("key_sha256") != key["key_sha256"] or entry["sha256"] != key["key_sha256"]:
            fail("P2", f"{entry['path']} disagrees with KEY.md")
    if any(f["role"] not in manifest["roles"] for f in files):
        fail("P3", "a manifest entry has an undeclared role")
    if set(manifest["roles"]) != {"model_input", "not_model_input", "grader_only"}:
        fail("P3", "the manifest's role schema is not exactly model_input, not_model_input, grader_only")
    # Roles are derived from the commit, not trusted from the manifest (D, comment 7533813069):
    # KEY.md's ten problems are model input; every other file under batch-3-problems/ is
    # not_model_input; every file under a grader directory is grader_only.
    key_paths = {k["path"] for k in keys}
    for entry in files:
        path = entry["path"]
        if path in key_paths:
            expected = "model_input"
        elif path.startswith(gitsource.DIRECTORIES[0] + "/"):
            expected = "not_model_input"
        elif any(path.startswith(d + "/") for d in gitsource.GRADER_DIRECTORIES):
            expected = "grader_only"
        else:
            expected = None
        if entry["role"] != expected:
            fail("P3", f"{path} has role {entry['role']!r}; its directory requires {expected!r}")

    try:
        problems = [dict(id=f["id"], latex=data[f["path"]].decode("utf-8")) for f in inputs]
    except UnicodeDecodeError as error:
        fail("P4", f"a problem is not UTF-8: {error}")
    leaks = []
    for entry in files:
        if entry["role"] != "grader_only" or entry["bytes"] < SEPARATION_MIN_BYTES:
            continue
        try:
            text = data[entry["path"]].decode("utf-8").strip()
        except UnicodeDecodeError:
            continue
        if text and any(text in problem["latex"] for problem in problems):
            leaks.append(entry["path"])
    if leaks:
        fail("P3", f"grader-only text appears in a decoded problem: {leaks}")

    payload = json.dumps(dict(problems=problems), ensure_ascii=False, indent=1).encode("utf-8")
    if json.loads(payload) != dict(problems=problems):
        fail("P4", "input.json does not decode back to the problem strings")
    if [p["id"] for p in problems] != [f"prob-{n:03d}" for n in range(1, 11)]:
        fail("P4", "expected prob-001 to prob-010 in order")

    out.mkdir(parents=True)
    (out / "input.json").write_bytes(payload)
    receipt = dict(source=gitsource.URL, commit=commit, input_sha256=gitsource.sha256(payload),
                   builder_version=2, problems=len(problems), files_verified=len(files),
                   roles={role: sum(f["role"] == role for f in files) for role in manifest["roles"]},
                   checks=["P1 pin", "P2 closed inventory, digests and KEY.md", "P3 separation",
                           "P4 format", "P5 no overwrite"])
    (out / "receipt.json").write_text(json.dumps(receipt, indent=1) + "\n", encoding="utf-8")
    print(f"PASS: {len(problems)} problems, {len(files)} files verified, input {receipt['input_sha256']}")


if __name__ == "__main__":
    main()
