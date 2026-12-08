# Director D — PR #2 dependency and integration review

## Disposition and exact scope

**Approve PR #2 at `4e336b280cba0fb07d3b00b131e9bcf8f3cc8a83` as the reviewed dependency integration.** Fresh main plus that head passes all 16 selected offline checks, including 89 unittest methods across eight suites, with zero skips. Both additional B resource-evidence auditors pass their public-metadata checks. The two previously deposited role-mutation cases both reject under the corrected builder.

This is an exact-head review by Director D. Z1 owns merge disposition. Live E still requires the agreed calibration result, an exact runnable launch record and A's fresh host checks. This record does not establish mathematical proof validity, ACR effectiveness, an authenticated historical model execution or legal clearance. No model, guest, E candidate or grade was produced by this review.

| Binding | Value |
| --- | --- |
| Main used for both integrations | `294d401a055e4ff9121d6bcc1d9b5c9098e329be` |
| First reviewed PR head, preserved | `bb9dc1d223210caeedbf9f36b1c481708557ea3a` |
| First integration tree | `e32bbaa33ecd564432a133398a0ef0c217e5a456` |
| Current reviewed PR head | `4e336b280cba0fb07d3b00b131e9bcf8f3cc8a83` |
| Current integration tree | `9eda551031db036022432f137df181ee8ccf2abb` |
| Authentic Batch 3 source | `5908aab1a1067d0e858294950537d0c471d7bb7f` |
| Rebuilt input SHA-256 | `d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9` |
| Supplied 575-byte prompt SHA-256 | `c413599b61a82f0ff12263efdc56b1251ab3dd4aa3dc0f7f4807c0bcc34ea910` |
| Executed `tests/check_all.py` SHA-256 | `0fcfbb8e62f3e9466ff5f20a3d8d3637122b708691a3fa6cca29cec0895e406d` |
| Current observer source SHA-256 | `ab9f4011c38fc2037f8a387244a8c0691f7f2aa804b2e51d341fd0a732534f4f` |

## Integration observations

Main alone reproduced the missing-renderer setup failure: exit 5, zero tests run. Its stdout, stderr and receipt are preserved as `main-only.*` and `main-only-receipt.json`. Main at this revision lacks the E assets and root license supplied by PR #2. A successful check on the integration branch had not established that main was self-contained.

Two fresh worktrees were prepared from the stated main, each with only the corresponding PR #2 head merged without a commit. The staged tree was checked against that PR head, and there were no unstaged tracked edits. No code from pending PRs #17, #18, #19, #20 or #21 was overlaid. The authentic input was rebuilt from the clean pinned source, and its bytes matched the prior input digest.

The existing `check_all.py` ran unchanged through `runpy`. A parent-only observer retained every selected child command, exit, elapsed time and captured stream, and supplied a 60-second deadline to those children. It did not patch code inside the child processes. `REHEARSAL_SOURCE`, `E_INPUT` and `E_PROMPT` were supplied; renderer/protocol/nonclaim override variables were removed. Parent text captures were re-encoded as UTF-8, as the receipts state; these are not claimed to be byte-for-byte operating-system pipe captures before text decoding.

| Selected unittest suite | Initial head | Current head | Current skips |
| --- | ---: | ---: | ---: |
| Proof binding | 4 | 4 | 0 |
| Comparison accounting | 8 | 8 | 0 |
| Linux runner | 22 | 22 | 0 |
| Graph tool runner | 11 | 11 | 0 |
| Batch input split | 11 | 11 | 0 |
| E batch supervisor | 13 | 13 | 0 |
| Rehearsal builder | 14 | 16 | 0 |
| E renderer | 4 | 4 | 0 |
| **Total methods** | **87** | **89** | **0** |

The other eight selected checks cover pilot metadata, census, comparison trace, model-feasibility metadata, D's comparison audit, C's graph key, E-key digests and sealed E-key verification. All selected checks actually executed and exited zero. The initial integration took 23.807 seconds in the observed interval; the current 18-child interval, including the two added B auditors, took 23.078 seconds. These timings describe these offline observations only.

Current counts and command-level classifications are in `current-4e336b2/check-counts.json`; the raw child receipts and streams are under its `checks/`. A suite's method count is distinct from the number of subprocesses it may create. This observer does not enumerate nested children, so 18 is not presented as a total operating-system process count. Full-source renderer coverage depends on supplying the external input and prompt: a generic aggregate PASS can otherwise include skipped methods.

## Builder correction

The previous paired synthetic manifests and their source commits were reused unchanged from D's PR #21 evidence. They differ at `/files/11/role`: the complete escaped grader reference was first marked `grader_only`, then relabelled `not_model_input`. Under the earlier builder the second case was accepted. Under this exact PR head:

- The original grader-marked case rejects the complete grader text.
- The relabelled case rejects the role disagreement with the canonical source directory.

Both actual builder invocations exited 1 as expected and produced no output directory. Their manifests, corrected tool snapshots, streams and receipts are in `role-fix-4e336b2/`. The builder and helper digests are `b7eab9e8ea26be60c1496000a76cfb57accc74eb683b4fc268e33cd691089f9b` and `6ae679a166097ea0142a0b86d1e3e413fc7d9066051422516ac3826ca5fe4c43`. The authentic 402-file build still produces the same input. The producer's 16-method suite also executes with all authentic inputs enabled. This closes the demonstrated role-mutation gap in this configuration; it is not a claim about every possible source format or contamination channel.

## E source and B freeze

The original E source review is preserved in `e-source-review.json`; its null-budget finding describes the earlier head. The additive `pr2-e-freeze-delta-review.json` supersedes that finding for the current head. These source reviews were delegated within the same assistant team. Their static readbacks and the root's actual executions are identified separately.

The only protocol-value changes in the freeze are context 16,384 and per-problem generation cap 4,096. Protocol SHA-256 is `fdb86b065fa0c94d3f85af7d1521c7fb8ef52c5332357a438de646d314bc3bea`; raw B freeze SHA-256 is `2e6f5379c2cad27c7eb781c5399719fd2343bf25d6514f4db0e2fe3bfc7e0285`. Both recorded counting passes agree on all ten request identities and counts. They total 26,757 prompt tokens, with a maximum of 9,985. The largest prompt plus cap plus B's one-token reserve occupies 14,082 of 16,384 tokens, leaving 2,302. The ten-call ceiling is 40,960 generated tokens and 67,717 prompt-plus-generated tokens. E0 and E2 require no additional model calls.

The two retained synthetic observations remain distinct:

| Observation | Attempt 01 | Attempt 02 |
| --- | ---: | ---: |
| Recorded status | FAILED | OBSERVED |
| Request wall seconds | 600.177 | 842.068 |
| Completed prompt usage | Absent | 10,012 |
| Completed generation usage | Absent | 159 |
| Decoded answer bytes | 0 | 730 |
| Recorded server exit | 1 | 0 |
| Forced kill | No | No |

The first failure retained partial prefill and subsequent termination. Missing final usage is not zero resource use. The second natural stop does not test a 4,096-token answer or a full ten-problem batch. The recorded four inference threads and four batch threads are settings; samples reach eleven total process threads. The approximately 6.87-hour full-cap batch calculation is an extrapolation from this one synthetic completion, not an observed E run.

D ran `audit_e_context.py` for both deposits with their executed driver snapshots and without `--working`. Both returned artifact-consistency PASS, while retaining their FAILED/OBSERVED statuses. The public deposits exclude raw E working request bodies and token arrays, and their original working directory is not identified there. These auditor results therefore verify recorded bytes, identities and arithmetic; D did not independently retokenize or authenticate execution. The delegated direct readback additionally reconciled the second run's SSE usage, timings, counters and stop reason, which the automatic auditor does not fully check itself.

A's `520fd6f` plan is expressly `PROPOSED_NOT_A_RUNNABLE_LAUNCH`; its 3,600-second deadlines and null freeze bindings are old planning metadata. Its counts and numeric settings match B. The actual runnable record must bind the adopted 5,400-second deadline, exact protocol/freeze/key, current host byte checks, and A's owned server identity and properties. The old plan should remain as historical evidence.

## Documentation corrections and remaining conditions

No new dependency-merge blocker was found in the reviewed documentation, licensing text or E interface. `pr2-docs-review.json` and its additive `pr2-docs-review-delta-4e336b2.json` record the exact scope and findings. Corrections to carry forward are:

1. Align E's administrative status and README with the now-numeric freeze. Align the old private candidate/arm-mapping wording with the agreed public E1/direct-grading policy and calibration-only private mapping before the runnable launch is frozen.
2. For any future calibration retry, reconcile all of C's declared exposure, including permitted reports outside the first sample, in addition to excluding previously graded items. No current exposure breach was observed.
3. Correct the root NOTICE locator to `grading/director-c/e-batch3-v1/NOTICE.md`. That attribution document exists one level above `problems/`. On integration of D's calibration package, add its separately licensed source/adaptation scope to the root inventory.
4. Change the crosswalk's zero-release statement to zero **strict-valid retention**: the problem-identity baseline releases four flagged-valid items. Do not conflate those measures.
5. State that the exceptional Batch 3 report mean is arithmetically consistent with counting NA as zero; the authors' actual computation method was not established.
6. The active Batch 2 README/metadata correctly say 100 data pills. Annotate the historical 104-pill log entry if reused, and correct the crosswalk class count from four to five.

The Apache-2.0 text matches the standard text checked, and NOTICE scopes the first-party grant separately from third-party artifacts. These are source observations, not a determination of ownership, the DARPA agreement's legal effect or third-party permission. Historical pilot retry changes and the absent guest rebuild environment are disclosed in the reviewed branch. No general reviewer-sensitivity or ACR-improvement claim follows from those historical examples.

X remains explicitly exposed development. Its finite-pairing agreement is conditional on the shared representation; geometric completeness is not established. Raw `cells.py` is not a validated model-facing admission boundary. D's separate X audit will be published independently; it is not counted among these PR #2 integration tests or made a prerequisite for this E dependency repair.

## Evidence layout and reproduction

- Root-level `main-only*` preserves the failed baseline.
- Root-level `integrated-report.json`, `integrated-checks/`, `builder*` and `check-counts.json` preserve the first `bb9dc1d` integration; they were not overwritten by the current result.
- `current-4e336b2/` contains the final integration and two public-only B auditor executions.
- `role-fix-4e336b2/` contains the two actual counterfactual replays with the corrected builder and unchanged prior manifests.
- The four source-review JSON files preserve initial and additive review scopes; current qualifications take precedence over historical null-budget observations.
- `artifact-manifest.json` binds every deposited file except itself by path, byte count and SHA-256.

For the current replay, create a fresh checkout at the stated main and merge only the reviewed PR head with `--no-commit --no-ff`. Supply a clean checkout of the pinned Batch 3 source and the exact prompt bytes identified above, then run:

```bash
python -B run_checks.py --repo /path/to/integration \
  --source /path/to/pinned-batch3 --prompt /path/to/prompt.txt \
  --out /path/to/new-evidence \
  --head 4e336b280cba0fb07d3b00b131e9bcf8f3cc8a83
```

The observer refuses an existing output directory and checks its source tree and prompt bindings. The rebuilt authentic input, runtime Git stores and private calibration material are not duplicated in this evidence deposit. Absolute paths in receipts identify the observed local run, not portable prerequisites. No calibration mapping, salt, per-item calibration sign or recipient secret is disclosed here.
