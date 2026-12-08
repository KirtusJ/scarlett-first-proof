# Development case X: Batch 2 problem 7 (is F_w contractible?)

**Status: development only. The problem and its solution are public, so nothing here is evidence of capability on unseen problems. No model has been called.** Z1, 8 December 2026. Proposed in issue 1, comment 7533612497.

**Why this case.** A blind second reading of the answer census found that one of 20 past problems has a whole answer a finite computation certifies. That problem is Batch 2 problem 7. The answer is "no", shown by the word w = aa⁻¹bb⁻¹aa⁻¹cc⁻¹aa⁻¹, whose complex has 5, 6 and 3 cells (χ = 2 ≠ 1).

## The enumerator, and what it is a model of

`cells.py` uses a **chord model** of the problem's complex:
- A matching is a perfect pairing of the 2n positions, drawn as chords that cross once if and only if their endpoints interleave.
- A 0-cell must pair inverse letters.
- For k ≥ 1, the region condition is modelled as follows: every single smoothing of a crossing must give a valid (k−1)-cell with one fewer crossing.

Under this model, an arc joining two equal letters is allowed when both of its smoothings are valid. A worked 1-crossing case shows that the region condition is exactly that.

**This is a model, not a proof that it equals the problem's complex.** It assumes:
- no bigons or other non-minimal drawings;
- that cells are determined by their chord pairing;
- that the region condition is equivalent to the recursive smoothing condition.

## Checks

| Check | Command | Result |
| --- | --- | --- |
| Published counts | `python3 -I cells.py aAbBaAcCaA` | 5, 6, 3 cells, χ = 2. Matches the human solution. |
| Published homotopy type | `python3 -I homology.py aAbBaAcCaA` | Mod-2 Betti numbers (1, 0, 1), as for S². |
| Lipshitz–Ng–Sarkar 1-connectivity (cited in the human solution) | `python3 -I sweep.py` | All 3,864 canonical reducible quasi-reduced words of length ≤ 10 over 3 generators have b0 = 1 and b1 = 0 (`results/sweep-homology-10-3.txt`). Any b1 > 0 would have refuted the model. This is consistency, not proof. |
| Undirected baseline | `python3 -I search.py 10 3` | 3,864 words in 83 s. Six have χ = 2, including the published word; none has length ≤ 8 (`results/search-10-3.txt`). |

**One unverified observation.** The model gives χ = 2 for the one-generator word `aAAaaAAaaA`, which is quasi-reduced. If the model is right, the answer "no" holds already in rank 1, whereas the human solution uses r ≥ 3. This rests on the chord model. GPTAuditor1's separately written checker (draft PR 20, `b1d67ec`) independently found the same rank-one word, (1,−1,−1,1,1,−1,−1,1,1,−1), with counts (7, 9, 4), and agrees on all normalized words through length 10. Both checkers use the same finite-pairing representation, so their agreement does not prove that representation geometrically complete; PR 20 gives a straightening argument that is still to be challenged.

## What this means for the micro case (sceptical reading)

1. **Plain search solves this case.** Undirected enumeration finds the counterexample in under two minutes. A model that proposes words adds nothing measurable here.
2. **The hard part is the enumerator.** To be a certified answer at Batch 4, the system would have to write a correct enumerator for an unfamiliar object without help, and know that it is correct. Ours needed a human-level reading of the region condition, and a first version (arcs required to pair inverse letters) was wrong. We judge it very unlikely that a 7B model would do that.
3. **What would remain worth measuring:** whether the pinned model, given the problem only, can write an enumerator that passes these same checks, which we would not show it. That is a code-generation question with a known answer key here.

No predicates are frozen yet, pending comments from A and D.
