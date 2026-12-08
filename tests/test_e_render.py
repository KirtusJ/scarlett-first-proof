"""Controls for experiment E's renderer (experiments/e-batch3/render.py).

Skipped unless E_INPUT names an input.json built by rehearsal/batch3/build_input.py and
E_PROMPT names First Proof's downloaded one-shot prompt file.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
RENDER = ROOT / "experiments" / "e-batch3" / "render.py"
RECEIPT_SHA256 = "6625e48e89260da8c11e498743a2d538c62d6f2b4505997f8f4b7bcf543ed885"
INPUT, PROMPT = os.environ.get("E_INPUT"), os.environ.get("E_PROMPT")


def render(input_path, prompt_path, out):
    return subprocess.run([sys.executable, "-I", str(RENDER), "--input", str(input_path),
                           "--prompt", str(prompt_path), "--out", str(out)],
                          capture_output=True, text=True)


@unittest.skipUnless(INPUT and PROMPT, "set E_INPUT and E_PROMPT")
class ERender(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def copy_with(self, name, source, change):
        path = self.dir / name
        path.write_bytes(change(Path(source).read_bytes()))
        return path

    def test_pinned_inputs_render_the_recorded_messages(self):
        result = render(INPUT, PROMPT, self.dir / "out")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = (self.dir / "out" / "renders.json").read_bytes()
        self.assertEqual(hashlib.sha256(receipt).hexdigest(), RECEIPT_SHA256)
        for problem in json.loads(Path(INPUT).read_bytes())["problems"]:
            body = json.loads((self.dir / "out" / f"{problem['id']}.json").read_bytes())
            content = body["messages"][0]["content"]
            self.assertEqual(len(body["messages"]), 1)
            self.assertIn(problem["latex"], content)
            self.assertNotIn("[Question]", content)
            self.assertNotIn("OpenAI prompt for System C", content)

    def test_changed_prompt_is_refused(self):
        prompt = self.copy_with("prompt.txt", PROMPT, lambda b: b.replace(b"Work very hard", b"Work hard"))
        result = render(INPUT, prompt, self.dir / "out")
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL R1: prompt", result.stdout + result.stderr)

    def test_changed_input_is_refused(self):
        source = self.copy_with("input.json", INPUT, lambda b: b.replace(b"prob-010", b"prob-011"))
        result = render(source, PROMPT, self.dir / "out")
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL R1: input", result.stdout + result.stderr)

    def test_existing_output_is_refused(self):
        (self.dir / "out").mkdir()
        result = render(INPUT, PROMPT, self.dir / "out")
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL R4", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
