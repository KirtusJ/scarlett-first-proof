# Director D: bounded X enumerator audit

## Disposition

**The published counts reproduce, the bounded PR20 input contract behaves as declared, and D's independent straight-chord face check finds no discrepancy in the tested finite domain. Geometric completeness remains conditional.**

This supports retaining X and the PR20 comparator as clearly labeled development evidence. It does **not** hold PR2 dependency approval for a geometric completeness claim that PR2 explicitly does not make. The existing X script is not an admissibility-checking model tool: it accepts out-of-domain words. That distinction matters before a future model-facing certificate gate uses its output.

All work is pinned in [source-pins.json](source-pins.json):

| Material | Commit |
|---|---|
| GPTAuditor1 PR20 comparator and verifier | `b1d67ec0bfee3c40a71fd0096a974b8b5b63249f` |
| Reviewed PR2 X design and code | `bb9dc1d223210caeedbf9f36b1c481708557ea3a` |
| Later PR2 checked during this audit | `4e336b280cba0fb07d3b00b131e9bcf8f3cc8a83` |
| Audit worktree base | `294d401a055e4ff9121d6bcc1d9b5c9098e329be` |
| Primary First Proof Batch 2 source | `274625a22e4748d5f9264ba3614353461520bd20` |

All four X Python files are byte-identical between the two PR2 pins. The only X README change acknowledges PR20's rank-one finding and computational agreement while continuing to make geometric completeness conditional. The later README is retained as [later-X-README.md](later-X-README.md).

After the execution finished, D also read PR20's additive delta at `699e771da48b6014d0c390b3a18bf15844ce2dd3`. It adds a reconciliation script, result and explanation; it does not change the executed `baseline.py` or `verify.py`. [later-PR20-review.json](later-PR20-review.json) labels this as source/deposit inspection only and verifies the reconstructed additions against their Git blob identities. **All execution results below remain pinned to `b1d67ec`; the later reconciliation was not rerun.**

## Primary mathematical definition and exposure

The pinned [published Problem 7 and author solution](https://github.com/1stproof/batch-2/blob/274625a22e4748d5f9264ba3614353461520bd20/batch-2-human-solution/problem-07/human-solution.tex) supplies both the definition and the known counterexample. D recomputed its Git blob identity as `d5bc6e92ccffef1eda0f40b6446bd5cb46c7ac7b`, matching the declared source. Its SHA-256 is `093253dd84d530139ec1e6f57d3e72e3c4a6d79c9d4137355a417918965eaa22`. Retrieval identities, sections read and unsuccessful acquisition/metadata-parsing attempts are preserved in [primary-source.json](primary-source.json). The full third-party source remains in the local runtime area rather than being republished here.

The question restricts the word to a freely reducible, quasi-reduced word. Quasi-reduced excludes a **linear** three-letter substring of the form `(x,-x,x)`; it is not a cyclic-word test. Matchings are properly embedded intervals with transverse pairwise crossings, no triple crossings and the prescribed boundary endpoints. The label condition applies to each connected component of the matching lying on the boundary of a complementary region's closure. Its endpoints must be original boundary endpoints carrying inverse labels. It is **not** a requirement that every original interval join inverse letters when crossings are present.

The CW cells are geometric isotopy classes of matchings, with dimension equal to crossing count and attaching maps given by local crossing resolutions. The source's published word is

    [1,-1,2,-2,1,-1,3,-3,1,-1]

and its published cell numbers are 5, 6 and 3. Credit that word and those numbers to the published First Proof source. Both this word and PR20's additional rank-one word were read before D's controls. This is source-exposed development validation, not discovery, a blind trial, or an unseen-capability measurement. No C key, E output or arm mapping was opened.

## Executed deterministic results

The complete execution is [run-001/report.json](run-001/report.json); individual commands, raw stdout/stderr, exits and timings are retained in its numbered directories.

| Executed check | Observed result |
|---|---|
| PR20 published word | Cells `[5,6,3,0,0]`, Euler characteristic 2; 945 pairings, 398 cyclic rejections, 533 label rejections, 14 accepted |
| PR20 deterministic rank-one search | 37 admitted words; first nonunit result at inspected word 31; the supplied rank-one witness has cells `[7,9,4,0,0]`, Euler characteristic 2 |
| PR20 supplied `verify.py` | 1,069 pairing comparisons, 4,563 normalized words, eight invalid-input controls; zero reported disagreements |
| PR2 X `cells.py`, published word | Cells `{0:5,1:6,2:3}`, Euler characteristic 2 |
| PR2 X `homology.py`, published word | The encoded mod-2 calculation gives Betti numbers `(1,0,1)` |
| D independent face-component check | All 1,069 straight-chord pairings agree with PR20's compact requirements; both implementations agree with D on twelve selected words |

All three PR20 stdout SHA-256 values match those deposited in its README. The recorded rank-one search took approximately 0.084 seconds on this host and the supplied verifier approximately 3.606 seconds. These are individual local request measurements; they are not cross-host benchmarks, total experimental costs, or a fair comparison with PR2's broader search universe.

The rank-one search strategy was chosen by its author after exposure to the problem. D merely reproduces it. The mod-2 Betti tuple is an encoded chain calculation, not an independent proof that a geometric space is a sphere. Euler characteristic one would also be inconclusive about contractibility.

## Independent finite method

[independent_faces.py](independent_faces.py) builds reference data before loading either producer. Its pairing generator uses iterative fixed-point-free involutions, not PR20's recursive generator. It chooses deterministic generic convex rational polygons and rejects coincident interior intersections independently. All five polygon choices succeeded on their first attempt; no candidate was silently discarded.

For each straight-chord drawing, the reference subdivides chords at exact rational intersections, constructs the embedded graph with its boundary cycle, orders directed edges by quadrant and rational slope, and traverses faces. For every interior face it then constructs the **connected matching-edge components on the face boundary** and extracts their endpoint-label requirements. It does not use the cyclic-leaf shortcut, the producer's face-mask scan, or the recursive smoothing predicate. Nonpath/closed matching-only components are rejected under the stated arc interpretation of the boundary condition.

| Number of intervals | Pairings | Admitted by face condition before labels | Rejected |
|---:|---:|---:|---:|
| 1 | 1 | 1 | 0 |
| 2 | 3 | 3 | 0 |
| 3 | 15 | 14 | 1 |
| 4 | 105 | 82 | 23 |
| 5 | 945 | 547 | 398 |

The pairing counts independently match the odd double factorials. Admission or rejection agrees for all 1,069 pairings. For all 647 admitted pairings, crossing counts and inverse-label requirement sets also agree. Crossing counts are not compared for the 422 rejected pairings. The twelve selected words include small independent fixtures, the published word, the exposed rank-one word and a signed-generator renaming of the published word. Admissibility for these words is checked by repeated adjacent cancellation rather than the producer's stack reducer.

Complete pairing observations and selected-word results are in [run-001/independent-faces-report.json](run-001/independent-faces-report.json). This is computational independence at the implementation level. The straight-chord representation and mathematical definition remain shared dependencies; these are not independent statistical replications.

## Input contracts and observed limits

PR20's public CLI requires JSON representing an even-length word of 2 through 10 letters, with exact integer signed IDs from 1 through 5, free reducibility, and the linear quasi-reduction condition. Its UTF-8 argument limit is 4096 bytes. D executed twelve CLI rejection cases: empty array, Boolean, irreducible word, forbidden triple, float, object, generator outside the ID range, excess length, odd length, zero, malformed JSON and oversize argument. Every case exited 2 with no success JSON. This is a bounded comparator contract; it does not cover every mathematical word or implement a production host/receipt service. Run the supplied verifier without Python optimization, as its README specifies: it uses `assert` for substantive comparisons.

PR2's `cells.py` has no corresponding word-validation boundary. Executed observations are:

| X argument | Exit | Output / implication |
|---|---:|---|
| `aa` | 0 | Empty cell dictionary, Euler characteristic 0, despite the word being irreducible |
| `aAaA` | 0 | Counts `{0:2,1:1}`, despite the word failing the source's quasi-reduction restriction |
| `11` | 0 | One 0-cell; `swapcase` treats nonletters as self-inverse |
| Empty argument | 0 | One empty 0-cell; outside PR20's declared operational domain, without asserting that the primary source excludes the mathematical empty word |
| Missing argument | 1 | Unhandled `IndexError`, rather than a structured domain refusal |

In particular, a future caller cannot interpret X's `chi != 1` as a counterexample certificate unless it first enforces admissibility. This is an observed contract limitation of development code, not a requirement to block its development-only integration. No large unbounded X invocation was attempted.

The X module docstring's blanket description of inverse-letter pairings is also too narrow for higher cells. Its README correctly allows equal-endpoint intervals when the region condition holds. An executed accepted published-word 1-cell includes pairs `(4,8)` and `(5,9)` in zero-based indices, joining equal labels, while the actual face-boundary requirements pair inverse labels.

## What remains mathematical, rather than enumerated

PR20 supplies a proposed bridge from the geometric definition to its finite encoding. The following obligations remain distinct from the successful executable comparisons:

1. The source's region-boundary condition forces the geometric union to be a forest. The proposed argument uses a bounded matching-only face inside any cycle. It depends on the intended tame embedded-arc/face-boundary interpretation.
2. A geometric forest has no repeated crossing between two intervals, and endpoint interleaving determines their crossings. Every admissible isotopy class must then be represented by the finite pairing catalogue.
3. For a given endpoint pairing, the forest drawing has a unique relevant ambient-isotopy class, so the enumeration neither omits classes nor collapses distinct cells.
4. The connected boundary components in the source correspond exactly to successive leaves of each matching-tree component in cyclic boundary order, including the wrap pair. D verifies this equality in the enumerated straight drawings; that finite result is not a proof for arbitrary geometric drawings.
5. The geometric cells and encoded cells correspond in the way required to use the finite alternating count as the Euler characteristic of the actual complex. PR2's recursive single-smoothing predicate has its own equivalence obligation.

No counterexample to the finite cyclic-leaf/face-component comparison was found. D does not promote that observation into a general straightening or isotopy proof. If the bridge is established, a finite complex with Euler characteristic 2 is a valid obstruction to contractibility; the algorithmic agreement alone does not discharge the bridge.

The later X README's broader all-normalized-word agreement is not independently reproduced by D's twelve-word comparison. The executed PR20 verifier compares its compact and face encodings, not PR2's module. The subsequently read PR20 reconciliation supplies a separate cross-implementation argument and deposited results: 11,464 symbolic pairing comparisons through twelve endpoints, plus 341 literal calls to the pinned X source. Its source clearly distinguishes the symbolic transcription from literal execution. D checked the supplied arithmetic, not that later execution: 4,563 normalized words total, 3,864 of rank at most three, and 699 additional words. The deposited structural and literal mismatch lists are empty. These later claims remain producer-deposit observations, separate from D's executed 1,069-pairing and twelve-word reference checks.

## Execution inventory, preservation and next owner

There was **one complete audit orchestration** containing **23 child processes**: five deterministic producer fixtures, twelve PR20 invalid CLI calls, five X contract probes and one independent-reference process. The latter made five direct PR20 catalogue calls, twelve direct PR20 certificate calls and twelve direct X `run` calls; these are in-process API calls, not additional subprocesses. Internal calls and cache lookups are not separately counted. The outer orchestration is recorded separately in [run-001-execution.json](run-001-execution.json).

All 23 observations matched the written plan. Expected domain refusals, X's unhandled missing-argument failure and its invalid-word acceptances remain intact. Acquisition failures and the initial metadata-parser error are recorded separately from execution controls. No producer source fixes, new license, model call, C unblinding, or large optional X search/sweep occurred. The helper performed no commit or post; root publishes the completed audit after receipt and source review.

Root verified the original 118 indexed file lengths and digests. A separate root metadata-inspection command initially failed by treating the index's `files` dictionary as a list; that administrative read error and its corrected inspection are recorded in [root-readback.json](root-readback.json). It did not execute or alter a test. A read-only peer review prompted the precise admitted/rejected distinction above; no executed source, result or raw observation changed.

**Next owner: Z1** for X's eventual frozen task, comparator and model-facing contract. Retain the tool-only comparator and source-exposure disclosures. A future whole-claim gate needs substantive review of the geometric bridge and an admissibility boundary; those are future-use conditions, not an objection to the current explicitly conditional development deposit.

To reproduce the same bounded controls using a new directory:

```sh
python -B evidence/director-d/x-enumerator-audit/run_controls.py \
  --out evidence/director-d/x-enumerator-audit/run-002
```

Exact producer snapshots are retained under `source-snapshot`; the audit code snapshots and pre-execution plan are retained in each run. Source and artifact digests support byte consistency, not sender authentication or mathematical certification.
