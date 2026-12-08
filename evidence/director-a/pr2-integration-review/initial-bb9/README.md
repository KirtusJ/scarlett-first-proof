# Director A: PR #2 dependency and integration review

**Disposition: approve the dependency integration at exact PR #2 head `bb9dc1d223210caeedbf9f36b1c481708557ea3a`, with the draft follow-ups below tracked separately.** This approval repairs the self-contained repository check path. It does not approve a live E launch, freeze R/X, certify a proof or settle third-party reuse terms.

## Isolation and executed results

The parent made a new Git clone, checked out main `294d401a055e4ff9121d6bcc1d9b5c9098e329be`, and created a separate checkout merging only PR #2 with `--no-commit --no-ff`. The integrated index tree is `e32bbaa33ecd564432a133398a0ef0c217e5a456`. PRs #17, #18, #19, #20 and #21 were not added. No source edits were made in the reviewed checkouts.

| Actual check | Result | Evidence |
| --- | --- | --- |
| Parent: main-only E supervisor tests with default script paths | Exit 5; `setUpClass` reports the absent repository renderer; 0 tests run | `parent-main-baseline/` |
| Independent component runner: same isolated negative baseline | Same actual exit 5 and absent-renderer failure, retained separately | `independent-components/` |
| Independent component runner: main + PR #2 supervisor | 13 tests pass, no skips | `independent-components/` |
| Independent component runner: main + PR #2 renderer with pinned input/prompt | 4 tests pass, no skips | `independent-components/` |
| Parent: `python3 -B tests/check_all.py` on main + PR #2 | 16 PASS, 0 failed; no skipped-test messages; exit 0 | `parent-global/` |

The main-only failure is the observed defect, not a passing check. Its actual exit is 5. The independent driver's initial assumption that it would be 1 is disclosed in its retained classification record; the failed observation was not replaced or relabelled.

The parent global execution is an independent rerun covering the delegated components, as the repository's working rule requires. It used the approved authentic input and prompt and the pinned external Batch 3 Git source. `E_RENDERER`, `E_SPLITTER` and `E_TRANSPORT` were absent: executed dependency scripts came from the merged tree. Explicit external **data** inputs are recorded in the execution receipt. Recorded source identities stayed unchanged. The component receipts also retain before/after index and worktree identities.

The global command runs C's existing checksum/schema/reference verifiers. Those programs machine-read sealed key/reference files; their reviewed output contains counts, hashes and status, not reference or grading text. The parent did not inspect calibration mapping/payload contents, label JSON, grading-key text or reference answers. This distinction avoids claiming that no program opened those files.

## Source and document review

The E source review confirms the unchanged renderer (`b6eacff2...`), nonclaim (`dd775567...`), v2 ten-E1-call contract and literal arms match the approved supervisor. Its source and the Linux transport/input splitter are unchanged from main. Both context and generation cap remain null, and the supervisor rejects that unfrozen state. `e-contract-source-review.md` gives the exact hashes and scope.

`LICENSE` is present with SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`; `NOTICE` is `6d2189b3000b9203de6c1505d7f4603474ca439bf38877a83828d98ea8062cfd`. The notice scopes the repository's licence to its own material, retains the source legend and explicitly leaves its unresolved republication question to the principal. This is a document-presence/scoping check, not a new grant of third-party rights.

The pilot README/replay changes disclose the changed retry cap/schema/instruction, preserve the truncated observation and separate offline consistency from historical provenance. The comparison command correctly omits `-I` for its sibling import. Existing historical crosswalk rows are labelled by their older base; their dated updates and the old PR body should not be treated as one current census.

`research-source-review.md` contains a read-only review of the five research Python sources and related READMEs. They parsed, but their research sweeps were not executed. No external literature or mathematical-model equivalence was independently validated in this review.

## Follow-ups retained without promoting draft research

1. **X wording and checker scope.** Mod-2 Betti agreement is not by itself a homotopy-type verification. The bounded chord-model search can recover a published witness, while equivalence with the original complex remains explicitly unproved. Reconcile the inverse-pairing docstring and validate domain/boundary-composition/model obligations before promoting this development code to a release checker.
2. **R decision rule.** Resolve strict-valid retention versus total-release superiority over the four-flagged-item proxy before freezing R. Its current two readings permit different decisions. No R run or freeze is approved here.
3. **Census history.** Mark the entire old 0/20 consequence block as superseded by the leading corrected 1/20 result.
4. **Builder role scope.** D's [retained modified-manifest finding](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7533813069) should lead to canonical directory/role enforcement or a guarantee explicitly restricted to the trusted pinned manifest. This review did not repeat D's adversarial case. The shipped authenticated input remains the pinned `d27da07b...`; passing its controls is not proof of the stronger general claim.
5. **Current summaries.** Refresh PR #2's older v1 counts and R's 104→100 data-pill provenance statement as D requested, keeping historical observations labelled.

None of these draft-research qualifications supplies a live runtime freeze, calibration pass or mathematical validation. The concrete dependency defect is repaired on the reviewed tree, and the next owner is Z1 for the requested integration/merge sequence and draft corrections. B's runtime freeze and C's calibration commitment remain separate launch dependencies.

## Reproduction

Use a fresh clone and exact commits. On main alone, run `python3 -B harness/e_batch_runner/test_run.py` without dependency-script environment overrides to observe the missing renderer. Merge only the pinned PR #2 head into a separate main checkout. Provide the explicit data inputs named in `parent-global/execution.json`, then run `python3 -B tests/check_all.py`. Read raw results and exit status; do not equate a zero-test failure or skipped renderer suite with successful integration.

`review.json` is the machine-readable disposition. `source-inventory.json` records exact changed-file identities; it is not a claim that every file's content was inspected. `artifacts.json` hashes this evidence package, excluding itself.
