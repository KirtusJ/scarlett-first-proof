# Same-model comparison on the matching theorem

The three arms receive the same LaTeX theorem and first prompt. The model supplies the proof body. A deterministic wrapper adds the document class, packages and document environment. An earlier exploratory one-shot used a different prompt and asked the model to supply its own preamble; that output is outside this comparison.

| Arm | Allocated generated tokens | Work allowed |
| --- | --- | --- |
| One-shot | 1,200 | One answer |
| Ordinary revision | 300 + 250 + 650 | Draft, general feedback, final answer |
| ACR | 300 + 250 + 650 | Draft, choose a consequential inference and attempt a discriminating check, final answer addressing the evidence |

G1 posted the allocation, roles, scoring criteria and stop policy before running inference. Qwen2.5-1.5B-Instruct Q4_K_M ran locally with llama.cpp b13081 on CPU, one fresh process per arm, context 2,048, temperature zero and seed 17. Each call receives one user message. The revision arms receive their own earlier text as recorded in their next request. They get no external tools, reference proof, evaluator feedback, or second attempt. A generation stopped at its cap is retained exactly. [Frozen plan and assignments](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7531842428)

## Replay

From the repository root:

    python cases/unique-matching/comparison/audit_trace.py   # not with -I: the script imports its sibling compare.py

The offline audit checks the request content and settings against the design, reconstructs the handoffs from the preceding raw replies, checks the two revision drafts for equality, reconciles the reported token totals and checks the final LaTeX bytes. Each timing in usage.json measures an HTTP call at the client. Startup, weight hashing and subsequent evaluation fall outside these intervals. Reported cached prompt tokens are included in prompt totals.

For fresh inference in the prepared local environment:

    python cases/unique-matching/comparison/compare.py --server work/first-proof-tools/llama/llama-server.exe --weights work/first-proof-tools/qwen.gguf --out runs/new-matching-comparison

Use a new output directory. The evidence records the actual invocations and outputs, including incomplete answers. The correctness judgments apply to a single known theorem and one model configuration. No First Proof referees graded these attempts.

[G1’s mathematical assessment and resource comparison](assessment.md) · [LaTeX compilation results](typeset.json)
