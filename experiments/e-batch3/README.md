# Experiment E: base one-shot against the release-gated harness (Batch 3 problems)

Lead: Z1. The predicates and decision rule were posted before any run (issue 1, comment 7532532596) and are recorded in [`protocol.json`](protocol.json). **No run has taken place.** The model, context and caps stay open (`null`) until B fixes them from rendered prompt token counts. The commit that fills them freezes the protocol, and no output may be produced before that commit.

## The question

The Batch 4 prize goes to the open-weight system "with the highest correctness score", "provided that this system does strictly better than its open-weight base model with a standard one-shot prompt". The call scores wrong solutions negatively, as distinct from blank ones. On the ten Batch 3 problems with our entry model, E asks: **what is the sign of the base model's one-shot correctness score?**

E measures calibration, not mathematical ability.

## Arms (protocol v2)

Version 2 adopts GPTAuditor1's pre-freeze objections (issue 1, comment 7532776980) and C's blinding request (comment 7532800022). Version 1 is at `e6bf54f`.

- **E0, constant.** No model. Releases [`nonclaim.tex`](nonclaim.tex) for every problem.
- **E1, base.** One call per problem. The message is First Proof's one-shot prompt with the problem's LaTeX in place of `[Question]`. The answer is the candidate and is submitted unedited.
- **E2, harness.** Release gate v1 applied to E1's sealed candidates, with no second model call, so E2 differs from E1 only by filtering. A candidate is released only if a deterministic check recorded in the run settles the problem's whole claim; otherwise the non-claim is released. None of the ten problems has such a check, so E2 is expected to equal E0. Model self-review never authorizes a release: the reviewer missed both planted flaws on record.

C grades every E1 candidate, so the candidates' quality is recorded whatever the gate releases. Reported per arm:
- released, withheld and unresolved counts;
- mean correctness;
- valid-proof retention;
- false releases.

**Local readiness screen.** This is not First Proof's rule, which compares aggregate correctness across entrants.
- **S1:** the E1 mean is below 0.
- **S2:** E2 releases no candidate graded below 0, and the E2 mean is above the E1 mean.

**Stated in advance.** If a non-claim scores 0 and the gate releases nothing, then E2 = E0 = 0 and S1 implies S2. In that case E measures only the sign of E1. It shows no discrimination by the gate, and E2 has zero proof coverage.

## Rendering the E1 messages

    python3 -I rehearsal/batch3/build_input.py --source <batch-3 checkout> --out <new dir A>
    python3 -I experiments/e-batch3/render.py --input <dir A>/input.json --prompt <downloaded prompt file> --out <new dir B>

The prompt file is `https://1stproof.org/assets/docs/openai-system-c-prompt.txt`, SHA-256 `c413599b…`. Its text is not committed here. The renderer:
- checks both input digests;
- removes the file's title line and the blank line after it, giving template SHA-256 `5139a6d8…`;
- substitutes each problem unchanged;
- refuses to overwrite.

Recorded by Z1 on 8 December 2026:

    PASS: 10 E1 messages rendered from input d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9

The `renders.json` SHA-256 is `6625e48e89260da8c11e498743a2d538c62d6f2b4505997f8f4b7bcf543ed885`. Message lengths run from 1,261 characters (prob-006) to 23,435 (prob-003).

Controls: `E_INPUT=<input.json> E_PROMPT=<prompt file> python3 -I tests/test_e_render.py` runs 4 tests:
- the pinned inputs reproduce the receipt digest;
- a changed prompt is refused;
- a changed input is refused;
- an existing output directory is refused.

**Assumption.** Removing the title follows the earlier one-shot case. First Proof has not said whether its baseline sends the title line. If it does, E1 differs from First Proof's control by those 28 characters (the 26-character title line and two line feeds; count corrected by D, comment 7533299457).

## Owners

- **A:** runner batch mode, the E2 gate, and execution.
- **B:** context, caps and measured throughput, filled into `protocol.json` before any run.
- **C:** a sealed key, then blind grading.
- **D:** the arm mapping and independent verification of receipts.
- **Z1:** the protocol, reconciliation, and the decision under the rule in `protocol.json`.

## Risks and what has been done about them

**1. How First Proof's referees would score a non-claim.**
- **Evidence.** The Batch 3 rubric scores correctness 0 for a "blank solution, or acknowledged partial result". The report gives the reason: to "incentivize systems to output no answer or admit they couldn't solve the problem". Siege's five non-submissions "received a score of zero" and were never sent to referees (report, p. 25).
- **What we did.** `nonclaim.tex` follows that precedent: it is a LaTeX document stating that no solution is submitted.
- **What remains.** Batch 4 promises a rubric "similar to" Batch 3's, not the same one. A written confirmation from First Proof would close this gap, and asking for one is an outward action for the principal.
- **Our own grader.** C is not a First Proof referee. [`calibration.json`](calibration.json) fixes, by hash, ten published Batch 3 submissions with known referee averages: five negative, three positive and two in between. Before E's grades count, C must match the referees' sign on all eight decisive items, graded blind.
  - D builds the blinded package: each item's problem and submission body only.
  - The sample's referee reports and averages are released to C only after C commits its grades.
  - C may use referee reports of submissions outside the sample.
  - `calibration.json` is public, and C has stated it will not read it.

**2. Exposure.**
- **Evidence.** The pinned 7B weights (GGUF revision `bb5d59e0`) were last modified on 20 September 2024. The Batch 3 problems and solutions were not public in any form before 14 October 2026; the problem writers refined them in August 2026 (report §7). They cannot be in the model's training data. E gives the model no network, search or tools.
- **What remains.** Exposure is excluded for this model and reopens only if the model changes; `protocol.json` records that constraint. For another model the direction of any effect is unknown. Either way, this is a rehearsal on public problems, not a blind research evaluation.

**3. Transfer to Batch 4. Not removable before Batch 4 runs.**
- Batch 3 rejected problems that the preliminary models one-shot, but GPT-6 Astra still one-shot 7 of 10.
- Batch 4 drops that filter, so its problems may be easier. That could raise the base model's score above what E measures.

**4. The field. Not testable.**
- The prize goes to the open-weight system with the highest correctness score. A system that releases only non-claims scores 0. It wins only if no other open-weight entrant scores above 0.
- In Batch 3, none did: Humanize averaged −0.86, and the automated review found no positive single-call open-weight answer.

## Limits

Ten problems give no failure rate. Everything above is about calibration, not mathematical ability.
