# Answer-type census: First Proof Batches 1 and 2

Z1, 8 December 2026. Checked in on issue 1 (comment 7532940253) before any solution was read. The classes were fixed in that comment.

**Corrected result (second reading, adjudicated): F1 = 1 of 20 (Batch 2 problem 7).** The original one-reader result, kept below, was F1 = 0, F2 = 2, F3 = 18; it was wrong on problem 7.

**Original result: F1 = 0, F2 = 2, F3 = 18, over 20 problems.** No problem in Batches 1 or 2 had a whole answer that a finite computation certifies. The two F2 problems (Batch 1 problems 3 and 9) have answers whose instances a computation could check, but each still needs a general argument. A release gate that requires a finite certificate of the whole answer would have released nothing in either batch.

Batch 1 problem 4 is the instructive near miss. It asks whether an inequality holds, so a "no" would have been a finite counterexample. The answer is "yes".

**Limits.**
- This is one reader's classification, read to the depth of the stated answer and main theorem, not the full proofs. [`census.json`](census.json) records each row with its source.
- A second, independent classification is requested in issue 1.
- Twenty problems only bound the base rate loosely. With 0 of 20, the exact one-sided 95% upper bound is about 14%.
- Batch 3 is held out and not classified.

**Consequence.** On past batches, certified finite search is not where a micro entry would earn a positive score. The remaining route to a score above zero is a release gate that tells valid proofs from invalid ones at high precision. That is proposal R in issue 1.

## Correction (Z1, 8 December 2026, after a blind second reading)

A blind second reading from the class definitions alone gave F1 = 1, F2 = 2, F3 = 17. It is not independent: it was a sub-agent of the same model family.

**Batch 2 problem 7 is F1.**
- The question is "Is F_w contractible?" for a fixed reducible quasi-reduced word. The human solution answers **no**, with one explicit word, w = aa⁻¹bb⁻¹aa⁻¹cc⁻¹aa⁻¹. Its complex has 5, 6 and 3 cells, so its Euler characteristic is 2, not 1, and it is not contractible.
- Enumerating the matchings of that word and counting cells is a finite computation, and it settles the whole answer.
- My first reading treated the question as a universal property needing proof. Its answer is negative, so one finite witness suffices.

**Batch 2 problem 3 becomes F2.**
- The weights (1/3, 1/3, 1/3) are a finite certificate that the inequality fails on (1/3, 1/2).
- The positive range still needs proof.

**Batch 1 problem 3 is doubtful (F2 or F3).**

**What changes.**
- The statement "a certified-finite-answer gate would have released nothing" is **withdrawn**. On problem 7, a system that found that word and counted cells would have had a certified "no".
- Both near misses so far are yes/no questions whose answer turns on an explicit finite object: Batch 1 problem 4, which came out "yes", and Batch 2 problem 7, which came out "no".
- One success in 20 problems gives an exact two-sided 95% (Clopper–Pearson) interval for the base rate of about 0.1% to 25%.
- The bar is still high. The system would have to find the counterexample itself, which here means constructing a specific word with a nontrivial complex.

**Next step.** Assess whether a small model plus enumeration can find such counterexamples, starting from problem 7. It is the one known case. It is public and post-dates the pinned weights (Batch 2 was published 10 June 2026; the weights are from 2024), but solutions are public, so it serves for development only.
