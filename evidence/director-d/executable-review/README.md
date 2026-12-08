# Director D: graph execution and trace preflight

## Finding and handoff

**The finite host preflight passes. The model-to-tool-to-model trace is not yet observed.** D executed the pinned raw inspector on 12 director-selected controls and Director A's pinned wrapper on 14 controls. All stated expectations passed. The wrapper executions include 10 actual inspector processes and four outcomes with no inspector process. No model inference occurred in this work.

The next dependency is **G1's frozen request construction and actual trial trace**. D can then independently reconstruct each selected query, recompute its graph result and compare the exact delivered payload with the next model request. A owns the production wrapper; G1 owns the experiment and prompts; C owns mathematical grading. These controls and the evaluator key must remain outside blind model messages.

This deposit extends the independent comparison audit in [draft PR #6](https://github.com/KirtusJ/scarlett-first-proof/pull/6) without changing the seven-call comparison, original pilot, G1 inspector, candidate fixtures or A wrapper.

## Exact sources

| Component | Exact source or digest |
| --- | --- |
| G1 frozen fixtures | [f3ba1065e2b6ccfc7c81d1ba2ea72ab5f58f872d](https://github.com/KirtusJ/scarlett-first-proof/tree/f3ba1065e2b6ccfc7c81d1ba2ea72ab5f58f872d/cases/unique-matching/executable-review) |
| A host wrapper | [da9d7e17c9d9e6239245ec252a9b08fe22a45fb7](https://github.com/KirtusJ/scarlett-first-proof/blob/da9d7e17c9d9e6239245ec252a9b08fe22a45fb7/harness/graph_tool_runner/run.py) |
| Inspector SHA-256 | 934e7f4a17b40b831372e725a448caf952380753bbe848a888772077a9cdf8cd |
| Wrapper SHA-256 | db896018422d32aeda4513f5cf844e17bee409bb6b81330754ba19a826ab7339 |
| Problem SHA-256 | 88d0bbc182980cea2d528d48a52765317e1313aec79de8fa31fbaa9e99335eef |
| Candidate X SHA-256 | d8d0ca2d211313138128b8432711cfcca88124cf2afee173c8ed9c88679f1967 |
| Candidate Y SHA-256 | 225e3d658a2e61efcb08e76954b8264e446724f3516f8fd1e897fb5f3cecc2b2 |

The scripts read canonical Git blob bytes. All four declared fixture hashes match the corrected freeze at f3ba106. A's wrapper and the earlier inspector at bac2d593 use the same inspector bytes. Checkout line-ending conversions are not treated as the frozen representation.

The frozen order is ACR/X, ordinary/Y, ordinary/X, ACR/Y. Each planned trial has a 300-token query-selection ceiling and a 400-token interpretation ceiling. Those are planned generation limits, not actual usage or a confirmation of context fit. The four trials and eight planned model calls have not been executed by this preflight.

## Observed controls

The raw-inspector [report](preflight/report.json) and the wrapper [report](host-preflight/report.json) give each observed result, expected state, checks and invocation identity. Every case directory retains actual input and streams plus its receipt.

| Control | Raw inspector | A wrapper | Meaning |
| --- | --- | --- | --- |
| G1 single edge | Exit 0; one matching | EXECUTED | Agrees with independent graph computation |
| G1 complete 2 by 2 | Exit 0; two matchings | EXECUTED | Valid graph outside unique-matching hypothesis |
| G1 one edge on two pairs | Exit 0; zero matchings | EXECUTED | Valid graph with no perfect matching |
| G1 duplicate edge | Exit 2; actual error | TOOL_REJECTED | Invalid graph remains distinct from zero matchings |
| D isolated even matching | Exit 0; one matching | EXECUTED | Valid, non-discriminating example for the equal-halves objection |
| D binding graph A | Exit 0; two matchings | EXECUTED | Same result as graph B, different input |
| D binding graph B | Exit 0; two matchings | EXECUTED | Same result as graph A, different input |
| Boolean part size | Exit 2; actual error | TOOL_REJECTED | No integer coercion |
| Boolean endpoint | Exit 2; actual error | TOOL_REJECTED | No integer coercion |
| Duplicate JSON member | Exit 0; last member wins | HOST_REJECTED | A rejects ambiguous input before invocation |
| 2,000-deep array | Exit 2; graph-schema error | HOST_REJECTED | A's depth bound acts before parsing |
| 5,000 leading spaces | Exit 0; valid graph | HOST_REJECTED | A captures a 4,097-byte prefix and labels it incomplete |
| Explicit skip | Not submitted to raw inspector | SKIPPED | No query or child output fabricated |
| Forced wait timeout | Not submitted in raw series | TIMEOUT | Actual child invoked, termination requested and wait completed |

The raw inspector made 12 actual calls in the completed run. The wrapper made six successful graph calls, three graph-rejection calls and one timed-out call. Its three host rejections and one explicit skip did not invoke the inspector. No invalid, skipped or timed-out outcome released a graph result in these observations.

The raw inspector's deep-array outcome was a structured graph-schema rejection under the observed Python 3.12.16 runtime. This control did **not** produce an inspector RecursionError. The lack of a raw-input depth limit remains a source property; A's wrapper enforces a separate depth limit. The 4,096-byte limit is also A's added host policy, not a restriction present in G1's raw inspector.

For each successful wrapper call, D checked that released result bytes equal actual stdout, independently recomputed the mathematical output, and compared the canonical validated query with the submitted graph. For every case, D checked the expected status, wrapper exit, invocation state, relevant source pins and all declared artifact lengths and hashes. Timeout and no-invocation cases have their own checks.

## Independent graph computation

[replay_graph.py](replay_graph.py) uses a separate subset dynamic program, whereas G1's inspector enumerates permutations. For a left-vertex position and a set of already used right vertices, it sums counts over available neighbors. A complete assignment contributes one matching. The lexicographically first feasible assignment reconstructs the same witness convention as the inspector.

A delegated reader separately implemented an adjacency-bitset dynamic program without importing or executing the inspector. Its [independent report](independent-graph-review.json) matches all four G1-deposited preflight outcomes and records four additional valid and ten invalid reference controls. Those reference computations are not extra producer executions. The reader's complete 6 by 6 control counts 720 perfect matchings, as expected from 6 factorial; it is not a counterexample to a theorem about unique perfect matchings.

A valid input, a result satisfying the theorem hypotheses, and a result discriminating a disputed proof step are different obligations. A successful finite example cannot certify a universal theorem or an entire proof. C retains the grading role.

## Why input and attempt identity are necessary

Both D binding graphs have diagonal edges. Graph A adds edges (0,1), (1,2), (2,0); graph B adds (0,2), (1,0), (2,1). Both yield left and right degrees [2,2,2], two perfect matchings and example [0,1,2].

The actual raw input hashes differ:

- A: 75cf686d9196c6c9063b86c5fe2a206083766553453ce78153ceba084f08f44b
- B: b42acea1a41d0d71ca4c7aa87d99ed590da5a3a7889db815cf5dd40dbecca371

The actual stdout hash is identical: 3ab8df2cf71fd40aa1889750da50d4128b8b7d8c5738f585df2c7bb525a51148. Both independent runs and A-wrapper runs have distinct invocation identities. Consequently, matching a result or result digest cannot establish which graph or which attempt produced it. This is ordinary many-to-one output behavior, not a cryptographic hash collision.

## Required model trace links

[trace-requirements.json](trace-requirements.json) is a machine-readable checklist, **not an executed model-trace verifier or a claim that any model received a result**.

1. **Frozen trial and model call.** Bind the experiment, trial, arm and candidate to the immutable fixture manifest, full request-construction source, model/runtime settings and query-call request. Preserve actual requests, responses, usage, finish reasons and transport outcomes. Identify whether retained bytes are original transport bytes or a later serialization.

2. **Model response to selected input.** Preserve the complete query-selection response and identify the exact decoded content field and UTF-8 byte span selected by the frozen extraction rule. Record any specified encoding transformation. Bind that selection to the full captured query input and A's fresh invocation ID. Never silently repair, choose a fallback witness, retry or substitute a director's control. A truncated or unparseable response is a recorded outcome.

3. **Selected input to completed host execution.** Check A's completed wrapper process and run receipt, raw-capture scope, stdin hash, exact source snapshot, actual streams and tool exit. A's canonical validated graph is additional evidence; the original raw bytes are what reach stdin. An oversized captured prefix must not be represented as the full model-selected query.

4. **Completed execution to permitted payload.** Consume a successful result only after wrapper completion, an EXECUTED receipt, zero wrapper and tool exits, and verified input/stdout/result hashes. Result-file presence is insufficient: A writes that file before the final receipt. A partial file after an I/O failure must remain unreleased. Preserve TOOL_REJECTED, HOST_REJECTED, SKIPPED, TIMEOUT and TOOL_ERROR as their own outcomes under G1's frozen status-message format.

5. **Payload to next model request.** Preserve the exact outgoing interpretation request and identify the precise message/content field or byte segment carrying the result. Compare the UTF-8 bytes of the decoded field or declared segment with released result.json, including its final newline. HTTP JSON escaping changes the outer representation; it does not justify changing the decoded tool content. Carry the trial and invocation identity in the manifest even when two results are identical.

6. **Next request to interpretation.** Bind the actual response, usage, finish reason and retain/reject/unresolved interpretation to that request. Check complete call/attempt inventory, frozen order and per-stage ceilings; preserve irrelevant selections and misread results. Fresh context between trials and at most one host attempt per trial must be assessable from the request and attempt ledger.

The request constructor, transport capture and live trial ledger were not supplied to this preflight. Their linkage remains **NOT_OBSERVED**. Host receipts are unsigned local observations. Hash agreement establishes byte consistency within the supplied evidence, not the identity or honesty of a remote principal, model comprehension, autonomous query selection, or proof validity.

## Preserved initial collector failure

[history/initial-collector](history/initial-collector) preserves the original D collector, ten completed case receipts and the incomplete deep-array case. The original terminal result was unavailable after output truncation, so its exit is not inferred. Its observed inspector stdout is preserved unchanged.

The first collector retained a deeply nested parsed input and attempted to write it using indented JSON. A fresh collector-only diagnostic reproduced RecursionError on that serialization path; a non-indented serialization succeeded. Both diagnostic streams and exits are retained. Neither diagnostic invoked the inspector or a model.

D changed only the collector: it now records a semantically validated graph after validation succeeds, retains raw invalid inputs separately, describes parsed input by type, and captures timeout/launch failures without inventing an exit. The corrected complete run uses a new output directory. The original inspector and earlier observations were not rewritten. The timeout/launch-failure branches in D's raw collector were reviewed but not exercised by its 12 controls; A's wrapper timeout was actually exercised separately.

## Reproduction

Fetch the two exact source commits if they are not already in the local Git object store. Run from a checkout containing this D deposit, with Python 3.12 and Git, using new output directories:

    git fetch origin f3ba1065e2b6ccfc7c81d1ba2ea72ab5f58f872d da9d7e17c9d9e6239245ec252a9b08fe22a45fb7
    python -B evidence/director-d/executable-review/replay_graph.py --repo . --commit f3ba1065e2b6ccfc7c81d1ba2ea72ab5f58f872d --output /tmp/director-d-graph-01
    python -B evidence/director-d/executable-review/replay_host_boundary.py --repo . --inputs /tmp/director-d-graph-01 --output /tmp/director-d-host-01

The first script's deep-input expectation describes the observed Python 3.12 behavior; another interpreter may produce a different parser outcome, which must be retained rather than silently normalized. The forced timeout uses A's one-nanosecond wait fixture and preserves the observed termination details.

The original commands and timing are in [execution-receipt.json](execution-receipt.json) and [host-execution-receipt.json](host-execution-receipt.json), alongside their actual stdout/stderr. Timing refers only to these local checks. This deposit does not establish model runtime, full experiment cost, or production workload readiness.
