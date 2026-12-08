"""Replay the deposited pilot and exercise the packet-to-LaTeX release boundary."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harness"))
from audit import audit, expected_proof
from run import polynomial, proof_tex

PILOT = ROOT / "evidence" / "pilot"


class ProofBinding(unittest.TestCase):
    def test_deposited_pilot(self):
        audit(PILOT)

    def test_false_theorem_with_consistent_candidate_digest(self):
        with tempfile.TemporaryDirectory() as temporary:
            case = Path(temporary) / "pilot"
            shutil.copytree(PILOT, case)
            candidate = case / "unattended-candidate.tex"
            original = candidate.read_bytes()
            theorem = br"\(2\mid P(n)\), where"
            self.assertEqual(original.count(theorem), 1)
            false_proof = original.replace(theorem, br"\(4\mid P(n)\), where")
            candidate.write_bytes(false_proof)
            (case / "unattended.tex").write_bytes(false_proof)
            result = json.loads((case / "result.json").read_text())
            result["findings"][0]["candidate_sha256"] = hashlib.sha256(false_proof).hexdigest()
            (case / "result.json").write_text(json.dumps(result))
            with self.assertRaisesRegex(ValueError, "unattended: frozen proof differs from checked packet"):
                audit(case)

    def test_changed_export_with_original_candidate(self):
        with tempfile.TemporaryDirectory() as temporary:
            case = Path(temporary) / "pilot"
            shutil.copytree(PILOT, case)
            shutil.copyfile(case / "false-lemma-candidate.tex", case / "unattended.tex")
            with self.assertRaisesRegex(ValueError, "unattended: accepted proof differs from checked packet"):
                audit(case)

    def test_rendering_compatibility(self):
        for coefficients in ([0], [1], [-1], [0,0,0], [0,-1,1], [-1,1,0,-1,1],
                             [1000,-1000,0,2,-3]):
            for divisor in range(2,10):
                for modulus in range(2,10):
                    with self.subTest(coefficients=coefficients, divisor=divisor, modulus=modulus):
                        self.assertEqual(expected_proof(coefficients, divisor, modulus),
                                         proof_tex(polynomial(coefficients), divisor, modulus).encode())


if __name__ == "__main__":
    unittest.main(verbosity=2)
