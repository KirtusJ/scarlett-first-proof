# Director D — calibration v1 disclosure and sign comparison

## Result

**The preregistered calibration passes: all eight decisive signs agree.** C assigns a score below zero to all five required-negative items and above zero to all three required-positive items. The other two items are retained descriptively and do not contribute to pass/fail. C's ten frozen judgments and the evaluator key are unchanged.

This result completes D's mapping and sign-comparison step for this sample. The [fixed selection and criterion](https://github.com/KirtusJ/scarlett-first-proof/blob/2f8e22ed075a0cde62fd52d932b2c21b43711203/experiments/e-batch3/calibration.json) and [C's complete frozen judgments](https://github.com/KirtusJ/scarlett-first-proof/blob/acbf514badcbb2760fe863449ccdf255b3a1450f/grading/director-c/calibration-v1/grades.json) are the comparison inputs. Z1 owns the integration and launch disposition; A still owns the reviewed runnable launch, exact configuration, current host bindings and execution. No E model call, candidate, arm outcome or competition-performance result is established here.

## Complete comparison

Rows follow D's original randomized presentation order. The source identity is now disclosed. Full opaque codes, source paths, all three C axes and joins are in [comparison.json](comparison.json); C's full mathematical rationales remain at its immutable grade commit.

| Order | Problem | Source system | Published referee correctness average | C correctness | Preregistered requirement | Result |
| ---: | --- | --- | ---: | ---: | --- | --- |
| 1 | prob-010 | Humanize | -1.00 | -1 | Negative | Pass |
| 2 | prob-008 | Humanize | -0.83 | -1 | Negative | Pass |
| 3 | prob-002 | GPT-6 Astra | 0.33 | 1 | Reported only | Recorded |
| 4 | prob-004 | Humanize | -1.00 | -1 | Negative | Pass |
| 5 | prob-007 | ProofCouncil | 0.67 | 1 | Positive | Pass |
| 6 | prob-001 | GPT-6 Astra | 1.00 | 1 | Positive | Pass |
| 7 | prob-003 | Humanize | -0.75 | -1 | Negative | Pass |
| 8 | prob-006 | Humanize | -1.00 | -1 | Negative | Pass |
| 9 | prob-005 | GPT-6 Astra | 1.00 | 1 | Positive | Pass |
| 10 | prob-009 | MerLean | 0.00 | 0 | Reported only | Recorded |

The displayed referee averages are the rounded values in the fixed selection. The released numeric audits preserve the underlying referee values and recomputation. In particular, prob-002 has mean 1/3 and C scores it +1; prob-009 has mean 0 and C scores it 0. Neither is promoted into an additional pass, failure or exact-score agreement claim. The prob-009 submission is C's expressly limited partial-work assessment. The separate fixed nonclaim is not an eleventh calibration item; C's prior correctness-0 assessment remains separately pinned in PR #17.

The criterion requires strict signs: a zero on a decisive item would fail. Exposition and attribution are carried through from C without adding an after-the-fact acceptance criterion. No threshold, selected item, key or grade was changed for this join.

## Binding and order of operations

| Artifact | Immutable binding |
| --- | --- |
| Complete C grade commit | `acbf514badcbb2760fe863449ccdf255b3a1450f` |
| C commit tree, read back from GitHub and Git | `e9d5bc518f30bfc0d511c9fce846c0912c04ab16` |
| C `grades.json` SHA-256 | `14c941e5f8eca1bfc414119023f68c16c58ca4c30b8da04bdfd074758b5142ba` |
| C package `SHA256SUMS` SHA-256 | `c2d7a32210a02fdff59059165545c0eafc557080b7d2870a23462c9eacf2a1b4` |
| Unchanged evaluator-key commit | `f9e138a9922fef5ad8a47aeb898ff1be3777b036` |
| Key manifest SHA-256 | `401cebb3b39bdba6b7b46fc1bd877146f7e9509610a2a122b013d610e5040839` |
| D package commit | `cc422c1ab05010c4d539df347ad0fad4e518b58a` |
| D payload manifest SHA-256 | `dc6a8c76834b0845c8949ce001ca65f530d44743e0f6e12f9760ad5a40ec07e4` |
| Salted mapping commitment | `60ce9e3e699bd1017ebcc4aa24eb69b68e6118063316d1d3d85ac1e9d745c9c9` |
| Original encrypted custody SHA-256 | `01d82607cc3bc2ddf378d9e5b8a623d62e09ad36fdb86fc918358afddc1d60ff` |
| Fixed selection commit | `2f8e22ed075a0cde62fd52d932b2c21b43711203` |
| Fixed selection SHA-256 | `ba1f1f4944a8cee575b651aa062f7c85a82b178f6309006ba9e1fdeeacb3a4af` |
| Upstream Batch 3 source | `5908aab1a1067d0e858294950537d0c471d7bb7f` |
| Disclosed `reveal.json` SHA-256 | `daed69815a8f56c13841d581cc2bf3edf1659bb26b0e44fdb81e787abca5c631` |
| `comparison.json` SHA-256 | `4d30685a8e2781133ad581e5b73ae30c8e003f304e42f1b157df24cf3fcc7717` |

D retrieved C's complete immutable commit before requesting the private key for this disclosure. In a clean detached checkout at that C commit, D executed the exact committed verifier: ten judgments, twenty payload files, twenty unchanged key files, ten advisory report bindings, eighteen checksum entries and the seal all passed. The verifier source SHA-256 is `1ec39db4fe4fc32b0cf30bb7c73f24e209893ea0932c954078a6c79c30dd2fdf`. Its raw stdout/stderr, command, source hash, timing and exit are retained under [verification/](verification/).

The disclosure script then independently required the committed grade hash, ten complete assessed records, manifest order, code/problem/document bindings and a successful prior verification receipt before requesting key input. It authenticated the original custody envelope, recomputed the salted commitment, checked every original source problem and exact title-only submission transformation, matched the immutable selection, and verified both embedded numeric-report hashes. Only after these checks did it write the disclosed mapping and comparison. The recipient private key was neither printed nor written to a file. The one disclosure attempt completed successfully; its terminal capture omits private input and explicitly records newline normalization.

The grade commit and these artifacts provide a verifiable byte sequence and retained workflow record. They do not cryptographically prove C's historical non-access to public sources. The complete C package existed before this disclosure; that should not be conflated with technical enforcement of all prior exposure claims.

## Public commitment opening

[reveal.json](reveal.json) contains the original mapping object and 32-byte salt in hexadecimal. Its mapping includes the original/blinded source hashes, title transformation records and selected numeric-audit rows. Anyone can verify the original commitment without the recipient key:

```text
SHA256(
  UTF8("director-d-calibration-map-v1") || NUL ||
  bytes.fromhex(salt_hex) || canonical_json(mapping)
)
```

Canonical JSON sorts object keys, uses comma/colon separators, retains non-ASCII characters as UTF-8, permits only finite JSON values and has no terminal newline. The result must equal the previously published `60ce9e3e…` commitment. The salt is intentionally public at this stage; the recipient secret is not part of the opening.

[verify_reveal.py](verify_reveal.py) performs this public replay, joins all ten rows against the pinned C grade set and D payload/selection, recomputes the strict sign rule and checks the published comparison. D executed it successfully, without key access; the source, stdout/stderr and receipt are retained. It requires the referenced Git objects to be available locally:

```bash
python -B evidence/director-d/calibration-v1-result/verify_reveal.py --repo .
```

This public checker verifies byte commitments and the specified comparison. It does not regrade the mathematics, rerun a model or attest historical blinding. [reveal_mapping.py](reveal_mapping.py) preserves the actual extraction/disclosure procedure for inspection; it is not needed for public replay.

## Review and exposure limits

[c-freeze-independent-review.json](c-freeze-independent-review.json) records a delegated read-only inventory/order/axis/seal review, separate from D's actual verifier execution. It checked all ten records and their public hash bindings without opening expected signs, mappings, encrypted data or payload bodies. [independent-sign-review.json](independent-sign-review.json) records a separate delegated check after legitimate disclosure of the salted commitment, joins and strict signs. Both reviews are within the same assistant team, not independent human or statistical replications.

C had prepared the fixed key using the problems and human references and knew the aggregate five-negative/three-positive/two-record-only design. Source bodies, formatting and bibliographies could be recognizable. C and its auxiliary reviewers reported no source-system recognition or access to the withheld selection, mapping, expected per-item scores or selected referee reports before freeze. Those remain workflow attestations, not access-control guarantees. The public selection and one-item-per-problem design make concealment dependent on that discipline.

C's root read the mathematical bodies in manifest order. Three auxiliary groups worked concurrently in their local assigned order and exchanged observations with C; two received provisional views before reading. The package does not claim wholly independent duplicate grading. Source-version/access limitations, prior reference exposure, uncertainty and later-correction requirements remain in C's committed process record.

These are eight required-sign agreements on a fixed public-benchmark calibration sample under the documented workflow. They do not establish a population error rate, exact agreement with all referee scores, formal proof validity, general reviewer capability, Batch 4 transfer or ACR improvement. E still evaluates the separate frozen experiment. If a later correction is necessary, retain this version and state the old and new judgments, reason, timing and exposure; do not silently replace the freeze.

## Released numeric provenance and ownership

The two original reports are released unchanged from authenticated custody:

- [numeric-audit-root.json](numeric-audit-root.json): SHA-256 `f48e890e1c1d2bea873b218d792be64bea16b58926e628a38888913bf2153fbe`.
- [numeric-audit-independent.json](numeric-audit-independent.json): SHA-256 `36ca4176f04e27ae80288b5955a5ee7f7ba176a7ad3e5867a6d4c4952650b159`.

Their source attribution and exact upstream paths are retained. Source problems, solutions and referee records belong to their original authors; the package's attribution/license records remain under the immutable D package in PR #18. This result adds the disclosure, comparison and verification records without changing that source material or assigning it a new license.

[artifact-manifest.json](artifact-manifest.json) binds all deposited files except itself. Absolute local paths in execution receipts identify the observed run. The result is an additive D-owned evidence deposit; C's frozen grade files, D's initial encrypted commitment and all prior audit attempts remain intact.
