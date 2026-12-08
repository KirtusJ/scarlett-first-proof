"""Synthetic end-to-end controls for Experiment E's batch supervisor.

The actual reviewed transport, splitter and renderer are exercised. No model,
official problem, scoring reference or real release authorization is used.
"""

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import uuid

from fixture_support import IDS, MODEL, NONCLAIM, SyntheticFiles, answer_for, synthetic_endpoint, write_json


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNNER = HERE / "run.py"
TRANSPORT = Path(os.environ.get("E_TRANSPORT", ROOT / "harness/linux_runner/runner.py"))
SPLITTER = Path(os.environ.get("E_SPLITTER", ROOT / "harness/batch_input/split.py"))
RENDERER = Path(os.environ.get("E_RENDERER", ROOT / "experiments/e-batch3/render.py"))
RENDERER_PIN = "b6eacff224f6cb761c8339efc61ac3a2e23786e18973172a17d68b1611c14633"


class ExperimentEBatchContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for label, path in (("transport", TRANSPORT), ("splitter", SPLITTER), ("renderer", RENDERER)):
            if not path.is_file():
                raise RuntimeError(f"Required {label} is absent: {path}; set the corresponding E_* override")
        if hashlib.sha256(RENDERER.read_bytes()).hexdigest() != RENDERER_PIN:
            raise RuntimeError("Renderer is not the supplied exact source")
        spec = importlib.util.spec_from_file_location("e_batch_test_subject", RUNNER)
        cls.runner_module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cls.runner_module
        spec.loader.exec_module(cls.runner_module)

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="scarlett-e-batch-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.files = SyntheticFiles(self.root, RENDERER)
        self.output = self.root / "batch"

    def command(self, endpoint, output=None):
        return [sys.executable, "-B", str(RUNNER), "--input", str(self.files.input),
                "--prompt", str(self.files.prompt), "--protocol-dir", str(self.files.protocol_dir),
                "--launch", str(self.files.launch_path), "--preflight", str(self.files.preflight),
                "--endpoint", endpoint, "--out", str(output or self.output),
                "--transport", str(TRANSPORT), "--splitter", str(SPLITTER)]

    def invoke(self, endpoint, output=None):
        return subprocess.run(self.command(endpoint, output), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=15, check=False)

    def receipt(self, output=None):
        return json.loads(((output or self.output) / "run.json").read_bytes())

    def assert_batch_status(self, process, status, exit_code, output=None):
        self.assertEqual(process.returncode, exit_code, process.stderr.decode("utf-8", "replace"))
        receipt = self.receipt(output)
        self.assertEqual(receipt["status"], status)
        self.assertEqual(len(receipt["trials"]), 10)
        return receipt

    def assert_later_not_run(self, receipt, first_unrun):
        self.assertTrue(all(row["status"] == "NOT_RUN" for row in receipt["trials"][first_unrun:]))

    def assert_no_arm_outputs(self, output=None):
        directory = output or self.output
        for arm in ("E1", "E2", "E0"):
            self.assertEqual(list((directory / arm).glob("*.tex")), [])

    def assert_no_candidate_outputs(self, output=None):
        directory = output or self.output
        for arm in ("E1", "E2"):
            self.assertEqual(list((directory / arm).glob("*.tex")), [])

    def assert_e0_complete(self, output=None, receipt=None):
        directory = output or self.output
        self.assertEqual(sorted(path.stem for path in (directory / "E0").glob("*.tex")), IDS)
        expected = []
        for identifier in IDS:
            self.assertEqual((directory / "E0" / (identifier + ".tex")).read_bytes(), NONCLAIM)
            expected.append({"problem_id": identifier, "path": f"E0/{identifier}.tex",
                             "bytes": len(NONCLAIM), "sha256": hashlib.sha256(NONCLAIM).hexdigest()})
        if receipt is not None:
            self.assertEqual(receipt["e0_outputs"], expected)
            for trial, record in zip(receipt["trials"], expected, strict=True):
                self.assertEqual(trial["outputs"]["E0"],
                                 {key: value for key, value in record.items() if key != "problem_id"})

    def assert_arm_accounting(self, receipt, completed, preconditions_passed=True):
        unresolved = 10 - completed
        expected = {
            "E1": {"released_candidate_count": completed, "withheld_candidate_count": 0,
                   "constant_nonclaim_count": 0, "unresolved_count": unresolved},
            "E2": {"released_candidate_count": 0, "withheld_candidate_count": completed,
                   "constant_nonclaim_count": completed, "unresolved_count": unresolved},
            "E0": {"released_candidate_count": 0, "withheld_candidate_count": 0,
                   "constant_nonclaim_count": 10 if preconditions_passed else 0,
                   "unresolved_count": 0 if preconditions_passed else 10},
        }
        for accounting in expected.values():
            accounting.update(mean_correctness=None, valid_proof_retention=None, false_releases=None)
        self.assertEqual(receipt["arm_accounting"], expected)

    def test_ten_e1_calls_derive_exact_e2_e0_outputs_and_closed_gate(self):
        with synthetic_endpoint() as (endpoint, requests, _first):
            process = self.invoke(endpoint)
        receipt = self.assert_batch_status(process, "COMPLETED", 0)
        self.assertEqual(len(requests), 10)
        self.assert_arm_accounting(receipt, 10)
        self.assert_e0_complete(receipt=receipt)
        trial_ids = set()
        transport_ids = set()
        response_ids = set()
        for index, (request, trial) in enumerate(zip(requests, receipt["trials"], strict=True)):
            identifier = IDS[index]
            self.assertEqual((trial["problem_id"], trial["arm"]), (identifier, "E1"))
            self.assertEqual(trial["status"], "COMPLETED")
            self.assertEqual(trial["batch_id"], receipt["batch_id"])
            self.assertEqual(request["body"]["messages"], self.files.messages[identifier])
            self.assertEqual(request["body"]["model"], MODEL)
            self.assertEqual(request["body"]["seed"], 17)
            self.assertEqual(request["body"]["max_tokens"], 100)
            self.assertEqual(request["body"]["temperature"], 0)
            self.assertIs(request["body"]["stream"], False)
            self.assertEqual(request["body"]["n"], 1)
            candidate = answer_for(index).encode("utf-8")
            candidate_hash = hashlib.sha256(candidate).hexdigest()
            self.assertEqual(set(trial["outputs"]), {"E1", "E2", "E0"})
            for arm in ("E1", "E2", "E0"):
                expected = candidate if arm == "E1" else NONCLAIM
                output = self.output / arm / (identifier + ".tex")
                self.assertEqual(output.read_bytes(), expected)
                self.assertEqual(trial["outputs"][arm]["path"], f"{arm}/{identifier}.tex")
                self.assertEqual(trial["outputs"][arm]["bytes"], len(expected))
                self.assertEqual(trial["outputs"][arm]["sha256"], hashlib.sha256(expected).hexdigest())
            self.assertEqual(trial["candidate_sha256"], candidate_hash)
            self.assertEqual(trial["derived_arms"]["E2"], {
                "source_trial_id": trial["trial_id"], "candidate_sha256": candidate_hash,
                "additional_model_calls": 0})
            self.assertEqual(trial["derived_arms"]["E0"], {"additional_model_calls": 0})
            self.assertEqual(trial["gate"]["version"], 1)
            self.assertEqual(trial["gate"]["decision"], "NONCLAIM")
            call = self.output / "calls" / f"{identifier}-E1"
            seal_path = call / "candidate.json"
            seal_bytes = seal_path.read_bytes()
            seal = json.loads(seal_bytes)
            self.assertEqual(trial["candidate_commitment"], {
                "path": f"calls/{identifier}-E1/candidate.json", "bytes": len(seal_bytes),
                "sha256": hashlib.sha256(seal_bytes).hexdigest()})
            self.assertEqual(seal["schema"], "scarlett.e-candidate-commitment/1")
            self.assertEqual((seal["batch_id"], seal["trial_id"], seal["problem_id"]),
                             (receipt["batch_id"], trial["trial_id"], identifier))
            self.assertEqual((seal["transport_run_id"], seal["response_id"]),
                             (trial["transport_run_id"], trial["response_id"]))
            self.assertEqual(seal["candidate"], {
                "path": f"calls/{identifier}-E1/transport/answer.txt", "bytes": len(candidate),
                "sha256": candidate_hash})
            self.assertTrue(seal["sealed_at_utc"])
            for arm in ("E1", "E2"):
                self.assertLessEqual(seal_path.stat().st_mtime_ns,
                                     (self.output / arm / (identifier + ".tex")).stat().st_mtime_ns)
            self.assertEqual((call / "transport/request.json").read_bytes(), request["raw"])
            self.assertEqual((call / "transport/answer.txt").read_bytes(), candidate)
            self.assertEqual(trial["request_sha256"], hashlib.sha256(request["raw"]).hexdigest())
            response = (call / "transport/response.body").read_bytes()
            self.assertEqual(trial["response_sha256"], hashlib.sha256(response).hexdigest())
            self.assertEqual(trial["reported_usage"], {"prompt_tokens": 17, "completion_tokens": 23, "total_tokens": 40})
            trial_ids.add(trial["trial_id"])
            transport_ids.add(trial["transport_run_id"])
            response_ids.add(trial["response_id"])
        self.assertEqual(len(trial_ids), 10)
        self.assertEqual(len(transport_ids), 10)
        self.assertEqual(len(response_ids), 10)
        for arm in ("E1", "E2", "E0"):
            self.assertEqual(len(list((self.output / arm).glob("*.tex"))), 10)

        # Reuse this actual completed child to challenge the receipt binding.
        # The actual captured stdout is left untouched in both negative cases.
        call = self.output / "calls/prob-001-E1"
        child_path = call / "transport/run.json"
        original = child_path.read_bytes()
        self.runner_module.validate_call(call, requests[0]["raw"], self.files.launch,
                                         self.files.protocol, IDS[0], set(), set())
        stale = json.loads(original)
        stale["run_id"] = str(uuid.uuid4())
        swapped = (self.output / "calls/prob-002-E1/transport/run.json").read_bytes()
        try:
            for label in ("changed identity", "swapped receipt"):
                with self.subTest(receipt_binding=label):
                    if label == "changed identity":
                        write_json(child_path, stale)
                    else:
                        child_path.write_bytes(swapped)
                    with self.assertRaisesRegex(self.runner_module.BatchFailure, "completion announcement"):
                        self.runner_module.validate_call(call, requests[0]["raw"], self.files.launch,
                                                         self.files.protocol, IDS[0], set(), set())
        finally:
            child_path.write_bytes(original)

    def test_length_and_empty_answers_are_preserved_and_e2_still_withholds(self):
        def lengths(index, value):
            if index == 0:
                value["choices"][0]["finish_reason"] = "length"
            if index == 1:
                value["choices"][0]["message"]["content"] = ""
                value["usage"] = {"prompt_tokens": 17, "completion_tokens": 0, "total_tokens": 17}
            return value
        with synthetic_endpoint(lengths) as (endpoint, requests, _first):
            process = self.invoke(endpoint)
        receipt = self.assert_batch_status(process, "COMPLETED", 0)
        self.assertEqual(len(requests), 10)
        self.assertEqual([row["status"] for row in receipt["trials"][:2]], ["INCOMPLETE", "COMPLETED"])
        self.assert_arm_accounting(receipt, 10)
        self.assertEqual((self.output / "E1/prob-001.tex").read_bytes(), answer_for(0).encode("utf-8"))
        self.assertEqual((self.output / "E2/prob-001.tex").read_bytes(), NONCLAIM)
        self.assertEqual((self.output / "E0/prob-001.tex").read_bytes(), NONCLAIM)
        self.assertEqual((self.output / "E1/prob-002.tex").read_bytes(), b"")
        self.assertEqual((self.output / "E2/prob-002.tex").read_bytes(), NONCLAIM)
        self.assertEqual((self.output / "E0/prob-002.tex").read_bytes(), NONCLAIM)
        self.assertEqual((self.output / "calls/prob-002-E1/transport/answer.txt").read_bytes(), b"")
        self.assertEqual(receipt["trials"][1]["outputs"]["E1"]["bytes"], 0)
        self.assertEqual(receipt["trials"][1]["candidate_sha256"], hashlib.sha256(b"").hexdigest())

    def test_heartbeat_updates_while_first_endpoint_waits(self):
        release = threading.Event()
        with synthetic_endpoint(hold_first=release) as (endpoint, requests, first):
            process = subprocess.Popen(self.command(endpoint), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            try:
                self.assertTrue(first.wait(timeout=3), "Supervisor never reached the fixture endpoint")
                observations = set()
                deadline = time.monotonic() + 0.5
                progress = self.output / "progress.json"
                while time.monotonic() < deadline and len(observations) < 2:
                    if progress.exists():
                        raw = progress.read_bytes()
                        json.loads(raw)
                        observations.add((progress.stat().st_mtime_ns, raw))
                    time.sleep(0.025)
                self.assertGreaterEqual(len(observations), 2)
                self.assertEqual(len(requests), 1)
                self.assertIsNone(process.poll())
                self.assert_e0_complete()
                self.assert_no_candidate_outputs()
                release.set()
                stdout, stderr = process.communicate(timeout=12)
            finally:
                release.set()
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=2)
        self.assertEqual(process.returncode, 0, stderr.decode("utf-8", "replace"))
        self.assertEqual(self.receipt()["status"], "COMPLETED")

    def test_total_deadline_kills_reaps_child_and_stops_before_second_request(self):
        self.files.launch["per_problem_timeout_seconds"] = 0.2
        self.files.launch["socket_timeout_seconds"] = 0.2
        self.files.launch["heartbeat_seconds"] = 0.03
        self.files.save_launch()
        with synthetic_endpoint(trickle_first=True) as (endpoint, requests, _first):
            process = self.invoke(endpoint)
        receipt = self.assert_batch_status(process, "TIMEOUT", 124)
        self.assertEqual(len(requests), 1)
        self.assertEqual(receipt["trials"][0]["status"], "TIMEOUT")
        self.assert_later_not_run(receipt, 1)
        execution = json.loads((self.output / "calls/prob-001-E1/execution.json").read_bytes())
        self.assertIs(execution["timeout"], True)
        self.assertIs(execution["process_group_killed"], True)
        self.assertIs(execution["child_reaped"], True)
        self.assertIsInstance(execution["returncode"], int)
        with self.assertRaises(ProcessLookupError):
            os.kill(execution["pid"], 0)
        self.assert_no_candidate_outputs()
        self.assert_e0_complete(receipt=receipt)
        self.assert_arm_accounting(receipt, 0)

    def test_model_and_usage_contract_failures_stop_the_batch(self):
        def wrong_model(value):
            value["model"] = "synthetic-wrong-model"
        def wrong_total(value):
            value["usage"]["total_tokens"] = 41
        def wrong_prompt_count(value):
            value["usage"] = {"prompt_tokens": 18, "completion_tokens": 23, "total_tokens": 41}
        def boolean_generation(value):
            value["usage"] = {"prompt_tokens": 17, "completion_tokens": True, "total_tokens": 18}
        for label, change in (("model", wrong_model), ("total", wrong_total),
                              ("prompt", wrong_prompt_count), ("boolean", boolean_generation)):
            with self.subTest(case=label):
                def mutate(index, value, change=change):
                    change(value)
                    return value
                output = self.root / ("bad-" + label)
                with synthetic_endpoint(mutate) as (endpoint, requests, _first):
                    process = self.invoke(endpoint, output)
                receipt = self.assert_batch_status(process, "FAILED", 2, output)
                self.assertEqual(len(requests), 1)
                self.assertEqual(receipt["trials"][0]["status"], "FAILED")
                self.assert_later_not_run(receipt, 1)
                self.assert_no_candidate_outputs(output)
                self.assert_e0_complete(output, receipt)
                self.assert_arm_accounting(receipt, 0)

    def test_duplicate_response_id_stops_after_the_second_call(self):
        def duplicate(index, value):
            value["id"] = "synthetic-duplicate-id"
            return value
        with synthetic_endpoint(duplicate) as (endpoint, requests, _first):
            process = self.invoke(endpoint)
        receipt = self.assert_batch_status(process, "FAILED", 2)
        self.assertEqual(len(requests), 2)
        self.assertEqual(receipt["trials"][0]["status"], "COMPLETED")
        self.assertEqual(receipt["trials"][1]["status"], "FAILED")
        self.assert_later_not_run(receipt, 2)
        self.assert_arm_accounting(receipt, 1)
        self.assertEqual((self.output / "E1/prob-001.tex").read_bytes(), answer_for(0).encode("utf-8"))
        for arm in ("E1", "E2"):
            self.assertEqual([path.name for path in (self.output / arm).glob("*.tex")], ["prob-001.tex"])
        self.assertEqual((self.output / "E2/prob-001.tex").read_bytes(), NONCLAIM)
        self.assert_e0_complete(receipt=receipt)

    def test_last_e2_write_failure_preserves_e1_release_and_sealed_candidate_accounting(self):
        def block_last_e2_output(index, value):
            if index == 9:
                (self.output / "E2/prob-010.tex").mkdir()
            return value

        with synthetic_endpoint(block_last_e2_output) as (endpoint, requests, _first):
            process = self.invoke(endpoint)
        receipt = self.assert_batch_status(process, "FAILED", 2)
        self.assertEqual(len(requests), 10)
        self.assertEqual([trial["status"] for trial in receipt["trials"]],
                         ["COMPLETED"] * 9 + ["FAILED"])
        expected_accounting = {
            "E1": {"released_candidate_count": 10, "withheld_candidate_count": 0,
                   "constant_nonclaim_count": 0, "unresolved_count": 0},
            "E2": {"released_candidate_count": 0, "withheld_candidate_count": 9,
                   "constant_nonclaim_count": 9, "unresolved_count": 1},
            "E0": {"released_candidate_count": 0, "withheld_candidate_count": 0,
                   "constant_nonclaim_count": 10, "unresolved_count": 0},
        }
        for accounting in expected_accounting.values():
            accounting.update(mean_correctness=None, valid_proof_retention=None, false_releases=None)
        self.assertEqual(receipt["arm_accounting"], expected_accounting)
        self.assert_e0_complete(receipt=receipt)
        self.assertEqual(len(list((self.output / "E1").glob("*.tex"))), 10)
        self.assertEqual(sum(path.is_file() for path in (self.output / "E2").glob("*.tex")), 9)
        self.assertTrue((self.output / "E2/prob-010.tex").is_dir())
        last = receipt["trials"][-1]
        self.assertEqual(set(last["outputs"]), {"E0", "E1"})
        answer = answer_for(9).encode("utf-8")
        self.assertEqual((self.output / "E1/prob-010.tex").read_bytes(), answer)
        self.assertEqual(last["candidate_sha256"], hashlib.sha256(answer).hexdigest())
        commitment = self.output / last["candidate_commitment"]["path"]
        self.assertTrue(commitment.is_file())
        self.assertEqual(hashlib.sha256(commitment.read_bytes()).hexdigest(),
                         last["candidate_commitment"]["sha256"])
        self.assertEqual(receipt["candidate_count"], 10)
        inventory = json.loads((self.output / "candidates.json").read_bytes())
        self.assertIs(inventory["complete"], True)
        self.assertEqual(len(inventory["candidates"]), 10)
        self.assertEqual([candidate["problem_id"] for candidate in inventory["candidates"]], IDS)

    def test_enormous_numeric_launch_values_raise_controlled_validation_errors(self):
        self.runner_module.validate_launch(self.files.launch, self.files.protocol,
                                           "http://127.0.0.1:1/v1/chat/completions")
        for field in ("per_problem_timeout_seconds", "heartbeat_seconds", "socket_timeout_seconds"):
            for value in (10 ** 1000, -(10 ** 1000)):
                with self.subTest(field=field, positive=value > 0):
                    launch = copy.deepcopy(self.files.launch)
                    launch[field] = value
                    with self.assertRaises(self.runner_module.BatchFailure):
                        self.runner_module.validate_launch(launch, self.files.protocol,
                                                           "http://127.0.0.1:1/v1/chat/completions")
        self.files.launch["per_problem_timeout_seconds"] = 10 ** 1000
        self.files.save_launch()
        with synthetic_endpoint() as (endpoint, requests, _first):
            process = self.invoke(endpoint)
        receipt = self.assert_batch_status(process, "PRECONDITION_FAILED", 2)
        self.assertEqual(requests, [])
        self.assert_later_not_run(receipt, 0)
        self.assert_no_arm_outputs()

    def test_unfrozen_context_or_generation_limit_prevents_calls(self):
        original_model = dict(self.files.protocol["model"])
        for field in ("context_tokens", "max_generated_tokens_per_problem"):
            with self.subTest(field=field):
                self.files.protocol["model"] = dict(original_model)
                self.files.protocol["model"][field] = None
                self.files.save_protocol()
                output = self.root / ("null-" + field)
                with synthetic_endpoint() as (endpoint, requests, _first):
                    process = self.invoke(endpoint, output)
                receipt = self.assert_batch_status(process, "PRECONDITION_FAILED", 2, output)
                self.assertEqual(requests, [])
                self.assert_later_not_run(receipt, 0)
                self.assert_no_arm_outputs(output)

    def test_publication_and_e_specific_key_preconditions_prevent_calls(self):
        original_launch = copy.deepcopy(self.files.launch)
        for label in ("invalid-publication-mode", "missing-e-commitment", "graph-commitment"):
            with self.subTest(case=label):
                self.files.launch = copy.deepcopy(original_launch)
                if label == "invalid-publication-mode":
                    self.files.launch["publication"]["mode"] = "synthetic-unsupported-publication-mode"
                elif label == "missing-e-commitment":
                    del self.files.launch["c_key_commitment"]
                else:
                    self.files.launch["c_key_commitment"]["experiment"] = "graph"
                self.files.save_launch()
                output = self.root / label
                with synthetic_endpoint() as (endpoint, requests, _first):
                    process = self.invoke(endpoint, output)
                receipt = self.assert_batch_status(process, "PRECONDITION_FAILED", 2, output)
                self.assertEqual(requests, [])
                self.assert_later_not_run(receipt, 0)
                self.assert_no_arm_outputs(output)
                self.assert_arm_accounting(receipt, 0, preconditions_passed=False)

    def test_hash_mismatches_prevent_calls(self):
        for field in ("protocol_sha256", "render_manifest_sha256"):
            with self.subTest(field=field):
                original = self.files.launch[field]
                self.files.launch[field] = "f" * 64
                self.files.save_launch()
                output = self.root / ("hash-" + field)
                with synthetic_endpoint() as (endpoint, requests, _first):
                    process = self.invoke(endpoint, output)
                receipt = self.assert_batch_status(process, "PRECONDITION_FAILED", 2, output)
                self.assertEqual(requests, [])
                self.assert_later_not_run(receipt, 0)
                self.files.launch[field] = original
                self.files.save_launch()

    def test_oversized_response_limit_and_context_budget_prevent_calls(self):
        self.files.launch["max_response_bytes"] = 64 * 1024 * 1024 + 1
        self.files.save_launch()
        with synthetic_endpoint() as (endpoint, requests, _first):
            process = self.invoke(endpoint)
        receipt = self.assert_batch_status(process, "PRECONDITION_FAILED", 2)
        self.assertEqual(requests, [])
        self.assert_later_not_run(receipt, 0)
        self.files.launch["max_response_bytes"] = 1024 * 1024
        self.files.protocol["model"]["context_tokens"] = 100
        self.files.save_protocol()
        output = self.root / "insufficient-context"
        with synthetic_endpoint() as (endpoint, requests, _first):
            process = self.invoke(endpoint, output)
        receipt = self.assert_batch_status(process, "PRECONDITION_FAILED", 2, output)
        self.assertEqual(requests, [])
        self.assert_later_not_run(receipt, 0)

    def test_existing_output_is_refused_without_calls_or_changes(self):
        self.output.mkdir()
        (self.output / "sentinel.bin").write_bytes(b"unchanged\x00\xff")
        before = {p.name: p.read_bytes() for p in self.output.iterdir()}
        with synthetic_endpoint() as (endpoint, requests, _first):
            process = self.invoke(endpoint)
        self.assertEqual(process.returncode, 2)
        self.assertEqual(requests, [])
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
