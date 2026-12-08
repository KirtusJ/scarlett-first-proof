"""Reconstruct the pinned Batch 3 input and measure inventory coverage.

Upstream grader files are hashed as bytes, never printed or copied into this
report. The exact producer builder runs from a temporary source snapshot.
No model or E output is involved.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

SCARLETT_PIN = "caf20eb33f8d00da158caf2fec7573ef62fb0731"
UPSTREAM_PIN = "5908aab1a1067d0e858294950537d0c471d7bb7f"
BASE = "rehearsal/batch3/"
EXPECTED_INPUT = "d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9"
ROOTS = ("batch-3-problems", "batch-3-human-solution", "batch-3-AI-solutions", "batch-3-reviews")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def blob(repo, commit, path):
    return git(repo, "show", commit+":"+path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    started, clock = datetime.now(timezone.utc).isoformat(), time.monotonic()
    manifest_bytes = blob(args.repo, SCARLETT_PIN, BASE+"manifest.json")
    builder = blob(args.repo, SCARLETT_PIN, BASE+"build_input.py")
    manifest = json.loads(manifest_bytes)
    if manifest["source"]["commit"] != UPSTREAM_PIN:
        raise ValueError("Unexpected upstream source pin")
    head = git(args.source, "rev-parse", "HEAD").decode().strip()
    clean_before = git(args.source, "status", "--porcelain") == b""
    if head != UPSTREAM_PIN or not clean_before:
        raise ValueError("Supply a clean checkout at the exact upstream pin")

    tree = {}
    for raw in git(args.source, "ls-tree", "-r", "-z", UPSTREAM_PIN, *ROOTS).split(b"\0"):
        if not raw:
            continue
        header, raw_path = raw.split(b"\t", 1)
        mode, kind, oid = header.decode().split()
        tree[raw_path.decode()] = {"mode":mode, "type":kind, "oid":oid}
    rows = []
    for entry in manifest["files"]:
        path = entry["path"]
        content = blob(args.source, UPSTREAM_PIN, path)
        checkout = (args.source/path).read_bytes()
        rows.append(dict(path=path, role=entry["role"], git_blob=tree[path]["oid"],
                         bytes=len(content), sha256=sha(content),
                         declared_bytes_match=len(content)==entry["bytes"],
                         declared_digest_match=sha(content)==entry["sha256"],
                         checkout_equals_git_blob=checkout==content))
    (args.out/"listed-file-checks.json").write_text(json.dumps(rows, indent=2)+"\n")

    key_bytes = blob(args.source, UPSTREAM_PIN, "KEY.md")
    key = []
    for line in key_bytes.decode("utf-8").splitlines():
        cells = [cell.strip() for cell in line.split("|")[1:-1]]
        if len(cells) != 6 or not cells[0].isdigit():
            continue
        link = re.fullmatch(r"\[\x60([^\x60]+)\x60\]\(([^)]+)\)", cells[4])
        digest = cells[5].strip(chr(96))
        if link is None or link[1] != link[2] or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("Unsupported KEY row")
        key.append(dict(number=int(cells[0]), authors=cells[1], subject=cells[2],
                        path=link[1], sha256=digest))
    if [row["number"] for row in key] != list(range(1,11)):
        raise ValueError("KEY does not contain exactly ten ordered problems")
    inputs = [row for row in manifest["files"] if row["role"] == "model_input"]
    problems, problem_checks = [], []
    for row, entry in zip(key, inputs, strict=True):
        number = row["number"]
        expected_path = f"batch-3-problems/problem-{number:02d}/problem.tex"
        content = blob(args.source, UPSTREAM_PIN, expected_path)
        checks = dict(exact_path=row["path"]==entry["path"]==expected_path,
                      exact_id=entry["id"]==f"prob-{number:03d}",
                      source_key_digest=sha(content)==row["sha256"],
                      manifest_key_digest=entry.get("key_sha256")==row["sha256"],
                      manifest_digest=entry["sha256"]==row["sha256"],
                      metadata=entry["authors"]==row["authors"] and entry["subject"]==row["subject"])
        problem_checks.append(dict(id=entry["id"], path=expected_path, bytes=len(content),
                                   sha256=sha(content), carriage_returns=content.count(b"\r"),
                                   checks=checks, passed=all(checks.values())))
        problems.append(dict(id=entry["id"], latex=content.decode("utf-8")))
    independent_input = json.dumps(dict(problems=problems),ensure_ascii=False,indent=1).encode("utf-8")

    with tempfile.TemporaryDirectory(prefix="director-d-batch3-builder-") as temporary:
        root = Path(temporary)
        tool = root/"repo"/BASE
        tool.mkdir(parents=True)
        (tool/"build_input.py").write_bytes(builder)
        (tool/"manifest.json").write_bytes(manifest_bytes)
        out = root/"built"
        command = [sys.executable,"-I",str(tool/"build_input.py"),"--source",str(args.source.resolve()),"--out",str(out)]
        builder_started, builder_clock = datetime.now(timezone.utc).isoformat(), time.monotonic()
        process = subprocess.run(command,capture_output=True,timeout=120)
        builder_elapsed = time.monotonic()-builder_clock
        (args.out/"builder.stdout").write_bytes(process.stdout)
        (args.out/"builder.stderr").write_bytes(process.stderr)
        built = (out/"input.json").read_bytes() if (out/"input.json").exists() else None
        producer_receipt = json.loads((out/"receipt.json").read_bytes()) if (out/"receipt.json").exists() else None
        (args.out/"producer-receipt.json").write_text(json.dumps(producer_receipt,indent=2)+"\n")
        execution = dict(argv_representation="Paths normalized to temporary snapshot and supplied source; flags unchanged",
                         argv=["python","-I","<snapshot>/rehearsal/batch3/build_input.py","--source","<pinned-upstream-checkout>","--out","<fresh-output>"],
                         interpreter=sys.version, interpreter_binary_sha256=sha(Path(sys.executable).resolve().read_bytes()),
                         builder_sha256=sha(builder), started_utc=builder_started, elapsed_seconds=builder_elapsed,
                         exit=process.returncode, stdout_sha256=sha(process.stdout), stderr_sha256=sha(process.stderr))
        (args.out/"builder-execution.json").write_text(json.dumps(execution,indent=2)+"\n")

    listed = {row["path"] for row in manifest["files"]}
    omitted = sorted(set(tree)-listed)
    clean_after = git(args.source,"status","--porcelain") == b""
    checks = dict(source_head_matches=head==UPSTREAM_PIN, source_clean_before=clean_before,
                  source_clean_after=clean_after, unique_manifest_paths=len(listed)==len(rows),
                  all_listed_blob_checks=all(all(row[k] for k in ("declared_bytes_match","declared_digest_match","checkout_equals_git_blob")) for row in rows),
                  all_problem_key_checks=all(row["passed"] for row in problem_checks),
                  producer_exit_zero=process.returncode==0,
                  reconstructed_input_equals_producer=built==independent_input,
                  reconstructed_input_matches_recorded_digest=sha(independent_input)==EXPECTED_INPUT)
    report = dict(schema="director-d-batch3-source-audit/1", started_utc=started,
                  elapsed_seconds=time.monotonic()-clock, scarlett_commit=SCARLETT_PIN, upstream_commit=UPSTREAM_PIN,
                  script_sha256=sha(Path(__file__).read_bytes()), manifest_sha256=sha(manifest_bytes),
                  builder_sha256=sha(builder), upstream_key_sha256=sha(key_bytes),
                  checked_files=len(rows), checked_file_bytes=sum(row["bytes"] for row in rows),
                  model_input_files=len(inputs), grader_only_files=sum(row["role"]=="grader_only" for row in rows),
                  upstream_files_in_declared_directories=len(tree), manifest_covers_every_upstream_file=not omitted,
                  omitted_paths=omitted, problems=problem_checks,
                  input_bytes=len(independent_input), input_sha256=sha(independent_input),
                  byte_identical_to_producer=built==independent_input,
                  authentic_input_checks=checks, authentic_input_checks_passed=all(checks.values()),
                  new_model_inference_calls=0, e_outputs_opened=0,
                  grader_content_handling="Read as bytes for hashes and by the supplied builder's separation check; no grader text is printed or deposited",
                  scope="Authentic reconstruction and explicit inventory coverage; boundary mutations are recorded separately")
    (args.out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:report[k] for k in ("checked_files","model_input_files","grader_only_files","upstream_files_in_declared_directories","manifest_covers_every_upstream_file","omitted_paths","input_bytes","input_sha256","authentic_input_checks_passed","new_model_inference_calls","e_outputs_opened")},indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
