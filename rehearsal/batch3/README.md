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

[`manifest.json`](manifest.json) lists all 391 files under the source's problems, human-solution, AI-solution and review folders, with SHA-256 and size:
- **10 `model_input`:** the `problem.tex` files;
- **381 `grader_only`:** everything else.

Grader-only files are references for grading and calibration only. They never go into any model message, prompt, retrieval index or fine-tuning set. The builder enforces this for the input it writes; see predicate P3 in [`build_input.py`](build_input.py). Every other use stays under the rule in `CLAUDE.md`, which forbids putting a known answer into a prompt of a model under test.

## Usage

From the repository root, with Python 3.11 or later and git:

    python3 -I rehearsal/batch3/build_input.py --source <dir outside this repository> --out <new dir>

If `--source` does not exist, the script clones the pinned repository into it (LFS objects are not fetched). The source is treated as untrusted: the script only reads bytes from it. Predicates P1 to P5 are fixed in the script's docstring:
- P1: the source commit equals the pin;
- P2: every manifest file has its digest and size, and each problem digest matches First Proof's `KEY.md`;
- P3: the input is built only from model-input files, and no grader-only file of at least 2,000 bytes appears verbatim in it;
- P4: the input uses the Batch 3 schema;
- P5: an existing output directory is never overwritten.

Recorded result, from Z1 on 8 December 2026:

    PASS: 10 problems, 391 files verified, input d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9

A second build from a fresh clone produced the same bytes. A rerun into the existing output exited 1. The controls in [`tests/test_rehearsal_input.py`](../../tests/test_rehearsal_input.py) check that:
- the pinned source reproduces this digest;
- a changed problem or grader file is refused;
- a solution relabelled as an input is refused;
- a wrong commit is refused;
- an existing output directory is refused.

Run them with:

    REHEARSAL_SOURCE=<pinned checkout> python3 -I tests/test_rehearsal_input.py

Without `REHEARSAL_SOURCE`, they are skipped.

[`make_manifest.py`](make_manifest.py) regenerates `manifest.json` from a checkout. Use it only to re-pin to a new commit, and record the new commit and digest here.

## Schema note

`input.json` is `{"problems": [{"id": "prob-001", "latex": "..."}, ...]}`. This is the input schema of First Proof's published Batch 3 benchmarking protocol. It is stated in `README.md` (lines 108 to 118) of `batch-3-submissions/humanize/first-proof-batch3/` at the pinned commit, and the container reads the file at `/data/input/input.json` (`first-proof-benchmarking-protocol.md`, line 44). It is Batch 3 implementation, which Batch 4 has not promised (crosswalk class B3-impl). The builder will follow A's runner contract once that settles.
