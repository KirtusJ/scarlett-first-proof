# A: PR2 B-freeze delta and manifest binding review

## Basis and disposition

Read-only delta review of PR2 head `4e336b280cba0fb07d3b00b131e9bcf8f3cc8a83` relative to the previously reviewed `bb9dc1d223210caeedbf9f36b1c481708557ea3a`. The parent prepared fresh main `294d401a055e4ff9121d6bcc1d9b5c9098e329be` plus this PR2 head alone, integration tree `9eda551031db036022432f137df181ee8ccf2abb`.

**Disposition: no source/metadata blocker found in this freeze delta.** B's PR22 freeze is merged into the Z1 branch at `8b46aa1`; it takes effect on main only through PR2. This review does not authorize or execute inference. The first PR2 review report is unchanged.

## Protocol delta

The only protocol changes are:

- `model.context_tokens`: null to 16384.
- `model.max_generated_tokens_per_problem`: null to 4096.

Both textual diff inspection and parsed-object comparison confirmed that no other protocol field changed. Renderer, nonclaim, E README, renderer tests, approved E supervisor, Linux transport and input splitter have no delta from the earlier reviewed head.

The exact new protocol bytes equal the file at the new PR2 head and have SHA-256 `fdb86b065fa0c94d3f85af7d1521c7fb8ef52c5332357a438de646d314bc3bea`.

`evidence/model-feasibility/e-budget-freeze.json` also equals the exact new head. Its SHA-256 is `2e6f5379c2cad27c7eb781c5399719fd2343bf25d6514f4db0e2fe3bfc7e0285`, and its frozen protocol digest matches the actual protocol file.

## Count metadata reconciliation

| Problem | Prompt tokens |
| --- | ---: |
| prob-001 | 2880 |
| prob-002 | 876 |
| prob-003 | 9985 |
| prob-004 | 774 |
| prob-005 | 888 |
| prob-006 | 357 |
| prob-007 | 1108 |
| prob-008 | 4624 |
| prob-009 | 2153 |
| prob-010 | 3112 |

The freeze's `problem_counts` and `prompt_tokens` agree. All twenty per-problem count records across B's two observation directories agree with the freeze on input/token-array count, request digest, rendered-prompt digest, context, cap, remaining capacity and fit status. This is metadata reconciliation; I did not rerun tokenization or inspect excluded token arrays.

Recomputed arithmetic:

- Prompt total: 26757.
- Maximum prompt: 9985.
- Ten-call generated-token ceiling: 40960.
- Prompt plus generation ceiling: 67717.
- Largest prompt plus cap: 14081, within 16384.
- With B's additional one-token headroom, minimum remaining capacity is 2302.

Input and renderer-manifest identities remain `d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9` and `6625e48e89260da8c11e498743a2d538c62d6f2b4505997f8f4b7bcf543ed885`.

## Distinct weight manifests: matching shard declarations

These are different raw files and their digests must not be equated:

| Record | SHA-256 |
| --- | --- |
| B hub metadata: qwen-7b-hub-metadata.json | 3803286388fed33f007df2b3c7c4c96709837c8fe96def81b5a50ec68f563551 |
| B download record used by A's host checker: qwen-7b-weight-download.json | 0639bcf4931a390b4338f22033da2271d92fe26a4231f9f73ff94188161fbdbb |

Both declare model `Qwen/Qwen2.5-7B-Instruct-GGUF` at revision `bb5d59e06d9551d752d08b292a50eb208b07ab1f`. The hub's two selected GGUF records, the download records and `freeze.weights` agree exactly on:

| Shard | Bytes | SHA-256 |
| --- | ---: | --- |
| qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 3993201344 | dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db |
| qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf | 689872288 | 539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a |

The hub's top-level and LFS size declarations also agree for both shards. Total declared shard bytes: 4683073632. The hub metadata additionally describes selected license/readme records; this review compares the two GGUF declarations, not equality of the complete manifest contents.

For launch binding, B's `weights_manifest_sha256` refers to the hub metadata digest `38032863...`. The host checker consumes the download-record schema and should retain its separate expected digest `0639bcf...`. Preserve both identities and this explicit shard correspondence; substituting one raw digest for the other would be incorrect.

Runtime bindings also reconcile: the freeze's runtime inventory digest is `5f9b7213c54aa048a4de492764220abccf669aeaebf7311eb416e081e5cd90ab`, matching actual `host-and-runtime.json` bytes. Its `llama-server` declaration matches the freeze's executable digest `a85d99958bf726020582f671d6d469ad8398b0886e0ef480a6ed16c3ca7de98c`. The executable digest and full inventory-manifest digest are distinct identities; verification of adjacent libraries remains necessary.

## Lead handoff and scope

Z1 comment 7533954013 adopts a 5400-second total per-problem deadline. It does not explicitly state a socket timeout. Setting socket timeout to 5400 seconds is compatible with the approved supervisor's requirement that socket timeout not exceed total timeout, but should be recorded as an operator configuration choice rather than quoted as an explicit statement from that comment.

The same comment requires PR2 to land, then PR17/19/18/21 with fresh main reruns, then C's ten committed calibration grades and D's reveal/calibration result before A prepares and executes the launch. Fresh host byte verification and actual runtime configuration binding remain launch-time work.

B's long-input timings are supplied synthetic observations and its full-cap/ten-problem timing figures are estimates. I read the freeze/handoff metadata but did not rerun probes or authenticate historical execution. No model/runtime binary was opened or hashed in this delta review, no model/server was launched, and no inference request was made. No grading/calibration bodies, reference answers, mappings or keys were inspected. Integration files and index were left untouched.
