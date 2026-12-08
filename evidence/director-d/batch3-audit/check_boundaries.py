"""Exercise the unchanged pinned builder with synthetic, explicitly labelled data.

These controls characterize predicates, not contamination of the authentic input.
No real grader text, model call or E output is used.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from audit_source import BASE, SCARLETT_PIN, blob, sha

CASES = [
    ("unchanged-synthetic", 0, "Correct synthetic input passes"),
    ("changed-problem-stale-digest", 1, "Changed problem with stale manifest is rejected"),
    ("traversal-outside-source", 0, "Allowed-looking prefix follows traversal outside source; equal bytes preserve output"),
    ("symlink-outside-source", 0, "Canonical-looking path follows symlink outside source; equal bytes preserve output"),
    ("changed-key-only", 0, "Builder accepts despite actual KEY.md being changed"),
    ("missing-key-fields", 0, "Builder accepts missing optional manifest key_sha256 fields"),
    ("decoded-grader-leak", 0, "Escaped synthetic grader text is included in decoded problem but missed in serialized JSON"),
    ("plain-grader-leak", 1, "Unescaped synthetic grader text is detected by the existing raw search"),
]


def git(source, *args):
    env = dict(os.environ, GIT_AUTHOR_DATE="2026-12-08T00:00:00+00:00",
               GIT_COMMITTER_DATE="2026-12-08T00:00:00+00:00")
    return subprocess.check_output(["git","-C",str(source),*args], env=env, stderr=subprocess.PIPE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    builder = blob(args.repo,SCARLETT_PIN,BASE+"build_input.py")
    (args.out/"plan.json").write_text(json.dumps(dict(
        pinned_builder_commit=SCARLETT_PIN,pinned_builder_sha256=sha(builder),
        cases=[dict(name=name,expected_exit=code,predicate=claim) for name,code,claim in CASES],
        input_origin="Entirely synthetic director-selected controls; no actual grader text"),
        indent=2)+"\n")
    records = []
    for name, expected_exit, predicate in CASES:
        case = args.out/name
        case.mkdir()
        with tempfile.TemporaryDirectory(prefix="director-d-batch3-control-") as temporary:
            root = Path(temporary)
            source = root/"source"
            source.mkdir()
            tool = root/"repo"/BASE
            tool.mkdir(parents=True)
            (tool/"build_input.py").write_bytes(builder)
            escaped_grader = ('SYNTHETIC GRADER ONLY "quoted" \\\\command\n'*60).encode()
            plain_grader = ("SYNTHETIC_GRADER_ONLY_"+"Z"*2200).encode()
            grader = plain_grader if name == "plain-grader-leak" else escaped_grader
            entries, problem_bytes = [], []
            for n in range(1,11):
                path = f"batch-3-problems/problem-{n:02d}/problem.tex"
                data = f"Synthetic problem {n}.\n".encode()
                if n == 1 and name in {"decoded-grader-leak","plain-grader-leak"}:
                    data += grader+b"\nEnd synthetic problem.\n"
                file = source/path
                file.parent.mkdir(parents=True)
                file.write_bytes(data)
                entries.append(dict(path=path,bytes=len(data),sha256=sha(data),key_sha256=sha(data),
                                    role="model_input",id=f"prob-{n:03d}"))
                problem_bytes.append(data)
            grader_path = "batch-3-human-solution/synthetic-grader.tex"
            (source/grader_path).parent.mkdir()
            (source/grader_path).write_bytes(grader)
            entries.append(dict(path=grader_path,bytes=len(grader),sha256=sha(grader),role="grader_only"))
            quote = chr(96)
            key = "| # | authors | subject | old | statement | SHA-256 |\n"
            for n,entry in enumerate(entries[:10],1):
                path,digest = entry["path"],entry["sha256"]
                key += f"| {n} | Synthetic | Synthetic | p{n:02d} | [{quote}{path}{quote}]({path}) | {quote}{digest}{quote} |\n"
            (source/"KEY.md").write_text(key)
            git(source,"init","-q")
            git(source,"add",".")
            git(source,"-c","user.name=Director D synthetic fixture","-c","user.email=director-d@example.invalid",
                "commit","-q","-m","Synthetic audit fixture; no actual problem or solution")
            head = git(source,"rev-parse","HEAD").decode().strip()
            manifest = dict(source=dict(repository="synthetic-local-fixture",commit=head),files=entries)
            original_first = source/entries[0]["path"]
            facts = dict(synthetic_source_commit=head,source_key_sha256_before=sha(key.encode()),
                         synthetic_grader_bytes=len(grader),synthetic_grader_sha256=sha(grader),
                         original_first_problem_sha256=sha(problem_bytes[0]))
            if name == "changed-problem-stale-digest":
                original_first.write_bytes(problem_bytes[0]+b"changed")
            if name == "traversal-outside-source":
                (root/"outside-copy.tex").write_bytes(problem_bytes[0])
                entries[0]["path"] = "batch-3-problems/../../outside-copy.tex"
            if name == "symlink-outside-source":
                (root/"outside-copy.tex").write_bytes(problem_bytes[0])
                original_first.unlink()
                original_first.symlink_to(root/"outside-copy.tex")
            if name == "changed-key-only":
                (source/"KEY.md").write_text("Synthetic altered KEY: no statement rows remain.\n")
            if name == "missing-key-fields":
                for entry in entries[:10]:
                    del entry["key_sha256"]
            selected = source/entries[0]["path"]
            facts.update(selected_manifest_path=entries[0]["path"],
                         selected_path_within_source=selected.resolve().is_relative_to(source.resolve()),
                         selected_path_is_symlink=selected.is_symlink(),
                         source_key_sha256_after=sha((source/"KEY.md").read_bytes()),
                         manifest_problem_key_fields=sum("key_sha256" in entry for entry in entries[:10]),
                         source_worktree_dirty=git(source,"status","--porcelain")!=b"")
            manifest_raw = (json.dumps(manifest,indent=2)+"\n").encode()
            (tool/"manifest.json").write_bytes(manifest_raw)
            (case/"manifest.json").write_bytes(manifest_raw)
            out = root/"built"
            command = [sys.executable,"-I",str(tool/"build_input.py"),"--source",str(source),"--out",str(out)]
            started,clock = datetime.now(timezone.utc).isoformat(),time.monotonic()
            process = subprocess.run(command,capture_output=True,timeout=10)
            elapsed = time.monotonic()-clock
            (case/"builder.stdout").write_bytes(process.stdout)
            (case/"builder.stderr").write_bytes(process.stderr)
            produced = (out/"input.json").read_bytes() if (out/"input.json").exists() else None
            if produced is not None:
                (case/"synthetic-input.json").write_bytes(produced)
                (case/"producer-receipt.json").write_bytes((out/"receipt.json").read_bytes())
            decoded = json.loads(produced)["problems"] if produced is not None else []
            baseline_payload = json.dumps(dict(problems=[
                dict(id=f"prob-{i:03d}",latex=data.decode()) for i,data in enumerate(problem_bytes,1)]),
                ensure_ascii=False,indent=1).encode()
            checks = dict(expected_exit=process.returncode==expected_exit,
                          output_presence=(produced is not None)==(expected_exit==0))
            if name == "changed-problem-stale-digest":
                checks["p2_diagnostic"] = b"P2 failed" in process.stderr
            if name in {"traversal-outside-source","symlink-outside-source"}:
                checks["selected_file_outside_source"] = facts["selected_path_within_source"] is False
                checks["input_bytes_unchanged"] = produced==baseline_payload
            if name == "changed-key-only":
                checks["actual_key_changed"] = facts["source_key_sha256_before"]!=facts["source_key_sha256_after"]
            if name == "missing-key-fields":
                checks["all_key_fields_absent"] = facts["manifest_problem_key_fields"]==0
            if name == "decoded-grader-leak":
                checks["synthetic_grader_present_after_json_decode"] = any(grader.decode().strip() in row["latex"] for row in decoded)
                checks["synthetic_grader_absent_from_serialized_search"] = grader.decode().strip() not in produced.decode()
            if name == "plain-grader-leak":
                checks["p3_diagnostic"] = b"P3 failed" in process.stderr
            record = dict(case=name,predicate=predicate,expected_exit=expected_exit,observed_exit=process.returncode,
                          started_utc=started,elapsed_seconds=elapsed,checks=checks,passed=all(checks.values()),
                          facts=facts,builder_sha256=sha(builder),manifest_sha256=sha(manifest_raw),
                          stdout_sha256=sha(process.stdout),stderr_sha256=sha(process.stderr),
                          input_sha256=sha(produced) if produced is not None else None,
                          command_representation=["python","-I","<snapshot>/rehearsal/batch3/build_input.py","--source","<synthetic-source>","--out","<fresh-output>"],
                          paths_normalized=True,scope="Synthetic characterization of the unchanged builder; not a real contamination event")
            (case/"receipt.json").write_text(json.dumps(record,indent=2)+"\n")
            records.append(record)
    report = dict(schema="director-d-batch3-boundary-controls/1",source_commit=SCARLETT_PIN,
                  builder_sha256=sha(builder),script_sha256=sha(Path(__file__).read_bytes()),
                  cases=records,passed=sum(row["passed"] for row in records),total=len(records),
                  pass_meaning="Observed behavior matches declared control expectation; accepted boundary cases are findings, not safety passes",
                  actual_upstream_grader_text_used=False,new_model_inference_calls=0,e_outputs_opened=0)
    (args.out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"passed":report["passed"],"total":report["total"],
                      "cases":[dict(case=row["case"],exit=row["observed_exit"],passed=row["passed"]) for row in records],
                      "new_model_inference_calls":0,"e_outputs_opened":0},indent=2))
    return 0 if report["passed"]==report["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
