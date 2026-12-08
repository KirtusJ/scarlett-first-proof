# E renderer and calibration-source audit — Director D

This audit verifies the draft renderer and published calibration source arithmetic. It contains **no model inference, E output, C calibration result or independent mathematical grade**. Executed evidence is retained at its original pin; later source readbacks identify exactly which observations still apply.

## Executed renderer checks

At `e119fe4b8d758c1762a5c9ee4a145761bf69b4c1`, `audit_renderer.py` executed the unchanged producer renderer and its four controls. All four tests actually ran with zero skips; the raw stderr records that count. D separately rebuilt and compared the **complete serialized request bytes** for every one of the ten problems, and checked the actual written message schema/digest and the complete rendering receipt. All ten comparisons passed. `renderer-replay/report.json` binds the invoked source hashes, command, exit status, runtime and actual streams.

| Artifact | Bytes / SHA-256 |
|---|---|
| Authentic Batch 3 input | 78,743 bytes; `d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9` |
| Downloaded source prompt | 575 bytes; `c413599b61a82f0ff12263efdc56b1251ab3dd4aa3dc0f7f4807c0bcc34ea910` |
| Prompt template | `5139a6d8c2d879f191b9db16d5962031cdc00b0928863e0208a34a018fc5f079` |
| Complete renders receipt | `6625e48e89260da8c11e498743a2d538c62d6f2b4505997f8f4b7bcf543ed885` |
| Fixed nonclaim | `dd7755673d82b12e235a206b8f4ffdfa2d8fecdc99e5b790eb27b0acd653e544` |

The source prompt was fetched from the exact URL retained in `prompt-download.json`; that record identifies the response and digest. The renderer removes **28 LF-normalized characters**, comprising the 26-character title and two line feeds. Its original README said 27. Z1 adopted the correction at `2f8e22ed075a0cde62fd52d932b2c21b43711203`. Whether the external organizer's baseline includes that title remains an assumption, not a verified equivalence.

The API payload contains one user message. Runtime chat-template/default-system behavior is a separate obligation for B/A. `renders.json` alone does not bind renderer/protocol source; D's outer execution report supplies those hashes. The renderer's missing general duplicate/path-ID checks are a conditional source risk for different inputs; this exact pinned input has ten expected safe IDs. No malformed input escaped its digest pin in this audit.

## Calibration numbers and selection

`audit_calibration.py` reads selected submission bytes and explicit correctness scores from canonical upstream Git objects at `5908aab1a1067d0e858294950537d0c471d7bb7f`, separately checks the clean checkout bytes, and computes exact rational means before decimal rounding. A second implementation independently reconciled the same records. The public records are `calibration-aggregate.json` and `calibration-independent-readback.json`.

- All ten selected submission hashes match.
- Twenty-six explicit numeric correctness records support all ten declared rounded means.
- Eight decisive sign requirements agree with the underlying means; two items are record-only.
- The selection is reproduced with unpadded decimal problem numbers, UTF-8 and unsigned big-endian SHA-256 interpretation.
- Changing only the retry label would reuse four already selected items. Z1's later rule now excludes every already graded item.

The originally audited calibration file has SHA-256 `100a7096e3dabc0c3ce3fc7fed2f13e19dfdccfcf78519b9fa83094e68725994`. The later corrected selection file has SHA-256 `ba1f1f4944a8cee575b651aa062f7c85a82b178f6309006ba9e1fdeeacb3a4af`; its item array is unchanged. The earlier aggregate's `selection_encoding_explicit_in_protocol: false` describes its actual original pin, not the corrected document. Original reports are not relabelled as later executions.

Detailed item identities, expected scores and review paths are excluded from this public aggregate. Both full numeric reports are retained inside the encrypted custody artifact in `../blind-calibration/package-v1/`, with their digests verified by an actual authenticated readback. This preserves the calibration mapping boundary while making the source audit recoverable after the permitted reveal.

## E v2 and date interpretation

`v2-delta.json` compares `e119fe4` with `0dd77f1b7b3b81713ba69e98a73e666f3f87807c`. Renderer, nonclaim, four tests and then-current calibration bytes are identical; the input/prompt/template fields read by the renderer are identical. The earlier executions therefore cover those unchanged bytes. **D did not execute v2's supervisor or release gate in this audit.**

E v2 plans ten E1 calls. E2 filters the same sealed candidates and E0 uses a fixed nonclaim, adding no model calls. C grades the ten candidates and the nonclaim once. The local S1/S2 screen is not an organizer prize rule. With a closed gate and a zero-grade nonclaim, E2 and E0 both score zero and carry zero proof coverage; passing such a screen alone demonstrates no gate discrimination. This follows the adopted v2 design, conditional on the actual nonclaim grade and observed gate outputs.

`model-date-observation.json` records an independent primary Hugging Face API readback for Qwen2.5-7B-Instruct-GGUF revision `bb5d59e06d9551d752d08b292a50eb208b07ab1f`. Its September 2024 repository metadata and LFS identities agree with B's deposited response. The [Batch 3 primary report](https://hexagonmath.org/pdf/2610.00244v1), dated October 14, 2026, describes unpublished problems and controlled evaluation preparation (methods §2.1 and limitations §7). This supports a temporal-provenance argument. It does not inspect the training corpus, prove historical secrecy, attest the weights actually loaded, or verify no-retrieval runtime behavior. Any contamination-exclusion claim remains conditional on those separate facts; no contamination is alleged by this audit.

## Current handoff limits

The audited draft leaves context/output caps null. B's later committed freeze, A's actual launch/weight hashes, complete call/failure/token ledger and runtime receipts remain separately reviewable evidence. C's now-published E-specific key and D's actual ten-item calibration package are bound in `../blind-calibration/`; prior graph-key or twenty-output proposals cannot substitute for them. No statement here promotes proposed settings, synthetic controls or a source review into an observed live E run.
