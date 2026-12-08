# Director A: local E host preparation

Both Qwen weight shards and all 39 named runtime entries matched B's pinned manifests in the actual local observation. This preparation starts no runtime process, makes no model call and produces no E answer.

## Actual observation

`host-observation-01/run.json` contains the per-file measurements; its SHA-256 is `baa29d27aca0aa26765dc8ad7fbd447123b9c57f9dcf8ee6607fba79f778cf86`. The parent execution receipt and exact stdout/stderr are beside it. The checker exited 0 / `VERIFIED`, with no reported errors, after reading 4,683,073,632 bytes across the two GGUF shards. It also read every one of the 39 runtime manifest entries, including contained library aliases. `llama-server` matched `a85d99958bf726020582f671d6d469ad8398b0886e0ef480a6ed16c3ca7de98c`.

The existing B files were reused read only. Nothing was downloaded, copied into a second model inventory, chmodded or executed. The raw manifests were captured unchanged and pinned before binary reads:

| Inventory | Exact manifest SHA-256 |
| --- | --- |
| Qwen 7B weights | `0639bcf4931a390b4338f22033da2271d92fe26a4231f9f73ff94188161fbdbb` |
| Host/runtime declarations | `5f9b7213c54aa048a4de492764220abccf669aeaebf7311eb416e081e5cd90ab` |

This measures listed local bytes at observation time. It does not verify an unlisted directory entry, independently authenticate the upstream archive, establish what a later process loads, or prove model capacity. Hashing may warm the cache. Memory and disk values in the receipt are observations of a shared host, not capacity reservations or a cold-cache benchmark.

## Checker and controls

The separate standard-library checker is under `harness/e_host_preflight/`; the already approved E supervisor at `91d7ef8a2d324baac6a3cccc7ef48ed9a8de5e00` was not changed. Its full invocation and receipt contract are in the harness README.

Final `check.py` SHA-256: `208d5137027ee84bb81d357633c9be0cf60f1a29cf01ea96f031e5e61a2689c0`.

Final `test_check.py` SHA-256: `a5664743a1907d5a4ec5c958e3b3a64c5ff84841d334126051be6ebde274658a`.

`controls-02.*` preserves the executed corrected-source run: 9 test methods passed, exit 0, with unchanged before/after source hashes. The independent controls exercise real CLI invocations with synthetic files, exact manifest pins, streamed byte mismatches, strict JSON/count/name validation, contained runtime aliases, escaping aliases, symlinked manifests and no overwrite. A deterministic in-process control replaces a runtime alias target's containing directory during hashing. The old descriptor's stats/hash and alias metadata remain unchanged, but reopening the target observes a different inode; the checker rejects it as `IDENTITY_CHANGED`. The earlier implementation was not run against this control, so this is not presented as a demonstrated historical false acceptance.

`controls-01.*` retains the initial 7-method run against earlier source hashes. It is development history, not validation of the final checker. `source-review.json` records the independent source review and its limits. Neither review nor synthetic controls constitute a lead merge approval or model evidence.

Run the current controls from the repository root:

```sh
python3 -B harness/e_host_preflight/test_check.py
```

## Exact render preparation

`render-preparation.json`, its stdout/stderr and `renders.json` retain a separate actual invocation of Z1's unchanged renderer from protocol commit `0dd77f1b7b3b81713ba69e98a73e666f3f87807c`. It rendered all ten E messages from the pinned Batch 3 input and pinned public prompt. The complete manifest matched `6625e48e89260da8c11e498743a2d538c62d6f2b4505997f8f4b7bcf543ed885`, and each generated message matched its declared hash. This preparation makes no tokenization or inference claim. Original problem/prompt bodies are not duplicated in these metadata artifacts.

## Launch remains pending

`launch-plan.json` is deliberately marked `PROPOSED_NOT_A_RUNNABLE_LAUNCH`; its schema is not accepted by the E supervisor. It tracks C's E-key commitment, D's calibration-package handoff, the merged supervisor, B's measured context proposal and prospective client settings. The 3,600-second socket timeout matches the proposed total client deadline so a nonstreaming long prefill is not accidentally cut off by the transport's 30-second default. These settings remain a plan, not B's frozen runtime contract or measured throughput.

[Z1's latest integration direction](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7533544585) identifies B's reviewed 16,384/4,096 freeze, D's package and C's complete calibration grades before sign release as the remaining prelaunch work. [D has handed off the package](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7533662278); no completed calibration or passed-calibration claim is made here. Only public commitment/coordination metadata was inspected; no calibration submission, private mapping or C grading key was opened by this preparation.

Before actual generation, bind a fresh successful host observation to the reviewed frozen launch, exact server command, owned PID/start identity and observed health/properties. Coordinate one model process with B. This preparatory receipt is not a launch-time process attestation. No live E generation, mathematical result or Batch 4 readiness is claimed.
