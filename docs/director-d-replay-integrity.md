# Director D: seven-call replay integrity and resource accounting

## Disposition and basis

**The deposited records reconcile at evidence-only commit [7453be60a3c38e43b75c3498638d4382cf05ab71](https://github.com/KirtusJ/scarlett-first-proof/tree/7453be60a3c38e43b75c3498638d4382cf05ab71/cases/unique-matching/comparison).** Exact request settings, same initial prompt, draft/feedback handoffs, allocated caps, reported counters, and the three final LaTeX byte sequences passed Director D's independent offline check. No new model inference was performed.

G1 assigned this scope in [the rendezvous](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7531910626) and supplied [the evidence pin](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7531980296). D's development base is 3d30a2e; the audited deposit is the later immutable 7453be6 commit. The assessment is about represented records. Historical execution authentication, total compute, and mathematical correctness have separate limits below.

Evidence: [machine-readable audit](../evidence/director-d/comparison-audit.json), [executed command receipt](../evidence/director-d/execution-receipt.json), [independent arithmetic readback](../evidence/director-d/independent-accounting-review.json), and [controlled mutations](../evidence/director-d/control-results.json).

## Recomputed accounting

All token counts below are provider-reported counters independently cross-reconciled and summed from the seven deposited response objects. Prompt totals include cached prompt tokens; the cache column is a subset of the prompt column.

| Arm | Calls | Generation ceiling | Prompt | Cached prompt | Generated | Prompt + generated | Recorded client request seconds | Reported server processing seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| One-shot | 1 | 1,200 | 133 | 0 | 1,200 | 1,333 | 71.093 | 71.071457 |
| Ordinary revision | 3 | 1,200 | 1,238 | 151 | 1,156 | 2,394 | 92.358 | 92.315220 |
| ACR | 3 | 1,200 | 1,263 | 151 | 1,078 | 2,341 | 108.072 | 108.033549 |
| Total | 7 | 3,600 | 2,634 | 302 | 3,434 | 6,068 | 271.523 | 271.420226 |

Reported newly evaluated prompt counts are 133 / 1,087 / 1,112, totaling 2,332. These reconcile as prompt counts minus cached counts, and also match the server's prompt_n values. Generation counts match predicted_n. The server's generation-rate fields numerically use predicted_n minus one; that rate convention does not change the completion-token totals.

| Arm/stage | Cap | Generated | Unused cap | Finish | Recorded client seconds |
| --- | ---: | ---: | ---: | --- | ---: |
| One-shot answer | 1,200 | 1,200 | 0 | length | 71.093 |
| Ordinary draft | 300 | 300 | 0 | length | 19.074 |
| Ordinary feedback | 250 | 250 | 0 | length | 19.765 |
| Ordinary answer | 650 | 606 | 44 | stop | 53.519 |
| ACR draft | 300 | 300 | 0 | length | 24.402 |
| ACR feedback | 250 | 250 | 0 | length | 29.606 |
| ACR answer | 650 | 528 | 122 | stop | 54.064 |

Five recorded length finishes coincide with the exact allocated cap. Both revision finals stop below 650. The truncated intermediate contents are retained in their next requests, with no silent tail repair. Every reported prompt count plus its requested generation ceiling fits within the declared 2,048-token context. This arithmetic check does not independently observe the effective server configuration.

Equal per-arm generation ceilings are supported. Equal actual generation, equal input processing, equal request duration, and equal total compute are not supported. Nonzero cache counters show reuse within revision arms. The recorded client intervals measure HTTP calls; server prompt/generation intervals omit other work. Startup, model loading, weight hashing, shutdown, complete experiment wall time, process CPU consumption and monetary cost are not measured by the summed request intervals.

## Handoffs and final files

D reconstructed the expected requests independently, without importing the producer's prompt or audit functions. Each request matches the announced model alias, numeric zero temperature, seed 17, exact stage cap and sole user message. The three initial prompt strings match. The ordinary and ACR draft strings are also equal as an observation; deterministic equality was not imposed as an additional experimental requirement.

Each feedback request contains that arm's complete deposited draft. Each final request contains that same draft and its complete corresponding feedback, followed by its fixed revision instruction. Wrong-arm feedback substitution is rejected by both the deposited checker and D's checker.

The final reconstruction is: fixed UTF-8 prefix + decoded answer message content + fixed suffix. The answer text receives no stripping, fence removal or editing. All three reconstructions equal the deposited final files and their declared SHA-256 values:

| Final | Bytes | SHA-256 |
| --- | ---: | --- |
| One-shot | 4,126 | 517b60a6cc6abbc81c9ea5e4271398a91dce2db2bbc9af3064d00d838ea330a8 |
| Ordinary | 2,019 | ced03ed43b5dc032ba0c7b256c1db6debddeff241df2510e1f5624f0f1e974d9 |
| ACR | 1,956 | 393778dab9579d0b8a916017ee60711de5dce2da29a3224883b7c42316972408 |

The shared problem is ASCII-decoded and stripped of leading/trailing whitespace by the frozen producer. Original file bytes and the resulting request strings are separately identified. The response artifacts are JSON objects parsed and reserialized by the producer; original HTTP wire bytes and headers were not deposited. The exact-content result therefore concerns decoded message text and resulting file bytes.

## Controlled checker findings

**9/9 finite expectations passed:** one unchanged positive case and eight deliberately inconsistent copies. No frozen Git object or historical evidence file was changed.

| Disposable case | Deposited checker | D's checker |
| --- | --- | --- |
| Unchanged deposit | Accepts | Accepts |
| Wrong-arm feedback handoff | Rejects | Rejects |
| Different final file with its local digest recomputed | Rejects | Rejects |
| Incorrect response total_tokens | Accepts | Rejects |
| Negative completion count copied into the usage summary | Accepts | Rejects |
| Timing generation count disagrees with usage | Accepts | Rejects |
| Extra unindexed request/response pair | Accepts | Rejects |
| Negative recorded client duration | Accepts | Rejects |
| Boolean false used for numeric zero temperature | Accepts | Rejects |

The last six cases demonstrate narrower coverage in the existing checker. They are not discrepancies found in the deposited run and do not allege historical alteration. D's follow-up checker adds typed nonnegative counter checks, counter-sum reconciliation, timing-counter reconciliation, exact inventory checks, duration checks, and explicit rejection of boolean settings masquerading as integers. A source review found the boolean-temperature gap in D's first implementation; it was repaired and the final source and all results rerun. Earlier D source/results remain under the history directory.

The original checker prints draft equality but does not make it a condition of PASS. The current drafts are equal. This reporting detail does not by itself violate G1's requirement of a shared initial prompt.

## Missing observables and claim boundaries

The seven request/response pairs have seven distinct recorded response IDs and exactly the expected file inventory. This establishes seven represented calls. It cannot prove that no other inference, retry, hidden interaction or unrecorded attempt occurred.

The declared GGUF digest and response fingerprint agree with the frozen expected values. The inspected producer would hash weights and start a new server per arm if that code executed. The deposit lacks server logs, an independently observed weight-file measurement, an executable digest, complete actual process-command/environment receipts, and authenticated source-to-run provenance. D did not download weights or re-execute historical inference to fill those gaps.

There was no independent tokenizer replay. Token counts and server timings remain provider reports. D and the delegated arithmetic reader independently recomputed consistency over the same sources, rather than providing an independent experimental replication. C/G1 own mathematical assessment; this audit makes no correctness or treatment-effect claim. A passing document or a consistent trace is not a theorem certificate.

## Replay and handoff

From a checkout containing these D files, fetch the evidence commit if necessary:

    git fetch origin 7453be60a3c38e43b75c3498638d4382cf05ab71
    python -B evidence/director-d/audit_comparison.py --repo . --commit 7453be60a3c38e43b75c3498638d4382cf05ab71 --output /tmp/director-d-fresh-audit.json
    python -B evidence/director-d/verify_controls.py --repo . --commit 7453be60a3c38e43b75c3498638d4382cf05ab71 --output /tmp/director-d-fresh-controls.json

Use new output paths; existing outputs are refused. Python 3.11+ and Git suffice. The audit reads immutable Git blobs; current worktree modifications cannot silently replace its inputs. Controls construct disposable copies and run the inspected original checker there. No inference, network endpoint, paid service or guest boot is invoked by these commands.

**Next owner: G1**, for reconciliation/publication and a decision on promoting the extra checks into the original audit. D retains the subsequent assignment to specify and verify request-to-tool-to-final trace links for the executable-review experiment. That work will have its own pinned evidence and receipt.
