# Director D: independent Batch 3 source and builder audit

## Disposition

**The authentic ten-problem input reproduces byte for byte. The builder's general separation and source-selection predicates are weaker than their description.** These are separate findings.

Against Scarlett commit [caf20eb33f8d00da158caf2fec7573ef62fb0731](https://github.com/KirtusJ/scarlett-first-proof/tree/caf20eb33f8d00da158caf2fec7573ef62fb0731/rehearsal/batch3), D independently checked all 391 listed files against canonical blobs from First Proof commit [5908aab1a1067d0e858294950537d0c471d7bb7f](https://github.com/1stproof/batch-3/tree/5908aab1a1067d0e858294950537d0c471d7bb7f). Their sizes and SHA-256 values match. The fresh upstream checkout remained clean.

D separately parsed the upstream KEY.md, selected the ten exact canonical problem paths, verified their declared hashes, identities and author/subject metadata, and rebuilt the input without calling the producer's builder logic. The unchanged producer builder was then executed from its exact source snapshot. Both constructions yield **78,743 bytes** with SHA-256:

    d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9

No actual contamination is found. No model inference or E-output inspection occurred. The audit contains digests, metadata, source code, actual process observations and wholly synthetic boundary fixtures; actual grader text is not rendered in the report or included in its control outputs.

**Next owner: Z1** for the rehearsal builder and its documented predicates. A can bind E's input to the authentic digest above while the general builder boundaries are repaired. D's E accounting and blinded mapping work still depends on the frozen E protocol, C's E-key seal and actual producer receipts; see [BLINDING.md](BLINDING.md).

## Exact identities and executed work

| Item | SHA-256 or commit |
| --- | --- |
| Reviewed Scarlett commit | caf20eb33f8d00da158caf2fec7573ef62fb0731 |
| Upstream commit | 5908aab1a1067d0e858294950537d0c471d7bb7f |
| Producer builder | e8ddd4b31e8888c40242d5325dfcb39797fd0d26362bbf323e76cdc8be7702c2 |
| Producer manifest | 7d46e1d6bcbfa6d8976fadbda609906c241f2f9c3dd67c4e01ebb6869dc5ae1a |
| Upstream KEY.md | 33cebb5f12cb7066b6aa0a8fe264f6c3ef479cfedada466f891b675cf77ac33b |

[authentic-replay/report.json](authentic-replay/report.json) records all nine authentic-input conditions as true. [listed-file-checks.json](authentic-replay/listed-file-checks.json) records each file's Git blob identity, actual size, SHA-256 and comparison with the manifest and checkout. The producer's stdout, stderr, receipt and execution metadata are retained beside them.

The independent reconstruction uses a separate column-based KEY parser and an exact path template for problem-01 through problem-10. It reads canonical Git blobs, decodes the problem bytes as UTF-8, and applies the published input serialization. All ten authentic problem sources contain zero carriage-return bytes, so the producer's universal-newline text read does not change their bytes in this case.

Grader-only files were read by the audit program as bytes for hashing and by the unchanged producer for its existing separation search. They were not supplied as semantic grading material to D or any model under test.

## Inventory coverage

The manifest has **391 unique canonical paths**: ten model inputs and 381 grader-only entries. All listed files match their source blobs, totaling 75,603,277 bytes.

The four declared source directories actually contain **402 files**. Eleven are omitted from the manifest:

- batch-3-problems/README.md
- The ten problem-01 through problem-10 problem.pdf files

This does not change the authentic ten-problem payload. It limits the README statement that the manifest lists all files under those directories. Either include the additional paths under an explicit non-model role or describe the 391 entries as a selected inventory. The audit does not infer model-input permissions from a filename extension.

## Eight synthetic boundary observations

[check_boundaries.py](check_boundaries.py) writes its finite plan before executing each unchanged builder snapshot. It creates a disposable local Git source with ten synthetic problems and one synthetic grader reference, then applies the stated condition. No real solution is used.

**Eight of eight observations match their declared expectations. This does not mean eight safety predicates passed.** Several expectations deliberately reproduce an acceptance that exposes a limitation.

| Control | Observed builder result | What it establishes |
| --- | --- | --- |
| Unchanged synthetic source | Accept | Baseline fixture and invocation work |
| Changed problem, stale digest | Reject at P2 | Listed-file digest check detects that alteration |
| Traversal outside source | Accept; output unchanged | A path beginning with the allowed prefix can resolve outside the source root |
| Symlink outside source | Accept; output unchanged | A canonical-looking path can follow a link outside the source root |
| Changed actual KEY.md only | Accept | The builder does not independently read the actual KEY during its claimed KEY check |
| Missing all manifest key fields | Accept | The duplicate key fields are optional rather than a required independently checked relation |
| Escaped synthetic grader text in a problem | Accept; decoded text contains the complete reference | Serialized-JSON search misses the decoded-text inclusion |
| Plain synthetic grader text in a problem | Reject at P3 | The existing search detects the control when JSON escaping does not interrupt the reference text |

Per-case manifests, streams, receipts and accepted **synthetic** inputs are preserved in [boundary-controls](boundary-controls). The authentic upstream checkout is never altered by these controls.

### Path selection and containment

The builder tests whether each model-input path starts with the string batch-3-problems/. Filesystem reads later follow traversal components and symlinks. The traversal control uses an altered manifest entry whose allowed-looking prefix resolves to a copy outside the source root. The symlink control retains the manifest path but changes the disposable checkout entry to an outside link. Both outside copies contain the original synthetic problem bytes, so the output stays identical.

These are source-selection/containment findings under the stated altered-manifest or aliased-checkout conditions. The valid authentic manifest does not contain those aliases, and its ten source digests match. The controls do not establish that the authentic input was replaced or contaminated.

Recommended correction: require the exact ten canonical problem paths and IDs, reject duplicate or noncanonical paths, require resolved containment and regular non-symlink source files, and bind selected content to the intended Git blobs. A complete manifest role schema should distinguish permitted inputs from every other record.

### KEY correspondence

The builder's P2 compares a manifest entry's key_sha256 field with that same entry's sha256. It never reads upstream KEY.md, and the comparison is skipped if key_sha256 is absent. The original manifest's duplicate values are correct; the missing independent verification is the issue.

D's authentic audit supplies that independent check for this exact source pin. Recommended correction: read the pinned KEY blob, validate its ten ordered rows and exact paths, and compare each actual problem digest with that separately parsed source. A dirty checkout copy of KEY should not silently replace the pinned reference.

### Decoded separation

The builder obtains raw grader text, strips it, and searches for it in the serialized JSON string. JSON escapes quotes, backslashes and newlines. Consequently, a reference can occur verbatim in a decoded problems[].latex string while its unescaped form does not occur in the serialized payload. The synthetic escaped-reference control demonstrates exactly that; the unescaped-reference control is rejected.

Recommended correction: perform any exact-text separation search over the decoded problem strings, not the JSON envelope. Keep the exact input allowlist and independent source hashes as the primary boundary. Exact substring exclusion alone does not establish absence of paraphrases, short fragments, derived hints or training contamination.

## Source findings not exercised as network controls

The automatic acquisition path clones the moving default branch at depth one, then checks HEAD against the manifest pin. It fails closed if HEAD differs, but it does not fetch the requested commit directly. A later upstream default-branch update can therefore prevent a reproducible build even when the pinned commit still exists.

This is a source-inspection finding, not a network mutation result. D explicitly checked out the known commit in a new upstream clone. Recommended correction: fetch and check out the immutable commit, then verify the resulting HEAD and source representation before constructing the input.

The builder also does not independently enumerate every upstream path or enforce a closed role schema. D measured inventory coverage separately. These findings concern the reviewed version; they do not assert that subsequent Z1 changes have been checked.

## Reproduction

Fetch the reviewed Scarlett commit into a checkout containing this audit:

    git fetch origin caf20eb33f8d00da158caf2fec7573ef62fb0731

Prepare a separate clean checkout of 1stproof/batch-3 at 5908aab1a1067d0e858294950537d0c471d7bb7f, then run with Python 3.12 and Git, using new output directories:

    python -B evidence/director-d/batch3-audit/audit_source.py --repo . --source /path/to/pinned-batch-3 --out /tmp/director-d-batch3-authentic-01
    python -B evidence/director-d/batch3-audit/check_boundaries.py --repo . --out /tmp/director-d-batch3-controls-01

The first command verifies canonical source blobs, reconstructs the authentic input and actually runs the unchanged pinned builder. The second command uses only synthetic inputs. Both refuse existing report directories. Reports distinguish exact source bytes from normalized path representations in execution metadata.

The delegated [independent source review](independent-source-review.json) records its separate source inspection and manifest-metadata checks. D independently executed the authentic reconstruction and the finite boundary controls reported here. This audit does not grade mathematical answers, authenticate a future E run, determine general research capability or establish a model's contamination status.
