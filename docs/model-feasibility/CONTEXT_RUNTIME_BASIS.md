# Context preflight runtime basis

Source-only review: 2026-12-08, 14:03 PST (22:03 UTC). Runtime: llama.cpp **b13081**, commit **`553923ee5c23e89fcb91efe21be851d75e4bb08f`**. Scope: one loaded text model, ordinary chat completion, fixed server/template configuration, no speculative decoding. This note records code inspection, not a generation-boundary experiment or a completed check of an undeclared future request.

## No-generation HTTP contract

Let `R` be the exact intended chat request. Preserve its original bytes; send its unchanged JSON object to both chat-based endpoints.

| Endpoint | Request | Successful response |
|---|---|---|
| `POST /apply-template` | `R`, including required `messages` | `{"prompt":"…"}` |
| `POST /tokenize` | `{"content": prompt, "add_special": true, "parse_special": true, "with_pieces": false}` | `{"tokens":[integer IDs…]}` |
| `POST /v1/chat/completions/input_tokens` | `R` | `{"input_tokens":N,"object":"response.input_tokens"}` |

`/apply-template` uses the same chat parser as generation. For text-only input, generation and the dedicated count handler tokenize the rendered string with both flags `true`; neither of the inspection handlers queues an inference task. Require `len(tokens) == input_tokens`. These endpoints establish tokenization, not successful generation or output-budget admission. See [template/token handlers][handlers], [count handler][count], and [generation tokenization][generation].

The tokenizer endpoint defaults `add_special` to **false**, so it must be explicit. `parse_special=true` recognizes template control-token spellings. `add_special=true` honors loaded vocabulary BOS/EOS settings; it does not universally add one BOS. Do not prepend BOS manually or add a guessed BOS allowance. The Jinja renderer removes an edge BOS/EOS when the vocabulary will insert it automatically. See [vocabulary insertion][vocab] and [template edge handling][edges]. Missing `content` produces an empty token array in this handler, so validate the payload and response locally.

## Supported request subset

Require `model`, `messages`, and one strictly positive integer `max_tokens` (JSON booleans are not integers for this check). Match `model` to the intended loaded model. Require a nonempty message array of `{role, content}` objects, string content, roles `system`/`user`/`assistant`, at most one initial system message, alternating user/assistant turns, and a final user turn. These are deliberate checker restrictions. The server supports additional forms.

Preserve these optional non-prompt settings unchanged:

| Field | Supported checker form | Code basis |
|---|---|---|
| `temperature` | Finite JSON number in `[0,2]`, excluding booleans | Sampling temperature, [schema][temperature] |
| `seed` | JSON integer in `[0,4294967295]`, excluding booleans | Sampling RNG seed; the server also supports `-1` for randomness, outside this checker's subset, [schema][seed] |
| `stream` | Boolean | Response streaming, [schema][stream] |
| `stream_options` | Object containing exactly boolean `include_usage`, only with `stream=true` | Stream usage reporting, [schema][stream] |

Within this subset, none is supplied to chat-template inputs: the parser constructs the prompt first and then copies remaining request fields into completion parameters. The sampling/output schema is evaluated after input tokenization. Thus they are pass-through settings for this check; they can affect later sampling or transport but not prompt rendering/count. See [chat parser and pass-through][parser] and [generation tokenization][generation]. `stream=true` does not turn these inspection responses into generation streams.

Reject unsupported fields/forms rather than silently deleting them: tools/tool calls, media or content arrays, null content, assistant-final prefill/continuation, template kwargs/overrides, reasoning controls, grammar/response schemas, explicit prompt/token arrays, multiple completions, unknown fields, and competing `n_predict`/`max_completion_tokens` aliases. Normal `add_generation_prompt` defaults to true; assistant-final input can activate automatic prefill. See [chat parser][parser] and [budget aliases][aliases].

## Context boundary and one-token headroom

Read `GET /props`: `default_generation_settings.n_ctx` is the actual per-slot context. Verify it is 2048 and preserve the model alias/path, build information, template, and slot count. Slot context is capped by actual allocation, any per-slot cap, and training context. See [slot limit][slot] and [properties][props].

For measured prompt count `N`, requested output budget `M`, and verified `C=2048`, report distinct results:

```text
requested_budget_fits = N + M <= 2048
prompt_admissible     = N < 2048
one_token_headroom    = N + M <= 2047
```

The generative prompt-admission branch rejects `N >= C` ([admission][admission]). With context shifting disabled, the generation loop sets `truncated=true` when `prompt_so_far + 1 >= C`, before its normal output-budget stop ([stop guards][stop]). The current sampled token is processed after incrementing the generated count; earlier sampled tokens have been appended for decoding ([sampling][sampling], [append][append]).

**Source-derived inference, not a tested boundary outcome:** in this ordinary non-speculative path, exact `N+M=C` can meet the context guard on the final requested sampled token and receive a truncation flag. Reserving one token (`N+M<=C-1`) avoids that boundary. Keep this operational headroom result separate from the requested `<=2048` arithmetic; it is not a hidden BOS token or proof of later generation behavior.

## Evidence to retain

Retain original request bytes, exact inspection request/response bodies and HTTP statuses, rendered prompt UTF-8 without trimming/normalization, token IDs, dedicated count response, `/props`, runtime/model identities, launch configuration, timestamps, and hashes. A mismatch or malformed response fails closed. This review performed no server run, HTTP POST, generation, or generation-boundary test.

[handlers]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-context.cpp#L6405-L6472
[count]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-context.cpp#L7239-L7287
[generation]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-context.cpp#L5340-L5367
[vocab]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/src/llama-vocab.cpp#L3883-L3927
[edges]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/common/chat.cpp#L1300-L1311
[parser]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-common.cpp#L1674-L1804
[temperature]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-schema.cpp#L118-L120
[seed]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-schema.cpp#L178-L180
[stream]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-schema.cpp#L25-L31
[aliases]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-schema.cpp#L46-L50
[slot]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-context.cpp#L5044-L5053
[props]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-context.cpp#L5660-L5695
[admission]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-context.cpp#L4059-L4089
[stop]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-context.cpp#L2184-L2199
[sampling]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-context.cpp#L4852-L4889
[append]: https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-context.cpp#L630-L684
