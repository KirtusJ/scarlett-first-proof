"""Independent controls for the JSON-to-LaTeX byte-preserving input bridge.

Fixtures are synthetic. These tests do not verify source origin, mathematical
content, absence of grader material, or any model execution.
"""

import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import unittest
import uuid


SPLITTER = Path(__file__).with_name("split.py")
IDS = [f"prob-{n:03d}" for n in range(1, 11)]


def fixture():
    texts = [
        " \r\n% Synthetic α — café fixture.\r\n\\begin{document}\r\nA\\B\r\n\\end{document}\t ",
        "\\(x^2\\) — no appended newline",
        "Combining form: e\u0301; precomposed: é.\n",
    ]
    return {"problems": [{"id": identifier, "latex": texts[index % len(texts)]}
                         for index, identifier in enumerate(IDS)]}


def encoded(value, *, ascii_only=False):
    return (" \r\n" + json.dumps(value, ensure_ascii=ascii_only, indent=1) + "\r\n\t").encode("utf-8")


class BatchInputBridgeContract(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="scarlett-batch-bridge-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.input = self.root / "input.json"
        self.output = self.root / "split"
        self.value = fixture()
        self.raw = encoded(self.value)
        self.input.write_bytes(self.raw)

    def invoke(self, raw=None, *, output=None, expected=None, cap=None):
        if raw is not None:
            self.input.write_bytes(raw)
        command = [sys.executable, "-B", str(SPLITTER), "--input", str(self.input),
                   "--out", str(output or self.output)]
        if expected is not None:
            command += ["--expected-input-sha256", expected]
        if cap is not None:
            command += ["--max-input-bytes", str(cap)]
        return subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=10, check=False)

    def receipt(self, output=None):
        return json.loads(((output or self.output) / "run.json").read_bytes())

    def assert_no_problem_outputs(self, output=None):
        directory = output or self.output
        self.assertFalse((directory / "manifest.json").exists())
        self.assertEqual(list(directory.rglob("*.tex")), [])

    def assert_invalid(self, process, output=None):
        self.assertEqual(process.returncode, 2, process.stderr.decode("utf-8", "replace"))
        receipt = self.receipt(output)
        self.assertEqual(receipt["status"], "INVALID_INPUT")
        self.assertEqual(receipt["exit_code"], process.returncode)
        self.assert_no_problem_outputs(output)
        return receipt

    def assert_artifact_hashes(self, output=None):
        directory = output or self.output
        artifacts = self.receipt(output)["artifacts"]
        for name, info in artifacts.items():
            with self.subTest(artifact=name):
                relative = PurePosixPath(name)
                self.assertFalse(relative.is_absolute())
                self.assertNotIn("..", relative.parts)
                data = (directory / name).read_bytes()
                self.assertEqual(info["bytes"], len(data))
                self.assertEqual(info["sha256"], hashlib.sha256(data).hexdigest())

    def test_exact_text_bytes_and_ordered_manifest(self):
        process = self.invoke()
        self.assertEqual(process.returncode, 0, process.stderr.decode("utf-8", "replace"))
        receipt = self.receipt()
        self.assertEqual(receipt["status"], "COMPLETED")
        self.assertEqual(receipt["exit_code"], 0)
        manifest = json.loads((self.output / "manifest.json").read_bytes())
        self.assertIsInstance(manifest["schema"], str)
        self.assertEqual(manifest["run_id"], receipt["run_id"])
        uuid.UUID(manifest["run_id"])
        self.assertEqual((self.output / "input.json").read_bytes(), self.raw)
        self.assertEqual(manifest["input"]["bytes"], len(self.raw))
        self.assertEqual(manifest["input"]["sha256"], hashlib.sha256(self.raw).hexdigest())
        self.assertIs(receipt["input_capture"]["complete"], True)
        self.assertEqual(receipt["input_capture"]["bytes"], len(self.raw))
        self.assertEqual(receipt["input_capture"]["sha256"], hashlib.sha256(self.raw).hexdigest())
        self.assertEqual([entry["id"] for entry in manifest["problems"]], IDS)
        self.assertEqual(sorted(p.name for p in (self.output / "problems").iterdir()),
                         [identifier + ".tex" for identifier in IDS])
        for source, entry in zip(self.value["problems"], manifest["problems"], strict=True):
            expected = source["latex"].encode("utf-8")
            self.assertEqual(entry["path"], f"problems/{source['id']}.tex")
            self.assertEqual((self.output / entry["path"]).read_bytes(), expected)
            self.assertEqual(entry["bytes"], len(expected))
            self.assertEqual(entry["sha256"], hashlib.sha256(expected).hexdigest())
            self.assertIn(entry["path"], receipt["artifacts"])
        self.assertIn("input.json", receipt["artifacts"])
        self.assert_artifact_hashes()

    def test_wrong_counts_are_refused(self):
        for count in (9, 11):
            with self.subTest(count=count):
                value = fixture()
                if count == 9:
                    value["problems"].pop()
                else:
                    value["problems"].append({"id": "prob-011", "latex": "fixture"})
                output = self.root / f"count-{count}"
                self.assert_invalid(self.invoke(encoded(value), output=output), output)

    def test_wrong_duplicate_out_of_order_and_traversal_ids_are_refused(self):
        cases = []
        for identifier in ("prob-000", "prob-011", "../escape", "/tmp/escape", 1):
            value = fixture()
            value["problems"][0]["id"] = identifier
            cases.append(value)
        duplicate = fixture()
        duplicate["problems"][1]["id"] = "prob-001"
        cases.append(duplicate)
        reordered = fixture()
        reordered["problems"][0], reordered["problems"][1] = reordered["problems"][1], reordered["problems"][0]
        cases.append(reordered)
        for index, value in enumerate(cases):
            with self.subTest(case=index):
                output = self.root / f"id-{index}"
                self.assert_invalid(self.invoke(encoded(value), output=output), output)
        self.assertFalse((self.root / "escape.tex").exists())

    def test_schema_and_extra_grader_fields_are_refused(self):
        extra_root = fixture()
        extra_root["solutions"] = ["synthetic grader-only marker"]
        extra_record = fixture()
        extra_record["problems"][-1]["solution"] = "synthetic answer marker"
        missing_latex = fixture()
        del missing_latex["problems"][-1]["latex"]
        missing_id = fixture()
        del missing_id["problems"][-1]["id"]
        cases = [extra_root, extra_record, missing_latex, missing_id, {}, [],
                 {"problems": "not an array"}, {"problems": [None] * 10}]
        for index, value in enumerate(cases):
            with self.subTest(case=index):
                output = self.root / f"schema-{index}"
                self.assert_invalid(self.invoke(encoded(value), output=output), output)

    def test_invalid_latex_in_last_record_creates_no_partial_problem_files(self):
        for index, latex in enumerate((None, False, 7, [], {}, "", " \r\n\t", "\ud800", "\udfff")):
            with self.subTest(case=index):
                value = fixture()
                value["problems"][-1]["latex"] = latex
                output = self.root / f"latex-{index}"
                process = self.invoke(encoded(value, ascii_only=True), output=output)
                self.assert_invalid(process, output)

    def test_malformed_duplicate_nonfinite_deep_and_non_utf8_json_are_refused(self):
        compact = json.dumps(fixture(), ensure_ascii=True, separators=(",", ":")).encode("ascii")
        duplicate_root = b'{"problems":[],"problems":' + json.dumps(fixture()["problems"]).encode() + b'}'
        duplicate_id = compact.replace(b'"id":"prob-001"', b'"id":"wrong","id":"prob-001"', 1)
        cases = [b'{"problems":', duplicate_root, duplicate_id,
                 b'{"problems":NaN}', b'{"problems":Infinity}', b'{"problems":1e999}',
                 b'[' * 2000 + b'0' + b']' * 2000, b'\xff\xfeinvalid UTF-8', b'']
        for index, raw in enumerate(cases):
            with self.subTest(case=index):
                output = self.root / f"parse-{index}"
                process = self.invoke(raw, output=output)
                self.assert_invalid(process, output)
                self.assertNotIn(b"Traceback", process.stderr)

    def test_expected_input_digest_accepts_uppercase_and_exact_byte_limit(self):
        expected = hashlib.sha256(self.raw).hexdigest()
        process = self.invoke(expected=expected.upper(), cap=len(self.raw))
        self.assertEqual(process.returncode, 0, process.stderr.decode("utf-8", "replace"))
        receipt = self.receipt()
        self.assertEqual(receipt["status"], "COMPLETED")
        self.assertEqual(receipt["expected_input_sha256"].lower(), expected)
        self.assertIs(receipt["input_capture"]["complete"], True)
        self.assertEqual((self.output / "input.json").read_bytes(), self.raw)
        self.assert_artifact_hashes()

    def test_mismatched_input_digest_is_refused_before_problem_writes(self):
        process = self.invoke(expected="f" * 64)
        receipt = self.assert_invalid(process)
        self.assertEqual(receipt["input_capture"]["sha256"], hashlib.sha256(self.raw).hexdigest())

    def test_oversize_capture_is_explicitly_a_prefix(self):
        cap = 32
        process = self.invoke(cap=cap)
        receipt = self.assert_invalid(process)
        captured = (self.output / "input.json").read_bytes()
        self.assertEqual(captured, self.raw[:cap + 1])
        self.assertIs(receipt["input_capture"]["complete"], False)
        self.assertEqual(receipt["input_capture"]["bytes"], cap + 1)
        self.assertEqual(receipt["input_capture"]["sha256"], hashlib.sha256(captured).hexdigest())
        self.assertIn("prefix", receipt["input_capture"]["hash_scope"].lower())
        self.assertNotEqual(receipt["input_capture"]["sha256"], hashlib.sha256(self.raw).hexdigest())
        self.assert_artifact_hashes()

    def test_existing_output_is_refused_without_changes(self):
        self.output.mkdir()
        (self.output / "sentinel.bin").write_bytes(b"untouched\x00\xff")
        before = {p.name: p.read_bytes() for p in self.output.iterdir()}
        process = self.invoke()
        self.assertEqual(process.returncode, 2)
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, before)

    def test_identical_input_has_distinct_attempt_ids_and_equal_problem_hashes(self):
        first = self.invoke()
        self.assertEqual(first.returncode, 0, first.stderr.decode("utf-8", "replace"))
        second_output = self.root / "second"
        second = self.invoke(output=second_output)
        self.assertEqual(second.returncode, 0, second.stderr.decode("utf-8", "replace"))
        first_manifest = json.loads((self.output / "manifest.json").read_bytes())
        second_manifest = json.loads((second_output / "manifest.json").read_bytes())
        self.assertNotEqual(first_manifest["run_id"], second_manifest["run_id"])
        for key in ("bytes", "sha256"):
            self.assertEqual(first_manifest["input"][key], second_manifest["input"][key])
        for first_entry, second_entry in zip(first_manifest["problems"], second_manifest["problems"], strict=True):
            for key in ("id", "path", "bytes", "sha256"):
                self.assertEqual(first_entry[key], second_entry[key])


if __name__ == "__main__":
    unittest.main(verbosity=2)
