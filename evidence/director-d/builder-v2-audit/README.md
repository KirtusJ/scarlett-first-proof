# Director D: bounded independent audit of the Batch 3 builder v2

## Disposition

**The adopted path, KEY, inventory, decoded-text and commit-fetch changes behave as intended in the executed controls. The authentic input is unchanged. A remaining role-classification gap is observable under an edited synthetic manifest.**

Reviewed commit: `73bfee2028a81692047e97030655e11ada7a3d58`. The six relevant builder, helper, generator, manifest, README and test files are byte-identical at later commit `2f8e22ed075a0cde62fd52d932b2c21b43711203`; this comparison was performed on canonical Git blob bytes, not checkout representations. Exact identities are in [run-001/source-pins.json](run-001/source-pins.json).

The upstream source remained clean at `5908aab1a1067d0e858294950537d0c471d7bb7f`. D's independent reconstruction and an actual v2 builder run both produced 78,743 bytes with SHA-256:

    d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9

The unchanged producer suite passed **14 tests, with no skips**. D's **12 independent observations** all matched their pre-execution expectations. That denominator includes an expected acceptance demonstrating the remaining role gap; it is not a claim that twelve protection predicates passed.

No model inference, E-output or arm-mapping inspection, guest work, upstream source edit, audit-branch commit, external post or new licensing decision occurred. Git commit objects created by the producer tests and D's controls belong only to isolated synthetic fixtures required to exercise the builder.

## Authentic source and closed inventory

[run-001/authentic/report.json](run-001/authentic/report.json) records an independent whole-tree enumeration, filtered locally to the four source directories. All **402 unique paths** match the manifest exactly, including each canonical blob identity, size, SHA-256 and path-derived role:

| Role | Count |
|---|---:|
| `model_input` | 10 |
| `not_model_input` | 11 |
| `grader_only` | 381 |

The eleven entries missing from v1 are included. [listed-file-checks.json](run-001/authentic/listed-file-checks.json) preserves the per-file comparisons.

D parsed the pinned KEY with a separate column parser rather than the producer regex. Its ten ordered canonical paths, hashes and author/subject fields agree with the source blobs and manifest. KEY.md's SHA-256 remains `33cebb5f12cb7066b6aa0a8fe264f6c3ef479cfedada466f891b675cf77ac33b`. No Git replacement refs were present in the audited upstream source.

The ten problem strings were reconstructed from `git show COMMIT:path` and serialized using the published input representation, without importing producer helpers or calling its manifest generator. The unchanged builder was then executed separately. Actual grader bytes were handled only by local hashing and the unchanged builder's separation check; their contents are not rendered in this evidence or supplied to a model. Actual input files remain in the retained local runtime area; published evidence contains their hashes and receipts.

## Independent boundary observations

[run-001/plan.json](run-001/plan.json) was written before execution. D constructs its own fifteen-entry synthetic source and manifest, with ten canonical problem paths, two other problem-directory entries and three reference entries. It does not use the producer's synthetic-fixture functions or manifest generator. One baseline problem uses CRLF to ensure byte preservation is actually compared.

| D control | Actual result | Finding |
|---|---|---|
| Unchanged synthetic source | Accept, exact independent bytes | Independently constructed fixture and invocation are valid |
| Traversal outside source | Reject at P2 inventory | The formerly accepted alias cannot enter the closed path set |
| Uncommitted problem symlink plus changed working KEY | Accept, original pinned bytes | Working-tree aliases and KEY edits do not affect this pinned reconstruction |
| Committed symlink at a canonical input path | Reject at P2 regular-file mode | The builder reaches and enforces the intended guard with the correct fixture pin and inventory |
| Changed committed KEY digest | Reject at P2 KEY agreement | Actual pinned KEY is checked independently of the manifest's duplicate digest |
| Missing actual KEY blob | Reject at P2 | A manifest alone cannot supply KEY correspondence |
| Missing manifest `key_sha256` fields | Reject at P2 | These fields are required |
| Omitted grader inventory entry | Reject at P2 | The path set is closed |
| Escaped complete reference in a decoded problem | Reject at P3 | Newlines, quotes and backslashes no longer evade this exact-text check |
| Plain complete reference in a decoded problem | Reject at P3 | The plain-text comparison control is also detected |
| Exact commit fetch after default branch advances | Accept, requested old pin and bytes | Actual Git fetch selects the explicit commit in the local transport control |
| Reference role changed to `not_model_input` | **Accept, complete synthetic reference present** | P3 trusts the manifest's role classification |

Every rejected D build left no output directory. Each case retains its manifest, fixture tree/hash description, fixture-creation commands, raw builder stdout/stderr, execution receipt and observation report. Accepted outputs in the committed evidence are synthetic only. The independent control files are under [run-001/independent](run-001/independent).

### Remaining role-classification gap

The escaped-reference and role-laundering cases share the same synthetic source commit, `fbaeceab1040946ab06d9e97815f4d3a37afd5ee`. The source contains a long synthetic reference under `batch-3-human-solution/`, and that complete reference occurs inside a canonical problem string. Its path, blob, size, SHA-256, problem digest and pinned KEY remain consistent.

With the reference labeled `grader_only`, P3 rejects. Changing only that manifest entry's role to the already-declared `not_model_input` makes the unchanged builder accept. The resulting decoded input demonstrably contains the complete reference. The builder checks whether a role is declared in `manifest["roles"]`; it does not derive or validate the non-input role from the canonical directory. The separation loop runs only for entries labeled `grader_only`.

This is an executed modified-manifest boundary finding, **not evidence of contamination in the shipped input**. D independently verified that the shipped manifest assigns all 381 reference-directory entries correctly. Literal P3 describes its scan in terms of declared `grader_only` files, so the broader path-based separation claim requires either trusting the exact manifest or enforcing that role-to-path relation.

**Next owner: Z1.** Decide whether to enforce a closed role schema and the directory-to-role mapping, or explicitly narrow the general claim to the trusted shipped manifest. This audit makes no producer-source fix.

### Exact-fetch evidence and its limit

The fetch control starts with an absent destination and a local source whose default branch has advanced beyond the requested commit. A process-scoped Git `insteadOf` setting redirects the producer's unchanged public URL to that local repository. The retained [Git trace](run-001/independent/exact-commit-fetch/git-trace.log) records an actual `git fetch --depth 1 ... <full requested SHA>`. `FETCH_HEAD` equals the old requested commit, differs from the advanced default HEAD and produces the expected old input bytes.

This executes commit-specific acquisition without modifying producer code. It does not test public GitHub availability, remote identity or a live network fetch. The source statement that the URL targets the public upstream is inspected separately from this local transport observation.

## Producer controls and execution accounting

[run-001/producer/calls/report.json](run-001/producer/calls/report.json) records the unchanged producer test code run through D's observer. The observer records each parent `subprocess.run` result and the unittest result. It suppresses only teardown deletion beneath its dedicated fixture directory, preserving every fixture and failed child attempt. Builder and generator child scripts are unchanged. Producer child streams are explicitly labeled as text-mode decoded output re-encoded as UTF-8; the outer suite and D's direct builder runs retain original subprocess bytes.

| Observed process category | Count |
|---|---:|
| Producer unittest-suite process | 1 |
| Builder children in that suite | 14 |
| Manifest-generator children in that suite | 9 |
| Git/setup children directly observed in that suite | 38 |
| Separate authentic replay builder | 1 |
| D's independent boundary builders | 12 |
| **Total actual builder processes** | **27** |

These categories are not a count of every OS process or internal Git subprocess, and they are not total-compute measurements. The outer audit orchestration is recorded separately in [run-001-execution.json](run-001-execution.json). No earlier audit run was discarded: this deposit has one completed orchestration attempt, `run-001`. Expected nonzero child exits are preserved as observations, not erased or converted to successes.

One producer coverage limit is visible in the actual receipts. Its symlink test correctly observes manifest-generation rejection, but then invokes the builder using the copied authentic manifest against a synthetic repository. That builder exits at **P1 because the authentic commit is absent**, before its regular-file check. The producer test therefore does not independently exercise the builder's symlink guard. D's committed-input-symlink control supplies the missing observation, reaching P2 with a matching pin and inventory.

## Executed evidence versus source inference

| Claim | Evidence class |
|---|---|
| Six relevant files unchanged between the two Scarlett commits | Executed byte comparison |
| Authentic 402-entry inventory, roles, KEY agreement and unchanged input | Executed independent reconstruction plus actual builder |
| Dirty working files cannot change the tested pinned reconstruction | Executed symlink/KEY mutation; general mechanism also inspected in source |
| Traversal, committed symlink, missing/changed KEY and escaped reference are rejected | Executed independent cases, with exact rejection stage retained |
| Acquisition requests the full pin rather than the moving branch | Executed local Git fetch and source inspection; public network untested |
| Modified role can skip a reference during P3 | Executed paired cases and source explanation |
| No possible paraphrase, partial leak, source-store attack or future failure exists | **Not established** |

The fixes address the observed v1 faults in these finite conditions. Exact substring checks remain limited by their declared 2,000-byte threshold, UTF-8 decoding and complete-reference matching. This audit does not assess mathematical answers, model capability, training contamination, E execution or grading.

## Reproduction

Use Python 3.12 and Git, with the two exact Scarlett commits and the upstream pin already available. Run from a checkout containing this audit, choosing a **new** output directory:

```sh
python -B evidence/director-d/builder-v2-audit/audit_builder_v2.py \
  --repo . \
  --upstream /path/to/clean-batch3-source \
  --out evidence/director-d/builder-v2-audit/run-002
```

The harness snapshots the reviewed producer and auditor source bytes, retains the plan and all child results, and leaves its isolated runtime fixtures available locally. Source hashes are in the plan, reports and execution receipt. Root can inspect the evidence before any publication; this worktree has not been committed or posted by this reviewer.
