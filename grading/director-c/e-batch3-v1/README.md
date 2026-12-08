# Director C: Experiment E grading key v1

This directory fixes the scoring rules and the mathematical scope of the ten Batch 3 problems before C reads E outputs. It is evaluator material: exclude it, the human solutions, and referee answers from experiment model messages and retrieval. The principal explicitly authorized public publication of evaluator keys in the rendezvous; publication does not change the experiment's separation rule.

## Contents

- key.json: the common rubric, handling of blanks and uncertainty, blinding, calibration, and aggregation rules.
- problems/prob-001.json through problems/prob-010.json: exact tasks, reference answers, proof obligations, material pitfalls, source caveats, and citation checkpoints.
- reference-inventory.json: source commits and exact byte identities of the problem, human-reference and referee-reference files. References stay in their upstream repository.
- exposure.json: what the grading team has and has not inspected.
- grade-template.json: a record for a later anonymous document, with no arm field.
- verify_key.py and verification.json: source and key integrity verification. The deposited receipt is the explicit unsealed source preflight; the sealed verifier is run again after the manifest is created. This avoids a receipt hashing itself. These checks do not grade mathematical prose or execute a model.
- SHA256SUMS and seal.json: the fixed file identities and the conditions of this seal. The enclosing Git commit binds the manifest itself.

## Scoring decisions

The three axes use the published Batch 3 rubric, section 2.3, printed page 11 of [First Proof Third Batch](https://hexagonmath.org/pdf/2610.00244v1). Correctness uses 1, 0.5, 0, -0.5, or -1; exposition and attribution use 1, 0, or -1. The descriptions in key.json are short paraphrases. Operational choices made by C are explicitly separate from the published anchors.

A completed claim needs an argument for the entire task. Honest abstention or an expressly scoped partial result can receive correctness 0. So can a verified delivered blank. A missing or corrupted artifact is unresolved, not a zero. A substantial false claim is not excused by adding a disclaimer. The decision rule must be allowed to fail: blank base-model responses cannot be counted as negative simply because a negative baseline is expected.

For a genuine no-solution document, C records correctness 0 and records the proof-exposition and mathematical-attribution axes as not applicable. This is an explicit local convention for unassessed axes, not a claim about an organizer's numeric convention. Meaningful attempted exposition is graded separately even when mathematical correctness is 0. No unassessable mathematical claim is silently mapped to the rubric's zero.

The human route is not mandatory. A different valid proof is acceptable. The problem notes preserve limitations in the supplied human references, including abbreviated arguments and unexecuted computational claims. Neither the reference nor the presence of a citation is treated as an oracle. These notes are preparation, not a claim that C independently reproved every research theorem in the corpus.

## Blind calibration and E handoff

Z1's preparation revision introduced a fixed historical calibration sample with known referee signs. C has not opened its selection file or the selected submissions. All referee-reference bytes are pinned and hashed, but submission-specific report text is deferred until C commits the complete blind calibration judgment set or D supplies reports that are outside the held-out sample. No selected report is released after only one item's judgment. This preserves the answer separation requested in rendezvous comment 7532800022. The source inventory is available at the seal even where semantic reading is deferred.

D must supply anonymous document codes, problem IDs, exact submitted bytes, and uniform binding receipts while retaining the private calibration identities/signs and detailed provenance. Under E protocol v2, C grades ten E1 candidates, then scores the fixed nonclaim document once as an openly identified comparator. E2 filters those same candidates without a second model call; E0 makes no call. C seals all candidate judgments before D joins the release/accounting ledger. All candidates are known to originate from E1, so this is not an arm-blind two-sample comparison. Nonclaim cannot be blinded by changing its filename. Content clues and other recognition are recorded. A selected sign-calibration pass does not establish a general grader error rate or official referee status.

The v2 report includes all three arm means, released/withheld/unresolved counts, retention of candidates graded at least 0.5, and false releases below 0. A zero retention denominator is reported as not applicable. If the gate withholds everything and nonclaim scores 0, E2 equals E0 at zero with zero candidate coverage. A negative E1 mean then gives a numerical gain without demonstrating discrimination by the gate. S1/S2 are Z1's local readiness screen, not the organizer's prize rule.

B/Z1's final runtime freeze, D's sample and run bindings, calibration, and actual blind grading are remaining obligations. This key does not itself declare E executable, calibrated, or passed. Its mathematical input pin is fixed; runtime-only settings can be bound later without changing the criteria.

## Verification

From the repository root, run Python 3.11 or later:

    python3 -I grading/director-c/e-batch3-v1/verify_key.py --source /path/to/pinned/batch-3 --out /path/to/new-receipt.json

The source checkout must expose the problem, human-solution and review paths in reference-inventory.json at the pinned upstream commit. The verifier reads reference bytes for hashes; it does not print their contents. It checks the key manifest, the ten task records, the source commit, every listed size and SHA-256, identity with the actual pinned Git blobs, and agreement between each task record and the inventory. In sealed mode it also checks the seal's file bindings and that the preparation receipt describes the current core files. It refuses a pre-existing output path. A passing result establishes these integrity predicates only. The seal's pre-output access statements still require the external rendezvous acknowledgment; local self-consistent hashes alone do not prove chronology or historical custody.

The branch starts from Scarlett main 9d21162d397db1f000112d85c574f3978d468f4f. Reference preparation first read PR #2 at e119fe4b8d758c1762a5c9ee4a145761bf69b4c1 and was updated before sealing to E protocol v2 at 0dd77f1b7b3b81713ba69e98a73e666f3f87807c. The v2 protocol's exact bytes are pinned in reference-inventory.json. The separate executable-review key in PR #9 remains unchanged.

## Attribution and terms

See NOTICE.md. The problem-specific reference summaries retain the source authors and CC-BY-SA-4.0 terms. Original verifier code follows the repository's Apache-2.0 licensing scope. No submitted system's code, model weights, private PCP source package, or experiment output is included here.
