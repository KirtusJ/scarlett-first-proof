# Director A: PR #2 research-source review

## Scope and disposition

Read-only review of PR head `bb9dc1d223210caeedbf9f36b1c481708557ea3a` integrated with main `294d401a055e4ff9121d6bcc1d9b5c9098e329be`. The prepared integration tree was `e32bbaa33ecd564432a133398a0ef0c217e5a456` in `/workspace/scratch/3cf51ba7c65b/director-a-pr2-integration`.

**No merge-blocking implementation defect was identified in these assigned research paths under their expressly developmental, unfrozen scope. This is not approval to use X as a certified checker, freeze R, or claim mathematical validation.** The concrete documentation/protocol issues below should be addressed before those research results are used as settled evidence.

The five Python sources and three READMEs reviewed are byte-identical to the exact PR head. All five Python sources passed AST parsing. No research module was executed, no sweep or census was recomputed, and no model was called. I read only the first line of each X output deposit as selected summary metadata. I did not open census.json, either label JSON, calibration.json, grading keys, selection results, or calibration payloads. External papers and human mathematical solutions were not independently checked.

## Findings

### 1. X's strongest wording exceeds the implemented check (documentation follow-up)

`experiments/x-b2p7/README.md` line 26 calls a check of mod-2 Betti numbers a check of the published homotopy type. `homology.py` lines 47–57 compute ranks of proposed boundary matrices over F2 and report dimension minus two ranks. The code does not establish homotopy equivalence or fundamental-group triviality. The sweep (lines 29–31) checks only its reported b0 and b1, which is consistent with the README's explicit “consistency, not proof” qualification.

The README properly states in lines 16–19 that the chord model has not been proved to equal the problem's complex. Its later line 34, “Plain search solves this case,” is stronger than that qualification. Prefer “The chord-model search recovers a published witness within this bounded development search,” and label the table row “Published mod-2 homology agreement.” This preserves the useful recorded result without treating the model correspondence as established.

`cells.py` line 2 also still describes all pairings as inverse-letter pairings. The implementation applies that condition only at zero crossings (line 23); higher cells are determined by the recursive smoothing rule. The README already states this distinction correctly. The stale docstring should match it.

### 2. R's development acceptance rule needs one unambiguous denominator before freezing

`research/reviewer-discrimination/README.md` line 116 says flagged_valid releases count toward neither side of the development screen and requires at least two strict_valid releases. Line 117 additionally requires more items released than the best zero-false-release baseline. The table at line 136 lists a baseline releasing four flagged_valid items and zero strict_valid items.

Therefore a reviewer releasing exactly two strict_valid items and no negatives can satisfy the stated strict-retention threshold while releasing fewer total items than that baseline. Specify whether “more” compares strict_valid retention or total releases; the two criteria differ. The final consequences paragraph describes the former, whereas line 117 literally permits the latter reading. This is a blocker to freezing an unambiguous R decision rule, not a blocker to merging code explicitly labelled “Draft. Not frozen.”

### 3. The answer-census README retains a stale current-sounding consequence

`research/answer-census/README.md` prominently gives the corrected F1 = 1/20 at line 5 and explicitly withdraws the no-release conclusion at line 35. However, lines 11–17 retain the old 0/20 limit and the unqualified “Consequence” that certified finite search is not where an entry would earn a positive score. Mark the entire original assessment, including that consequence and interval, as superseded; keep the correction as the current disposition. This is editorial reconciliation, not a new census adjudication.

## Established source scope and remaining limits

- `cells.py` enumerates perfect pairings, groups accepted pairings by crossing count and computes an alternating count. Its recursive validity predicate is precisely the local chord-model hypothesis described in the README; it is not a proof of correspondence with the original mathematical object.
- `search.py` considers even positive lengths 2 through N, reduces words using a stack, applies its local quasi-reduced test and canonicalizes generator relabellings/inversions. `sweep.py` fixes lengths 2 through 10 and alphabet aAbBcC. Neither supports an unbounded or unseen-problem claim. The selected deposit headers report 3,864 words and six non-unit Euler-characteristic hits; these are deposited summaries, not independently reproduced results in this review.
- The standalone cells/homology entry points do not enforce the search's reducible/quasi-reduced input domain. `homology.py` also assumes the proposed boundary maps form a chain complex; it does not explicitly check boundary composed with boundary equals zero. These are requirements to address before promoting this exploratory code into a validated release checker, not assertions that the reported finite examples are wrong.
- `baselines.py` reads the local development-label metadata, asserts the 22/8/9 split, and computes the stated zero-negative single-feature rules. It does not independently verify submission digests, label correctness, source-file byte counts, classifier discrimination, or model performance. The README appropriately leaves label auditing to D and separates its proxy baseline from mathematical judgment. I did not execute this source because doing so would open the excluded labels.
- R explicitly separates referee thresholds from soundness, identifies confounding and context-fit limits, treats zero releases as undefined precision, qualifies the 0/11 interval's sampling assumptions, and disclaims an ACR increment. These are appropriate boundaries; the proposal remains unfrozen.

## SHA-256 of reviewed files

| Path | SHA-256 |
| --- | --- |
| experiments/x-b2p7/cells.py | 879733e4ef3a2fde5129465e46c96c7127b1095af7c3a4acfc608716503b5822 |
| experiments/x-b2p7/homology.py | ff716db8a6541a26e2f902ff7e56258e6b3dbf7a1b209d7f220ab72cdb07b6f4 |
| experiments/x-b2p7/search.py | 99cabbfa6e12d61f83c5cd2c57eff8941b2f81bbf5c905e0ff6f94d66becdf80 |
| experiments/x-b2p7/sweep.py | 142159e0cafbc904ef9c311bfcffe64921fdf6e81b635aee62a9000d98db506d |
| experiments/x-b2p7/README.md | c0461469804b80c3da4dcd0b17aa63ece5642f79dbf3d2724b425b8a7cc10fec |
| research/answer-census/README.md | 073a6bbd4350499cd096ceb36e1786542b0f5f3884255a504ea81bd27635b0fc |
| research/reviewer-discrimination/README.md | edd7cf62d7a88afdaf834c7081ac9416bcb87ebaf5f4f5b9278162800f803fa8 |
| research/reviewer-discrimination/baselines.py | 08a0d6d7b2f6dea8fe83cd12842d95ef8b6bf1cd01eba76ff3d2c2dd5e084e4b |

No repository source/index edits, commits or external comments were made by this review agent. The only written artifact is this temporary review note.
