"""Finite adverse controls for Director D's deposited-record audit.

Mutations exist only in memory and temporary directories. No frozen Git blob,
inference input, or repository evidence file is modified.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from audit_comparison import BASE, PIN, AuditFailure, audit, capture, sha


def alter_json(files, path, change):
    value = json.loads(files[path].decode("utf-8"))
    change(value)
    files[path] = json.dumps(value, indent=2, ensure_ascii=False).encode("utf-8")


def wrong_handoff(files):
    ordinary = json.loads(files[BASE + "evidence/ordinary/feedback-response.json"])["choices"][0]["message"]["content"]
    own = json.loads(files[BASE + "evidence/acr/feedback-response.json"])["choices"][0]["message"]["content"]
    def edit(value):
        prompt = value["messages"][0]["content"]
        assert prompt.count(own) == 1
        value["messages"][0]["content"] = prompt.replace(own, ordinary)
    alter_json(files, BASE + "evidence/acr/answer-request.json", edit)


def consistent_hash_wrong_final(files):
    path = BASE + "evidence/acr/final.tex"
    files[path] = files[BASE + "evidence/ordinary/final.tex"]
    alter_json(files, BASE + "evidence/acr/usage.json",
               lambda d: d.update(final_sha256=sha(files[path])))


def wrong_total(files):
    alter_json(files, BASE + "evidence/ordinary/draft-response.json",
               lambda d: d["usage"].update(total_tokens=d["usage"]["total_tokens"] + 1))


def negative_generated(files):
    alter_json(files, BASE + "evidence/one-shot/answer-response.json",
               lambda d: d["usage"].update(completion_tokens=-1))
    alter_json(files, BASE + "evidence/one-shot/usage.json",
               lambda d: d["stages"][0].update(generated=-1))


def wrong_timing_counter(files):
    alter_json(files, BASE + "evidence/ordinary/draft-response.json",
               lambda d: d["timings"].update(predicted_n=d["timings"]["predicted_n"] + 1))


def extra_pair(files):
    prefix = BASE + "evidence/ordinary/"
    files[prefix + "retry-request.json"] = files[prefix + "draft-request.json"]
    files[prefix + "retry-response.json"] = files[prefix + "draft-response.json"]


def negative_time(files):
    alter_json(files, BASE + "evidence/one-shot/usage.json",
               lambda d: d["stages"][0].update(seconds=-1))


def boolean_temperature(files):
    alter_json(files, BASE + "evidence/one-shot/answer-request.json",
               lambda d: d.update(temperature=False))


CONTROLS = [
    ("unchanged deposit", None, True, True),
    ("wrong-arm feedback handoff", wrong_handoff, False, False),
    ("wrong final with recomputed local digest", consistent_hash_wrong_final, False, False),
    ("inconsistent response total_tokens", wrong_total, False, True),
    ("negative completion count duplicated in summary", negative_generated, False, True),
    ("timing and usage generation counters disagree", wrong_timing_counter, False, True),
    ("extra unindexed request/response pair", extra_pair, False, True),
    ("negative client duration", negative_time, False, True),
    ("boolean temperature masquerades as numeric zero", boolean_temperature, False, True),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--commit", default=PIN)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Use a new result path")
    baseline, inventory = capture(args.repo, args.commit)
    results = []
    for name, mutate, expected_d, expected_original in CONTROLS:
        files = dict(baseline)
        if mutate:
            mutate(files)
        try:
            audit(files)
            accepted, diagnostic = True, "DEPOSIT_CONSISTENCY_CHECKS_PASSED"
        except (AuditFailure, KeyError, ValueError, TypeError) as exc:
            accepted, diagnostic = False, str(exc)
        changes = [dict(path=p, original_sha256=sha(baseline[p]) if p in baseline else None,
                        mutated_sha256=sha(content)) for p, content in sorted(files.items())
                   if baseline.get(p) != content]
        with tempfile.TemporaryDirectory(prefix="director-d-control-") as tmp:
            root = Path(tmp)
            for path, data in files.items():
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            command = [sys.executable, "-B", str(root / BASE / "audit_trace.py")]
            process = subprocess.run(command, cwd=root, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, timeout=20)
            original_accepted = process.returncode == 0
            results.append(dict(name=name, mutation_only_in_disposable_copy=bool(mutate), changes=changes,
                                director_d_accepted=accepted, director_d_diagnostic=diagnostic,
                                original_checker_accepted=original_accepted,
                                original_checker_command=command,
                                original_checker_exit=process.returncode,
                                original_checker_stdout=process.stdout,
                                original_checker_stderr=process.stderr,
                                expected_director_d_accepted=expected_d,
                                expected_original_checker_accepted=expected_original,
                                expectation_met=accepted == expected_d and original_accepted == expected_original))
    report = dict(target_commit=args.commit, observed_utc=datetime.now(timezone.utc).isoformat(),
                  python=sys.version, source_inventory=inventory,
                  verifier_sha256=sha(Path(__file__).with_name("audit_comparison.py").read_bytes()),
                  control_script_sha256=sha(Path(__file__).read_bytes()),
                  results=results, passed=sum(x["expectation_met"] for x in results), total=len(results),
                  scope="Finite acceptance-boundary controls; no inference, mathematical grading, historical tampering allegation, or general sensitivity claim.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("target_commit", "passed", "total", "scope")}, indent=2))
    raise SystemExit(0 if report["passed"] == report["total"] else 1)


if __name__ == "__main__":
    main()
