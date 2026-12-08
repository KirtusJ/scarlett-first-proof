"""Controls for rehearsal/batch3/build_input.py (builder v2).

Two groups:
- Synthetic controls (always run). Each builds a disposable Git repository shaped like
  First Proof's Batch 3 (KEY.md plus the four directories), with synthetic text only.
  A copy of the tool generates its manifest. These cover the boundaries D's audit
  (PR 13) found in v1: escaped grader text in a decoded problem, a symlinked file, an
  uncommitted working-tree change, an altered KEY.md, a missing key_sha256 and an
  incomplete inventory.
- Authentic controls (need REHEARSAL_SOURCE, a Git directory holding the pinned
  1stproof/batch-3 commit; skipped otherwise). They check the recorded input digest, a
  relabelled solution, a wrong pin and no overwrite.

    python3 -I tests/test_rehearsal_input.py
    REHEARSAL_SOURCE=work/batch-3 python3 -I tests/test_rehearsal_input.py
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
GIT = ["git", "-c", "user.name=control", "-c", "user.email=control@invalid", "-c", "commit.gpgsign=false"]
GRADER_TEXT = 'Synthetic reference: "quoted" text,\na backslash \\ and a newline.\n' + "x" * 2100


def run(*command, cwd=None):
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True)


def build(tool_dir, source, out):
    return run(sys.executable, "-I", str(tool_dir / "build_input.py"), "--source", str(source), "--out", str(out))


def copy_tool(destination):
    tool = destination / "repo" / "rehearsal" / "batch3"
    tool.mkdir(parents=True)
    for name in ("build_input.py", "make_manifest.py", "gitsource.py", "manifest.json"):
        shutil.copy2(TOOL / name, tool / name)
    return tool


def edit_manifest(tool, edit):
    manifest = json.loads((tool / "manifest.json").read_text(encoding="utf-8"))
    edit(manifest)
    (tool / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


class Synthetic(unittest.TestCase):
    """Disposable Batch 3-shaped Git repositories with synthetic text only."""

    def setUp(self):
        self.temp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.temp)

    def make_source_at(self, source):
        return self.make_source(source=source)

    def make_source(self, problem6=None, symlink=False, key_override=None, source=None):
        source = source or self.temp / "source"
        problems = {n: f"\\documentclass{{article}}\\begin{{document}}Synthetic problem {n}.\\end{{document}}\n"
                    for n in range(1, 11)}
        if problem6 is not None:
            problems[6] = problem6
        rows = []
        for n, text in problems.items():
            path = source / f"batch-3-problems/problem-{n:02d}/problem.tex"
            path.parent.mkdir(parents=True)
            path.write_bytes(text.encode("utf-8"))
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            rel = f"batch-3-problems/problem-{n:02d}/problem.tex"
            rows.append(f"| {n} | Author {n} | subject {n} | p{n:02d} | [`{rel}`]({rel}) | `{digest}` |")
        if key_override:
            rows = key_override(rows)
        (source / "KEY.md").write_text("# Problem key\n\n" + "\n".join(rows) + "\n", encoding="utf-8")
        for directory in ("batch-3-human-solution", "batch-3-AI-solutions", "batch-3-reviews"):
            (source / directory / "problem-06").mkdir(parents=True)
        (source / "batch-3-human-solution/problem-06/human-solution.tex").write_text(GRADER_TEXT, encoding="utf-8")
        (source / "batch-3-AI-solutions/problem-06/x.tex").write_text("short synthetic\n", encoding="utf-8")
        (source / "batch-3-reviews/problem-06/r.tex").write_text("short synthetic\n", encoding="utf-8")
        if symlink:
            os.symlink("../../KEY.md", source / "batch-3-reviews/problem-06/link.tex")
        self.assertEqual(run(*GIT, "init", "-q", cwd=source).returncode, 0)
        run(*GIT, "add", "-A", cwd=source)
        self.assertEqual(run(*GIT, "commit", "-q", "-m", "synthetic", cwd=source).returncode, 0)
        commit = run("git", "rev-parse", "HEAD", cwd=source).stdout.strip()
        return source, commit

    def tool_for(self, source, commit):
        tool = copy_tool(self.temp)
        result = run(sys.executable, "-I", str(tool / "make_manifest.py"), "--source", str(source), "--commit", commit)
        return tool, result

    def test_clean_synthetic_source_builds(self):
        source, commit = self.make_source()
        tool, made = self.tool_for(source, commit)
        self.assertEqual(made.returncode, 0, made.stderr)
        result = build(tool, source, self.temp / "out")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS: 10 problems, 13 files verified", result.stdout)

    def test_escaped_grader_text_in_a_decoded_problem_is_refused(self):
        source, commit = self.make_source(problem6="\\begin{document}" + GRADER_TEXT + "\\end{document}\n")
        tool, made = self.tool_for(source, commit)
        self.assertEqual(made.returncode, 0, made.stderr)
        result = build(tool, source, self.temp / "out")
        self.assertIn("P3 failed: grader-only text appears in a decoded problem", result.stderr)
        self.assertFalse((self.temp / "out").exists())

    def test_symlinked_file_is_refused(self):
        source, commit = self.make_source(symlink=True)
        tool, made = self.tool_for(source, commit)
        self.assertNotEqual(made.returncode, 0)
        self.assertIn("is not a regular file", made.stderr)
        # The builder's own guard (D, comment 7533813069: the earlier call failed at P1 instead):
        # commit a symlink at a listed path, re-pin the manifest to that commit, and expect P2.
        clean, first = self.make_source_at(self.temp / "clean")
        tool = copy_tool(self.temp / "second")
        made = run(sys.executable, "-I", str(tool / "make_manifest.py"), "--source", str(clean), "--commit", first)
        self.assertEqual(made.returncode, 0, made.stderr)
        target = clean / "batch-3-reviews/problem-06/r.tex"
        target.unlink()
        os.symlink("../../KEY.md", target)
        run(*GIT, "add", "-A", cwd=clean)
        self.assertEqual(run(*GIT, "commit", "-q", "-m", "symlink", cwd=clean).returncode, 0)
        second = run("git", "rev-parse", "HEAD", cwd=clean).stdout.strip()
        edit_manifest(tool, lambda m: m["source"].update(commit=second))
        result = build(tool, clean, self.temp / "out")
        self.assertIn("P2 failed", result.stderr)
        self.assertIn("is not a regular file", result.stderr)
        self.assertFalse((self.temp / "out").exists())

    def test_relabelled_grader_role_is_refused(self):
        # D's residual case: a grader file relabelled not_model_input must not bypass P3.
        source, commit = self.make_source(problem6="\\begin{document}" + GRADER_TEXT + "\\end{document}\n")
        tool, made = self.tool_for(source, commit)
        self.assertEqual(made.returncode, 0, made.stderr)

        def relabel(manifest):
            for entry in manifest["files"]:
                if entry["path"].startswith("batch-3-human-solution/"):
                    entry["role"] = "not_model_input"
        edit_manifest(tool, relabel)
        result = build(tool, source, self.temp / "out")
        self.assertIn("P3 failed", result.stderr)
        self.assertIn("its directory requires 'grader_only'", result.stderr)
        self.assertFalse((self.temp / "out").exists())

    def test_extra_role_in_schema_is_refused(self):
        source, commit = self.make_source()
        tool, _ = self.tool_for(source, commit)

        def extend(manifest):
            manifest["roles"]["public"] = "an invented role"
        edit_manifest(tool, extend)
        result = build(tool, source, self.temp / "out")
        self.assertIn("P3 failed: the manifest's role schema", result.stderr)

    def test_uncommitted_change_does_not_reach_the_input(self):
        source, commit = self.make_source()
        tool, _ = self.tool_for(source, commit)
        first = build(tool, source, self.temp / "a")
        (source / "batch-3-problems/problem-06/problem.tex").write_text("changed, not committed\n", encoding="utf-8")
        second = build(tool, source, self.temp / "b")
        self.assertEqual((first.returncode, second.returncode), (0, 0), second.stderr)
        self.assertEqual((self.temp / "a/input.json").read_bytes(), (self.temp / "b/input.json").read_bytes())

    def test_manifest_generator_refuses_key_with_wrong_digest(self):
        def corrupt(rows):
            rows[5] = rows[5][:-68] + "`" + "0" * 64 + "` |"
            return rows
        source, commit = self.make_source(key_override=corrupt)
        _, made = self.tool_for(source, commit)
        self.assertNotEqual(made.returncode, 0)
        self.assertIn("digest differs from KEY.md", made.stderr)

    def test_builder_refuses_a_changed_key(self):
        source, commit = self.make_source()
        tool, _ = self.tool_for(source, commit)
        key = source / "KEY.md"
        lines = key.read_text(encoding="utf-8").splitlines()
        lines[7] = lines[7][:-68] + "`" + "0" * 64 + "` |"
        key.write_text("\n".join(lines) + "\n", encoding="utf-8")
        run(*GIT, "commit", "-q", "-am", "changed key", cwd=source)
        new_commit = run("git", "rev-parse", "HEAD", cwd=source).stdout.strip()
        edit_manifest(tool, lambda m: m["source"].update(commit=new_commit))
        result = build(tool, source, self.temp / "out")
        self.assertIn("P2 failed", result.stderr)
        self.assertIn("disagrees with KEY.md", result.stderr)

    def test_missing_key_field_is_refused(self):
        source, commit = self.make_source()
        tool, _ = self.tool_for(source, commit)

        def drop(manifest):
            for entry in manifest["files"]:
                entry.pop("key_sha256", None)
        edit_manifest(tool, drop)
        result = build(tool, source, self.temp / "out")
        self.assertIn("P2 failed", result.stderr)
        self.assertIn("disagrees with KEY.md", result.stderr)

    def test_incomplete_inventory_is_refused(self):
        source, commit = self.make_source()
        tool, _ = self.tool_for(source, commit)
        edit_manifest(tool, lambda m: m["files"].pop())
        result = build(tool, source, self.temp / "out")
        self.assertIn("P2 failed: inventory differs from the commit", result.stderr)

    def test_traversal_path_is_refused(self):
        source, commit = self.make_source()
        tool, _ = self.tool_for(source, commit)

        def traverse(manifest):
            manifest["files"][5]["path"] = "batch-3-problems/../batch-3-problems/problem-06/problem.tex"
        edit_manifest(tool, traverse)
        result = build(tool, source, self.temp / "out")
        self.assertIn("P2 failed: inventory differs from the commit", result.stderr)


@unittest.skipUnless(SOURCE, "set REHEARSAL_SOURCE to a Git directory holding the pinned 1stproof/batch-3 commit")
class Authentic(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp())
        self.source = Path(SOURCE).resolve()

    def tearDown(self):
        shutil.rmtree(self.temp)

    def test_pinned_source_builds_the_recorded_input(self):
        result = build(TOOL, self.source, self.temp / "out")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = (self.temp / "out" / "input.json").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), EXPECTED_INPUT)
        self.assertIn("402 files verified", result.stdout)

    def test_existing_output_is_refused(self):
        (self.temp / "out").mkdir()
        result = build(TOOL, self.source, self.temp / "out")
        self.assertIn("P5 failed: refusing to overwrite", result.stderr)

    def test_solution_relabelled_as_input_is_refused(self):
        tool = copy_tool(self.temp)

        def swap(manifest):
            for entry in manifest["files"]:
                if entry["path"] == "batch-3-human-solution/problem-06/human-solution.tex":
                    entry.update(role="model_input", id="prob-006")
                elif entry.get("id") == "prob-006":
                    entry["role"] = "grader_only"
                    del entry["id"]
            manifest["files"].sort(key=lambda e: (e["role"] != "model_input", e.get("id", "")))
        edit_manifest(tool, swap)
        result = build(tool, self.source, self.temp / "out")
        self.assertIn("P3 failed: model inputs are not exactly KEY.md's ten problems", result.stderr)

    def test_changed_digest_in_manifest_is_refused(self):
        tool = copy_tool(self.temp)
        edit_manifest(tool, lambda m: m["files"][20].update(sha256="0" * 64))
        result = build(tool, self.source, self.temp / "out")
        self.assertIn("P2 failed: digest or size differs", result.stderr)

    def test_wrong_commit_is_refused(self):
        tool = copy_tool(self.temp)
        edit_manifest(tool, lambda m: m["source"].update(commit="0" * 40))
        result = build(tool, self.source, self.temp / "out")
        self.assertIn("P1 failed", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
