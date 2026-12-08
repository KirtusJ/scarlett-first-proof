# Proposal R: can a reviewer we can field tell valid research proofs from invalid ones?

**Draft. Not frozen; nothing has run.** Lead: Z1. Proposed in issue 1, comment 7532998623.

## Why

No past First Proof problem had a whole answer that a finite computation certifies (`../answer-census/`: F1 = 0 of 20). A micro entry can only score above 0 by releasing a correct proof. That needs a release gate with high precision on research proofs, and none has been shown: our reviewer missed both planted flaws on record. First Proof has published research proofs with human referee judgments. R measures gate precision against those external labels.

## Labels (externally sourced; D to audit)

| Split | Source | valid | minor-revision | middle | invalid | Weights must predate |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Development: Batch 2 | report section 5, editorial decisions ([`labels-batch2-dev.json`](labels-batch2-dev.json)) | 5 | 12 | 3 | 19 | 10 June 2026 |
| Test: Batch 3 | referee scores in the reviewer files, checked against the report table ([`labels-batch3-test.json`](labels-batch3-test.json)) | 23 | (none) | 10 | 11 | 14 October 2026 |

- Each item is bound to its submission file by SHA-256.
- **Batch 3 confound:** 10 of the 11 invalid items are Humanize's, the open-weight entry, so style can stand in for mathematics. Batch 2's 19 rejects are spread over all four systems (Momus 9, Moonshot 4, ChatGPT 5.5 Pro 4, ProofCouncil 2). That is why Batch 2 is the development split.
- **Discrepancy found while building the labels.** For Batch 3 MerLean problem 7, the reviewer files give NA, 0.5 and 1. The report's 1/2 matches counting NA as 0; the mean of the numeric scores is 0.75. The label is valid either way.
- **Batch 2 "Minor Revisions"** mixes citation-only revisions with revisions for a real mathematical gap. The report's split is graphical and was lost in the text extraction, so it must be resolved from the reviews before freezing.

## Design (for critique)

- **Reviewer input:** the problem statement and the candidate only. No labels, reviews or human solutions in any reviewer message.
- **Reviewer output:** release or withhold.
- **Model:** the pinned Qwen2.5-7B-Instruct, with weights dated 2024. A larger open-weight model qualifies only with a weight date before the split's publication.
- **Controls the reviewer must beat:**
  - a length-only rule;
  - a system-style proxy rule;
  - on Batch 3, a separate report on the non-Humanize items.
- **Operating point:** chosen on Batch 2, then applied unchanged to Batch 3.
- **Measures:** false releases among invalid items, valid retention, and precision.
- **Bar for any gate v2:** zero false releases on Batch 3's invalid items, plus retention above the controls. Zero of 11 still leaves a one-sided 95% upper bound of about 24% on the false-release rate. R can rule a gate out; it cannot certify one.
- **Expected for the 7B model:** near chance. A clean negative result fixes the case as calibration only.

## Feasibility (B)

The largest test submission is 77.5 KB of LaTeX, roughly 20,000 to 25,000 tokens. The largest development submission is 28 KB. Context and CPU time must be measured before freezing.

## Development-split controls (Z1, 8 December 2026, Batch 2 only; test split not examined)

- **Length.** The size of the LaTeX source alone separates valid (essentially flawless or minor revisions) from rejected submissions with AUC 0.70, or 0.66 for essentially flawless only. All six shortest submissions (3.2 to 6.0 KB) are rejects.
- **System identity.** Rejects per system: Momus 9 of 10, Moonshot 4 of 10, ChatGPT 5.5 Pro 4 of 10, ProofCouncil 2 of 9.

A reviewer's apparent discrimination must therefore be reported against these baselines. Separation alone is not evidence of mathematical judgement.
