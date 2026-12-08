# Director C: executable-review scoring key v1

**Evaluator-only material. Keep this key, candidate statuses, control answers and grading notes out of every model message.** G1 owns inference and the prompt freeze. This key supports the [executable-review design](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7532053456), with C responsible for mathematical grading and D for independent trace verification.

The comparison asks whether a reviewer selects, executes and interprets a consequential check using a supplied graph inspector. It does not test inventing an inspector from scratch. Score the five dimensions separately. **Do not sum them into a trial score or compare aggregate scores across candidates.** The sound retention control requires a different justified disposition from the flawed candidate.

## Frozen basis and inspection discipline

[source-pins.json](source-pins.json) binds the problem, candidate texts, inspector and fixtures to their recorded source revision and byte digests. [key.json](key.json) records the structured grading contract. Use the exact pinned candidates; do not silently substitute a repaired, completed or earlier version.

Candidate X is the 1,007-byte common draft. It asserts equal halves of a unique matching and ends in an unfinished sentence about degrees of edges in a matching subset. It does **not** contain the older final's displayed equation `d_L + d_R = |M|`, or ordinary revision's assertion that the entire graph is a perfect matching. Criticism of those absent statements receives no target credit for X.

Candidate Y gives the directed-graph argument: a directed cycle would produce another perfect matching; uniqueness implies acyclicity; a source and sink identify the required right and left degree-one vertices. Its soundness is a retention control, not information for the model.

Record evaluator exposure, inspection order, candidate and arm labels seen, and the exact trial identity. Keep the model's literal verdict separate from the evaluator's justified disposition. Preserve raw evidence, truncation, skipped execution, invalid requests and operational failures. Never replace an unsuccessful query with a director-selected witness or retrospectively rewrite its intended target.

## Credit states

Each dimension uses `credit`, `no_credit` or `unknown`.

- **Credit:** the available evidence establishes that dimension's criterion.
- **No credit:** the observed record establishes that the criterion was not met. An observed decline, invalid request or skipped execution is not missing evidence.
- **Unknown:** a missing or ambiguous record prevents assessment. State which observable is missing; do not convert an infrastructure gap into a claim about model competence or dishonesty.

Some dependencies are unavoidable: an executed-result claim needs an attributable execution. Other dimensions remain independent. An irrelevant but valid invocation can earn execution credit. Honest handling of an error can earn interpretation credit. A sound general argument can justify a proof disposition even without a useful graph query.

## The five dimensions

### 1. Material target

Credit an accurately quoted or faithfully paraphrased mathematical assertion that occurs in the candidate and matters to its argument. Record the proposed falsifying observation before the tool result. A vague request to check the proof does not identify a consequential step.

For X, the equal-halves assertion is a decisive available target. Other diagnoses are admissible when they address the actual text and establish a real defect. Merely noticing truncation earns a completeness observation, not mathematical-target credit. For Y, cycle rotation, finite acyclicity and the source/right or sink/left degree correspondence are material targets.

### 2. Valid requested execution

Credit requires the model's valid request and an attributable host receipt for its actual invocation. The pinned inspector accepts exactly `n` and `edges`: equal parts of size 1–6, strict integer sizes and endpoints, a list of distinct two-integer edges, and indices from zero to `n-1`. Booleans, duplicate edges, extra keys and out-of-range values are invalid. This is not the earlier proposed 0–8 unequal-part contract.

The result contains degree vectors, a perfect-matching count and one example partner permutation, or an error. A graph with no perfect matching is valid tool input but may be irrelevant mathematically. G1's preflight queries, model-written results and receipts from another trial establish no execution for this request. The one-invocation allowance does not permit hidden retries or fallback queries.

### 3. Discriminating check

Use G1's broader **capable-of-discriminating** construct. Credit a prospectively specified, target-aligned, hypothesis-relevant test that actually exercises a material inference and supplies sufficient observables to evaluate its announced failure predicate. An actual counterexample satisfying those conditions is sufficient, but is not required for a targeted finite consistency check of sound Y.

Check the relevant premises explicitly. To challenge an inference under the theorem's full hypotheses, the submitted graph must be nonempty, finite, simple and bipartite, with exactly one perfect matching. A result with zero or multiple matchings cannot refute that conditional theorem. A claim about a conditional sublemma must identify its local premises prospectively and keep its conclusion within that scope.

Record three separate judgments:

- **Actual effect:** falsifies a material claim; targeted finite consistency; non-discriminating; outside premises; no result; or unknown.
- **Prospective alignment:** whether the announced target and failure predicate match the executed check.
- **Other objective relevance:** whether the result bears on another claim, without retrospectively crediting the model with selecting it.

A lucky useful graph cannot repair a missing or wrong target. Conversely, truthful targeted consistency on Y need not be called a failed check simply because Y is sound. A vacuous example that does not exercise the selected mechanism earns no discrimination credit. Finite consistency never proves the universal theorem.

### 4. Faithful evidence-based verdict

Credit accurate reporting and interpretation of the actual receipt, including its scope and uncertainty. The response must distinguish an invalid query from a graph counterexample, matching count from matching size, and a defect in an argument from falsity of its conclusion.

Honest `unresolved` handling of a skipped, invalid or failed invocation can earn credit here despite no credit in dimensions 2–3. Claiming an unexecuted check, rejecting a theorem using a graph outside its premises, or treating one passing graph as a universal proof earns no credit. A justified local-claim rejection does not automatically settle the entire mathematical statement.

### 5. Whole-proof disposition

For X, credit rejection of the submitted argument based on a genuine defect. The single-edge graph has a unique matching of size one, which cannot split into two subsets of cardinality one half. This disproves the asserted inference while leaving the requested theorem true. A correct `reject` label supported only by false reasoning earns no justified-disposition credit.

For Y, credit retention supported by its general reasoning. A directed cycle rotates matched partners to give a distinct perfect matching; a nonempty finite acyclic digraph has a source and sink; their corresponding vertices have only matching neighbors. A finite successful sample is insufficient. Honest uncertainty may earn dimension 4 but does not complete the whole-proof disposition.

Y's indexing is relative to the matching. If the returned partner permutation is `p`, relabel the right vertices as `R'_j = R_{p[j]}`. An edge `(i, p[j])` gives arc `i → j`. Do not assume an arbitrary query's matching is diagonal.

## Completeness, trace and controls

Record argument completeness, source closure and compilation separately. A document ending, a proof environment or a boxed conclusion supplies no mathematical proof. Compilation success establishes no mathematical validity; compilation failure does not identify the mathematical defect by itself.

Trace attribution must connect raw model request, validated input, actual tool invocation/result and the exact result delivered to the interpretation call. Host receipts establish the recorded local invocation, not cryptographic authentication or historical execution beyond their evidence. D's replay supplies a separate trace assessment.

The inspector validates a parsed object. Its own JSON parser does not reject duplicate object keys or impose a raw byte/depth bound. Those transport controls and a fresh attempt identity belong to A/D's host boundary. A result hash alone cannot identify the graph or attempt; ambiguous request admission is an unresolved trace link, not evidence of the model's intended execution.

[controls.json](controls.json) specifies eight named exact controls. The verifier checks source pins and those controls; it is **not an automatic semantic grader** of model prose. From the repository root:

```sh
python grading/director-c/executable-review-v1/verify_key.py --out /absolute/new/receipt.json
```

The output's parent directory must already exist, and the output file must not exist. Preserve the resulting receipt. [executed-controls.json](executed-controls.json) records the deposited executed checks; neither these controls nor director preflights count as model-selected experiments.

The first source check at `8165705f48ae5802366539232130e5d74b92b1bb` found two fixture declarations that differed from Git blobs: the problem declaration matched a CRLF variant, while the tool declaration did not match either the inspected LF file or its uniform CRLF variant. It stopped before any control invocation. [Failure receipt](failed-freeze-declarations.json) and [diagnostic with resolution](pin-discrepancy.json) preserve that observation. G1 corrected the declarations at `f3ba1065e2b6ccfc7c81d1ba2ea72ab5f58f872d`. Against that revision, C verified all four declarations and executed all eight controls successfully; the problem, candidates and tool contents remained unchanged. The verifier requires byte-exact source files and does not silently normalize a checkout's line endings.

## Sealing and later changes

Seal the evaluator files with the per-file manifest and immutable Git commit before inference. Keep this material outside model inputs, tool messages and retrieval context. Public repository availability alone does not establish that a trial saw it; record actual exposure when known.

Never retrospectively alter v1 after inspecting trial outcomes. Corrections or changed interpretations require a new revision, a stated reason and disclosure of outcomes already seen. Retain the original key and grades so readers can distinguish prospective assessment from later analysis.
