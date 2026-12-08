"""Director-A-selected host-wrapper controls; no model-selected query is claimed.

The expected graph measurements are explicit small fixtures. These controls do
not implement a second matching oracle or score any candidate proof.
"""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNNER = HERE / "run.py"
INSPECTOR = ROOT / "cases/unique-matching/executable-review/graph_tool.py"
PIN = "934e7f4a17b40b831372e725a448caf952380753bbe848a888772077a9cdf8cd"


def encoded(value):
    return (json.dumps(value, separators=(",", ":")) + "\n").encode("utf-8")


class GraphToolHostContract(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="scarlett-graph-host-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.query = self.root / "input.json"
        self.output = self.root / "run"
        self.query.write_bytes(encoded({"n": 1, "edges": [[0, 0]]}))

    def invoke(self, raw=None, *, output=None, timeout=2, inspector=None, skip=None):
        if raw is not None:
            self.query.write_bytes(raw)
        command = [sys.executable, "-B", str(RUNNER), "--out", str(output or self.output),
                   "--timeout-seconds", str(timeout)]
        if skip is None:
            command += ["--query", str(self.query)]
        else:
            command += ["--skip-reason", skip]
        if inspector is not None:
            command += ["--inspector", str(inspector)]
        return subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=10, check=False)

    def receipt(self, output=None):
        return json.loads(((output or self.output) / "run.json").read_bytes())

    def assert_status(self, process, status, exit_code, *, output=None, invoked=None):
        self.assertEqual(process.returncode, exit_code, process.stderr.decode("utf-8", "replace"))
        receipt = self.receipt(output)
        self.assertEqual(receipt["status"], status)
        if invoked is not None:
            self.assertIs(receipt["invoked"], invoked)
        return receipt

    def assert_no_result(self, output=None):
        directory = output or self.output
        self.assertFalse((directory / "result.json").exists())
        self.assertFalse((directory / "validated-query.json").exists())

    def assert_artifact_hashes(self, output=None):
        directory = output or self.output
        for name, info in self.receipt(output)["artifacts"].items():
            with self.subTest(artifact=name):
                raw = (directory / name).read_bytes()
                self.assertEqual(info["bytes"], len(raw))
                self.assertEqual(info["sha256"], hashlib.sha256(raw).hexdigest())

    def test_valid_graph_measurement_fixtures(self):
        fixtures = [
            ("single-edge", {"n": 1, "edges": [[0, 0]]},
             {"left_degrees": [1], "right_degrees": [1],
              "perfect_matching_count": 1, "example_matching": [0]}),
            ("multiple", {"n": 2, "edges": [[0, 0], [0, 1], [1, 0], [1, 1]]},
             {"left_degrees": [2, 2], "right_degrees": [2, 2],
              "perfect_matching_count": 2, "example_matching": [0, 1]}),
            ("no-matching", {"n": 2, "edges": [[0, 0]]},
             {"left_degrees": [1, 0], "right_degrees": [1, 0],
              "perfect_matching_count": 0, "example_matching": None}),
            ("triangle-obstruction", {"n": 3, "edges": [[0, 0], [1, 1], [2, 2],
                                                                     [0, 1], [0, 2], [1, 2]]},
             {"left_degrees": [3, 2, 1], "right_degrees": [1, 2, 3],
              "perfect_matching_count": 1, "example_matching": [0, 1, 2]}),
            ("no-edges", {"n": 1, "edges": []},
             {"left_degrees": [0], "right_degrees": [0],
              "perfect_matching_count": 0, "example_matching": None}),
        ]
        for name, query, expected in fixtures:
            with self.subTest(fixture=name):
                output = self.root / name
                process = self.invoke(encoded(query), output=output)
                receipt = self.assert_status(process, "EXECUTED", 0, output=output, invoked=True)
                self.assertEqual(receipt["tool_exit_code"], 0)
                raw_result = (output / "result.json").read_bytes()
                self.assertEqual(raw_result, (output / "tool.stdout").read_bytes())
                self.assertEqual(json.loads(raw_result), expected)
                self.assertEqual((output / "tool.stderr").read_bytes(), b"")
                self.assert_artifact_hashes(output)

    def test_maximum_supported_complete_graph(self):
        query = {"n": 6, "edges": [[i, j] for i in range(6) for j in range(6)]}
        process = self.invoke(encoded(query))
        self.assert_status(process, "EXECUTED", 0, invoked=True)
        result = json.loads((self.output / "result.json").read_bytes())
        self.assertEqual(result, {"left_degrees": [6] * 6, "right_degrees": [6] * 6,
                                  "perfect_matching_count": 720, "example_matching": list(range(6))})

    def test_raw_query_and_stdout_are_preserved_and_edge_order_is_not_changed(self):
        raw = b' \r\n{ "n" : 2, "edges" : [[1,1], [0,1], [0,0]] }\r\n\t '
        process = self.invoke(raw)
        receipt = self.assert_status(process, "EXECUTED", 0, invoked=True)
        self.assertEqual((self.output / "query.raw").read_bytes(), raw)
        self.assertIs(receipt["raw_query_capture"]["capture_complete"], True)
        self.assertEqual(receipt["raw_query_capture"]["bytes"], len(raw))
        self.assertEqual(receipt["raw_query_capture"]["sha256"], hashlib.sha256(raw).hexdigest())
        canonical_raw = (self.output / "validated-query.json").read_bytes()
        canonical = json.loads(canonical_raw)
        self.assertEqual(canonical, json.loads(raw))
        self.assertEqual(canonical["edges"], [[1, 1], [0, 1], [0, 0]])
        self.assertLess(canonical_raw.index(b'"edges"'), canonical_raw.index(b'"n"'))
        direct = subprocess.run([sys.executable, "-I", "-S", "-B", str(INSPECTOR)], input=raw,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5, check=False)
        self.assertEqual(direct.returncode, 0)
        self.assertEqual((self.output / "tool.stdout").read_bytes(), direct.stdout)
        self.assertEqual((self.output / "tool.stderr").read_bytes(), direct.stderr)
        self.assertEqual((self.output / "result.json").read_bytes(), direct.stdout)
        self.assertEqual((self.output / "inspector.py").read_bytes(), INSPECTOR.read_bytes())
        self.assertEqual(hashlib.sha256(INSPECTOR.read_bytes()).hexdigest(), PIN)
        self.assert_artifact_hashes()

    def test_graph_validation_belongs_to_the_invoked_inspector(self):
        cases = [
            {"n": 2, "edges": [[0, 1], [0, 1]]},
            {"n": 0, "edges": []},
            {"n": 7, "edges": []},
            {"n": True, "edges": []},
            {"n": 1.0, "edges": []},
            {"n": 1, "edges": [[0, 1]]},
            {"n": 1, "edges": [[False, 0]]},
            {"n": 1, "edges": [], "extra": 1},
            [],
        ]
        for index, query in enumerate(cases):
            with self.subTest(case=index):
                output = self.root / f"tool-invalid-{index}"
                process = self.invoke(encoded(query), output=output)
                receipt = self.assert_status(process, "TOOL_REJECTED", 2, output=output, invoked=True)
                self.assertEqual(receipt["tool_exit_code"], 2)
                result = json.loads((output / "tool.stdout").read_bytes())
                self.assertEqual(set(result), {"error"})
                self.assertIsInstance(result["error"], str)
                self.assert_no_result(output)
                self.assert_artifact_hashes(output)

    def test_host_parse_failures_do_not_invoke_the_inspector(self):
        cases = [
            b'{"n":1,',
            b'{"n":1,"n":1,"edges":[[0,0]]}',
            b'{"n":NaN,"edges":[]}',
            b'{"n":Infinity,"edges":[]}',
            b'{"n":-Infinity,"edges":[]}',
            b'{"n":1e999,"edges":[]}',
            b'[' * 33 + b']' * 33,
            b'\xff\xfe not UTF-8',
            b'',
        ]
        for index, raw in enumerate(cases):
            with self.subTest(case=index):
                output = self.root / f"host-invalid-{index}"
                process = self.invoke(raw, output=output)
                self.assert_status(process, "HOST_REJECTED", 2, output=output, invoked=False)
                self.assertEqual((output / "query.raw").read_bytes(), raw)
                self.assertFalse((output / "tool.stdout").exists())
                self.assertFalse((output / "tool.stderr").exists())
                self.assert_no_result(output)
                self.assert_artifact_hashes(output)

    def test_oversize_capture_is_explicitly_a_prefix(self):
        raw = b' ' * 4200 + encoded({"n": 1, "edges": [[0, 0]]})
        process = self.invoke(raw)
        receipt = self.assert_status(process, "HOST_REJECTED", 2, invoked=False)
        captured = (self.output / "query.raw").read_bytes()
        self.assertEqual(captured, raw[:4097])
        self.assertEqual(len(captured), 4097)
        self.assertIs(receipt["raw_query_capture"]["capture_complete"], False)
        self.assertEqual(receipt["raw_query_capture"]["bytes"], len(captured))
        self.assertEqual(receipt["raw_query_capture"]["sha256"], hashlib.sha256(captured).hexdigest())
        self.assertNotEqual(receipt["raw_query_capture"]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertFalse((self.output / "tool.stdout").exists())
        self.assert_no_result()

    def test_explicit_skip_creates_no_query_or_tool_result(self):
        process = self.invoke(skip="Director-A fixture: no query was selected")
        receipt = self.assert_status(process, "SKIPPED", 3, invoked=False)
        self.assertIsNone(receipt["tool_exit_code"])
        for name in ("query.raw", "tool.stdout", "tool.stderr", "validated-query.json", "result.json"):
            self.assertFalse((self.output / name).exists(), name)

    def test_source_pin_mismatch_is_refused_before_invocation(self):
        fake = self.root / "wrong-inspector.py"
        fake.write_bytes(b'raise RuntimeError("This source must never execute")\n')
        process = self.invoke(inspector=fake)
        self.assert_status(process, "HOST_REJECTED", 2, invoked=False)
        self.assertFalse((self.output / "tool.stdout").exists())
        self.assertFalse((self.output / "tool.stderr").exists())
        self.assert_no_result()

    def test_identical_inspector_copy_is_accepted(self):
        copy = self.root / "pinned-copy.py"
        copy.write_bytes(INSPECTOR.read_bytes())
        process = self.invoke(inspector=copy)
        self.assert_status(process, "EXECUTED", 0, invoked=True)
        self.assertEqual((self.output / "inspector.py").read_bytes(), copy.read_bytes())

    def test_existing_output_is_refused_without_changes(self):
        self.output.mkdir()
        (self.output / "sentinel.bin").write_bytes(b'untouched\x00\xff')
        before = {p.name: p.read_bytes() for p in self.output.iterdir()}
        process = self.invoke()
        self.assertEqual(process.returncode, 2)
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, before)

    def test_timeout_waits_for_its_child_and_never_promotes_partial_output(self):
        process = self.invoke(timeout=1e-9)
        receipt = self.assert_status(process, "TIMEOUT", 124, invoked=True)
        self.assertIs(receipt["termination"]["kill_requested"], True)
        self.assertIs(receipt["termination"]["wait_completed"], True)
        self.assertIsInstance(receipt["termination"]["returncode"], int)
        self.assertEqual(receipt["tool_exit_code"], receipt["termination"]["returncode"])
        self.assertTrue((self.output / "tool.stdout").exists())
        self.assertTrue((self.output / "tool.stderr").exists())
        self.assert_no_result()
        self.assert_artifact_hashes()


if __name__ == "__main__":
    unittest.main(verbosity=2)
