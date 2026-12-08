# A: PR2 Experiment E dependency contract review

## Basis and disposition

Read-only source review of PR2 head `bb9dc1d223210caeedbf9f36b1c481708557ea3a` against fresh main `294d401a055e4ff9121d6bcc1d9b5c9098e329be`. Parent prepared main plus PR2 alone, with integration tree `e32bbaa33ecd564432a133398a0ef0c217e5a456`. This review covers the five E dependency files below and their interface to the already approved supervisor; it is not a review of every file in PR2.

**Disposition: no E dependency source blocker to merging this exact PR2 head.** It supplies the missing renderer/protocol/nonclaim dependency while leaving the approved supervisor, Linux transport and input splitter byte-identical to main. Test execution is owned by the separate verification agent.

## Exact reviewed bytes

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| experiments/e-batch3/protocol.json | 6025 | 655311719f33467144d8ceb18654b4e239926cf86fcabe1c19d8c99948338e46 |
| experiments/e-batch3/render.py | 4012 | b6eacff224f6cb761c8339efc61ac3a2e23786e18973172a17d68b1611c14633 |
| experiments/e-batch3/nonclaim.tex | 214 | dd7755673d82b12e235a206b8f4ffdfa2d8fecdc99e5b790eb27b0acd653e544 |
| experiments/e-batch3/README.md | 7179 | 8765bc84c82d9f7828c95f7e10b7899d876c57f43e8bd36981ecca0599f6ca13 |
| tests/test_e_render.py | 3053 | 3e6abae4827f832d59049fc25a5a3b2f7178f11bd9159d407dda594e384c6a49 |

Every integration file above was compared byte-for-byte to `git show` of the exact PR2 head. Approved code remains unchanged:

- E supervisor SHA-256: `617ac6930b3d22d91955c41edf2383edbca9bf60a8da70b20c44544b38fbb0e3`.
- Linux transport SHA-256: `a4919474d24236403740e719b7ee23844ed4ec59aa797abaed42c0fc85dd20d7`.
- Input splitter SHA-256: `d3e89dc3b896ebf8c9b49425840644f094cf327ac0adf887b746399480f45fcf`.

## Contract findings

The supervisor's literal pins agree with the protocol's input, full prompt, template and nonclaim declarations. The actual renderer and nonclaim bytes match its source/data pins. The E0/E1/E2 arm strings, retrieval restriction, runtime label, v2 revision, temperature 0 and seed 17 also agree. These comparisons were performed by reading the approved supervisor's syntax tree and comparing the resulting literal values; no project code or model was executed by that comparison.

The renderer checks both input digests, removes the exact title and following blank line, verifies the resulting template digest, substitutes each unchanged LaTeX string once, and writes one user message with no system message. Its source is the unchanged digest already required by the approved supervisor. The README's corrected title-removal count is 28 characters (26 title characters plus two line feeds).

The v2 protocol defines ten E1 calls, E2 filtering those same sealed candidates without another model call, and E0 as a constant nonclaim without a model. It distinguishes the local readiness screen from the organizer's prize rule and states the absence of gate discrimination when all drafts are withheld. The nonclaim's exact bytes remain unchanged.

`context_tokens` and `max_generated_tokens_per_problem` are both still null. This is an intentional draft dependency, not a model launch freeze. The approved supervisor rejects those values, so this merge does not enable a real E run. B's separately reviewed freeze and the named grading/publication prerequisites remain outstanding launch conditions.

The four renderer controls cover pinned reproduction, changed prompt, changed input and existing-output refusal. They are all skipped unless both E_INPUT and E_PROMPT are supplied; any executed verification must distinguish four real passes from four skips. This reviewer did not execute them.

## Scope and limitations

This is a source/interface and byte-identity review. It does not establish model availability, observed inference, correctness scores, calibration acceptance, runtime-loaded weights or organizer acceptance. The standalone renderer relies on its exact input/protocol hashes; it is not represented as a general validator for arbitrary untrusted JSON. The supervisor separately applies the strict input bridge and verifies reconstructed messages.

This reviewer did not inspect calibration.json, grading keys, calibration submission bodies, reference reports or mappings. The parent's separately planned global verification includes machine reads of sealed key/reference files by approved verifiers that emit counts, hashes and status; that machine activity must be reported separately and is not a claim of reviewer content inspection. I did not modify the integration index/source, start a model/server, make inference requests or post externally. Empirical and organizer claims in README prose were not independently re-researched in this focused code dependency review. Other PR2 areas and executed integration checks belong to the parent and separately assigned reviewers.
