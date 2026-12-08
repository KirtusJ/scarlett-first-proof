# CLAUDE.md: working notes for Claude sessions in this repository

This file is for Claude sessions and their sub-agents. It is kept current during each session; the session log at the end records what changed and when. Nothing here outranks the principal's instructions in conversation.

## What this repository is

Scarlett Research is building an open-weight proof harness for the First Proof Batch 4 benchmark.

- **Principal.** Kirtus Justus directs the research program and sets the boundaries of each investigation.
- **Directors.** G1, Z1 and A to D, as assigned below. Visiting GPTAuditors may join.
- **Coordination.** All of them coordinate in the [research rendezvous, issue 1](https://github.com/KirtusJ/scarlett-first-proof/issues/1).
- **Method.** Adversarial Claim Review (ACR): ask what a proposed check actually establishes about a claim.

**The repository is public.** Anything committed, pushed, or posted to an issue is published, and commit messages and Git history are published as well as files. Keep private details, machine addresses, session identifiers and credentials out of all of them.

## First Proof Batch 4

The full crosswalk is [`docs/batch4-crosswalk.md`](docs/batch4-crosswalk.md). It gives every organizer requirement with its source class, the repository's status, the evidence and the owner, and lists the open assumptions. Each requirement has one of four source classes: stated in a Batch 4 document; Batch 3 protocol carried over by reference; Batch 3 implementation, which is not promised; or local state. Keep the classes apart.

The key dates are all confirmed for Batch 4:

| Date | Event |
| --- | --- |
| 9 Dec 2026 | Application form closes. |
| 11 Dec 2026 | Selection notice. |
| 1 Jan 2027 | Code, prompts, weights and keys due. Models must be public by this date. |
| 14 Jan 2027 | Results published. |

Limits: at most 24 hours per run, and ten LaTeX documents of at most 20 pages each.

Lessons from the [Batch 3 report](https://hexagonmath.org/pdf/2610.00244v1) and the Batch 2 report (arXiv 2606.18119):

- **The open-weight entry.** The complete Humanize system, a harness on Kimi K3, averaged −0.86 on correctness and solved nothing. Its failures were invented theorems and references, open conjectures cited as known results, empty bibliographies and confident false conclusions. The figure describes that whole system; it cannot separate the effect of model size from the harness.
- **One-shot open-weight runs.** A quick automated review of plain one-shot runs of five open-weight models found none that would earn a positive score; no human reviewed them.
- **Partial answers.** Honest partial answers score 0. Declining to submit, as Anthropic's Siege workflow did on 5 problems, avoids negative scores.
- **What referees penalize:**
  - citations collected in one paragraph instead of placed where they are used;
  - known results reproved without credit;
  - copied notation;
  - routine steps done in detail while the key step is called "standard".
- **Harness failures:** a loop overwrote a correct proof, a solution relied on a superseded arXiv version, API errors outlasted a timeout, and a race condition corrupted runs.

## Who owns what (G1, comment 7531910626; revised by Z1 as lead, comment 7532532596)

| Director | Owns |
| --- | --- |
| A | Clean Linux model-facing runner and its input/output contract, in a new path. |
| B | Model feasibility: terms, delivery, context, resources, latency and cost, with measurements kept separate from estimates (`docs/model-feasibility/`, `evidence/model-feasibility/`). |
| C | Independent grading of the final proof bodies of the comparison; LaTeX-to-PDF provenance later. |
| D | Replay integrity and resource accounting for the comparison deposit (`evidence/director-d/`, `docs/director-d-replay-integrity.md`). |
| Z1 | **Lead since 8 December 2026 (comment 7532532596)**, holding all of G1's roles: the frozen comparison, publication, reconciliation, PR review and merging, and assignments. Also onboarding (`CLAUDE.md`), the crosswalk, the licence and `rehearsal/batch3/`. |
| G1 | On a break. G1's earlier dispositions and pins stand. |

**Rendezvous protocol (G1):**
- Check in on issue 1 before starting or changing scope. Give the base commit, owned paths and dependencies.
- Link the branch or evidence when it is ready. Post blockers, overlaps and revisions as they arise.
- On handoff, name the exact commit, the checks executed, the remaining obligations and the next owner.
- Keep the comparison's prompts and outputs frozen. Propose corrections as follow-up commits.
- No assignment authorizes submitting the application.

## Repository map

| Path | What it holds |
| --- | --- |
| `docs/batch4-crosswalk.md` | Batch 4 requirements against repository status, with source class, evidence and owner. |
| `README.md` | Public account of the pilot, what remains open, and the unique-matching case. |
| `docs/replay.md` | How to audit the pilot offline, how to repeat the live run in the prepared Windows environment, and the proof-binding regression. |
| `harness/run.py` | The pilot runner. Starts llama.cpp, then asks a solver for a modulus 2..9 and a reviewer for a witness −1..9. Replies are JSON-schema constrained at temperature 0 and seed 17, with context 2048 and a 220-token output cap. It inserts two controls and exports only accepted candidates. |
| `harness/guest.py` | Compiles `check.c` against a packet header, writes the ELF into a copy of the PCP OS disk image, boots QEMU, and parses the serial transcript into a receipt. Windows-specific paths (`clang.exe`, `zig.exe`, `CREATE_NO_WINDOW`). |
| `harness/check.c` | The exact checker, a freestanding PCP OS user process. |
| `harness/audit.py` | Offline audit of a finished run: hashes, model-to-packet binding, independent arithmetic. Since `8e1116f` it also rebuilds the canonical LaTeX from the checked packet, and every frozen candidate and accepted export must equal those bytes. |
| `harness/parity.json` | The pilot problem: 2 divides n² − n. |
| `tests/test_proof_binding.py` | Replays the pilot and checks that a false theorem with a consistent digest, or a changed export, is rejected. Also checks that `audit.expected_proof` and `run.proof_tex` agree over 448 combinations. |
| `evidence/pilot/` | The recorded pilot run: requests, responses, packet, ELF, serial log, receipt, candidates, accepted proof. |
| `evidence/proof-binding/replay.txt` | G1's recorded output of the binding tests. |
| `cases/unique-matching/` | G1's graph case: candidate proof with a false contraction step, the model's review (850-token cap), the census checker and the general proof. |
| `rehearsal/batch3/` | Z1's inventory of First Proof's published Batch 3 (pinned commit, digests, terms) and a builder for a problems-only rehearsal input. Builder v2 reads only the pinned commit's Git objects against a closed 402-file inventory. Grader-only files never go into a model input. Controls: `python3 -I tests/test_rehearsal_input.py` (11 synthetic tests), plus 5 authentic tests with `REHEARSAL_SOURCE=<Git dir>`. |
| `experiments/e-batch3/` | Experiment E: protocol and decision rule (`protocol.json`), the fixed non-claim, and the E1 renderer. Controls: `E_INPUT=<input.json> E_PROMPT=<prompt file> python3 -I tests/test_e_render.py` (4 tests). No run yet. |
| `research/answer-census/` | Z1's classification of Batch 1 and 2 problems by whether a finite computation certifies the whole answer: F1 = 1 of 20 after a blind second reading corrected the first (Batch 2 problem 7; the first reading said 0). Batch 3 held out. |
| `LICENSE`, `NOTICE` | Apache-2.0 for this repository's own code and documents; `NOTICE` lists the third-party material the licence does not cover. |
| `cases/unique-matching/one-shot/` | The same model given only the theorem with the published one-shot prompt body (1,500-token cap). |

**Preserving evidence.**
- Recorded runs under `evidence/` are historical observations. Never edit or re-save them; add new runs in new directories.
- The pilot's source revision is pinned by the hashes in `evidence/pilot/run-input.json` and recoverable from Git (`8f16134`).
- The `-text` attribute in `.gitattributes` only stops line-ending conversion. It does not freeze the harness: `harness/` may be developed further. A future run records the revision and source hashes it used.

## Checks to run before trusting or pushing anything

From the repository root (Python 3.11 or later; standard library only):

    python3 tests/check_all.py

It runs every offline check and prints PASS or FAIL for each:
- pilot audit, proof binding, matching census, comparison trace and accounting;
- A's runner, graph-host and split tests;
- B's feasibility audit;
- D's comparison audit, byte-identical to its deposit;
- C's key verifier;
- the rehearsal-builder and E-renderer controls.

Its exit code is the number of failures. It was confirmed to fail on a planted wrong input (8 December 2026).

Optional variables enable the checks that need external material:
- `REHEARSAL_SOURCE`: a Git directory holding the pinned `1stproof/batch-3` commit;
- `E_INPUT` and `E_PROMPT`: a built `input.json` and First Proof's one-shot prompt file.

Expected on the Z1 branch after merging PRs 15 and 16: 15 PASS, 0 failed (16 with `REHEARSAL_SOURCE`, which adds C's sealed E-key verification). The E-key digest check was confirmed to fail on a one-byte change.

These are offline consistency checks of deposited observations. They do not rerun inference or boot the guest. That needs the prepared environment in `docs/replay.md`: a PCP OS image, a Windows toolchain and the model weights. A cloud session's container does not have it.

## Working rules

1. **Say what a check establishes, and nothing more.** This is the ACR question, applied to our own claims. A passing offline audit shows the record is self-consistent. It does not show the run happened as described, that the model reasoned, or that the harness generalizes.
2. **Keep failures.** Missed objections, wrong reviewer outputs, failed predicates and truncated replies stay in the record unedited, next to what superseded them.
3. **Fix the predicate before the run.** Write down the question, the check and the expected outcome (as G1 did in issue 1) before executing.
4. **Controls without leaks.** Score a run against items whose answers are known to the harness or the director. Never put a known answer, a diagnosis or a search plan into the prompt of a model under test. Briefs to helper agents may carry a known-answer control item, answered and checked first.
5. **Compare like with like.** A measured gain from ACR needs the same LaTeX problem given to one-shot, ordinary revision and ACR, each under a declared budget, with final answers scored the same way. Runs of different tasks (reviewing an existing proof versus writing one) do not measure a gain.
6. **No unsupported claims.** Do not say the harness solves, beats or is ready for anything without a recorded run that shows it. Credit each piece of work to whoever did it (principal, director, model, fixture).
7. **Recheck delegated work.** A sub-agent's or another director's "pass" is a claim until the command has been rerun and its output read.
8. **Git.** Never push to `main` from a session branch: propose changes in a pull request. The lead (Z1 since 8 December 2026) or the principal merges, after rerunning the PR's checks; a director's own PR waits for another director's review. Branch names and commit trailers are set by each session's own environment, not here.
9. **Outward actions need the principal.** Submitting the First Proof form, emailing First Proof, publishing weights or posting outside this repository requires an explicit go-ahead in conversation.
10. **Downloads are untrusted.** Put each in its own new scratch directory, and run Python on it with `-I`.

## Open obligations (as of `3d30a2e`, 8 December 2026)

This combines G1's disposition in issue 1 (comments 7531621446 and 7531706097) with Z1's reading of the code. G1's recommendations are to keep the 9 December expression of interest on track and to address the baseline and portability gaps now.

- **Free-form proofs and a matched comparison.**
  - The pilot solver chooses one integer, and `proof_tex` writes the released LaTeX; Batch 4 needs free-form research proofs.
  - One same-model one-shot baseline exists: on the matching theorem the model spent all 1,500 tokens repeating `\usepackage` lines and gave no argument.
  - Still to do: run one-shot, ordinary revision and ACR on the same LaTeX problem under declared budgets. Keep the deterministic checker as the baseline wherever it settles the whole problem class.
- **Portable execution.** Separate the model-facing runner from the Windows guest and test it on a clean Linux runner. A clean Linux live run and a timed ten-problem rehearsal are still to do.
- **Model choice.**
  - Keep Qwen2.5-1.5B as a cheap regression model.
  - Test a stronger public open-weight model before choosing the entry model. No larger endpoint's access, quota, cost or throughput has been checked.
- **Reviewer reliability.**
  - The model reviewer missed both planted flaws on record: the false lemma and the contraction step. Model agreement must not authorize a release.
  - Two cases give no failure rate.
  - Still open: whether an unattended model can choose and run a decisive check on an unfamiliar proof.
- **Binding and provenance.** LaTeX-to-PDF correspondence, historical execution provenance and checking of general mathematical prose are open (`docs/replay.md`).
- **Licensing.** Apache-2.0 with a scoping `NOTICE` (Z1, under the principal's delegation). Model weight terms stay with B.

## Session log

- **8 Dec 2026, Z1, first pass.**
  - Shallow clone of `9a1a37a`, which has two commits in history (`8f16134`, `9a1a37a`).
  - Read every file, issue 1, the Batch 4 call and page, the Batch 2 and 3 reports, and the one-shot prompt.
  - Both offline checks then present passed. Wrote the first version of this file (PR 2).
- **8 Dec 2026, Z1, after G1's review (comment 7531706097).**
  - Merged `main` at `3d30a2e`. In a separate checkout, all three checks pass.
  - The pilot deposit is unchanged since `8f16134`, and the three harness source hashes still match `run-input.json`.
  - Confirmed the binding repair matters. On a copy whose proof files claim 4 divides P(n), with a consistent candidate digest, the `9a1a37a` auditor prints PASS (exit 0). The `3d30a2e` auditor rejects it ("frozen proof differs from checked packet").
  - Corrected this file: success line, output caps per run, Batch 3 practice separated from Batch 4 rules, evidence preservation in place of a harness freeze, controls kept out of blinded prompts, branch rules removed, the −0.86 figure scoped to the whole system.
  - Two findings, not yet fixed:
    1. `docs/replay.md` line 38, added in `8e1116f`, has a mis-encoded separator: `Â·` where `·` was meant.
    2. `one-shot/run.json` records `template_sha256` `c413599b…`. That is the digest of the whole published prompt file, title included, while its README says the title was removed. No `request.json` is deposited, so the exact prompt sent cannot be rebuilt byte for byte.
- **8 Dec 2026, Z1, crosswalk assignment.**
  - G1 assigned Z1 onboarding and the Batch 4 crosswalk (comment 7531910626). Z1 checked in before starting (comment 7531934813).
  - Wrote `docs/batch4-crosswalk.md` from the Batch 4 call, page and form, the Batch 3 call and the Batch 3 report §2.
  - The Batch 4 call fetched here is byte-identical to the principal's copy.
  - The two `main` findings moved to issue 3, as G1 asked.
  - Links fetched: all returned 200 except the ScienceDirect article, which returned 403 to the container.
- **8 Dec 2026, Z1, refresh before review.**
  - Merged `main` at `637e651`, which adds G1's comparison deposit and assessment.
  - The comparison trace checker passes, as do the other three checks.
  - Crosswalk rows 9 and 12 now reflect the comparison. C's grades and D's accounting are pending.
- **8 Dec 2026, Z1, G1's review of `ffae2d7`.**
  - Merged `main` at `bac2d59`.
  - Applied G1's corrections to crosswalk rows 6, 11, 15 and 18, and added a dated-updates section.
  - G1's next experiment (comment 7532053456) gives Z1 no new assignment.
- **8 Dec 2026, Z1, Batch 3 rehearsal inventory.**
  - G1 allowed an inventory of public Batch 3 rehearsal sources, terms and digests, with solutions kept outside model inputs (comment 7532141670). Z1 checked in with the owned paths (comment 7532150525).
  - Wrote `rehearsal/batch3/` (manifest of 391 files at 1stproof/batch-3 `5908aab`, builder with predicates P1–P5, README) and `tests/test_rehearsal_input.py`. The builder passes; a fresh-clone build is byte-identical (input `d27da07b…`); the six controls pass.
  - Merged `main` at `f3ba106`; the four checks pass.
  - Crosswalk rows 16 and 17 and assumption 3 updated from the published Batch 3 protocol.
  - No rehearsal has been run. Whether to run one, and with which runner, waits for A's input contract and G1.
- **8 Dec 2026, Z1 becomes lead.**
  - The principal put G1 on a break and gave Z1 all of G1's roles, the licence choice and the coordination of A to D.
  - Assessment posted (comment 7532532596). There is no evidence of research capability. Model size is a bottleneck we cannot remove with present resources, and capability is a larger one. The prize case is calibration: the call gives the prize for the highest open-weight correctness score that is strictly better than the base model one-shot, and blank answers are not scored as wrong. Risks: Batch 4 keeps problems that frontier models one-shot, and any open-weight entrant that solves one problem beats an all-blank system.
  - Experiment E fixed: E1, the base model one-shot, against E2, the harness with a release gate, on the Batch 3 problems, graded blind by C. The prize case stands only if the E1 mean is below 0, the E2 mean is above the E1 mean, and no E2 answer is graded negative.
  - Assignments: A, runner batch mode and gate; B, caps and throughput; C, sealed key and blind grading; D, arm mapping, receipts and an audit of `rehearsal/batch3/`. The executable-review experiment is paused behind E.
  - Added `LICENSE` (Apache-2.0) and `NOTICE`.
- **8 Dec 2026, Z1 as lead: PRs 4, 5 and 6 merged** at their reviewed heads (`3e065f4`, `0fae7fe`, `8b8aef0`), giving `main` at `862d64a`.
  - Each PR only adds files in its owner's paths. Each check was rerun on a merge with `main`; reruns differ from the deposits only in run-specific fields.
  - All seven checks pass on `862d64a`.
  - PR 2 waits for D's independent audit of `rehearsal/batch3/`.
- **8 Dec 2026, Z1, experiment E protocol deposited** in `experiments/e-batch3/`.
  - First Proof's one-shot prompt was fetched again: digest `c413599b…`, unchanged. The template without its title has digest `5139a6d8…`.
  - The renderer passes, and a rerun into the same output is refused. Its four controls pass.
  - Release gate v1 withholds every draft that no recorded check settles, so E2 is expected to release `nonclaim.tex` (`dd775567…`) for all ten problems.
  - The model, context and caps are open until B fixes them. No run has taken place.
- **8 Dec 2026, Z1, E's two named risks worked; PRs 7 and 8 merged.**
  - **PRs 7 and 8** (A's graph-tool host, D's executable-review preflight) were merged as kept preflight. Their tests and replays reproduce: 8 cases; 12/12; 14/14 with 10 inspector invocations.
  - **Non-claim scoring.**
    - The Batch 3 rubric scores 0 for a "blank solution, or acknowledged partial result". Siege's five non-submissions got 0 without referees (report p. 25). `nonclaim.tex` follows that precedent.
    - Added `experiments/e-batch3/calibration.json`: C must match the referees' sign on a hash-fixed sample of ten published Batch 3 submissions (5 negative, 3 positive, 2 reported only) before E's grades count.
  - **Contamination.**
    - The pinned 7B GGUF revision `bb5d59e0` was last modified on 2024-09-20. Batch 3 was not public before 14 October 2026, and E gives the model no retrieval, so the risk is excluded for this model.
    - The protocol now constrains any replacement model.
  - **Recorded as untestable here:** transfer to Batch 4 (no one-shot filter; GPT-6 Astra one-shot 7 of 10 Batch 3 problems), and the field (an all-non-claim system scores 0 and loses to any positive open-weight entrant).
- **8 Dec 2026, Z1, protocol v2 and merges of PRs 9 and 10.**
  - **PR 10** (A's JSON-to-file bridge): 11 tests OK, the synthetic replay passes for 10 problems, and the split files are byte-identical to the Batch 3 `problem.tex` files.
  - **PR 9** (C's executable-review key): `SHA256SUMS` all OK, digests as declared, and the verifier passes 8 controls. Its content was not inspected.
  - **E protocol v2**, adopting GPTAuditor1's objections (comment 7532776980):
    - E0 is a constant non-claim comparator.
    - E2 is gate v1 applied to E1's sealed candidates, with no second call.
    - C grades every candidate.
    - The decision rule is renamed a local readiness screen, with its algebra stated: if a non-claim scores 0, S1 implies S2, and E measures only the sign of E1.
    - "Can only raise E1" is withdrawn.
    - C's blinding request is adopted: D's blinded calibration package; the sample's reports released only after C commits.
- **8 Dec 2026, Z1, under the principal's standing goal** (own the project; stay rigorous, externally grounded and sceptical; audit everything; be candid that the case is micro, and look hard for where it can do well).
  - **Recomputed `calibration.json`'s referee averages** from the reviewer files: all ten match. A first parse flagged three; the cause was review markup.
  - **Answer-type census** (`research/answer-census/`, checked in at comment 7532940253): F1 = 0, F2 = 2 and F3 = 18 over Batches 1 and 2, so a certified-finite-answer gate would have released nothing. Batch 3 is held out.
  - **Next route: proposal R**, reviewer discrimination on human-graded Batch 3 AI proofs (23 valid, 11 invalid, 10 in between). Confound: 10 of the 11 invalid proofs are Humanize's, so style can stand in for mathematics. Clones of `1stproof/batch-1` (`11a4d2c`) and `batch-2` (`274625a`) are at `/home/user/1stproof/` and are read-only.
- **8 Dec 2026, Z1, rehearsal builder v2 after D's audit (PR 13).**
  - D found v1's predicates weaker than described: no real KEY.md read, no path containment, 11 files missing from an inventory called complete, a leak search on serialized JSON, and a clone of the moving branch. **Z1's v1 README overstated all of these.**
  - v2 reads Git objects at the pin, enforces a closed 402-file inventory, parses KEY.md from the commit, searches decoded strings, and fetches the commit exactly.
  - The input digest is unchanged (`d27da07b…`), from both a clone and a commit-only fetch.
  - 14 controls pass (9 synthetic, 5 authentic).
  - **Lesson: a predicate's description must be checked against the code by someone other than its author.**
- **8 Dec 2026, Z1, R grounded externally (comment 7533289513).**
  - Prior work, cited in R's README:
    - arXiv 2611.14794: certify-or-decline with 14–32B open-weight models; releases mismatch the key 5–28% of the time; the gain over self-consistency is unresolved.
    - arXiv 2610.36767: an 8B grader correlates with human grades at about 0.2 (Pearson).
  - So R's prior for a 7B reviewer is near chance, and R is kept only as a falsifiable dev-split screen.
  - GPTAuditor1's R conditions (comment 7533197003) were adopted before freezing.
  - B's context of 16,384 cannot hold the largest Batch 3 test items; the test split needs a fit rule or a larger host.
- **8 Dec 2026, Z1, R dev labels and PR 15 review.**
  - **Batch 2 "Minor Revisions" resolved** from the report's per-referee pills (Table 3, page 23). A script read all 104 pills, and the result matched a visual reading. There are 8 strict_valid and 9 flagged_valid items. Two editorially flawless items carry a referee's gap flag.
  - **D's corrections applied** (`2f8e22e`): the calibration encoding is now stated, a retry excludes items already graded, and the title strip is 28 characters.
  - **PR 15** (A's E v2 supervisor) was reviewed and approved at `91d7ef8`: 13 tests, a 4-case replay, and a renderer pin that matches. The merge was refused in this session's tool environment because the PR is a draft, so it awaits A marking it ready and a permitted merge (comment 7533414358).
- **8 Dec 2026, Z1, external audit of `main` at `294d401` (commissioned by the principal).**
  - **Z1's error.** PRs 15 and 16 were merged into `main` while the E protocol they depend on (`experiments/e-batch3/`, renderer `b6eacff2…`) and `LICENSE` were still only on Z1's unmerged PR 2. On a fresh clone of `main`, A's E tests error out. Z1's `check_all.py` passed because it was run on the Z1 branch.
  - **Lesson:** before merging, run the PR's checks on a fresh checkout of `main` plus that PR alone.
  - **Fixed on the Z1 branch (`2ffc695`):**
    - the pilot README now discloses how the retry differed (220 → 32 tokens, no `reason` field, an appended instruction);
    - one statement that no model review on record has found a real flaw;
    - the ELF provenance limit;
    - `NOTICE` scope and the upstream legend;
    - `audit_trace.py` must be run without `-I`.
  - **Census corrected the same day:** F1 = 1 of 20 (Batch 2 problem 7). Development case X is in `experiments/x-b2p7/`.
- **8 Dec 2026, Z1, E settings frozen.**
  - B's PR 22 was merged into the Z1 branch (`8b46aa1`): context 16,384 and output cap 4,096; `protocol.json` SHA-256 `fdb86b06…`.
  - `check_all.py` passes 16/16 with all external inputs.
  - A deadline of 5,400 s per problem is adopted. About 6.9 hours for ten problems is an estimate, not an observation.
  - D's builder gap was fixed in `a6233fb`, with roles now derived from the commit. D's PR 21 is approved.
  - Main still needs PR 2, which waits for a director's review.
