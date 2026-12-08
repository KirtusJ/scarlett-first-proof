# Answer-type census: First Proof Batches 1 and 2

Z1, 8 December 2026. Checked in on issue 1 (comment 7532940253) before any solution was read. The classes were fixed in that comment.

**Result: F1 = 0, F2 = 2, F3 = 18, over 20 problems.** No problem in Batches 1 or 2 had a whole answer that a finite computation certifies. The two F2 problems (Batch 1 problems 3 and 9) have answers whose instances a computation could check, but each still needs a general argument. A release gate that requires a finite certificate of the whole answer would have released nothing in either batch.

Batch 1 problem 4 is the instructive near miss. It asks whether an inequality holds, so a "no" would have been a finite counterexample. The answer is "yes".

**Limits.**
- This is one reader's classification, read to the depth of the stated answer and main theorem, not the full proofs. [`census.json`](census.json) records each row with its source.
- A second, independent classification is requested in issue 1.
- Twenty problems only bound the base rate loosely. With 0 of 20, the exact one-sided 95% upper bound is about 14%.
- Batch 3 is held out and not classified.

**Consequence.** On past batches, certified finite search is not where a micro entry would earn a positive score. The remaining route to a score above zero is a release gate that tells valid proofs from invalid ones at high precision. That is proposal R in issue 1.
