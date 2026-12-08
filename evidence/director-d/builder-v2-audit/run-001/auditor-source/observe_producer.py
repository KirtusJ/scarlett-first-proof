#!/usr/bin/env python3
"""Run unchanged producer unittest code while retaining its child receipts and fixtures."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
import unittest


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tests", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--temporary", type=Path, required=True)
    args = parser.parse_args()
    args.evidence.mkdir(parents=True)
    args.temporary.mkdir(parents=True)
    tempfile.tempdir = str(args.temporary)
    original_run, original_remove = subprocess.run, shutil.rmtree
    original_case, original_runner = unittest.TestCase.run, unittest.TextTestRunner.run
    current = {"test": None}
    calls, tests, retained = [], [], []

    def observed_run(command, *positional, **options):
        index = len(calls) + 1
        folder = args.evidence / f"call-{index:03d}"
        folder.mkdir()
        command = [str(x) for x in command]
        kind = ("builder" if any(x.endswith("/build_input.py") for x in command)
                else "manifest_generator" if any(x.endswith("/make_manifest.py") for x in command)
                else "git_or_setup")
        record = dict(index=index, test=current["test"], argv=command,
                      cwd=str(options.get("cwd")) if options.get("cwd") else os.getcwd(),
                      kind=kind, started_utc=datetime.now(timezone.utc).isoformat(),
                      representation="Producer requests text=True: decoded process streams re-encoded as UTF-8; not original transport bytes")
        calls.append(record)
        write(folder / "request.json", record)
        tool = next((Path(x) for x in command if x.endswith(("/build_input.py", "/make_manifest.py"))), None)
        if tool is not None:
            record["script_sha256"] = sha(tool.read_bytes())
            manifest = tool.with_name("manifest.json")
            if manifest.exists():
                (folder / "manifest-before.json").write_bytes(manifest.read_bytes())
        begin = time.perf_counter()
        try:
            result = original_run(command, *positional, **options)
            record["exit"] = result.returncode
            for name, value in [("stdout", result.stdout), ("stderr", result.stderr)]:
                raw = value.encode("utf-8") if isinstance(value, str) else (value or b"")
                (folder / f"{name}.txt").write_bytes(raw)
                record[f"{name}_sha256"] = sha(raw)
            if tool is not None and tool.with_name("manifest.json").exists():
                (folder / "manifest-after.json").write_bytes(tool.with_name("manifest.json").read_bytes())
            if "--out" in command:
                out = Path(command[command.index("--out") + 1])
                record["output_exists"] = out.exists()
                payload = out / "input.json"
                if payload.exists():
                    record["input_bytes"] = payload.stat().st_size
                    record["input_sha256"] = sha(payload.read_bytes())
                receipt = out / "receipt.json"
                if receipt.exists():
                    (folder / "producer-receipt.json").write_bytes(receipt.read_bytes())
            return result
        except BaseException as error:
            record["raised"] = type(error).__name__
            raise
        finally:
            record["elapsed_seconds"] = time.perf_counter() - begin
            write(folder / "receipt.json", record)

    def retained_remove(path, *positional, **options):
        candidate = Path(path).resolve()
        if candidate == args.temporary.resolve() or args.temporary.resolve() in candidate.parents:
            retained.append(str(candidate))
            return
        return original_remove(path, *positional, **options)

    def observed_case(self, result=None):
        previous = current["test"]
        current["test"] = self.id()
        tests.append(self.id())
        try:
            return original_case(self, result)
        finally:
            current["test"] = previous

    unittest_result = {}

    def observed_runner(self, suite):
        result = original_runner(self, suite)
        unittest_result.update(tests_run=result.testsRun, successful=result.wasSuccessful(),
                              skipped=[(str(t), reason) for t, reason in result.skipped],
                              failures=[str(t) for t, _ in result.failures],
                              errors=[str(t) for t, _ in result.errors])
        return result

    subprocess.run, shutil.rmtree = observed_run, retained_remove
    unittest.TestCase.run, unittest.TextTestRunner.run = observed_case, observed_runner
    sys.argv = [str(args.tests)]
    code = 0
    try:
        runpy.run_path(str(args.tests), run_name="__main__")
    except SystemExit as error:
        code = int(error.code or 0)
    except BaseException as error:
        code = 1
        unittest_result["observer_error"] = repr(error)
        raise
    finally:
        subprocess.run, shutil.rmtree = original_run, original_remove
        unittest.TestCase.run, unittest.TextTestRunner.run = original_case, original_runner
        write(args.evidence / "report.json", {
            "schema": "director-d-builder-v2-producer-observation/1",
            "producer_test_sha256": sha(args.tests.read_bytes()),
            "observer_sha256": sha(Path(__file__).read_bytes()),
            "exit": code, "unittest": unittest_result, "test_ids": tests,
            "child_counts": {kind: sum(c["kind"] == kind for c in calls)
                             for kind in ["builder", "manifest_generator", "git_or_setup"]},
            "child_calls": calls, "retained_fixture_directories": retained,
            "instrumentation": "Unmodified test source run through runpy. Parent subprocess.run logs returned results; TestCase/TextTestRunner observers record inventory; only teardown deletion under the dedicated fixture root is suppressed. Builder and manifest-generator child scripts are unchanged.",
            "new_model_inference_calls": 0,
        })
    return code


if __name__ == "__main__":
    raise SystemExit(main())
