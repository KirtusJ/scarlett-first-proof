"""Independent CLI controls using synthetic host files; no model is loaded."""

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


CHECKER = Path(__file__).resolve().with_name("check.py")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def metadata(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


class HostPreflightContract(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="scarlett-e-host-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.weights_dir = self.root / "weights"
        self.runtime_dir = self.root / "runtime"
        self.weights_dir.mkdir()
        self.runtime_dir.mkdir()
        self.weights = {
            "fixture-00001-of-00002.bin": b"SYNTHETIC first shard\x00\xff\r\n" * 257,
            "fixture-00002-of-00002.bin": b"SYNTHETIC second shard\x00\x80\n" * 113,
        }
        self.runtime = {
            "llama-server": b"#!/bin/sh\n# SYNTHETIC fixture; never executed.\nexit 0\n",
            "libfixture.so.1": b"SYNTHETIC shared-library bytes\x00\xff" * 31,
        }
        for name, raw in self.weights.items():
            (self.weights_dir / name).write_bytes(raw)
        for name, raw in self.runtime.items():
            (self.runtime_dir / name).write_bytes(raw)
        (self.runtime_dir / "libfixture.so").symlink_to("libfixture.so.1")
        self.runtime["libfixture.so"] = self.runtime["libfixture.so.1"]
        self.weights_document = {
            "model_id": "synthetic/no-model-loaded",
            "revision": "synthetic-fixture-revision",
            "downloads": [{"file": name, **metadata(raw)} for name, raw in self.weights.items()],
            "scope": "Synthetic engineering control; no model or inference evidence.",
        }
        self.runtime_document = {
            "runtime_files": {name: metadata(raw) for name, raw in self.runtime.items()},
            "scope": "Synthetic engineering control; no runtime executable is launched.",
        }
        self.weights_manifest = self.root / "weights-manifest.json"
        self.runtime_manifest = self.root / "runtime-manifest.json"
        self.set_manifest("weights", json_bytes(self.weights_document))
        self.set_manifest("runtime", json_bytes(self.runtime_document))
        self.output = self.root / "result"

    def set_manifest(self, role, raw):
        getattr(self, role + "_manifest").write_bytes(raw)
        setattr(self, role + "_pin", digest(raw))

    def invoke(self, output=None):
        return subprocess.run(
            [sys.executable, "-B", str(CHECKER),
             "--weights-dir", str(self.weights_dir),
             "--weights-manifest", str(self.weights_manifest),
             "--expected-weights-manifest-sha256", self.weights_pin,
             "--runtime-dir", str(self.runtime_dir),
             "--runtime-manifest", str(self.runtime_manifest),
             "--expected-runtime-manifest-sha256", self.runtime_pin,
             "--out", str(output or self.output)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=5, check=False)

    def assert_status(self, process, status, output=None):
        self.assertEqual(process.returncode, 0 if status == "VERIFIED" else 2,
                         process.stderr.decode("utf-8", "replace"))
        receipt = json.loads(((output or self.output) / "run.json").read_bytes())
        self.assertEqual(receipt["schema"], "scarlett.e-host-preflight/1")
        self.assertEqual(receipt["status"], status)
        self.assertEqual(receipt["exit_code"], process.returncode)
        self.assertIsInstance(receipt["run_id"], str)
        self.assertTrue(receipt["run_id"])
        return receipt

    def test_streamed_files_manifest_bindings_and_in_directory_runtime_alias(self):
        process = self.invoke()
        receipt = self.assert_status(process, "VERIFIED")
        retained = [path.read_bytes() for path in self.output.rglob("*") if path.is_file()]
        for role in ("weights", "runtime"):
            raw = getattr(self, role + "_manifest").read_bytes()
            capture = receipt["manifests"][role]
            self.assertEqual(capture["bytes"], len(raw))
            self.assertEqual(capture["sha256"], digest(raw))
            self.assertEqual(capture["expected_sha256"], digest(raw))
            self.assertIs(capture["complete"], True)
            self.assertIs(capture["matched"], True)
            self.assertIn(raw, retained)
            expected = getattr(self, role)
            rows = receipt[role]
            self.assertEqual(len(rows), len(expected))
            by_file = {row["file"]: row for row in rows}
            self.assertEqual(set(by_file), set(expected))
            for name, content in expected.items():
                row = by_file[name]
                self.assertEqual(row["status"], "VERIFIED")
                self.assertEqual(row["expected"], metadata(content))
                self.assertEqual(row["observed"], {**metadata(content), "complete": True,
                                                   "hash_scope": "complete file"})
                self.assertIs(row["identity_stable"], True)
                self.assertIsNone(row["error"])
                self.assertEqual(row["stat_before"], row["stat_after"])
                self.assertEqual(row["target_path_stat_after"], row["stat_after"])
                actual = (getattr(self, role + "_dir") / name).stat()
                self.assertEqual(row["stat_after"], {
                    "device": actual.st_dev, "inode": actual.st_ino, "size": actual.st_size,
                    "mode": actual.st_mode, "mtime_ns": actual.st_mtime_ns, "ctime_ns": actual.st_ctime_ns})
                self.assertTrue(stat.S_ISREG(row["stat_after"]["mode"]))
                alias = role == "runtime" and name == "libfixture.so"
                self.assertIs(row["path"]["symlink"], alias)
                self.assertEqual(row["path"]["link_target"], "libfixture.so.1" if alias else None)
                self.assertEqual(row["path"]["resolved_relative"], "libfixture.so.1" if alias else name)

    def test_changed_same_size_grown_and_missing_files_are_rejected(self):
        for role, name in (("weights", "fixture-00001-of-00002.bin"),
                           ("runtime", "libfixture.so.1")):
            path = getattr(self, role + "_dir") / name
            original = path.read_bytes()
            for alteration in ("same-size", "grown", "missing"):
                with self.subTest(role=role, alteration=alteration):
                    try:
                        if alteration == "same-size":
                            path.write_bytes(bytes([original[0] ^ 1]) + original[1:])
                        elif alteration == "grown":
                            path.write_bytes(original + b"extra synthetic bytes")
                        else:
                            path.unlink()
                        output = self.root / (role + "-" + alteration)
                        receipt = self.assert_status(self.invoke(output), "REJECTED", output)
                        self.assertFalse(all(row["status"] == "VERIFIED" for row in receipt[role]))
                    finally:
                        path.write_bytes(original)

    def test_changed_raw_manifest_bytes_reject_unchanged_expected_pins(self):
        for role in ("weights", "runtime"):
            with self.subTest(role=role):
                path = getattr(self, role + "_manifest")
                original = path.read_bytes()
                try:
                    # Equivalent JSON with different exact bytes must not reuse its pin.
                    path.write_bytes(original + b" \n")
                    output = self.root / (role + "-manifest-changed")
                    receipt = self.assert_status(self.invoke(output), "REJECTED", output)
                    self.assertIs(receipt["manifests"][role]["matched"], False)
                finally:
                    path.write_bytes(original)

    def test_manifest_symlinks_are_rejected_even_with_matching_pinned_bytes(self):
        for role in ("weights", "runtime"):
            with self.subTest(role=role):
                path = getattr(self, role + "_manifest")
                raw = path.read_bytes()
                target = path.with_name(role + "-manifest-target.json")
                target.write_bytes(raw)
                path.unlink()
                path.symlink_to(target.name)
                try:
                    output = self.root / (role + "-manifest-symlink")
                    self.assert_status(self.invoke(output), "REJECTED", output)
                finally:
                    path.unlink()
                    path.write_bytes(raw)

    def test_runtime_alias_target_directory_replacement_during_read_is_rejected(self):
        spec = importlib.util.spec_from_file_location("host_preflight_identity_control", CHECKER)
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        raw = self.runtime["libfixture.so"]
        original_directory = self.runtime_dir / "target-directory"
        replacement_directory = self.runtime_dir / "replacement-directory"
        retired_directory = self.runtime_dir / "retired-directory"
        for directory in (original_directory, replacement_directory):
            directory.mkdir()
            (directory / "libfixture.so.1").write_bytes(raw)
        target = original_directory / "libfixture.so.1"
        old_inode = target.stat().st_ino
        alias = self.runtime_dir / "libfixture.so"
        alias.unlink()
        alias.symlink_to("target-directory/libfixture.so.1")
        link_before = os.readlink(alias)
        actual_read = os.read
        replaced = False

        def read_and_replace_parent_directory(fd, count):
            nonlocal replaced
            block = actual_read(fd, count)
            if not replaced:
                # Moving the parent leaves the open file's metadata unchanged.
                # Each rename is atomic; the original alias is never rewritten.
                os.replace(original_directory, retired_directory)
                os.replace(replacement_directory, original_directory)
                replaced = True
            return block

        root_fd = os.open(self.runtime_dir, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            with mock.patch.object(checker.os, "read", side_effect=read_and_replace_parent_directory):
                row = checker.measure_file(self.runtime_dir, root_fd,
                                           {"file": alias.name, "expected": metadata(raw)},
                                           "runtime", set())
        finally:
            os.close(root_fd)
        self.assertTrue(replaced)
        self.assertEqual(os.readlink(alias), link_before)
        self.assertEqual(row["path_stat_before"], row["path_stat_after"])
        self.assertEqual(row["stat_before"], row["stat_after"])
        self.assertEqual(row["stat_after"]["inode"], old_inode)
        self.assertEqual(row["observed"], {**metadata(raw), "complete": True,
                                           "hash_scope": "complete file"})
        self.assertEqual(target.read_bytes(), raw)
        self.assertEqual(row["target_path_stat_after"]["inode"], target.stat().st_ino)
        self.assertNotEqual(row["target_path_stat_after"]["inode"], old_inode)
        self.assertEqual(row["status"], "REJECTED")
        self.assertIs(row["identity_stable"], False)
        self.assertEqual(row["error"]["kind"], "IDENTITY_CHANGED")

    def test_ambiguous_json_and_noninteger_byte_counts_are_rejected(self):
        documents = []
        weights_raw = json_bytes(self.weights_document)
        documents.append(("weights", "invalid-json", b"{"))
        duplicate_root = weights_raw.rstrip()[:-1] + b',"downloads":[]}'
        documents.append(("weights", "duplicate-root-key", duplicate_root))
        first = self.weights_document["downloads"][0]
        duplicate_count = (weights_raw.replace(
            (f'"bytes": {first["bytes"]}').encode(),
            (f'"bytes": {first["bytes"]}, "bytes": {first["bytes"]}').encode(), 1))
        documents.append(("weights", "duplicate-record-key", duplicate_count))
        library = json.dumps(self.runtime_document["runtime_files"]["libfixture.so.1"])
        duplicate_runtime = ('{"runtime_files":{"libfixture.so.1":' + library
                             + ',"libfixture.so.1":' + library + '}}').encode()
        documents.append(("runtime", "duplicate-runtime-name", duplicate_runtime))
        for role, value in (("weights", float("nan")), ("runtime", float("inf"))):
            document = copy.deepcopy(getattr(self, role + "_document"))
            document["synthetic_nonfinite_metadata"] = value
            documents.append((role, "nonfinite", json_bytes(document)))
        for label, value in (("boolean", True), ("float", 1.0), ("string", "1"),
                             ("negative", -1), ("null", None)):
            document = copy.deepcopy(self.weights_document)
            document["downloads"][0]["bytes"] = value
            documents.append(("weights", label + "-size", json_bytes(document)))
        runtime_boolean = copy.deepcopy(self.runtime_document)
        runtime_boolean["runtime_files"]["llama-server"]["bytes"] = True
        documents.append(("runtime", "boolean-size", json_bytes(runtime_boolean)))
        for role, label, raw in documents:
            with self.subTest(role=role, case=label):
                try:
                    self.set_manifest(role, raw)
                    output = self.root / ("strict-" + role + "-" + label)
                    self.assert_status(self.invoke(output), "REJECTED", output)
                finally:
                    self.set_manifest(role, json_bytes(getattr(self, role + "_document")))

    def test_traversal_absolute_names_and_duplicate_weight_entries_are_rejected(self):
        outside = self.root / "outside.bin"
        outside.write_bytes(next(iter(self.weights.values())))
        cases = []
        for name in ("../outside.bin", str(outside)):
            document = copy.deepcopy(self.weights_document)
            document["downloads"][0]["file"] = name
            cases.append(("weights", "relative" if name.startswith("..") else "absolute", document))
        duplicate = copy.deepcopy(self.weights_document)
        duplicate["downloads"][1] = copy.deepcopy(duplicate["downloads"][0])
        cases.append(("weights", "duplicate", duplicate))
        runtime_traversal = copy.deepcopy(self.runtime_document)
        runtime_traversal["runtime_files"]["../outside.bin"] = metadata(outside.read_bytes())
        cases.append(("runtime", "relative", runtime_traversal))
        for role, label, document in cases:
            with self.subTest(role=role, case=label):
                try:
                    self.set_manifest(role, json_bytes(document))
                    output = self.root / ("name-" + role + "-" + label)
                    self.assert_status(self.invoke(output), "REJECTED", output)
                finally:
                    self.set_manifest(role, json_bytes(getattr(self, role + "_document")))

    def test_weight_symlink_runtime_escape_and_retargeted_alias_are_rejected(self):
        weight = self.weights_dir / "fixture-00001-of-00002.bin"
        original = weight.read_bytes()
        target = self.weights_dir / "unlisted-weight-target.bin"
        target.write_bytes(original)
        weight.unlink()
        weight.symlink_to(target.name)
        self.assert_status(self.invoke(), "REJECTED")
        weight.unlink()
        weight.write_bytes(original)
        target.unlink()

        alias = self.runtime_dir / "libfixture.so"
        outside = self.root / "outside-library.so"
        outside.write_bytes(self.runtime["libfixture.so"])
        alias.unlink()
        alias.symlink_to("../outside-library.so")
        output = self.root / "escaping-runtime-alias"
        self.assert_status(self.invoke(output), "REJECTED", output)

        changed = self.runtime_dir / "changed-library.so"
        raw = self.runtime["libfixture.so"]
        changed.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
        alias.unlink()
        alias.symlink_to(changed.name)
        output = self.root / "retargeted-runtime-alias"
        self.assert_status(self.invoke(output), "REJECTED", output)

    def test_existing_output_is_refused_unchanged(self):
        self.output.mkdir()
        (self.output / "sentinel.bin").write_bytes(b"unchanged\x00\xff")
        before = {path.name: path.read_bytes() for path in self.output.iterdir()}
        process = self.invoke()
        self.assertEqual(process.returncode, 2)
        self.assertEqual({path.name: path.read_bytes() for path in self.output.iterdir()}, before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
