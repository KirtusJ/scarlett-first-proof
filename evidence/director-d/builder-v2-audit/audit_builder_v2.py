#!/usr/bin/env python3
"""Bounded independent v2 source reconstruction and prior-boundary controls."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

TARGET = "73bfee2028a81692047e97030655e11ada7a3d58"
LATER = "2f8e22ed075a0cde62fd52d932b2c21b43711203"
PIN = "5908aab1a1067d0e858294950537d0c471d7bb7f"
INPUT_DIGEST = "d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9"
DIRECTORIES = ("batch-3-problems", "batch-3-human-solution", "batch-3-AI-solutions", "batch-3-reviews")
FILES = ["rehearsal/batch3/" + n for n in
         ["build_input.py", "gitsource.py", "make_manifest.py", "manifest.json", "README.md"]]
FILES += ["tests/test_rehearsal_input.py"]
BASE = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)


def tree(repo, commit):
    # Enumerate the whole commit, then filter locally, independently of gitsource.tree.
    selected = {}
    for record in git(repo, "ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if not record:
            continue
        meta, name = record.split(b"\t", 1)
        path = name.decode("utf-8")
        if path.split("/", 1)[0] in DIRECTORIES:
            mode, kind, blob = meta.decode("ascii").split()
            selected[path] = dict(mode=mode, kind=kind, git_blob=blob)
    return selected


def problem_path(number):
    return f"batch-3-problems/problem-{number:02d}/problem.tex"


def serialize(problems):
    return json.dumps({"problems": problems}, ensure_ascii=False, indent=1).encode("utf-8")


def run_logged(argv, folder, *, cwd, env, timeout=60):
    folder.mkdir(parents=True)
    record = {"argv": [str(a) for a in argv], "cwd": str(cwd),
              "started_utc": datetime.now(timezone.utc).isoformat(), "stream_representation": "original subprocess bytes"}
    save(folder / "request.json", record)
    begin = time.perf_counter()
    try:
        result = subprocess.run(record["argv"], cwd=cwd, env=env, capture_output=True, timeout=timeout)
        record.update(exit=result.returncode, timed_out=False)
        stdout, stderr = result.stdout, result.stderr
    except subprocess.TimeoutExpired as error:
        record.update(exit=None, timed_out=True)
        stdout, stderr = error.stdout or b"", error.stderr or b""
    except OSError as error:
        record.update(exit=None, timed_out=False, launch_error=repr(error))
        stdout, stderr = b"", b""
    record["elapsed_seconds"] = time.perf_counter() - begin
    for name, raw in [("stdout", stdout), ("stderr", stderr)]:
        (folder / f"{name}.bin").write_bytes(raw)
        record[f"{name}_bytes"] = len(raw)
        record[f"{name}_sha256"] = sha(raw)
    save(folder / "execution.json", record)
    return record, stdout, stderr


def key_rows(raw):
    # Column parser, not the producer's regex. No producer helper is imported.
    rows = []
    for line in raw.decode("utf-8").splitlines():
        cells = [part.strip() for part in line.split("|")]
        if len(cells) < 2 or not cells[1].isdigit():
            continue
        if len(cells) != 8:
            raise ValueError("Unexpected KEY table shape")
        number = int(cells[1])
        rows.append({"number": number, "authors": cells[2], "subject": cells[3],
                     "path": cells[5].split("`")[1], "sha256": cells[6].strip("`")})
    if [r["number"] for r in rows] != list(range(1, 11)):
        raise ValueError("Wrong KEY row order")
    if any(r["path"] != problem_path(r["number"]) for r in rows):
        raise ValueError("Wrong KEY canonical path")
    return rows


def authentic_audit(source, manifest, folder):
    entries = tree(source, PIN)
    listed = {item["path"]: item for item in manifest["files"]}
    keys_raw = git(source, "show", f"{PIN}:KEY.md")
    keys = key_rows(keys_raw)
    checks, problem_bytes = [], {}
    paths = {problem_path(n) for n in range(1, 11)}
    for path, entry in sorted(entries.items()):
        raw = git(source, "show", f"{PIN}:{path}")
        item = listed.get(path, {})
        role = "model_input" if path in paths else (
            "not_model_input" if path.startswith("batch-3-problems/") else "grader_only")
        check = dict(path=path, **entry, bytes=len(raw), sha256=sha(raw), independent_role=role,
                     role_matches=item.get("role") == role,
                     digest_matches=item.get("sha256") == sha(raw),
                     size_matches=item.get("bytes") == len(raw),
                     blob_matches=item.get("git_blob") == entry["git_blob"],
                     regular=entry["kind"] == "blob" and entry["mode"] in ("100644", "100755"))
        checks.append(check)
        if path in paths:
            problem_bytes[path] = raw
    key_checks = []
    problems = []
    for row in keys:
        item = listed[row["path"]]
        data = problem_bytes[row["path"]]
        key_checks.append({"number": row["number"], "path": row["path"],
                           "digest_matches": row["sha256"] == sha(data) == item["key_sha256"],
                           "metadata_matches": row["authors"] == item["authors"] and row["subject"] == item["subject"]})
        problems.append({"id": f"prob-{row['number']:03d}", "latex": data.decode("utf-8")})
    payload = serialize(problems)
    report = {
        "source_commit": PIN, "source_HEAD": git(source, "rev-parse", "HEAD").decode().strip(),
        "working_tree_clean": git(source, "status", "--porcelain=v1") == b"",
        "replace_refs_absent": git(source, "replace", "-l") == b"",
        "tree_entries": len(entries), "manifest_entries": len(manifest["files"]),
        "unique_manifest_paths": len(listed), "sets_equal": set(entries) == set(listed),
        "role_counts": dict(Counter(c["independent_role"] for c in checks)),
        "all_file_checks_match": all(all(c[k] for k in
            ["role_matches", "digest_matches", "size_matches", "blob_matches", "regular"]) for c in checks),
        "KEY_sha256": sha(keys_raw), "key_checks": key_checks,
        "all_key_checks_match": all(c["digest_matches"] and c["metadata_matches"] for c in key_checks),
        "independent_input_bytes": len(payload), "independent_input_sha256": sha(payload),
        "expected_input_sha256_matches": sha(payload) == INPUT_DIGEST,
        "method": "Whole-tree enumeration filtered locally; git show COMMIT:path bytes; independent column-based KEY parser; published JSON serialization. No producer import or generator used.",
        "grader_text_exposure": "Bytes read only inside local hash computation; no actual grader content included in reports or shown to a model.",
    }
    save(folder / "listed-file-checks.json", checks)
    save(folder / "report.json", report)
    return report


class Fixture:
    def __init__(self, root, evidence, env):
        self.root, self.evidence, self.env = root, evidence, env
        self.source = root / "source"
        self.source.mkdir(parents=True)
        self.commands = []

    def command(self, *args):
        result = subprocess.run(["git", "-C", str(self.source), *args], env=self.env, capture_output=True)
        self.commands.append({"argv": ["git", "-C", str(self.source), *args], "exit": result.returncode,
                              "stdout": result.stdout.decode(errors="replace"), "stderr": result.stderr.decode(errors="replace")})
        save(self.evidence / "fixture-git-commands.json", self.commands)
        if result.returncode:
            raise RuntimeError("Synthetic Git fixture setup failed; see retained command receipt")
        return result.stdout

    def create(self, case):
        escaped = 'D independent synthetic reference: "quoted" \\text\n' + ('line "two" \\marker\n' * 150)
        plain = "D independent plain synthetic reference " + "r" * 2400
        self.grader = plain if case == "plain-grader-leak" else escaped
        data = {problem_path(n): (f"D independent synthetic statement {n}.\r\n" if n == 4
                                  else f"D independent synthetic statement {n}.\n").encode()
                for n in range(1, 11)}
        if case in ("escaped-grader-leak", "plain-grader-leak", "grader-role-launder"):
            data[problem_path(4)] = ("Synthetic prefix\n" + self.grader + "\nSynthetic suffix").encode()
        data.update({"batch-3-problems/README.md": b"D synthetic inventory extra\n",
                     "batch-3-problems/problem-07/problem.pdf": b"%PDF-synthetic-inventory-only\n",
                     "batch-3-human-solution/problem-04/reference.tex": self.grader.encode(),
                     "batch-3-AI-solutions/problem-04/reference.tex": b"short synthetic AI marker\n",
                     "batch-3-reviews/problem-04/reference.tex": b"short synthetic review marker\n"})
        if case == "committed-input-symlink":
            data[problem_path(7)] = b"../../../outside-proof.tex"
        for path, raw in data.items():
            destination = self.source / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            if case == "committed-input-symlink" and path == problem_path(7):
                destination.symlink_to(raw.decode())
            else:
                destination.write_bytes(raw)
        (self.root / "outside-proof.tex").write_bytes(b"D outside synthetic file; never an allowed source\n")
        rows = []
        for n in range(1, 11):
            path = problem_path(n)
            digest = "0" * 64 if case == "changed-actual-key" and n == 3 else sha(data[path])
            rows.append(f"| {n} | D fixture author {n} | synthetic {n} | d{n:02d} | [`{path}`]({path}) | `{digest}` |")
        if case != "missing-actual-key":
            (self.source / "KEY.md").write_text("# D synthetic KEY\n\n" + "\n".join(rows) + "\n")
        self.command("init", "--quiet")
        self.command("add", "--all")
        self.command("-c", "user.name=D synthetic control", "-c", "user.email=control@invalid",
                     "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "D synthetic fixture")
        commit = self.command("rev-parse", "HEAD").decode().strip()
        entries = tree(self.source, commit)
        files = []
        ordered = [problem_path(n) for n in range(1, 11)] + sorted(set(data) - {problem_path(n) for n in range(1, 11)})
        for path in ordered:
            role = ("model_input" if path in [problem_path(n) for n in range(1, 11)] else
                    "not_model_input" if path.startswith("batch-3-problems/") else "grader_only")
            entry = {"path": path, "bytes": len(data[path]), "sha256": sha(data[path]),
                     "git_blob": entries[path]["git_blob"], "role": role}
            if role == "model_input":
                n = int(path.split("/")[1].split("-")[1])
                entry.update(id=f"prob-{n:03d}", key_sha256=sha(data[path]),
                             authors=f"D fixture author {n}", subject=f"synthetic {n}")
            files.append(entry)
        manifest = {"source": {"repository": "D-local-synthetic-control", "commit": commit,
                                "directories": list(DIRECTORIES)},
                    "roles": {"model_input": "synthetic problem", "not_model_input": "synthetic other",
                              "grader_only": "synthetic reference"}, "files": files}
        self.data, self.commit, self.manifest = data, commit, manifest
        return manifest


PLAN = [
    ("unchanged-synthetic", 0, None, "Accept independently constructed canonical fixture"),
    ("traversal-outside-source", 1, "P2 failed: inventory differs", "Reject formerly accepted path traversal"),
    ("working-symlink-and-key", 0, None, "Ignore uncommitted input symlink and KEY edits; retain pinned bytes"),
    ("committed-input-symlink", 1, "is not a regular file", "Reach actual builder regular-mode guard with matching synthetic pin and inventory"),
    ("changed-actual-key", 1, "disagrees with KEY.md", "Reject changed committed KEY digest independently of manifest duplicate field"),
    ("missing-actual-key", 1, "P2 failed", "Require real KEY blob at pin"),
    ("missing-key-fields", 1, "disagrees with KEY.md", "Require manifest key_sha256 fields"),
    ("incomplete-inventory", 1, "P2 failed: inventory differs", "Reject omitted grader path"),
    ("escaped-grader-leak", 1, "grader-only text appears in a decoded problem", "Reject escaped whole-reference inclusion in decoded input"),
    ("plain-grader-leak", 1, "grader-only text appears in a decoded problem", "Reject plain whole-reference inclusion"),
    ("exact-commit-fetch", 0, None, "Fetch old pin through a local URL rewrite after default branch advances"),
    ("grader-role-launder", 0, None, "Characterize residual: declared not_model_input role skips a grader-directory file in P3"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.repo, args.upstream, args.out = args.repo.resolve(), args.upstream.resolve(), args.out.resolve()
    args.out.mkdir(parents=True)
    auditor_snapshot = args.out / "auditor-source"
    auditor_snapshot.mkdir()
    for source_file in [Path(__file__), BASE / "observe_producer.py"]:
        shutil.copyfile(source_file, auditor_snapshot / source_file.name)
    runtime = BASE / "runtime" / args.out.name
    runtime.mkdir(parents=True)
    template = runtime / "empty-git-template"
    template.mkdir()
    env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_TEMPLATE_DIR": str(template), "GIT_TERMINAL_PROMPT": "0",
           "GIT_AUTHOR_DATE": "2026-12-08T00:00:00+0000", "GIT_COMMITTER_DATE": "2026-12-08T00:00:00+0000"}
    source_pins = []
    snapshot = args.out / "source-snapshot"
    for path in FILES:
        original = git(args.repo, "show", f"{TARGET}:{path}")
        later = git(args.repo, "show", f"{LATER}:{path}")
        destination = snapshot / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(original)
        source_pins.append({"path": path, "target_git_blob": git(args.repo, "rev-parse", f"{TARGET}:{path}").decode().strip(),
                            "sha256": sha(original), "bytes": len(original), "later_sha256": sha(later),
                            "identical_at_later_commit": original == later})
    save(args.out / "source-pins.json", {"target_commit": TARGET, "later_commit": LATER,
        "upstream_commit": PIN, "expected_input_sha256": INPUT_DIGEST, "files": source_pins})
    save(args.out / "plan.json", {"independent_cases": [{"name": n, "expected_exit": e, "stderr_contains": s, "purpose": p}
        for n, e, s, p in PLAN], "producer_suite": "unchanged target test source, 14 declared cases with REHEARSAL_SOURCE",
        "scope": "Synthetic fixture commits only; no audit-branch commit, source fix, inference, guest or external post",
        "source_hashes": {p.name: sha(p.read_bytes()) for p in [Path(__file__), BASE / "observe_producer.py"]}})

    print("Independent authentic source reconstruction", flush=True)
    manifest = json.loads((snapshot / "rehearsal/batch3/manifest.json").read_bytes())
    authentic = authentic_audit(args.upstream, manifest, args.out / "authentic")
    payload_out = runtime / "authentic-output"
    process, _, _ = run_logged([sys.executable, "-I", str(snapshot / "rehearsal/batch3/build_input.py"),
                               "--source", str(args.upstream), "--out", str(payload_out)],
                              args.out / "authentic/builder", cwd=args.repo, env=env)
    authentic["producer_exit"] = process["exit"]
    if (payload_out / "input.json").exists():
        authentic["producer_input_sha256"] = sha((payload_out / "input.json").read_bytes())
        authentic["producer_matches_independent"] = authentic["producer_input_sha256"] == authentic["independent_input_sha256"]
        shutil.copyfile(payload_out / "receipt.json", args.out / "authentic/producer-receipt.json")
    save(args.out / "authentic/report.json", authentic)

    print("Unchanged producer controls with child-call observer", flush=True)
    producer_env = {**env, "REHEARSAL_SOURCE": str(args.upstream)}
    producer, _, _ = run_logged([sys.executable, "-B", str(BASE / "observe_producer.py"),
        "--tests", str(snapshot / "tests/test_rehearsal_input.py"),
        "--evidence", str(args.out / "producer/calls"), "--temporary", str(runtime / "producer")],
        args.out / "producer/execution", cwd=args.repo, env=producer_env, timeout=180)
    producer_report = json.loads((args.out / "producer/calls/report.json").read_bytes())

    observations = []
    for name, expected_exit, stderr_contains, purpose in PLAN:
        print("Independent control: " + name, flush=True)
        folder = args.out / "independent" / name
        folder.mkdir(parents=True)
        work = runtime / "independent" / name
        work.mkdir(parents=True)
        record = {"name": name, "purpose": purpose, "expected_exit": expected_exit,
                  "expected_stderr_contains": stderr_contains, "synthetic_only": True}
        try:
            fixture = Fixture(work, folder, env)
            local_manifest = fixture.create(name)
            tool = work / "tool/rehearsal/batch3"
            tool.mkdir(parents=True)
            for filename in ["build_input.py", "gitsource.py", "make_manifest.py"]:
                shutil.copyfile(snapshot / "rehearsal/batch3" / filename, tool / filename)
            source, invocation_env = fixture.source, env
            if name == "traversal-outside-source":
                (work / "outside-proof.tex").write_bytes(fixture.data[problem_path(7)])
                local_manifest["files"][6]["path"] = "batch-3-problems/../../outside-proof.tex"
            elif name == "working-symlink-and-key":
                link = source / problem_path(7)
                link.unlink()
                link.symlink_to("../../../outside-proof.tex")
                (source / "KEY.md").write_text("uncommitted invalid synthetic key\n")
            elif name == "missing-key-fields":
                for entry in local_manifest["files"]:
                    entry.pop("key_sha256", None)
            elif name == "incomplete-inventory":
                local_manifest["files"] = [e for e in local_manifest["files"] if e["path"] != "batch-3-reviews/problem-04/reference.tex"]
            elif name == "grader-role-launder":
                for entry in local_manifest["files"]:
                    if entry["path"] == "batch-3-human-solution/problem-04/reference.tex":
                        entry["role"] = "not_model_input"
            elif name == "exact-commit-fetch":
                (source / problem_path(1)).write_text("D advanced default branch; not the requested pin\n")
                fixture.command("add", "--all")
                fixture.command("-c", "user.name=D synthetic control", "-c", "user.email=control@invalid",
                                "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "Advance local default branch")
                record["remote_default_HEAD"] = fixture.command("rev-parse", "HEAD").decode().strip()
                record["requested_commit"] = fixture.commit
                record["local_remote"] = str(source)
                invocation_env = {**env, "GIT_CONFIG_COUNT": "2",
                    "GIT_CONFIG_KEY_0": "url." + source.as_uri() + ".insteadOf",
                    "GIT_CONFIG_VALUE_0": "https://github.com/1stproof/batch-3",
                    "GIT_CONFIG_KEY_1": "protocol.file.allow", "GIT_CONFIG_VALUE_1": "always",
                    "GIT_TRACE": str(folder / "git-trace.log")}
                source = work / "fresh-fetch"
            save(tool / "manifest.json", local_manifest)
            save(folder / "manifest.json", local_manifest)
            save(folder / "fixture.json", {"commit": fixture.commit, "tree": tree(fixture.source, fixture.commit),
                "KEY_sha256": sha(git(fixture.source, "show", f"{fixture.commit}:KEY.md")) if name != "missing-actual-key" else None,
                "manual_manifest": True, "producer_generator_used": False,
                "synthetic_file_hashes": {k: sha(v) for k, v in fixture.data.items()}})
            output = work / "output"
            execution, stdout, stderr = run_logged([sys.executable, "-I", str(tool / "build_input.py"),
                "--source", str(source), "--out", str(output)], folder / "execution", cwd=args.repo, env=invocation_env)
            record.update(actual_exit=execution["exit"], timed_out=execution["timed_out"],
                          output_exists=output.exists(), actual_builder_invocations=1,
                          builder_sha256=sha((tool / "build_input.py").read_bytes()),
                          helper_sha256=sha((tool / "gitsource.py").read_bytes()))
            record["expected_observation_met"] = execution["exit"] == expected_exit and (
                stderr_contains is None or stderr_contains in stderr.decode(errors="replace"))
            if expected_exit != 0:
                record["no_output_on_rejection"] = not output.exists()
                record["expected_observation_met"] &= not output.exists()
            if (output / "input.json").exists():
                raw = (output / "input.json").read_bytes()
                decoded = json.loads(raw)
                expected = serialize([{"id": f"prob-{n:03d}", "latex": fixture.data[problem_path(n)].decode()}
                                      for n in range(1, 11)])
                record["input_sha256"] = sha(raw)
                record["matches_independent_bytes"] = raw == expected
                record["decoded_contains_complete_synthetic_grader"] = any(fixture.grader.strip() in p["latex"] for p in decoded["problems"])
                record["expected_observation_met"] &= raw == expected
                shutil.copyfile(output / "input.json", folder / "synthetic-input.json")
                shutil.copyfile(output / "receipt.json", folder / "producer-receipt.json")
            if name == "exact-commit-fetch" and source.exists():
                fetched = git(source, "rev-parse", "FETCH_HEAD").decode().strip()
                record["FETCH_HEAD"] = fetched
                record["requested_old_commit_fetched"] = fetched == fixture.commit != record["remote_default_HEAD"]
                record["expected_observation_met"] &= record["requested_old_commit_fetched"]
                record["fetch_scope"] = "Actual git fetch against a local Git repository through process-scoped insteadOf; public GitHub network behavior not executed."
            if name == "grader-role-launder":
                record["residual_boundary_gap_observed"] = record.get("decoded_contains_complete_synthetic_grader", False) and execution["exit"] == 0
            record["source_commit"] = fixture.commit
        except Exception as error:
            record.update(error_type=type(error).__name__, error=str(error), expected_observation_met=False)
        observations.append(record)
        save(folder / "report.json", record)
    source_unchanged = git(args.upstream, "status", "--porcelain=v1") == b"" and git(args.upstream, "rev-parse", "HEAD").decode().strip() == PIN
    counts = producer_report["child_counts"]
    report = {"schema": "director-d-builder-v2-audit/1", "target_commit": TARGET, "later_commit": LATER,
              "all_relevant_bytes_identical_at_later_commit": all(p["identical_at_later_commit"] for p in source_pins),
              "authentic": authentic, "producer_test_result": producer_report["unittest"],
              "independent_observations": observations,
              "independent_expected_observations_met": sum(bool(r.get("expected_observation_met")) for r in observations),
              "independent_total": len(observations),
              "actual_execution_counts": {"producer_test_suite_processes": 1,
                  "producer_suite_builder_children": counts["builder"],
                  "producer_suite_manifest_generator_children": counts["manifest_generator"],
                  "producer_suite_git_setup_children": counts["git_or_setup"],
                  "authentic_independent_replay_builder_processes": 1,
                  "independent_mutation_builder_processes": sum(r.get("actual_builder_invocations", 0) for r in observations),
                  "total_builder_processes": counts["builder"] + 1 + sum(r.get("actual_builder_invocations", 0) for r in observations)},
              "upstream_clean_at_original_pin_afterward": source_unchanged,
              "new_model_inference_calls": 0, "actual_E_outputs_or_mapping_read": False,
              "limitations": ["Finite boundary observations, not universal source or semantic-contamination assurance.",
                  "Producer suite instrumented only in its parent observer and cleanup retention; child source unchanged.",
                  "Local fetch control does not establish public-network availability or remote identity.",
                  "A role-laundering acceptance is an observed residual under a modified synthetic manifest, not contamination of the shipped manifest/input."],
              "source_sha256": {p.name: sha(p.read_bytes()) for p in [Path(__file__), BASE / "observe_producer.py"]}}
    save(args.out / "report.json", report)
    print(json.dumps({"producer": report["producer_test_result"],
                      "independent_observations_met": report["independent_expected_observations_met"],
                      "independent_total": report["independent_total"],
                      "actual_execution_counts": report["actual_execution_counts"],
                      "authentic_input_sha256": authentic.get("producer_input_sha256"),
                      "source_unchanged": source_unchanged}, indent=2), flush=True)
    return 0 if (producer["exit"] == 0 and report["independent_expected_observations_met"] == len(PLAN)
                 and authentic.get("producer_matches_independent") and source_unchanged) else 1


if __name__ == "__main__":
    raise SystemExit(main())
