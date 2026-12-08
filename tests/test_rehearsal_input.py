"""Controls for rehearsal/batch3/build_input.py.

These need a checkout of https://github.com/1stproof/batch-3 at the pinned commit, outside
this repository. Point REHEARSAL_SOURCE at it; without it the tests are skipped:

    REHEARSAL_SOURCE=work/batch-3 python3 tests/test_rehearsal_input.py

Each test works on disposable copies and never modifies the checkout.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "rehearsal" / "batch3"
SOURCE = os.environ.get("REHEARSAL_SOURCE")
EXPECTED_INPUT = "d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9"


def build(tool_dir, source, out):
    return subprocess.run([sys.executable, "-I", str(tool_dir / "build_input.py"),
                           "--source", str(source), "--out", str(out)],
                          capture_output=True, text=True)


@unittest.skipUnless(SOURCE, "set REHEARSAL_SOURCE to a checkout of 1stproof/batch-3")
class RehearsalInput(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp())
        self.source = Path(SOURCE).resolve()

    def tearDown(self):
        shutil.rmtree(self.temp)

    def copy_source(self):
        copy = self.temp / "source"
        shutil.copytree(self.source, copy, symlinks=True)
        return copy

    def copy_tool(self, edit):
        tool = self.temp / "repo" / "rehearsal" / "batch3"
        shutil.copytree(TOOL, tool)
        manifest = json.loads((tool / "manifest.json").read_text(encoding="utf-8"))
        edit(manifest)
        (tool / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return tool

    def test_pinned_source_builds_the_recorded_input(self):
        result = build(TOOL, self.source, self.temp / "out")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = (self.temp / "out" / "input.json").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), EXPECTED_INPUT)
        problems = json.loads(data)["problems"]
        self.assertEqual([p["id"] for p in problems], [f"prob-{n:03d}" for n in range(1, 11)])
        self.assertEqual(set(problems[0]), {"id", "latex"})

    def test_changed_problem_is_refused(self):
        copy = self.copy_source()
        problem = copy / "batch-3-problems" / "problem-06" / "problem.tex"
        problem.write_bytes(problem.read_bytes().replace(b"two prime", b"three prime"))
        result = build(TOOL, copy, self.temp / "out")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("P2 failed", result.stderr)
        self.assertFalse((self.temp / "out").exists())

    def test_changed_grader_file_is_refused(self):
        copy = self.copy_source()
        solution = copy / "batch-3-human-solution" / "problem-06" / "human-solution.tex"
        solution.write_bytes(solution.read_bytes() + b"%")
        result = build(TOOL, copy, self.temp / "out")
        self.assertIn("P2 failed", result.stderr)

    def test_existing_output_is_refused(self):
        (self.temp / "out").mkdir()
        result = build(TOOL, self.source, self.temp / "out")
        self.assertIn("refusing to overwrite", result.stderr)

    def test_solution_relabelled_as_input_is_refused(self):
        def swap(manifest):
            for entry in manifest["files"]:
                if entry["path"] == "batch-3-human-solution/problem-06/human-solution.tex":
                    entry.update(role="model_input", id="prob-006")
            for entry in manifest["files"]:
                if entry.get("id") == "prob-006" and entry["path"].startswith("batch-3-problems/"):
                    entry["role"] = "grader_only"
                    del entry["id"]
            manifest["files"].sort(key=lambda e: e.get("id", "~"))
        result = build(self.copy_tool(swap), self.source, self.temp / "out")
        self.assertIn("P3 failed", result.stderr)

    def test_wrong_commit_is_refused(self):
        def repin(manifest):
            manifest["source"]["commit"] = "0" * 40
        result = build(self.copy_tool(repin), self.source, self.temp / "out")
        self.assertIn("P1 failed", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
