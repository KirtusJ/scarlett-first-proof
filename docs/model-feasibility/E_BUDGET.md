# Experiment E: context and output-budget proposal

**8 December 2026 — Director B.** Numeric freeze for lead review: **16,384 context tokens and 4,096 generated tokens per problem**, with the pinned Qwen2.5-7B-Instruct Q4_K_M model, temperature **0**, and seed **17**. All ten exact rendered prompts fit. A separate long-input synthetic request completed in **842.068 seconds**, with **159 output tokens** and **7.54 GiB maximum sampled RSS**; an earlier 600-second failure is retained. No E candidate was generated. The [machine-readable freeze record](../../evidence/model-feasibility/e-budget-freeze.json) binds settings, counts, model/runtime identities, and both observations.

Protocol basis: [v2 at `6f198ffc99dda7385048f08cddcbd751f537886b`](https://github.com/KirtusJ/scarlett-first-proof/blob/6f198ffc99dda7385048f08cddcbd751f537886b/experiments/e-batch3/protocol.json). E0 emits the constant nonclaim without inference. E1 makes one call per problem. E2 applies gate v1 to E1's sealed candidates and makes **no second model call**.

## Proposed settings and their scope

| Setting | Proposed value |
|---|---|
| `model.context_tokens` | 16,384 |
| `model.max_generated_tokens_per_problem` | 4,096 |
| Temperature / seed | 0 / 17, already specified by the protocol |
| Request/server alias | `qwen2.5-7b-instruct-q4_k_m` |
| Model repository | `Qwen/Qwen2.5-7B-Instruct-GGUF` |
| Model revision | `bb5d59e06d9551d752d08b292a50eb208b07ab1f` |
| Runtime | llama.cpp b13081, commit `553923ee5c23e89fcb91efe21be851d75e4bb08f`, Linux CPU |

The 4,096-token cap is a **local rehearsal budget chosen before E outputs**, applied uniformly to all ten E1 calls. It keeps each request bounded while leaving room for every measured prompt. It is not the model's maximum, an assertion that 4,096 tokens suffice for a solution, or a proof-quality assessment. The [pinned GGUF card](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/blob/bb5d59e06d9551d752d08b292a50eb208b07ab1f/README.md) specifies 32,768 total context and 8,192 generation tokens; the retained [model-source observations](../../evidence/model-feasibility/model-source-observations.json) also record a native 32,768-token architecture reference. No context extrapolation is assumed.

## Exact rendered-message counts

These are B's counts of the complete model-rendered chat prompts, including template framing, the Qwen template's default system text, and the assistant prefix. The original E messages remain one user message per problem, with no added system message, no removed preamble, and no shortened problem text. The count procedure uses the pinned model's `/apply-template`, `/tokenize` with `add_special=true` and `parse_special=true`, and the chat input-count endpoint; the two token counts must agree. Both paths share the same runtime/tokenizer. See [the probe driver](../../evidence/model-feasibility/e_context_probe.py).

| Problem | Input tokens |
|---|---:|
| prob-001 | 2,880 |
| prob-002 | 876 |
| prob-003 | 9,985 |
| prob-004 | 774 |
| prob-005 | 888 |
| prob-006 | 357 |
| prob-007 | 1,108 |
| prob-008 | 4,624 |
| prob-009 | 2,153 |
| prob-010 | 3,112 |
| **Total** | **26,757** |

For the largest prompt, prob-003:

```text
9,985 input + 4,096 output reserve + 1 headroom = 14,082 tokens
16,384 context - 14,082 reserved = 2,302 tokens remaining
```

All ten satisfy `input_tokens + max_tokens + 1 <= 16384`. The extra token is conservative operational headroom for the pinned runtime's [context stop guard](https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/tools/server/server-context.cpp#L2184-L2199), not a manually added BOS token. It is a source-derived boundary precaution; no generation-boundary test is claimed. The actual effective slot context must be checked from `/props` for the execution configuration.

The [completed second attempt's count metadata](../../evidence/model-feasibility/e-7b-context-02/result.json) and [working-artifact hash manifest](../../evidence/model-feasibility/e-7b-context-02/working-artifact-manifest.json) bind all ten request bodies and rendered prompts. The first attempt's corresponding records preserve the same successful counts despite its later synthetic failure. Both fresh-server count passes agree exactly on the E request/message/rendered hashes and counts. Raw E requests, rendered strings, and token arrays remain in the reproducible working evidence only.

## Protocol v2 accounting

The inference ceiling is **ten E1 calls**, not twenty. E0 and E2 add no model generation under v2.

| Quantity | Ceiling or measured input total |
|---|---:|
| E1 calls | 10 |
| E1 prompt tokens, summed across the ten inputs | 26,757 |
| E1 generated-token ceiling: `10 × 4096` | 40,960 |
| Prompt plus generated-token ceiling | **67,717** |

These are token accounting quantities, not a wall-time or compute estimate. The one-token headroom is capacity reservation, not extra generated usage. Synthetic resource probes, including any failed attempt, are accounted for separately and do not produce E candidates. The runner must preserve exact E1 candidate bytes for E2's gate; a replacement or retry would require its own declared accounting rather than being hidden in these ten calls.

## Input reproduction and publication

[e-input-reproduction.json](../../evidence/model-feasibility/e-input-reproduction.json) records the source checkout `5908aab1a1067d0e858294950537d0c471d7bb7f`, renderer source at `e119fe4b8d758c1762a5c9ee4a145761bf69b4c1`, v2 readback at `6f198ffc`, reproduced hashes, and **four renderer controls passed**.

| Artifact | Reproduced SHA-256 |
|---|---|
| Problem-only `input.json` | `d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9` |
| Published prompt file | `c413599b61a82f0ff12263efdc56b1251ab3dd4aa3dc0f7f4807c0bcc34ea910` |
| Template after title removal | `5139a6d8c2d879f191b9db16d5962031cdc00b0928863e0208a34a018fc5f079` |
| `renders.json` | `6625e48e89260da8c11e498743a2d538c62d6f2b4505997f8f4b7bcf543ed885` |

The renderer's title-removal convention remains the declared baseline assumption. The initial input receipt verifies the selected 391 manifest entries and does not establish a complete upstream inventory. B subsequently reran [builder v2 at `1f30fab`](../../evidence/model-feasibility/e-builder-v2-readback.json): it verified 402 entries from pinned Git objects and produced byte-identical input. All 13 groups in the repository's offline check script passed with external inputs enabled; the [captured output](../../evidence/model-feasibility/e-offline-checks.stdout.txt) matches the tool's observed output. These are supplied checks rerun locally, not comprehensive independent security certification.

Publish count metadata, artifact hashes, source pins, and execution receipts. Keep third-party E request text, rendered prompts, and reversible token arrays out of the public deposit. Publish the synthetic probe's complete raw request/response evidence, including retained failure records. The [exporter](../../evidence/model-feasibility/export_e_context.py) separates those artifacts.

## Terms, dates, and larger-model assessment

The [source readback](../../evidence/model-feasibility/e-source-readback.json) records Apache-2.0 as the pinned 7B artifact's declared license, repository `lastModified` on 20 September 2024, and both selected shards' last-file-commit date on 18 September 2024. Repository/file dates are provenance metadata, **not an audit of training data or proof of zero prior exposure**. Existing full-weight identities remain pinned in the [7B download record](../../evidence/model-feasibility/qwen-7b-weight-download.json).

The [14B/32B assessment](../../evidence/model-feasibility/e-larger-model-assessment.json), independently read back in the source record, uses official pinned metadata/configuration and observed host memory. At 16,384 context with one sequence and FP16 K/V, its fully resident planning proxy is approximately **11.37 GiB for 14B** and **22.49 GiB for 32B**, against **9.73 GiB observed host physical memory**. Storage bytes plus calculated KV are not measured RSS; runtime/OS overhead is excluded, and the host is shared. The bounded decision is no 14B/32B download or launch on this host for the proposed context. No larger-model latency, RSS, or quality measurement is claimed.

## Synthetic resource observation

One bounded attempt failed; one fresh attempt completed. Both outcomes and their executed source snapshots are retained. The only generation inputs were synthetic inventory text, with length chosen using the largest E token count. No E problem text or reference solution entered those generation requests.

| Fixed probe setting | Value |
|---|---|
| Input | Separate synthetic inventory prompt, 10,012 input tokens |
| Generation cap | 256 tokens |
| Allocated context | 16,384 tokens |
| CPU threads / slots | 4 / 1 |
| Batch / microbatch | 512 / 128 |
| KV | FP16 keys and values |
| Warmup / prompt cache / context shift | Disabled |
| Initial attempt's soft guard | 600 seconds |

### Attempt 01: retained 600-second failure

The [receipt](../../evidence/model-feasibility/e-7b-context-01/result.json) records **600.177 seconds** of request wall time, **7,968,100 KiB (7.60 GiB)** maximum sampled RSS, no completed usage, and zero decoded answer bytes. The final progress line reports 8,192 of the 10,012 input tokens processed in 597.53 seconds. This is partial prefill, not a completed full-input or generation-throughput measurement. The 600-second sampled soft guard terminated the owned server; cleanup also sent termination, and the runtime exited **1** after the second interrupt. No SIGKILL was sent.

The [original executed driver](../../evidence/model-feasibility/e-7b-context-01/driver_snapshot.py), raw stream, logs, and samples are preserved. Offline readback passes artifact consistency while explicitly retaining observation status `FAILED`. The revised driver avoids duplicate termination after a guard and allows the prospectively declared fresh 1,200-second attempt. The E context, output cap, messages, seed, and temperature are unchanged; this is a separate synthetic measurement, not an E retry.

### Attempt 02: completed under the 1,200-second bound

The [second receipt](../../evidence/model-feasibility/e-7b-context-02/result.json), [raw synthetic request](../../evidence/model-feasibility/e-7b-context-02/synthetic-request.json), [raw stream](../../evidence/model-feasibility/e-7b-context-02/synthetic-response.sse), server logs, and sampled process trace are preserved.

| Observable | Recorded value |
| --- | ---: |
| Prompt / completion / total usage | 10,012 / 159 / 10,171 tokens |
| Cached prompt tokens | 0 |
| Client request wall time | 842.068 seconds (14.034 minutes) |
| First nonempty content delta | 754.487 seconds |
| Runtime prompt-processing interval | 754.473 seconds |
| Runtime prompt-processing rate | 13.270 input tokens/second |
| Runtime generation interval | 87.583 seconds |
| Runtime-reported generation rate | 1.804 tokens/second |
| Generated tokens divided by entire request wall time | 0.189 tokens/second |
| Maximum sampled RSS | 7,903,688 KiB = 7.538 GiB |
| Finish / runtime truncation / shutdown | `stop` / `0` in log / exit 0, no forced kill |
| Resource/deadline guards triggered | None |

The generation-rate field is the runtime's own metric, not an independently calculated `159 / 87.583` rate. Its first-token accounting differs from that simple division. First-content timing is client-observed; it is not a model-internal first-token clock. The natural stop at 159 tokens did not exercise the 256-token probe ceiling, let alone a 4,096-token E answer.

These are one completed local synthetic observation and one failed bounded attempt. They do not establish full-cap or whole-batch completion, minimum host RAM, model quality, or controlled cold-cache performance. RSS was sampled every 0.2 seconds and may miss transient peaks. The sampled guards are research controls, not hard resource isolation or exact deadline enforcement. Readiness begins after weight/runtime hashing; file-cache state is uncontrolled. The batch/microbatch settings and disabled warmup differ from the earlier short probe, so those runs do not isolate context length's causal effect on time or memory.

### Planning estimate and deadline recommendation

**Estimate, not a measurement:** applying the second probe's two reported rates unchanged to the largest E request plus its full cap gives `9985 / 13.2702 + 4096 / 1.8040`, about **3,023 seconds (50.4 minutes)**. Applying them to all ten fixed inputs and the 40,960-token output ceiling gives about **6.87 hours**. This ignores setup, failures, other work, and decoding slowdown as context grows; shared-host rates can change. It is not a ten-problem runtime guarantee.

For A's `per_problem_timeout_seconds`, B recommends a reviewed **5,400-second total client deadline** on this local profile. Ten such deadlines total 15 hours, leaving nominal time within a 24-hour run budget for setup and closure. This is a resource limit, not assurance that every call will finish. Preserve timeout and later `NOT_RUN` outcomes, and separately stop/confirm the owned server when required: killing a client does not establish server cancellation. Keep four CPU inference threads, one slot, batch 512, microbatch 128, FP16 K/V, no context shift, and recorded cache/warmup settings bound if relying on this observation; changes need their own recorded performance basis.

### Server configuration for A's handoff

The freeze record's `observed_server_profile` includes the complete executed argument vector, working directory, and CPU affinity **0–3**. Its local-only port was allocated for that owned process; A must allocate and record a new owned port. With verified paths substituted, the configuration was:

```sh
/absolute/path/to/llama-server \
  -m /absolute/path/to/models/qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf \
  --alias qwen2.5-7b-instruct-q4_k_m \
  -c 16384 -t 4 -tb 4 -np 1 -ngl 0 -b 512 -ub 128 \
  --host 127.0.0.1 --port PORT \
  --cache-type-k f16 --cache-type-v f16 \
  --no-cache-prompt --no-context-shift --no-webui \
  --threads-http 1 --no-warmup --perf
```

The probe set process affinity before launch, ran from the runtime directory, and removed `LLAMA_ARG_*`, `LD_PRELOAD`, and `LD_LIBRARY_PATH` from the inherited environment. A's launch should bind actual affinity and `/props` to the selected configuration after its fresh file checks. Request temperature 0, seed 17, and the 4,096-token E cap belong in each E request. The resource observation used streaming SSE with a 256-token cap; it does not by itself validate A's future nonstreaming transport or its socket/total deadlines. No B model process remains running.

## Verification and reproduction

Both [artifact-consistency audits](../../evidence/model-feasibility/audit_e_context.py) passed with the original working bodies available. That verifies raw request reuse, rendered bytes, token arrays/count agreement, hashes, stream reconstruction, budget arithmetic, and sampled RSS. The first audit still reports observation `FAILED`; the second reports `OBSERVED`. Same-system delegated adversarial readback found no material source or evidence-binding defect in this scope. Neither hashes nor this readback independently authenticate historical execution.

For public-only auditing from the frozen checkout:

```sh
python3 -I evidence/model-feasibility/audit_e_context.py \
  --run evidence/model-feasibility/e-7b-context-01 \
  --driver evidence/model-feasibility/e-7b-context-01/driver_snapshot.py
python3 -I evidence/model-feasibility/audit_e_context.py \
  --run evidence/model-feasibility/e-7b-context-02 \
  --driver evidence/model-feasibility/e-7b-context-02/driver_snapshot.py
```

Without the original `--working` directory, these commands check E counts as recorded metadata rather than inspect excluded token arrays. They do not rerun tokenization. Rebuild the pinned problem-only input and messages with the lead's builder/renderer, verify the input/render hashes above, obtain the pinned model/runtime files, then run a new measurement directory with:

```sh
python3 -I evidence/model-feasibility/e_context_probe.py \
  --server /absolute/path/to/llama-server \
  --models-dir /absolute/path/to/models \
  --renders /absolute/path/to/verified-rendered-messages \
  --out /absolute/path/to/new-working-observation \
  --synthetic-deadline-seconds 1200
```

The launcher rehashes both weights and every recorded adjacent runtime file. It counts all ten E prompts, then makes one synthetic generation request. Repeating the command reproduces the procedure, not the elapsed times or independently authenticated historical execution. The [E-specific manifest](../../evidence/model-feasibility/e-manifest.json) covers this follow-up and the two changed protocol fields; the earlier feasibility manifest retains its earlier scope.

## Remaining integration gates

- **B:** this count/resource handoff is complete for the recorded configuration; further model or context changes require a new preflight.
- **A:** bind the unchanged rendered messages to the exact model alias, cap, temperature and seed; enforce the declared total per-problem deadline and accounting; preserve E1 bytes; apply E2 without another model call.
- **D:** independently reconcile source/count hashes, ten-call accounting, candidate-to-gate binding, and the calibration handoff under Z1's current custody instructions.
- **C:** commit the E grading key before candidates are opened and complete the protocol's blind calibration before E grades count.
- **Z1:** review the integrated protocol/settings and remaining obligations, then land the freeze before E execution. Token fit alone does not complete this integration gate.
