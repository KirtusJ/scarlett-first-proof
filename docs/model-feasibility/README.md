# Director B: initial model feasibility

Follow-up: the [exact-request context checker](CONTEXT_PREFLIGHT.md) has ten retained tokenizer/template-only controls for the paused 1.5B executable-review experiment. Its conservative input ceilings are 1,747/1,647 for generation caps 300/400; exact experiment fit remains conditional. This follow-up does not set the separate E experiment's 7B context or generation cap.

**Date:** 8 December 2026. **Base examined:** `3d30a2e3629ab700cffbca85d3840e5268c8328f`. **Commission:** [G1's accepted scope](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7531910626). **Owned paths:** `docs/model-feasibility/` and `evidence/model-feasibility/`.

## Finding

The pinned **Qwen2.5-1.5B-Instruct Q4_K_M** and the official **Qwen2.5-7B-Instruct Q4_K_M** both downloaded, matched their published file digests, loaded in the pinned Linux CPU runtime, answered one synthetic request, and shut down with exit 0. These observations support local acquisition and short-request execution feasibility. They do not establish mathematical quality, a review advantage, long-context behavior or completion of ten research problems within 24 hours.

The larger model is a stronger *published-benchmark candidate*: Qwen reports higher original-model instruction scores for 7B than 1.5B—MATH 75.5 versus 55.2, GSM8K 91.6 versus 73.2, and MMLU-Pro 56.3 versus 32.4. These are publisher reports, not this work's measurements, and are not assigned to the quantized deployment. [Qwen comparative evaluation](https://qwenlm.github.io/blog/qwen2.5-llm/).

Director B selected and executed the feasibility probes. Two same-system delegated inspectors checked primary-source identity/licensing/context information, and a further inspector reviewed the measurement claims. This is not independent external certification. G1's existing proof-comparison prompts and outputs were not used for these probes or changed by this work.

## Identity, terms and delivery

| Field | Pinned baseline | Larger candidate |
| --- | --- | --- |
| Publisher/repository | `Qwen/Qwen2.5-1.5B-Instruct-GGUF` | `Qwen/Qwen2.5-7B-Instruct-GGUF` |
| Revision | `91cad51170dc346986eccefdc2dd33a9da36ead9` | `bb5d59e06d9551d752d08b292a50eb208b07ab1f` |
| Quantization | Q4_K_M | Q4_K_M |
| Published parameter count | 1.54B | 7.61B |
| Downloaded weight bytes | 1,117,320,736 | 4,683,073,632 across two shards |
| Artifact-declared weight terms | Apache License 2.0; Copyright 2024 Alibaba Cloud | Same Apache-2.0 license bytes |
| Delivery observed | Anonymous HTTPS download from the pinned official Hugging Face revision | Same route; both shards downloaded and verified |
| Availability observation | Public, ungated metadata; HTTP 200 full transfer | Public, ungated metadata; HTTP 200 for both full transfers |

Source snapshots: [1.5B hub metadata](../../evidence/model-feasibility/qwen-1_5b-hub-metadata.json), [7B hub metadata](../../evidence/model-feasibility/qwen-7b-hub-metadata.json), [license observations](../../evidence/model-feasibility/license-source-observations.json), and [model-card/config observations](../../evidence/model-feasibility/model-source-observations.json). The metadata response hashes identify what was fetched at the recorded time; volatile API counters can change on a later fetch.

| Downloaded file | Locally verified SHA-256 |
| --- | --- |
| `qwen2.5-1.5b-instruct-q4_k_m.gguf` | `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e` |
| `qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf` | `dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db` |
| `qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf` | `539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a` |

The [1.5B download receipt](../../evidence/model-feasibility/qwen-1_5b-weight-download.json) and [7B download receipt](../../evidence/model-feasibility/qwen-7b-weight-download.json) contain the exact immutable URLs, bytes, observed durations and full-file checksums. The probe recomputed those hashes immediately before loading. The 7B server loaded the two adjacent shards directly from the first shard's path; no merged model artifact was created. That direct split-loading behavior was observed in this runtime, not merely inferred from the card.

The selected code runtime is **llama.cpp b13081**, commit `553923ee5c23e89fcb91efe21be851d75e4bb08f`. The GitHub release is marked **prerelease**. Its Ubuntu x64 CPU archive was 23,838,663 bytes and locally matched published SHA-256 `206fcd594b62718b1d28743e7b1d7a3a410adf82ada73dbc3b24bcf11328fffd`. The executable reported build 13081 and commit `553923ee5`. [Release metadata](../../evidence/model-feasibility/runtime-release-metadata.json), [download receipt](../../evidence/model-feasibility/runtime-download.json), [binary/library identities](../../evidence/model-feasibility/host-and-runtime.json).

The pinned [llama.cpp code license](https://github.com/ggml-org/llama.cpp/blob/553923ee5c23e89fcb91efe21be851d75e4bb08f/LICENSE) declares MIT terms. The model repositories' [pinned Apache-2.0 license](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/blob/bb5d59e06d9551d752d08b292a50eb208b07ab1f/LICENSE) and the runtime's code terms are separate. Distribution requires carrying applicable license and attribution notices; bundled dependencies can have additional notices. These observations identify supplied terms rather than deciding every proposed deployment's legal obligations. No model weights or runtime binaries are included in this change. The repository's own release-license choice remains G1/principal work; these third-party licenses do not grant a license to the harness.

The GGUF cards identify upstream model families, but do not establish the exact original-model revision used in conversion. The original-model configuration revisions in the source observations are architecture references, not claimed conversion provenance.

## Context and resource facts

Both pinned GGUF cards specifically state **32,768-token context and 8,192-token generation**. The 7B card directs readers to non-GGUF models for its 131,072-token YaRN extrapolation. This report therefore does not transfer the broader family/YaRN claim to this GGUF deployment. [Pinned 1.5B card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/91cad51170dc346986eccefdc2dd33a9da36ead9/README.md), [pinned 7B card](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/blob/bb5d59e06d9551d752d08b292a50eb208b07ab1f/README.md).

The actual local probes allocated **2,048 context tokens**, one sequence, FP16 key/value cache, four CPU threads and zero GPU layers. Runtime properties confirmed the allocation. Only 41 prompt tokens and 65/78 completion tokens were reported. Neither the card's full context nor its maximum generation length was exercised. A future problem, instructions, template and carried draft/feedback must fit the selected allocation together.

Hardware observed: Linux x86-64; `/proc/cpuinfo` reported Intel Xeon Platinum 8573C; nine affinity positions were exposed and the probe restricted itself and its server to four. `/proc/meminfo` reported approximately 9.73 GiB total memory. This is a shared virtual host, with no exclusive capacity guarantee. `lscpu` failed because the expected sysfs CPU topology file was absent, and cgroup CPU/memory limits were not exposed at the inspected paths. The exact host observation and these limits are preserved in [host-and-runtime.json](../../evidence/model-feasibility/host-and-runtime.json).

For planning only, the architecture references imply FP16 K/V storage of 28 KiB/token for 1.5B and 56 KiB/token for 7B, using `2 × layers × KV heads × head dimension × 2 bytes`. At 2,048 tokens that is 56/112 MiB; at 32,768 tokens it is 0.875/1.75 GiB. Adding stored weight bytes gives approximate 32K subtotals of 1.92/6.11 GiB **under an all-weights-resident assumption**. These are arithmetic components, not measured RAM requirements, recommended machine sizes or guarantees. They omit repacking, compute buffers, runtime state and OS memory; the observed 7B RSS at only 2K context already exceeded that simple 32K subtotal. GPU memory, concurrency and full-context resource behavior remain untested.

## Observed latency and usage

The [plan](../../evidence/model-feasibility/probe-plan.json) was written before inference. Both models received the same short request about organizing numbered notes. There was one application request per model, temperature 0, seed 17, a 128-token completion cap, prompt caching disabled, and streaming enabled. The selected models produced different-length answers, so this is not an equal-output-length performance comparison.

| Observation | 1.5B Q4_K_M | 7B Q4_K_M |
| --- | ---: | ---: |
| Server ready after process start | 4.056 s | 11.098 s |
| First nonempty text delta at client | 0.552 s | 2.622 s |
| Request wall time through SSE `[DONE]` | 4.358 s | 22.248 s |
| Runtime-reported prompt tokens | 41 | 41 |
| Runtime-reported completion tokens | 65 | 78 |
| Runtime-reported total tokens | 106 | 119 |
| Runtime-reported cached prompt tokens | 0 | 0 |
| Finish reason | `stop` | `stop` |
| Sampled peak server RSS | 1,838,920 KiB / 1.754 GiB | 7,746,432 KiB / 7.388 GiB |
| Server exit code | 0 | 0 |

Primary local records: [1.5B result](../../evidence/model-feasibility/qwen-1_5b-cpu-01/result.json), [7B result](../../evidence/model-feasibility/qwen-7b-cpu-01/result.json), [outer executions](../../evidence/model-feasibility/probe-executions.json), [machine-readable summary](../../evidence/model-feasibility/summary.json). Each directory retains the exact request, raw SSE response, decoded chunks, answer, server properties, stdout/stderr and process samples. Both owned servers stopped without forced killing.

The startup timer begins **after** full weight hashing, which reads the weights and can warm the OS page cache; downloads and hash verification are excluded. Default runtime warmup is retained, and health polling contributes to readiness time. Request time begins immediately before sending the HTTP request to the already-ready loopback server. First-text timing is a client-visible text delta, not an internal first-token clock. The runtime's reported generation rates are retained separately because their denominator differs from end-to-end request time; this table does not present them as independently measured throughput.

RSS samples were read every 50 ms and can miss a peak. Kernel `ru_maxrss` is separately retained, with slightly different readings, rather than silently replacing one counter with the other. Child CPU time covers startup, default warmup, request and shutdown. Usage and internal timings are server reports, not independent retokenization. One request provides no latency distribution, reliability rate or basis for extrapolating to organizer hardware.

The driver's socket timeout is an operation/inactivity timeout, not an end-to-end deadline. The wrapper's 420-second subprocess timeout is also not a hardened process-group supervisor. Neither timeout was reached in these observations. The driver is a research probe, not A's production entry point or a 24-hour scheduling guarantee.

## Quota, cost and unresolved assumptions

| Item | 1.5B | 7B | Consequence |
| --- | --- | --- | --- |
| Direct-download availability | Observed once, full digest verified | Observed for both shards, full digests verified | Does not guarantee future mirror availability or transfer rate. |
| Hugging Face account/rate quota | Not measured | Not measured | No account entitlement, sustained download rate or future 429 behavior is inferred. |
| Local inference concurrency | One slot observed | One slot observed | Multi-request throughput and contention remain untested. |
| Hosted model API quota | No hosted model endpoint selected or called | Same | Provider-specific quotas and account approval remain unknown if that route is later chosen. |
| Per-token API price | Not applicable to this direct local route | Same | A future hosted route needs its own exact model/quantization and current price verification. |
| Host compute/storage/bandwidth price | No invoice or allocation rate observed | Same | No dollar-cost estimate and no claim that compute is free. |
| Long-context and GPU capacity | Untested | Untested | Neither the 32K card limit nor a GPU specification has local acceptance evidence. |
| Proof quality and quantization loss | Not measured here | Not measured here | Published original-model scores do not settle research-proof performance. |
| Exact upstream GGUF conversion revision | Not established | Not established | Preserve the exact downloaded GGUF pin; do not invent a conversion chain. |
| Organizer installation/permitted resources | Not established | Not established | A successful local load is not organizer deployment acceptance. |

No paid provisioning was performed. Availability checks, metadata and full downloads used public artifacts; inference stayed on the loopback interface of the existing host.

## Replay and next owner

Run the offline evidence check without model downloads:

```sh
python -B evidence/model-feasibility/audit.py
```

It compares recorded artifact identities, the stream and reconstructed answer, reported token arithmetic, configured cap/context, latency ordering, RSS arithmetic and stopped-server receipts. It does not authenticate the historical execution, reproduce latency or grade model quality. [Observed audit output](../../evidence/model-feasibility/audit.txt).

For a new live observation, download and verify the archive and weight files at the URLs in the receipts, extract the Linux archive, and run from the repository root with a fresh output directory:

```sh
python evidence/model-feasibility/run_probe.py \
  --server /absolute/path/to/llama-b13081/llama-server \
  --models-dir /absolute/path/to/models \
  --metadata evidence/model-feasibility/qwen-1_5b-hub-metadata.json \
  --label qwen2.5-1.5b-instruct-q4_k_m \
  --out /absolute/path/to/fresh/qwen-1_5b-observation
```

For 7B, keep both shards adjacent, select `qwen-7b-hub-metadata.json`, use the 7B label, and use another fresh output directory. The script verifies weights, copies the plan into the run, binds the actual driver bytes, records one request and stops its server. Use a compatible Linux x86-64 host with four usable affinity positions and sufficient memory; success on other hardware is not assumed.

**Next owner: G1**, to decide whether the 7B candidate warrants a separately frozen quality/comparison run. **Dependency for A:** the tested local route exposes `/v1/chat/completions`, usage and streaming; A owns its entry-point integration and error/timeout contract. B's initial assignment is complete in scope: both candidate identities, terms, delivery/context/resource facts, one observed latency/usage per model, and individual unknowns are deposited. Broader model selection, provisioning, the application and publication remain G1/principal decisions.
