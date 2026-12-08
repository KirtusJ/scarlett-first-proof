"""Exercise the comparison checker on disposable copies, without inference.

Optional --receipt-dir records each actual checker subprocess and changed input
hashes. The deposited comparison and its historical receipts remain read-only.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
COMPARISON = ROOT / "cases/unique-matching/comparison"
EVIDENCE = COMPARISON / "evidence"
CHECKER = COMPARISON / "audit_trace.py"
RECEIPT_DIR = None
RECORDS = []


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def manifest(directory):
    return {path.relative_to(directory).as_posix():
            {"bytes": path.stat().st_size, "sha256": digest(path.read_bytes())}
            for path in sorted(directory.rglob("*")) if path.is_file()}


def edit_json(case, relative, change):
    path = case / relative
    value = json.loads(path.read_text(encoding="utf-8"))
    change(value)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


class ComparisonAccounting(unittest.TestCase):
    def observe(self, mutation=None, expected_error=None):
        with tempfile.TemporaryDirectory(prefix="comparison-accounting-") as temporary:
            case = Path(temporary) / "evidence"
            shutil.copytree(EVIDENCE, case)
            before = manifest(case)
            if mutation is not None:
                mutation(case)
            after = manifest(case)
            changed = [dict(path=name, original=before.get(name), checked=after.get(name))
                       for name in sorted(before.keys() | after.keys())
                       if before.get(name) != after.get(name)]
            command = [sys.executable, "-B", str(CHECKER), str(case)]
            started = datetime.now(timezone.utc).isoformat()
            process = subprocess.run(command, cwd=ROOT, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
            expected_exit = 0 if expected_error is None else 1
            diagnostic_matches = (b"PASS: three arms, seven calls" in process.stdout
                                  if expected_error is None else
                                  ("ValueError: " + expected_error).encode() in process.stderr)
            record = dict(case=self._testMethodName, command=command, cwd=str(ROOT),
                          started_utc=started, finished_utc=datetime.now(timezone.utc).isoformat(),
                          expected_checker_exit=expected_exit, actual_checker_exit=process.returncode,
                          expected_error=expected_error, diagnostic_matches=diagnostic_matches,
                          expectation_met=process.returncode == expected_exit and diagnostic_matches,
                          changed_inputs=changed, checked_input_manifest=after,
                          stdout_bytes=len(process.stdout), stdout_sha256=digest(process.stdout),
                          stderr_bytes=len(process.stderr), stderr_sha256=digest(process.stderr))
            RECORDS.append(record)
            if RECEIPT_DIR is not None:
                out = RECEIPT_DIR / self._testMethodName
                out.mkdir()
                (out / "stdout.bin").write_bytes(process.stdout)
                (out / "stderr.bin").write_bytes(process.stderr)
                (out / "receipt.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            self.assertEqual(process.returncode, expected_exit, process.stderr.decode(errors="replace"))
            self.assertTrue(diagnostic_matches, process.stderr.decode(errors="replace"))

    def test_unchanged_deposit_passes(self):
        self.observe()

    def test_auxiliary_server_logs_do_not_become_extra_calls(self):
        # harness/run.py creates these during fresh compare.py executions.
        def mutation(case):
            for arm in ("one-shot", "ordinary", "acr"):
                (case / arm / "server.log").write_text("Synthetic auxiliary log for this control.\n")
        self.observe(mutation)

    def test_bad_total_tokens_is_rejected(self):
        def mutation(case):
            edit_json(case, "ordinary/draft-response.json",
                      lambda d: d["usage"].update(total_tokens=d["usage"]["total_tokens"] + 1))
        self.observe(mutation, "Token total mismatch: ordinary/draft")

    def test_negative_completion_mirrored_in_summary_is_rejected(self):
        def mutation(case):
            edit_json(case, "one-shot/answer-response.json",
                      lambda d: d["usage"].update(completion_tokens=-1))
            edit_json(case, "one-shot/usage.json",
                      lambda d: d["stages"][0].update(generated=-1))
        self.observe(mutation, "one-shot/answer: completion_tokens: expected nonnegative integer")

    def test_generation_counter_mismatch_is_rejected(self):
        def mutation(case):
            edit_json(case, "ordinary/draft-response.json",
                      lambda d: d["timings"].update(predicted_n=d["timings"]["predicted_n"] + 1))
        self.observe(mutation, "Generation counter mismatch: ordinary/draft")

    def test_extra_unindexed_request_response_pair_is_rejected(self):
        def mutation(case):
            for suffix in ("request", "response"):
                shutil.copyfile(case / "ordinary" / ("draft-" + suffix + ".json"),
                                case / "ordinary" / ("retry-" + suffix + ".json"))
        self.observe(mutation, "Request/response inventory mismatch:")

    def test_negative_http_seconds_is_rejected(self):
        def mutation(case):
            edit_json(case, "one-shot/usage.json",
                      lambda d: d["stages"][0].update(seconds=-1))
        self.observe(mutation, "Expected finite nonnegative HTTP seconds: one-shot/answer")

    def test_boolean_temperature_is_rejected(self):
        def mutation(case):
            edit_json(case, "one-shot/answer-request.json", lambda d: d.update(temperature=False))
        self.observe(mutation, "Expected numeric zero temperature: one-shot/answer")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt-dir", type=Path)
    args, remaining = parser.parse_known_args()
    if args.receipt_dir is not None:
        args.receipt_dir.mkdir(parents=True, exist_ok=False)
        RECEIPT_DIR = args.receipt_dir
    source_paths = (CHECKER, COMPARISON / "compare.py", COMPARISON / "problem.tex",
                    ROOT / "harness/run.py", ROOT / "harness/guest.py", Path(__file__).resolve())
    source_hashes = lambda: {path.relative_to(ROOT).as_posix(): digest(path.read_bytes())
                             for path in source_paths}
    sources_before, evidence_before = source_hashes(), manifest(EVIDENCE)
    program = unittest.main(argv=[sys.argv[0], *remaining], verbosity=2, exit=False)
    sources_after, evidence_after = source_hashes(), manifest(EVIDENCE)
    unchanged = sources_before == sources_after and evidence_before == evidence_after
    if RECEIPT_DIR is not None:
        receipt = dict(schema="scarlett.comparison-accounting-controls/1", python=sys.version,
                       command=sys.orig_argv, cwd=str(Path.cwd()),
                       source_sha256_before=sources_before, source_sha256_after=sources_after,
                       frozen_evidence_before=evidence_before, frozen_evidence_after=evidence_after,
                       checked_sources_and_frozen_evidence_unchanged=unchanged,
                       cases=RECORDS, test_count=program.result.testsRun,
                       unittest_success=program.result.wasSuccessful(), inference_calls=0,
                       scope="Finite disposable-copy checks of accounting, call inventory and numeric setting types; no historical execution authentication or mathematical grading.")
        (RECEIPT_DIR / "summary.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    raise SystemExit(0 if program.result.wasSuccessful() and unchanged else 1)
