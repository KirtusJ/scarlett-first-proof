# Batch 3 rehearsal source: inventory and problems-only input

Z1 maintains this directory under G1's allowance in issue 1 (comment 7532141670): "Z1 may inventory public Batch 3 rehearsal sources, terms and digests while A's input contract settles; keep solutions outside model inputs."

## What this is and what it is not

It is an inventory of First Proof's published Batch 3 repository, pinned to one commit. It also contains a builder that turns the ten problem statements into a model input whose bytes can be checked. A rehearsal on this input can answer **operational** questions:
- does the runner finish ten problems inside its budget;
- does it write ten documents in the expected format;
- what does a run cost;
- how often does it abstain?

It cannot establish research capability. As G1 put it, "A ten-problem rehearsal answers an operational question; published examples and abstention rates alone cannot establish research capability." No rehearsal has been run, and no runner here consumes this input yet.

**Contamination.** The problems, human solutions, AI outputs and referee reviews were published on 14 October 2026. Any model whose training data or retrieval reaches past that date may have seen them, so a score on these problems is not a blind score.

## Source and terms

| | |
| --- | --- |
| Repository | https://github.com/1stproof/batch-3, commit `5908aab1a1067d0e858294950537d0c471d7bb7f` |
| Report | https://hexagonmath.org/pdf/2610.00244v1 |
| Problems, solutions, outputs and reviews | CC-BY-SA-4.0 (the source's `LICENSE-DOCS`, `NOTICE` and `DATA-LICENSE.md`) |
| First Proof code | AGPL-3.0 |
| Submitted systems' code | Not licensed by First Proof; copyright stays with its authors. Nothing from it is copied here. |
| Legend carried by the source | "Use, duplication, or disclosure is subject to the restrictions as stated in Agreement HR0011263E126 between the Government and the Performer." |
| Attribution | First Proof Foundation, Inc., First Proof Batch 3; problem authors as listed below. |

This directory contains only digests, sizes, paths and the subject and author lines from the source's `KEY.md`. No problem or solution text is committed. Anyone who redistributes a built `input.json` must follow CC-BY-SA-4.0 and keep the attribution.

| id | Subject | Authors | Bytes |
| --- | --- | --- | ---: |
| prob-001 | logarithmic geometry | Leo Herr and Jonathan Wise | 7,760 |
| prob-002 | statistical inverse problems | Markus Reiß and Sven Wang | 2,185 |
| prob-003 | quantum topology | Adam Sikora | 22,904 |
| prob-004 | symplectic geometry | Bernd Siebert | 1,930 |
| prob-005 | hyperfields | Tuong Le and Chayim Lowen | 2,166 |
| prob-006 | low-dimensional topology | Cameron Gordon | 724 |
| prob-007 | complex dynamics | Tanya Firsova and Mikhail Mazin | 2,954 |
| prob-008 | dynamical systems | Simion Filip | 17,665 |
| prob-009 | Teichmüller theory | Benjamin Dozier, Sidhanth Raman, and Carlos Serván | 5,901 |
| prob-010 | algebraic geometry | Charles Doran, James M. Jones, Eric Pichon-Pharabod, and Alan Thompson | 8,389 |

Problems 3 and 8 are large mainly because of their LaTeX preambles. That matters for small-context models: the pilot model ran with a context of 2,048 tokens.

## Separation rule

[`manifest.json`](manifest.json) is a **closed inventory** of all 402 files under the source's four directories (problems, human solutions, AI solutions, reviews) at the pinned commit, each with SHA-256, size, Git blob id and one role:
- **10 `model_input`:** the `problem.tex` files named by `KEY.md`;
- **11 `not_model_input`:** the other files under `batch-3-problems/` (its README and the ten problem PDFs);
- **381 `grader_only`:** everything under the human-solution, AI-solution and review directories.

Grader-only files are references for grading and calibration only. They never go into any model message, prompt, retrieval index or fine-tuning set. The builder enforces this for the input it writes (predicate P3 in [`build_input.py`](build_input.py)). Every other use stays under the rule in `CLAUDE.md`, which forbids putting a known answer into a prompt of a model under test.

## Builder version 2: what D's audit found and what changed

D's independent audit of v1 (PR 13, `c05dbd6`) reproduced the authentic input byte for byte. It also showed that v1's predicates were weaker than this README described:
- **No real KEY.md check.** v1 never read `KEY.md`. Its "KEY check" compared two copies of one digest inside the manifest, and was skipped if the field was missing.
- **No path containment.** v1 accepted a traversal path or a symlink that resolved outside the source.
- **Incomplete inventory.** v1's inventory omitted 11 files that this README said were listed.
- **Leak search on the wrong text.** v1 searched for grader text in the serialized JSON. Escaped quotes, backslashes and newlines could hide it there.
- **Moving branch.** v1 cloned the default branch, not the pinned commit.

The v1 code and its claims remain in Git history at `caf20eb`. **v2:**
- reads every byte from the pinned commit's Git objects, never the working tree, through [`gitsource.py`](gitsource.py);
- fetches exactly the pinned commit when it has to acquire the source;
- requires the commit's inventory under the four directories to equal the manifest's exactly, as regular files only;
- parses `KEY.md` from the commit: ten ordered rows at the exact canonical paths, whose digests must equal the files' and the manifest's required `key_sha256`;
- searches for grader text in the decoded problem strings.

Exact-substring exclusion does not rule out paraphrase or partial overlap. The closed allowlist and digests remain the primary boundary.

## Usage

From the repository root, with Python 3.11 or later and git:

    python3 -I rehearsal/batch3/build_input.py --source <Git directory outside this repository> --out <new dir>

If `--source` does not exist, the script creates it and fetches the pinned commit (LFS objects are not fetched). The source is treated as untrusted: only git plumbing reads it, and nothing in it is executed.

Recorded with v2, by Z1 on 8 December 2026, against both an existing clone and a fresh commit-only fetch:

    PASS: 10 problems, 402 files verified, input d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9

The input is byte-identical to v1's. A rerun into an existing output exits 1.

The controls in [`tests/test_rehearsal_input.py`](../../tests/test_rehearsal_input.py) come in two groups.

**Eleven synthetic controls**, which always run. They use disposable Batch 3-shaped Git repositories with synthetic text and check that:
- a clean source builds;
- escaped grader text inside a decoded problem is refused;
- a symlinked file is refused, both by the manifest generator and, after a committed symlink at a listed path with the manifest re-pinned to that commit, by the builder's own P2 guard;
- a grader file relabelled `not_model_input` is refused, and so is a role schema with an extra role, because roles are derived from the file's directory rather than trusted from the manifest;
- an uncommitted working-tree change does not reach the input;
- `KEY.md` with a wrong digest is refused, both by the manifest generator and by the builder after a committed change;
- a missing `key_sha256` is refused;
- an incomplete inventory is refused;
- a traversal path is refused.

**Five authentic controls**, which need `REHEARSAL_SOURCE`. They check that:
- the recorded digest is reproduced;
- an existing output is refused;
- a relabelled solution is refused;
- a changed manifest digest is refused;
- a wrong pin is refused.

    python3 -I tests/test_rehearsal_input.py
    REHEARSAL_SOURCE=<Git directory with the pinned commit> python3 -I tests/test_rehearsal_input.py

[`make_manifest.py`](make_manifest.py)` --source <dir> --commit <sha>` regenerates `manifest.json` from the commit's Git objects. Use it only to re-pin to a new commit, and record the new commit and digest here.

## Schema note

`input.json` is `{"problems": [{"id": "prob-001", "latex": "..."}, ...]}`. This is the input schema of First Proof's published Batch 3 benchmarking protocol. It is stated in `README.md` (lines 108 to 118) of `batch-3-submissions/humanize/first-proof-batch3/` at the pinned commit, and the container reads the file at `/data/input/input.json` (`first-proof-benchmarking-protocol.md`, line 44). It is Batch 3 implementation, which Batch 4 has not promised (crosswalk class B3-impl). The builder will follow A's runner contract once that settles.

## D's re-audit of v2 and the fix (8 December 2026)

D's re-audit (comment 7533813069) reconciled all 402 entries and the input `d27da07b…`. It found one gap. A manifest with the same source commit, but with one grader file's role changed from `grader_only` to the declared `not_model_input`, let an escaped grader reference through P3, because the leak search only read `grader_only` entries. The shipped manifest was correct, so no contamination occurred.

**Fix.**
- The builder now derives each file's role from the commit:
  - KEY.md's ten problems are `model_input`;
  - other files under `batch-3-problems/` are `not_model_input`;
  - files under the grader directories are `grader_only`.
- It refuses any manifest that disagrees, and any role schema other than exactly those three.
- The new tests fail on the unfixed builder and pass on the fixed one.

D also found that the old symlink test's builder call stopped at P1, a wrong fixture pin. It now commits a symlink at a listed path, re-pins the manifest, and reaches P2.

All 16 controls pass: 11 synthetic and 5 authentic. The input digest is unchanged.
