# Director A: PR #2 builder delta review

## Exact scope and disposition

Read-only source review of `bb9dc1d223210caeedbf9f36b1c481708557ea3a..4e336b280cba0fb07d3b00b131e9bcf8f3cc8a83`, restricted to the rehearsal builder, its README and test-source changes, plus the small X/R README deltas.

Checkout: `/workspace/scratch/3cf51ba7c65b/director-a-pr2-integration-4e336b`.

- Base main: `294d401a055e4ff9121d6bcc1d9b5c9098e329be`.
- Reviewed PR head: `4e336b280cba0fb07d3b00b131e9bcf8f3cc8a83`.
- Prepared integration tree supplied by parent: `9eda551031db036022432f137df181ee8ccf2abb`.
- Every reviewed worktree file was compared with the exact PR head using `git diff --exit-code`; the comparison passed.

**The source delta closes the stated grader-role relabelling gap and repairs the symlink control's predicate targeting. No new merge-blocking defect was identified in this delta.** Execution belongs to the independent tests agent; this report does not claim that the 16 controls were rerun by this reviewer.

The original report `/tmp/director-a-pr2-research-review.md` is retained unchanged, SHA-256 `49247b0e379d55ab9a4fa52da7b542eafa8d5b841f716ca0e70b9ce37217619a`.

## Builder boundary review

The existing P2 boundary requires the manifest's unique path set to equal the Git tree inventory under the four fixed directories, checks each entry is a regular blob, and verifies its length and SHA-256 (`build_input.py` lines 76–96). The supporting, unchanged `gitsource.key_rows` checks ten ordered canonical problem paths (`gitsource.py` lines 67–80).

The new code then:

1. Requires the role-name set to equal exactly `model_input`, `not_model_input`, and `grader_only` (`build_input.py` lines 104–107).
2. Derives the expected role from the canonical key paths and the fixed directory prefixes, including the trailing slash (`build_input.py` lines 111–123; directory constants are in `gitsource.py` lines 14–15).
3. Rejects any declared role that disagrees before constructing problem strings or running the exact-substring leak search.

Thus a listed human-solution, AI-solution or review file cannot be changed to `not_model_input` merely by editing its manifest role. That is the concrete former bypass: the leak search skips entries not labelled `grader_only`. With this delta the relabelled entry is rejected before the search. Relabelling a grader file as a model input also remains rejected by the earlier exact ordered input-path check.

“Closed role schema” here means a closed vocabulary of role names plus canonical per-path role assignment. This is not a general JSON-schema validator: the set check does not validate role-description values or require the roles container to be an object. That distinction does not provide a residual grader-role bypass in the reviewed flow.

## Controls reviewed in source

### Repaired symlink test

`tests/test_rehearsal_input.py` lines 120–141 now separates two cases:

- The manifest generator rejects a committed symlink.
- For the builder, a clean synthetic source first produces a valid manifest. A regular file at an existing listed path is then replaced by a committed symlink, and the manifest's source pin is updated to that new commit. The builder call asserts both `P2 failed` and the specific `is not a regular file` message, plus absence of the output directory.

The new commit exists, the synthetic canonical problem key is unchanged, and the listed path set is unchanged. Source inspection therefore supports that this control reaches the intended P2 file-mode guard instead of stopping at P1. It also distinguishes that guard from a later size/digest mismatch.

### New role controls

- `test_relabelled_grader_role_is_refused` embeds the synthetic grader text in a decoded problem, generates a matching fixture manifest, relabels the human-solution entry as `not_model_input`, and requires the new P3 canonical-role rejection and no output (lines 143–157).
- `test_extra_role_in_schema_is_refused` adds an otherwise-unused `public` role and requires the new exact-role-vocabulary rejection (lines 159–167). The old per-entry membership check alone would not reject that unused role.

The source now contains eleven synthetic test methods and five authentic test methods. The two new tests target the changed predicates, and the symlink test targets the previously missed predicate. Whether all 16 pass, whether these controls fail on the old source, and whether the authentic input digest is unchanged are execution claims to bind to the tests agent's results.

## Claim boundaries and remaining research follow-ups

- The builder README describes the canonical role fix and revised controls consistently with the new source. Its existing qualification remains important: the substring check does not exclude paraphrase or partial overlap; the pinned allowlist and digests are the primary boundary.
- The new sentence “The shipped manifest was correct, so no contamination occurred” should be read narrowly as saying this relabelling defect was not exercised in the shipped build. A correct role inventory alone is not a general proof that source content, training data or all later model inputs are uncontaminated. Prefer that narrower wording in a follow-up.
- X's README now attributes agreement on the rank-one example and normalized finite words to PR20 at `b1d67ec`, while explicitly saying that shared finite-pairing representations do not prove geometric completeness. That qualification is appropriate. This review did not inspect PR20 or reproduce its claimed coverage.
- X still calls the Betti-number comparison “Published homotopy type” (line 26) and says “Plain search solves this case” (line 34). The prior wording follow-ups remain. The cells.py docstring was outside this delta and was not changed by it.
- R changes the reported pill count from 104 to 100 and attributes the correction to D's audit. This review confirms the textual correction, not the underlying label audit; no label JSON was opened.
- R's decision-rule ambiguity remains unchanged: flagged releases count toward neither side (line 116), yet the reviewer must release more items than the best baseline (line 117), while a baseline releases four flagged items and no strict-valid ones (line 136). Specify strict-valid retention versus total releases before freezing R. This remains a research-freeze blocker, not a blocker to merging an explicitly unfrozen proposal.

## Reviewed file SHA-256

| Path | SHA-256 |
| --- | --- |
| rehearsal/batch3/build_input.py | b7eab9e8ea26be60c1496000a76cfb57accc74eb683b4fc268e33cd691089f9b |
| rehearsal/batch3/README.md | 76970d9a7fd96c2ab5d53a65848fea9cab12e87fa9f001d41da81494ea669fbe |
| tests/test_rehearsal_input.py | 7bdb456f0c54bc6b5ff27c9af9af9a7eb34542974e2faef289009c2073e88797 |
| experiments/x-b2p7/README.md | 64dbf87e9b663ba0137830afaee88a959c4071524c8f4d9765d69b48a347062e |
| research/reviewer-discrimination/README.md | 0ddab21575f97c15423397881ecdddafeb09ee9af92577a0df52ab79feee9cc9 |
| rehearsal/batch3/gitsource.py (supporting source) | 6ae679a166097ea0142a0b86d1e3e413fc7d9066051422516ac3826ca5fe4c43 |
| rehearsal/batch3/make_manifest.py (supporting source) | 48cc8cbd18b7a2a94092b419127eb95148e8f43ff575f35aeda620f6b78a5429 |

No builder, test module or model was executed by this review agent. No label JSON, calibration file, actual key content, grading payload or B-freeze metadata was opened. Only source code, READMEs, Git identity comparisons and file hashes were read. No repository file or index entry was edited, and no commit or external comment was made.
