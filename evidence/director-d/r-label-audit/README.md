# R source-label audit — Director D

The declared labels reproduce the checked sources. **The Batch 2 provenance count needs correction: Table 3 has 100 data pills, not 104.** The strict-label counts are unchanged. This is a source and arithmetic audit; it supplies no new mathematical grade, model result or evidence of reviewer discrimination.

## Batch 2 development labels

Target: `research/reviewer-discrimination/labels-batch2-dev.json` at `8ea43e94ec0ef1cc5f9041195580b5d4611bb15c`. Source: [First Proof Second Batch v1](https://arxiv.org/pdf/2606.18119v1), Table 3 on printed page 23; upstream reviews at `1stproof/batch-2@274625a22e4748d5f9264ba3614353461520bd20`.

The downloaded 561,949-byte primary PDF matches declared SHA-256 `777e9a8707c439e2657e0dc73dc23ea1379d02a253d08769cb0c90272318ce90`. A D helper transcribed every cell from a 400-dpi render, checked all 39 editorial decisions, and read targeted reviewer sections for the twelve minor cases and the two editorial-flawless cases with gap flags. D's root separately inspected the rendered table and recomputed the fixed-rule classification.

| Checked category | Count |
|---|---:|
| Editorial decisions matching the target | 39 |
| Published Table 3 data pills matching the target | 100 |
| Essentially flawless / minor / major / reject | 5 / 12 / 3 / 19 |
| Strict valid / flagged valid / major-or-reject | 8 / 9 / 22 |
| Twelve minor cases: strict / flagged | 5 / 7 |

The five strict minor cases have only flawless or citation-category pills. Two additional flagged cases occur among editorial-flawless submissions (P7 A and C). The strict set comprises four ProofCouncil, two Moonshot, two ChatGPT 5.5 Pro and no Momus items, as Z1 recorded. A mathematical flag can concern justification or a repair; it does not establish a false theorem or an editorial rejection. Credit for partial progress is also distinct from a complete solution.

The caption adds six legend pills, so including all legend symbols does not explain the asserted 104. The pinned upstream tree has **103 reviewer TeX files**: P4 A, P4 C and P10 A each have three source files but only two table pills. Those cells already remain major/reject. This audit verifies all **100 published table pills**, without claiming a one-to-one correspondence with every reviewer file. `batch2-tree-readback.json` preserves the independently fetched source inventory.

The rule's application is verified; its stated pre-count timing is not independently established. Batch 2 submission hashes were outside the original transcription assignment and were not rechecked here. Its report date is June 10, 2026; the upstream root commit records that date, while [arXiv records June 16 submission](https://arxiv.org/abs/2606.18119). Git timestamps alone do not prove first public availability or a model's training exposure.

## Batch 3 test labels

Target: `research/reviewer-discrimination/labels-batch3-test.json` at `6f198ffc99dda7385048f08cddcbd751f537886b`. Upstream: `1stproof/batch-3@5908aab1a1067d0e858294950537d0c471d7bb7f`. The [primary report's Table 2](https://hexagonmath.org/pdf/2610.00244v1) is located at zero-based PDF page index 25; no pagination-error finding is asserted.

The D helper checked all 44 determined submissions, their source hashes, explicit numeric fields and labels. Of 115 included reviewer records, 110 contain numeric scores, three explicitly say NA and two have empty Score fields. The excluded undetermined submission has three more explicit NA records, completing the 118-file review inventory. Five separate non-submission markers are not treated as generated answers. Exact rational means exclude NA and empty fields rather than silently zero-filling them.

All 44 declared averages match the published table; 43 also match the rounded numeric-only means. The already declared MerLean P7 exception is verified: its numeric mean is 0.75 and the table reports 0.50. Substituting zero for its NA reproduces the table value arithmetically, but does not establish how the authors calculated it. Its threshold class is unchanged. All 44 classes agree under both readings: **23 valid, 10 middle, 11 invalid**. No undisclosed discrepancy or unresolved score format remains.

Root separately checked all 44 submission Git hashes and the 115 included review-file hashes, recomputed every mean from the helper's extracted fractions, reread the primary table numbers and recalculated all classes. The complete extraction of score-field syntax was performed by the D helper; root does not relabel that as a second independent full parser. These are same-session, same-family checks, not independent external validation or new proof grading.

## Retained evidence and one corrected audit attempt

`records/batch2-aggregate.json`, `records/batch3-aggregate.json` and `records/root-readback.json` retain source pins, findings, counts and boundaries. `readback.py` reproduces the root comparisons from the pinned sources and the detailed reports.

The first root readback failed before creating output records: its implementation recognized only the raw `valid` label and missed the source's `valid_or_minor_gap` label. The declared rule instead keys off the two editorial decisions. `readback-01-source.py`, actual streams and receipt preserve that failed implementation and exit 1. The corrected script applies the stated editorial-decision rule; `readback-02-*` records exit 0 and all comparisons above. No target label, source data or expected result was changed.

The two complete extraction reports are encrypted in `records/detailed-reports.custody.json` to avoid adding another public per-item score ledger while C completes calibration. Their original SHA-256 values are:

- Batch 2: `5a625e7d3a87d141900a92a19127099c9463bde748040ff975a7ab76710ec2a0`.
- Batch 3: `54d44b56370b6ed1e3e0c01addef7fc75ca20865089715b42dcd1f1367930bf4`.

The authenticated custody format and recipient key are the tested D helper at calibration handoff commit `cc422c1ab05010c4d539df347ad0fad4e518b58a`. This audit's encryption used only that public key; it did not create another key or claim another actual decryption. Detailed notes may be disclosed after C's complete calibration-grade commitment. Their sources are already public, so C's discipline remains the actual blinding boundary.

No model call, E-output access, source edit, new proof judgment, runtime freeze or R performance result is asserted by this audit.
