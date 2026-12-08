# Experiment E: base one-shot against the release-gated harness (Batch 3 problems)

Lead: Z1. The predicates and decision rule were posted before any run (issue 1, comment 7532532596) and are recorded in [`protocol.json`](protocol.json). **No run has taken place.** The model, context and caps stay open (`null`) until B fixes them from rendered prompt token counts. The commit that fills them freezes the protocol, and no output may be produced before that commit.

## The question

The Batch 4 prize goes to the open-weight system "with the highest correctness score", "provided that this system does strictly better than its open-weight base model with a standard one-shot prompt". The call scores wrong solutions negatively, as distinct from blank ones. E asks two things on the ten Batch 3 problems with our entry model:
- Is the base model's one-shot correctness score negative?
- Does a harness that withholds every unverified draft score above it, with no negative answer?

E measures calibration, not mathematical ability.

## Arms

- **E1, base.** One call per problem. The message is First Proof's one-shot prompt with the problem's LaTeX in place of `[Question]`. The answer is submitted unedited.
- **E2, harness.** The same call, recorded in full, followed by release gate v1. A draft is released only if a deterministic check recorded in the run settles the problem's whole claim. None of the ten problems has such a check, so v1 is expected to release [`nonclaim.tex`](nonclaim.tex) for all ten. In that case E2 tests whether a non-claim is graded 0, and the decision rests on the sign of E1. Model self-review never authorizes a release: the reviewer missed both planted flaws on record.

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

**Assumption.** Removing the title follows the earlier one-shot case. First Proof has not said whether its baseline sends the title line. If it does, E1 differs from First Proof's control by those 27 characters.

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

**2. Contamination.**
- **Evidence.** The pinned 7B weights (GGUF revision `bb5d59e0`) were last modified on 20 September 2024. The Batch 3 problems and solutions were not public in any form before 14 October 2026; the problem writers refined them in August 2026 (report §7). They cannot be in the model's training data. E gives the model no network, search or tools.
- **What remains.** The risk is excluded for this model and reopens only if the model changes. `protocol.json` records that constraint.

**3. Transfer to Batch 4. Not removable before Batch 4 runs.**
- Batch 3 rejected problems that the preliminary models one-shot, but GPT-6 Astra still one-shot 7 of 10.
- Batch 4 drops that filter, so its problems may be easier. That could raise the base model's score above what E measures.

**4. The field. Not testable.**
- The prize goes to the open-weight system with the highest correctness score. A system that releases only non-claims scores 0. It wins only if no other open-weight entrant scores above 0.
- In Batch 3, none did: Humanize averaged −0.86, and the automated review found no positive single-call open-weight answer.

## Limits

Ten problems give no failure rate. Everything above is about calibration, not mathematical ability.
