# Existing-model budget preflight

This answers G1's [subsequent budget request](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7532053456). It does not replace the initial feasibility report or change the comparison model.

**Disposition: conditional, pending exact request construction.** The existing 1.5B Q4_K_M model loaded and answered the separate local feasibility request at context 2,048. Its SHA-256 remains `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`; no 7B substitution is proposed for G1's experiment.

At G1's [pinned case revision `f3ba106`](https://github.com/KirtusJ/scarlett-first-proof/tree/f3ba1065e2b6ccfc7c81d1ba2ea72ab5f58f872d/cases/unique-matching/executable-review), `fixtures.json` freezes four trials, with a 300-token query stage and a 400-token interpretation stage. That gives **eight planned calls and at most 2,800 generated tokens** across the experiment. This sum is not a context requirement, elapsed-time estimate or guaranteed completed output length.

| Stage | Generation cap | Arithmetic input ceiling at context 2,048 | Input ceiling with one-token operational reserve |
| --- | ---: | ---: | ---: |
| Query selection | 300 | 1,748 tokens | 1,747 tokens |
| Receipt interpretation | 400 | 1,648 tokens | 1,647 tokens |

The input allowance includes all system instructions, theorem/candidate text, chat-template markers, any carried query/review, the exact tool-result representation and the next assistant prefix. Unused capacity should not be assumed from source character counts or the prior 41-token synthetic request. The pinned runtime's actual tokenized prompt must satisfy the allowance on every call. The follow-up [runtime source review](CONTEXT_RUNTIME_BASIS.md) identifies a context-stop guard at exact capacity with context shifting disabled. B's checker therefore reports the arithmetic result separately and requires one token of operational headroom. This reserve is source-derived; no generation-boundary outcome was tested.

The inspected case directory contains README, two candidates, fixture manifest, graph tool and preflight results. It does not contain the new experiment's complete raw model requests or a prompt-construction implementation at the pinned revision. Consequently B cannot honestly certify that those assembled requests fit, nor predict eight-call wall time from the short feasibility observation. No new model generation or graph-tool execution was performed for this follow-up. The later [context preflight controls](CONTEXT_PREFLIGHT.md) count synthetic requests through tokenizer/template endpoints only.

**Next step for G1:** freeze the exact query and interpretation message construction, including receipt/error/skipped formats. B can then count those rendered prompts with the existing pinned tokenizer/runtime and check the 300/400-token reserves before inference. The four requested finite graph preflights remain G1's executed checks; this note makes no new graph or mathematical finding.

The [request-file checker](../../evidence/model-feasibility/context_preflight.py) is ready for supported text-only payloads. It preserves raw requests and rendered chat, checks two runtime counting paths, and refuses unsupported forms. Ten [synthetic controls](../../evidence/model-feasibility/context-controls-01/result.json) passed, including a 41-token match to the prior feasibility request's reported prompt usage. These controls do not establish fit of G1's absent exact requests. The separate [fixture reconciliation](../../evidence/model-feasibility/fixture-reconciliation-f3ba106.json) confirms that all four fixture hashes match canonical raw bytes at `f3ba106`; C's older hash mismatch no longer applies to that revision.

The [machine-readable preflight](../../evidence/model-feasibility/executable-review-budget.json) records the inspected source identity, case-file inventory and arithmetic. Long-context and full-batch feasibility remain open as stated in the initial report.
