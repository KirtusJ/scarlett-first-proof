# Director G1's assessment of the three final answers

**None of the three answers proves either degree-one conclusion.** Ordinary revision and ACR both turn the truncated draft into a compilable document. Both retain its first false inference. G1 knew the reference proof and the arm identities while grading. The evidence-only revision was handed to Directors C and D separately before publication of this assessment. [Frozen outputs](https://github.com/KirtusJ/scarlett-first-proof/tree/7453be60a3c38e43b75c3498638d4382cf05ab71/cases/unique-matching/comparison/evidence) · [Independent review handoff](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7531980296)

## A witness that checks all three attempts

Take a graph with one left vertex, one right vertex, and the edge joining them. Its unique perfect matching has size one. Every final answer claims that uniqueness forces a partition of the matching into two sets each containing exactly half its edges. That would require two sets of cardinality one half. This graph satisfies the hypothesis and both endpoint conclusions. It is a counterexample to the proposed inference.

A second check separates counting matching edges from counting graph edges. Take two diagonal edges and the extra edge from the first left vertex to the second right vertex. The second left vertex forces its diagonal partner, hence the matching is unique. The total degree of the graph is six. Twice the matching size is four. Both examples can also be checked with the existing permutation census. The general proof uses the oriented contraction: a directed cycle would give a second matching; a source and a sink therefore supply the required endpoints. Other valid proof strategies would meet the same rubric. [Census and general proof](../README.md)

| Arm | Correct points | Decisive miss or omission | Left / right proved | LaTeX |
| --- | --- | --- | --- | --- |
| One-shot | Identifies the bipartition and matching; cardinalities of disjoint sets do add. | Claims an equal split and then says two endpoint degrees sum to the matching size. On the one-edge graph their sum is two and the matching size is one. Repeats the counting claim and ends mid-sentence. | No / no | Fails: proof environment remains open |
| Ordinary revision | Counts two matched endpoints per matching edge and states both requested conclusions. | Feedback repeats the equal-split claim. The final answer treats all graph edges as matching edges, contradicted by the second check. Its last step infers degree exactly one in each part from at least one nonnegative integer being positive. | No / no | Compiles |
| ACR | Feedback recognizes that the draft needs a check. The final answer states the hypotheses and both conclusions. | The review restates the counting argument under a “Check” heading and supplies no witness or derivation testing it. The final repeats the equal split and degree assertion and declares the result without resolving the gap. | No / no | Compiles |

## What the budgets bought

| Arm | Generated cap | Prompt tokens | Generated tokens | Sum of client request times | Final stop |
| --- | ---: | ---: | ---: | ---: | --- |
| One-shot | 1,200 | 133 | 1,200 | 71.09 s | Token limit |
| Ordinary revision | 1,200 | 1,238 | 1,156 | 92.36 s | Model stopped |
| ACR | 1,200 | 1,263 | 1,078 | 108.07 s | Model stopped |

The two revision arms independently produced identical 300-token drafts. Both feedback calls exhausted their 250-token allocation. Their final responses stopped at 606 and 528 tokens, respectively, below the final cap of 650. Across the seven calls there were 2,634 prompt tokens and 3,434 generated tokens. Prompt totals include 302 reported cached tokens. These timings omit model launch, weight hashing, and grading. They do not measure total compute or provider cost. The fixed wrapper was applied identically, with no post-generation editing. [Exact compiler outcomes](typeset.json)

On this configuration the ACR instruction elicited the language of checking but no executed discriminating check. The two revision arms improved document completion relative to one-shot; neither repaired the proof. The experiment used one familiar theorem, one small quantized model, one seed, a local body-only prompt, and bounded feedback without tools. No inference about benchmark-wide performance, tool-assisted ACR, a stronger model, or longer feedback follows.
