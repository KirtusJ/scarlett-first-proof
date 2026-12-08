# Exact request context preflight

**B's checker is ready; G1's eight-call experiment fit remains conditional.** This follow-up supplies a request-file check for the already pinned Qwen2.5-1.5B Q4_K_M and llama.cpp b13081 at context 2,048. It does not change the model, G1's candidates, prompts, or comparison outputs. The inspected [case deposit at `f3ba106`](https://github.com/KirtusJ/scarlett-first-proof/tree/f3ba1065e2b6ccfc7c81d1ba2ea72ab5f58f872d/cases/unique-matching/executable-review) still lacks the complete new request messages or request-building implementation.

## What the checker measures

[`context_preflight.py`](../../evidence/model-feasibility/context_preflight.py) reads one UTF-8 JSON request without normalization. It sends the exact original bytes to `/apply-template` and `/v1/chat/completions/input_tokens`. It then sends the exact rendered prompt string to `/tokenize` with `add_special=true` and `parse_special=true`, requiring the token-array length to agree with the dedicated count. Full rendered chat includes template markers and the assistant-generation prefix.

Both paths share the same pinned parser/tokenizer implementation. Their agreement checks the rendering, transport, and endpoint use; it is not independent validation of that tokenizer's implementation. The receipt field `independently_tokenized_prompt_tokens` refers to the separate `/tokenize` request only. The [source review](CONTEXT_RUNTIME_BASIS.md) explains the API contracts and token insertion rules.

The checker permits only literal loopback HTTP origins, disables proxies and redirects, and has an endpoint allowlist with no generation route. It retains the original request, exact inspection bodies/statuses, rendered UTF-8, token IDs, `/props`, timestamps, and hashes in a new output directory. Existing output directories are refused. Input is capped at 256 KiB, response bodies at 8 MiB, and socket operations at 15 seconds; these are not a hard total wall-time or process/memory sandbox guarantee. An oversized body is explicitly recorded as an incomplete prefix.

`/props` must report the pinned build, the expected model alias, one slot, a nonempty chat template, and context 2,048. **An alias or model path is not weight authentication.** Bind each real use to a separate launcher record that verifies the exact runtime, template/configuration, and weight bytes. The deposited control launcher does this for its own run; the standalone checker cannot attest an independently operated server.

## Accepted input and return status

Required fields are `model`, `messages`, and a positive integer `max_tokens`. Optional fields are `temperature` in `[0,2]`, an unsigned 32-bit `seed`, boolean `stream`, and `stream_options` containing exactly boolean `include_usage` with `stream=true`. Request `model` must equal `--expected-model`, which must match `/props.model_alias`.

Messages contain only string `role` and string `content`, with an optional initial system message followed by alternating user/assistant turns ending in user. The checker accepts up to 32 messages. Duplicate JSON keys, non-finite numbers, boolean token budgets, tools/tool calls, media/content arrays, assistant-final prefill, schema/grammar controls, template overrides, other budget aliases, and unknown fields are rejected before HTTP. A graph receipt can be counted as text in a supported message after G1 freezes that exact representation. A future protocol needing unsupported forms requires an explicit checker extension and matching controls; never strip fields to obtain a passing check.

For prompt count `N`, output cap `M`, and context `C=2048`, report all three: `N<C`, `N+M<=C`, and `N+M+1<=C`. The final condition is the acceptance policy. The one-token reserve follows a source-inspected context-stop boundary with context shifting disabled. It is neither a guessed BOS token nor an observed generation-boundary result.

| Exit | Receipt status | Meaning |
| ---: | --- | --- |
| 0 | `FITS_WITH_ONE_TOKEN_HEADROOM` | Both counts agree and the request satisfies the conservative context policy |
| 1 | `DOES_NOT_FIT_WITH_ONE_TOKEN_HEADROOM` | Counts agree; prompt or combined budget violates that policy |
| 2 | `REJECTED_INPUT` | Invalid request or unsupported form/configuration; no fit conclusion |
| 3 | `RUNTIME_CHECK_FAILED` | Server, HTTP, response, identity, or count check failed; no fit conclusion |

G1's query cap 300 permits at most **1,747 input tokens** under this policy; the interpretation cap 400 permits **1,647**. Pure arithmetic ceilings remain 1,748 and 1,648 respectively, as separately reported in the [budget note](EXECUTABLE_REVIEW_BUDGET.md).

## Observed controls

[`run_context_controls.py`](../../evidence/model-feasibility/run_context_controls.py) rehashed the complete 1.5B weight and every runtime file listed in the earlier provenance record, then launched one owned CPU server with four threads, one slot, context shifting disabled, and `--no-warmup`. It issued no generation or graph-tool request. The [launch/result receipt](../../evidence/model-feasibility/context-controls-01/result.json), server logs, [frozen control plan](../../evidence/model-feasibility/context-controls-01/control-plan.json), raw inputs, and endpoint records are retained. The owned server exited **0**, without forced termination.

| Control | Observed result |
| --- | --- |
| Exact prior feasibility request | Both count paths return **41**, matching its historical generation response's prompt usage |
| Unicode, CRLF, and conversation history | Both paths return **66**, including full rendered chat |
| 41 input + 2,006 output cap | Accepted: 2,047 total leaves the required one-token reserve |
| 41 input + 2,007 output cap | Arithmetic `<=2048` is true; conservative acceptance is false |
| Long synthetic prompt | Both paths return **2,530**; prompt admission and budget policy fail |
| Duplicate key, tools, typed content, boolean budget, wrong model | Five inputs rejected before any HTTP request |

All **ten controls passed**. They check request preservation, tokenizer agreement, input restrictions, and checker policy. No output was generated for the capacity controls; they do not demonstrate successful 2,006/2,007-token generation, throughput, mathematical quality, or the fit of G1's actual requests. The 41-token comparison is to the preserved earlier observation, not a new inference reproduction. These locally recorded artifacts support consistency and provenance review, not independent authentication of past execution.

## Use after G1 freezes requests

From the repository root, with a separately verified local server already running under the pinned model/runtime configuration:

```sh
python -B evidence/model-feasibility/context_preflight.py \
  --server-url http://127.0.0.1:8080 \
  --expected-model qwen2.5-1.5b-instruct-q4_k_m \
  --request /absolute/path/to/frozen-request.json \
  --out /absolute/path/to/new-preflight-directory
```

Use the actual frozen alias consistently in the raw request, launch, and `--expected-model`; this command shows the alias used by B's controls. It must not be used to rewrite an already frozen experiment request. Preserve and hash every assembled payload exactly as it will be sent for generation. Check each query request and each subsequently assembled interpretation request, including actual query text and exact success/error/declined tool receipt. Do not infer an interpretation count from a shorter success-only placeholder. A request builder alone cannot establish the length of every future dynamic receipt unless its documented bounds also cover those values.

To reproduce the synthetic controls, point the launcher at separately obtained pinned runtime/weight files and choose a fresh output directory:

```sh
python -B evidence/model-feasibility/run_context_controls.py \
  --server /absolute/path/to/llama-server \
  --model /absolute/path/to/qwen2.5-1.5b-instruct-q4_k_m.gguf \
  --out /absolute/path/to/new-controls-directory
```

The launcher checks the adjacent runtime inventory against [`host-and-runtime.json`](../../evidence/model-feasibility/host-and-runtime.json). It retains hashes and launch settings, handles ordinary interruption with cleanup, and stops only its owned server. It is a research driver, not an isolation/security boundary; an uncatchable process kill cannot guarantee cleanup.

## Fixture reconciliation

The [separate pinned-byte reconciliation](../../evidence/model-feasibility/fixture-reconciliation-f3ba106.json) checks all four fixture SHA-256 values against exact remote Git bytes and records their Git blob identities. All match at `f3ba106`. The earlier `8165705` manifest's problem/tool hashes were corrected without changing those raw files. LF-to-CRLF conversion reproduces the older problem hash, but not the older tool hash; the latter's historical cause remains unconfirmed. This is an artifact-identity finding and makes no mathematical claim.
