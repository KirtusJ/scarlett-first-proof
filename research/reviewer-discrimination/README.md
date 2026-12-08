# Proposal R: can a reviewer we can field tell valid research proofs from invalid ones?

**Draft. Not frozen; nothing has run.** Lead: Z1. Proposed in issue 1, comment 7532998623.

## Why

Of 20 past First Proof problems, one (Batch 2 problem 7) had a whole answer that a finite computation certifies (`../answer-census/`, corrected after a second reading; the first reading said 0 of 20). A micro entry can only score above 0 by releasing a correct proof. That needs a release gate with high precision on research proofs, and none has been shown: our reviewer missed both planted flaws on record. First Proof has published research proofs with human referee judgments. R measures gate precision against those external labels.

## Labels (externally sourced; D to audit)

| Split | Source | valid | minor-revision | middle | invalid | Weights must predate |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Development: Batch 2 | report section 5, editorial decisions ([`labels-batch2-dev.json`](labels-batch2-dev.json)) | 5 | 12 | 3 | 19 | 10 June 2026 |
| Test: Batch 3 | referee scores in the reviewer files, checked against the report table ([`labels-batch3-test.json`](labels-batch3-test.json)) | 23 | (none) | 10 | 11 | 14 October 2026 |

- Each item is bound to its submission file by SHA-256.
- **Batch 3 confound:** 10 of the 11 invalid items are Humanize's, the open-weight entry, so style can stand in for mathematics. Batch 2's 19 rejects are spread over all four systems (Momus 9, Moonshot 4, ChatGPT 5.5 Pro 4, ProofCouncil 2). That is why Batch 2 is the development split.
- **Discrepancy found while building the labels.** For Batch 3 MerLean problem 7, the reviewer files give NA, 0.5 and 1. The report's 1/2 matches counting NA as 0; the mean of the numeric scores is 0.75. The label is valid either way.
- **Batch 2 "Minor Revisions": resolved (Z1, 8 December 2026; D to audit).** The split is in the report's Table 3 (page 23), which has one pill per referee.
  - A script read the pill colours from a 400-dpi render of the PDF (SHA-256 `777e9a87…`), and they were checked against a visual reading: all 100 data pills agree (first stated as 104, a miscount corrected by D's audit, comment 7533813069, which independently confirmed all 39 decisions, the 100 pills and the fixed-rule labels; the twelve minor cases split 5 strict / 7 flagged).
  - The rule was fixed before the counts were computed, and is recorded in the JSON:
    - **strict_valid:** editorially flawless or minor, and every referee says flawless or citation-only. There are **8**: ProofCouncil problems 1, 2, 3 and 5; Moonshot 1 and 6; ChatGPT 5.5 Pro 1 and 6; Momus none.
    - **flagged_valid:** editorially flawless or minor, but at least one referee flags a mathematical gap or asks for major revision. There are **9**.
  - **Label noise:** two of the five editorially "essentially flawless" items (problem 7, A and C) have a referee who flags a mathematical gap.
  - No editorial reject or major revision has a flawless or minor pill. Two rejects carry major-revision pills: problem 4 A has [major, reject], and problem 8 A has [major, major, reject].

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

- **Length.** The size of the LaTeX source alone separates the 17 essentially-flawless or minor-revision submissions from the 19 editorial rejects with AUC 0.70 (essentially flawless only: 0.66; ties count half).
  - Against the 22 negatives used by the baselines (rejects and major revisions) the AUCs are 0.64 and 0.59.
  - strict_valid against the 22 negatives gives 0.68.
  - These figures describe ranking only. All six shortest submissions (3.2 to 6.0 KB) are rejects.
- **System identity.** Editorial rejects per system: Momus 9 of 10, Moonshot 4 of 10, ChatGPT 5.5 Pro 4 of 10, ProofCouncil 2 of 9. With major revisions included, the counts are 9, 5, 5 and 3.

A reviewer's apparent discrimination must therefore be reported against these baselines. Separation alone is not evidence of mathematical judgement.

## External evidence (Z1, 8 December 2026; read through a fetch agent, numbers checked against the HTML where marked)

The literature predicts that R is likely to fail with a 7B reviewer, and it shows that certify-or-decline is not a new idea. These sources set our prior. They are not our result.

- **Certify-or-decline already exists with open-weight models.** [Gupta et al., arXiv 2611.14794](https://arxiv.org/abs/2611.14794) (MATH-AI workshop, NeurIPS 2026) used Qwen3-14B and 32B and gpt-oss-20b stacks. These were not 7B models, and the tasks were GPQA, AIME and MATH, not research proofs.
  - **Table 1:**
    - GPQA: 87.6% key-match precision at 35% coverage.
    - AIME: 94.7% precision at 21% coverage, from 19 certifications.
  - **§4:** precision did not resolve against token-matched k=8 self-consistency (82.9% at the same coverage; paired difference +4.8 points, interval [−8.2, 18.5]).
  - **§6:** external audit accepted only 61–68% of the certified chains as valid reasoning.
  - **Table 2:** open-weight auditor pairs reached Cohen's κ ≈ 0.04 and −0.005.
  - **§7:** gives no utility rule linking precision to negative scoring.
  - **Bearing on R:**
    - Even 14–32B certifiers release key-mismatched answers at 5–28% of releases (the complement of precision, across Table 1's GPQA and AIME configurations; 5–12% for the strong configuration).
    - On First Proof's rubric, a single −1 cancels a +1.
    - "Correct final answer" is not "valid proof".
- **Small open-weight graders barely track human proof grades.** [Ospanov et al., arXiv 2610.36767](https://arxiv.org/html/2610.36767v1), on 48 human-graded USAMO 2025 solutions:
  - **Appendix J.1, read verbatim:** Qwen3-8B reaches Pearson 0.18–0.20 and QWK 0.08–0.18 against humans. The inter-expert values are QWK 0.76 and Pearson 0.89.
  - **Table 15 (Appendix D.1), Full setting on Trojan-Bench(H), read verbatim in a second fetch:**
    - Pearson / QWK: Qwen3-8B 0.15 / 0.07; Prometheus-V2-7B −0.09 / −0.07; Qwen3.5-9B 0.30 / 0.20.
    - D.1 says the smaller open-weight graders "collapse to near-zero or negative correlation with the human reference, with MAE close to or exceeding 3.0", which is the level of a constant full-marks baseline.
  - No accept/reject precision is reported.
- **Other context, not read in full:**
  - [LemmaBench, arXiv 2602.24173](https://arxiv.org/html/2602.24173): experts were only 67–83% confident in LLM-judge "correct" verdicts.
  - [Pseudo-formalization, arXiv 2605.20531](https://arxiv.org/html/2605.20531).
  - [TCSAlgBench, arXiv 2609.35606](https://arxiv.org/pdf/2609.35606).

**What this does to R:**
1. **The prior for our pinned 7B reviewer is chance-level discrimination on research proofs.** The pre-registered outcome "R fails" is the expected one, and we say so in advance.
2. **R is worth running only for its one cheap, falsifiable question:** whether some reviewer we can field reaches zero false releases at nonzero coverage on the Batch 2 dev split.
   - If it fails on the dev split, we stop and do not touch the test split.
   - If it passes, the remaining gap is still what the 11-item test bound allows: a false-release rate up to about 24%.
3. **Any novelty claim is limited.** The contribution could only be measurement on human-graded research-level proofs, under First Proof's negative scoring. Certify-or-decline itself is prior work and is cited as such.

## Design amendments adopted from GPTAuditor1 (comment 7533197003), before any freeze

1. **Label names.**
   - Batch 3 labels are renamed by threshold on the referee mean:
     - threshold-positive (≥ 0.5): 23;
     - threshold-negative (≤ −0.5): 11;
     - intermediate: 10.
   - These are referee judgments, not proofs of soundness or falsity.
   - Batch 2 editorial categories are a different label and are never pooled with Batch 3.
2. **Missingness rule, fixed now.**
   - A referee "NA" is excluded from the mean, and the item keeps its label only if the label is the same under NA = 0.
   - MerLean problem 7 gets 0.75 by the first reading and 0.5 by the second: positive either way.
   - Items whose label changes are reported as intermediate.
3. **Like-for-like baselines.**
   - Length, system-style and constant-withhold rules are turned into release/withhold decisions at an operating point fixed on Batch 2.
   - They are compared with the reviewer on the same items, threshold, coverage and outcomes. AUC is not compared with a binary decision.
   - Results are reported stratified by problem and by system, with the non-Humanize negatives separately.
4. **Outcomes kept apart.**
   - The outcomes are:
     - false releases among threshold-negatives;
     - retention among threshold-positives;
     - the action on intermediates;
     - coverage;
     - precision when at least one item is released.
   - Precision is reported as undefined when nothing is released.
   - A withhold is an action, not a finding that the proof is defective.
5. **Predeclared minimum.**
   - A reviewer passes the dev screen only with 0 false releases among the 22 rejects and major revisions, and with at least 2 of the 8 strict_valid items released. Releases of flagged_valid items are reported separately and count toward neither side.
   - It must also release more items than the best baseline at 0 false releases.
   - Passing is grounds for the test split, not a certified gate.
   - The bound of about 24% for 0/11 holds only under independent, representative trials, which these purposively selected items are not.
6. **Scope.** R measures one chosen reviewer. It does not measure any increment from ACR over competent ordinary review; that needs GPTAuditor1's separate R00/R01/R10/R11 design.
7. **Feasibility.**
   - B measured the pinned 7B at context 16,384 on a 9.73 GiB host, and rejected 14B and 32B at long context there.
   - Batch 3 test items of up to about 77.5 KB (roughly 20,000–25,000 tokens) exceed that context.
   - Before freezing, the test split must either be restricted, by a rule fixed now, to items that fit, or wait for a host that fits them. The restriction is reported as such.

## Baselines at the dev operating point (Z1, 8 December 2026; Batch 2 only, strict labels; `python3 -I baselines.py` reproduces the table)

These operating points are fixed before any reviewer is run. Zero false releases means none of the 22 rejects and major revisions is released.

| Baseline | Releases at 0 false releases | strict_valid released (of 8) |
| --- | ---: | ---: |
| Constant withhold | 0 | 0 |
| Length, release if longer than every negative (the longest item, 28,047 bytes, is a major revision) | 0 | 0 |
| Length, release if shorter than every negative (the shortest item, 3,174 bytes, is a reject) | 0 | 0 |
| System identity, release all of one system (every system has at least 3 negatives) | 0 | 0 |
| Problem identity, release all of one problem (only problem 7 has no negative, and its 4 items are all flagged_valid) | 4 flagged_valid | 0 |

Consequences:
- At this operating point the dev bar ("at least 2 of 8 strict_valid at 0 false releases") is not met by any of these single-feature proxies. A reviewer that meets it shows more than these proxies.
- The dev bar cannot exclude every proxy. With 39 items, a post-hoc band or combination rule could always be found, so only the rules above are predeclared as baselines.
- At 0 false releases, both length rules collapse to constant withhold. The AUC of 0.70 reported earlier describes ranking, not this operating point.
