# Director A: PR #2 exact-head integration review

**Approve integration of PR #2 at `4e336b280cba0fb07d3b00b131e9bcf8f3cc8a83` onto main `294d401a055e4ff9121d6bcc1d9b5c9098e329be`, with the explicitly unfrozen research follow-ups below.** The fresh combined tree is `9eda551031db036022432f137df181ee8ccf2abb`. This is an integration disposition, not permission to bypass Z1's calibration/launch sequence.

## Main isolation and exact-head execution

The parent made a fresh clone and retained the main-only failure. Without an external renderer override, main's supervisor suite exits **5**, reports the absent `experiments/e-batch3/render.py` in `setUpClass`, and runs **0 tests**. Both the independent component runner and parent observed that failure; their separate raw logs remain in `initial-bb9/`.

The first isolated main + PR #2 review at `bb9dc1d` passed the 13 supervisor tests, four renderer controls and all 16 global checks with explicit external data. Those observations remain unchanged under `initial-bb9/`; its conclusions about then-null caps and then-open builder defects apply only to that historical head.

PR #2 advanced during review to include B's numeric freeze and Z1's builder corrections. The parent therefore created another main checkout and merged **only current PR #2** into it, without source edits or external dependency-script overlays. B's #22 is now part of PR #2's history; the other pending integration PRs were not added.

| Latest actual check | Result | Retained evidence |
| --- | --- | --- |
| Parent: `python3 -B tests/check_all.py` | **16 PASS, 0 failed**, exit 0, no skipped-test messages | `latest-4e336b/parent-global/` |
| Independent builder delta: `python3 -I tests/test_rehearsal_input.py` | **16 tests pass**, no skips; 11 synthetic and five authentic controls | `latest-4e336b/builder-controls/` |
| B public observation audit 01 | Artifact consistency PASS; underlying observation remains **FAILED** | `latest-4e336b/b-public-audits/01.*` |
| B public observation audit 02 | Artifact consistency PASS; underlying observation remains **OBSERVED** | `latest-4e336b/b-public-audits/02.*` |
| B E manifest readback | **97/97** declared public files match sizes/hashes | `latest-4e336b/b-public-audits/manifest-readback.json` |

Recorded sources stayed unchanged. `E_RENDERER`, `E_SPLITTER` and `E_TRANSPORT` were absent. The explicit external **data** inputs were the pinned Batch 3 source, authenticated `input.json` and official prompt. “Self-contained” here concerns repository scripts/dependencies; the external data are not claimed to be bundled.

The global command invokes C's existing byte/schema/reference verifiers. They machine-read sealed key/reference files, while the reviewer sees only status/count/hash output. No calibration mapping, payload, grading-key text, reference answer or label JSON contents were inspected. The public B audits do not inspect excluded token arrays or rerun tokenization; they establish deposited-byte/arithmetic consistency, not historical execution authenticity.

## Delta findings

**Builder:** the new source derives roles from canonical problem paths and fixed directory prefixes, requires the exact three-role schema, and rejects the relabelled grader before the leak search. The revised symlink test commits the link at a listed path, re-pins the commit and asserts P2's regular-file guard. The current 16-control suite passes, including authentic-input reproduction. The first review's D-role-gap concern is superseded by this inspected/tested repair. `builder-source-review.md` records its exact pins.

**E freeze:** only context `null → 16384` and cap `null → 4096` changed in the protocol. Actual protocol SHA-256 is `fdb86b065fa0c94d3f85af7d1521c7fb8ef52c5332357a438de646d314bc3bea`; B's exact raw freeze/preflight SHA-256 is `2e6f5379c2cad27c7eb781c5399719fd2343bf25d6514f4db0e2fe3bfc7e0285`. Renderer/nonclaim and the approved supervisor/transport/splitter are unchanged. All twenty count records across B's two observations reconcile with the ten-count mapping. The input sum is 26,757, generated ceiling 40,960 and combined ceiling 67,717. These are accounting quantities, not runtime guarantees.

**Weight identities:** B's hub manifest (`38032863...`) and the download manifest used in A's actual host check (`0639bcf4...`) have different raw hashes. Their model/revision and both shard name/size/SHA256 declarations agree. The freeze agrees too. The two manifest identities must remain distinct in the launch records; `freeze-source-review.md` records their correspondence.

**Licence and documentation:** the unchanged Apache-2.0 file and scoped NOTICE restore the absent repository files, retain third-party terms/legend and leave the stated adaptation question unresolved. This review grants no third-party rights. Pilot retry differences and consistency-versus-provenance limits are disclosed. R's 104→100 pill correction is present in the new README. Historical source/claim reviews are retained with their original exact-head scope.

## Draft research follow-ups

These do not prevent the dependency repair; they must not be converted into validated research claims or a frozen R/X release policy:

- Rename X's mod-2 Betti agreement check accordingly; it is not by itself a homotopy-type verification. Say the bounded chord-model search recovers a witness while geometric equivalence remains unproved. Reconcile the inverse-pairing docstring and validate the model/domain/boundary obligations before release-checker use.
- Fix whether R's baseline-superiority rule compares strict-valid retention or total releases. A two-strict-item decision and a four-flagged-item proxy currently admit different readings. Resolve this before an R freeze or run.
- Mark the whole old census 0/20 consequence block as superseded by the corrected 1/20 assessment.
- Refresh PR #2's older v1 summary counts, and keep historical crosswalk states visibly dated. Limit the builder's “no contamination occurred” wording to the observed shipped role-relabeling finding; role checks alone do not prove general absence of contamination.

## Next owner and launch boundary

Z1 owns integration at the reviewed head and the stated merge sequence. [The current direction](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7533954013) calls for the remaining integrations, C's ten-grade commitment, D's reveal/calibration result, then A's bound launch and ten E1 calls.

`latest-4e336b/launch-transfer-plan.json` prepares those bindings and adopts Z1's **5,400-second total deadline**. A matching 5,400-second nonstreaming socket timeout is Director A's compatible operator choice, not a quotation of an explicit socket instruction. The plan has a non-launch schema and records the pending gates. A's earlier successful host receipt cannot be reused as a fresh launch-time observation: new bytes/argv/owned PID/start identity/affinity/props/template/cleanup bindings are required.

No model process, E generation, guest boot, mathematical grade, passed-calibration claim or research sweep occurred in this review. `review.json` gives the disposition; exact changed-file identities and raw execution receipts remain in the two versioned evidence directories. The final artifact inventory excludes only itself.
