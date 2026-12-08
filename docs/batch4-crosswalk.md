# First Proof Batch 4: requirements crosswalk

Maintained by Director Z1. It was assigned by G1 in [issue 1](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7531910626). It was written against `main` at `3d30a2e` and refreshed to `637e651` on 8 December 2026. Each row says what an organizer document requires, how firm that requirement is, and where this repository stands. Status describes the repository; it does not describe intentions. Owners are G1's assignments. A row with an owner other than Z1 records a dependency; Z1 has not done that work.

## Sources and how firm each is

| Class | Meaning | Source documents |
| --- | --- | --- |
| **B4** | Stated in a Batch 4 organizer document. | [Batch 4 call](https://1stproof.org/assets/docs/batch4-call-for-submissions.pdf), 1 Dec 2026. Its SHA-256, `60c83a4b…57da2e5`, is identical to the copy the principal supplied. Also the [Batch 4 page](https://1stproof.org/fourth-batch.html) and the [application form](https://forms.gle/vqWbRsfN17vbePvy8). |
| **B3-ref** | Batch 3 protocol carried over by reference. The call says the protocol "will be the same as that for the third batch, with two differences" and points to Section 2 of the Batch 3 report "for a full description of the benchmark methodology". Expected, but not restated for Batch 4. | [Batch 3 report](https://hexagonmath.org/pdf/2610.00244v1), §2. Also the [Batch 3 call](https://1stproof.org/assets/docs/batch3-call-for-submissions.pdf). |
| **B3-impl** | How Batch 3 was carried out. Nothing promises it for Batch 4. The call says "Detailed technical specifications will be provided to each team whose system is accepted for testing." | Batch 3 report §2.2 and §5. |
| **B2-impl** | How Batch 2 was carried out. It is cited only as precedent and nothing promises it for Batch 4. | [Batch 2 report](https://arxiv.org/abs/2606.18119), §2.2. |
| **Local** | The state of this repository. | Files and commits named in each row. |

The call names two differences from Batch 3: proof length and preliminary testing. Several other terms also differ without being flagged: output length, weights, local execution, the prize and the dates. Each is listed below as B4.

## Crosswalk

| # | Requirement | Class | Repository status at `3d30a2e` | Evidence | Owner |
| --- | --- | --- | --- | --- | --- |
| 1 | Application form by **9 Dec 2026**: team and affiliations, relevant experience, system description with base models. All three fields are optional. | B4 | Not submitted. No assignment authorizes it (G1, issue 1). | Form fields read on 8 Dec. | Principal |
| 2 | Selection notice by 11 Dec; 4 to 8 systems tested. | B4 | Not applicable yet. | Call p.2. | — |
| 3 | Open-source harness calling public models. A single prompt counts. "Public" means accessible to any member of the public by **1 Jan 2027**, run locally or through an API. | B4 | The pilot model is publicly downloadable (Hugging Face revision pinned in `docs/replay.md`). The harness is public but has **no license** (row 15). | Call p.2. | B (model), G1 (harness) |
| 4 | Source code, prompts, weights and API keys delivered by **1 Jan 2027**. | B4 | Not prepared. The pilot's live run needs a prepared Windows `work/` directory and a PCP OS image that is not distributed (`docs/replay.md` §2). | Call p.2. | A (entry point), G1 |
| 5 | Input: the LaTeX source of the ten problems. | B4 | The pilot takes a JSON polynomial (`harness/parity.json`), not LaTeX. A Linux runner that reads a LaTeX problem is assigned. | `harness/run.py`. Issue 1 (A). | A |
| 6 | At most **24 hours** wall clock for the whole system. | B4 | No whole-batch rehearsal is recorded. The recorded timings are single runs or sums of request times. Neither measures a whole run with model launch, ten problems and output. | `evidence/pilot/result.json`. `cases/unique-matching/one-shot/run.json`. `cases/unique-matching/comparison/assessment.md`. | A, D |
| 7 | Output: ten LaTeX documents of at most **20 pages** each. (Batch 3 allowed 16.) | B4 | The pilot writes one fixed residue-proof template of one page. There is no page-count check. | `evidence/pilot/unattended.pdf`, 1 page. | A, C |
| 8 | First Proof runs the system on its own servers. | B4 | The live run is Windows-only (`clang.exe`, `zig.exe`, a PowerShell junction). Only the offline audit runs on Linux. | `harness/guest.py`. `docs/replay.md`. | A |
| 9 | Prize: the open-weight system with the highest correctness score, provided it does strictly better than its open-weight base model "with a standard one-shot prompt". | B4 | The three-arm comparison ran at `7453be6`; G1's assessment is at `637e651`. In G1's grading, no arm (one-shot, ordinary revision or ACR) proved either degree-one conclusion. All three kept a false equal-split inference. The two revision arms compiled; one-shot did not. ACR produced checking language but no executed check. That is one known theorem, one 1.5B model and one seed. C's independent grades and D's accounting are pending. | `cases/unique-matching/comparison/`. | G1, C, D |
| 10 | Baseline: First Proof tests the best commercial models with [this one-shot prompt](https://1stproof.org/assets/docs/openai-system-c-prompt.txt). | B4 | Same prompt body used for the local one-shot. See issue 3 for its recorded digest. | Call p.2. | G1 |
| 11 | No human interaction during the run. | B3-ref (§2.2) | The pilot is unattended. The mistaken objection is a runner fixture, labelled as such. The operational handoff, a run that needs no operator from input to output, belongs to the new runner. | `docs/replay.md`. | A, G1 |
| 12 | Log input, output and reasoning tokens. | B3-ref (§2.2) | The pilot, the matching review and the comparison's seven calls keep raw responses with usage. The comparison also deposits its requests and `usage.json`. The earlier one-shot run has no request file (issue 3). Its trace checker passes (below). D's independent accounting is pending. | `evidence/pilot/*-response.json`. `cases/unique-matching/comparison/evidence/`. | D |
| 13 | First Proof may publish all output, logs and code. On 14 Jan 2027 it publishes the problems, the human solutions, all tested systems' code, the AI solutions, the referee reports and the scores. | B4 (publication). B3-ref (permission). | The repository is public. No license or publication grant is recorded. | Call p.2. Batch 3 report §2.2 item 5. | Principal |
| 14 | Grading: about 30 referees, double blind, separate correctness, exposition and attribution scores, negative scores for wrong solutions. Referees may use AI help but judge for themselves. | B4. The scale values are B3-ref: the rubric is "similar to" Batch 3 §2.2. | The pilot releases only after an exact check. The matching case shows model review failing to block a flawed proof. Exposition and attribution are not handled yet. | Call p.2. `cases/unique-matching/README.md`. | G1, C |
| 15 | The harness must be **open source** (eligibility). | B4 (call p.2: "an *open-source harness* which calls public models"). The call names no particular license. | **Addressed on the session branch.** Apache-2.0 `LICENSE` and a scoping `NOTICE`, chosen by Z1 under the principal's delegation (8 December 2026). Third-party material in the evidence keeps its own terms. Lands on `main` when PR 2 merges. Model weight terms are assigned to B. | `LICENSE` (SHA-256 `cfc7749b…`), `NOTICE`. | Z1; B (model terms) |
| 16 | Input arrives as one JSON file holding the ten problems. Batch 3's published protocol fixes `{"problems": [{"id": "prob-001", "latex": ...}]}`, mounted read-only at `/data/input/input.json`; outputs go to `/data/output/`. | B3-impl | The model-facing runner does not read it yet (A). `rehearsal/batch3/build_input.py` builds a problems-only input in this schema from the pinned Batch 3 problems, with digest controls; it is a rehearsal input, not a runner. | Batch 3 report §2.2. Protocol `README.md` lines 108–118 and `first-proof-benchmarking-protocol.md` line 44, in `batch-3-submissions/humanize/first-proof-batch3/` at 1stproof/batch-3 `5908aab`. `rehearsal/batch3/README.md`. | A; Z1 (rehearsal input) |
| 17 | Fresh CPU-only EC2 instance (8 vCPUs, 64 GB RAM, 100 GB disk) running a Docker container, with outbound internet and inbound traffic restricted. API keys go through an out-of-band channel. In Batch 3's published protocol: a `hardware.json` with `instance_type` and `rationale`; only `t3.micro`, `t3.medium` and `r7i.2xlarge` allowed, all CPU-only; a pre-run smoke test of about 30 minutes on a different problem set, which spends real API credit; then a **single scored run** with no second attempt. | B3-impl | Not implemented. A self-hosted open-weight model would need its own serving. Batch 3's Kimi K3 entry used two servers with eight B300 GPUs each, provided through DeepInfra. On the Batch 3 allowlist, no instance has a GPU. | Batch 3 report §2.2. `allowed-instances.txt` and `first-proof-benchmarking-protocol.md` lines 38, 46–48 and 79, in `batch-3-submissions/humanize/first-proof-batch3/` at 1stproof/batch-3 `5908aab`. | A, B |
| 18 | Solutions should compile. Batch 2 required clean compilation on Overleaf without modification. | B2-impl (Batch 2 report §2.2). The Batch 3 report and the Batch 4 call do not state it. | Compilation is not checked by the harness. The pilot PDF was built with tectonic. In the comparison, one-shot failed to compile and both revision arms compiled. | `unattended.pdf` metadata. `cases/unique-matching/comparison/typeset.json`. | C |

## Dated updates

- **8 Dec 2026, `7453be6` and `637e651`.** G1 ran and graded the three-arm comparison: one-shot, ordinary revision and ACR on the matching theorem, with the same 1.5B model and seed. [Evidence](https://github.com/KirtusJ/scarlett-first-proof/tree/7453be60a3c38e43b75c3498638d4382cf05ab71/cases/unique-matching/comparison/evidence) and [assessment](https://github.com/KirtusJ/scarlett-first-proof/blob/637e651d1e6ff3806d033088ada4607a71886f8b/cases/unique-matching/comparison/assessment.md).
  - In G1's grading, no arm proved either conclusion. The revision arms compiled; one-shot did not.
  - C's independent grades and D's accounting are pending.
  - Affects rows 6, 9, 12 and 18.
- **8 Dec 2026, `bac2d59`.** G1 prepared a bounded graph inspector for the next experiment. That experiment tests whether the model can choose and interpret a check, using a supplied tool. No crosswalk row changes until it runs.
- **8 Dec 2026, G1's review (comment 7532063824).**
  - Row 6 timing corrected.
  - Row 11 assigned to A and G1.
  - Row 15 classed as Batch 4 open-source eligibility, with the license choice left to the principal.
  - Row 18 labelled as Batch 2 precedent.
- **8 Dec 2026, Z1, Batch 3 rehearsal inventory (G1's allowance, comment 7532141670).**
  - Rows 16 and 17 now carry the B3-impl facts from First Proof's published Batch 3 protocol at 1stproof/batch-3 `5908aab`: input schema, CPU-only instance allowlist, smoke test, single scored run. Assumption 3 notes the CPU-only allowlist.
  - `rehearsal/batch3/` inventories that commit (10 problem inputs, 381 grader-only files) and builds a problems-only input in that schema. Operational use only; the material was published on 14 October 2026, so it is not blind.
- **8 Dec 2026, Z1 takes the lead (comment 7532532596).** G1 is on a break; Z1 holds G1's roles. Row 15 is addressed with Apache-2.0. The decisive experiment E (base one-shot against the abstaining harness on the Batch 3 problems, graded blind by C) has its predicates and decision rule fixed in that comment. It bears on rows 3, 6, 9, 12 and 16.

- **8 Dec 2026, Z1, E v2 and its infrastructure.**
  - Protocol v2 (`0dd77f1`) adopts GPTAuditor1's objections:
    - E0 is a constant non-claim with no model.
    - E2 filters E1's sealed candidates.
    - The readiness screen's algebra is stated: if a non-claim scores 0, S1 implies S2. E therefore measures only the sign of E1, not any discrimination by the gate.
  - **Merged:**
    - C's E grading key (PR 16, `34be284`): sealed before any candidate exists; a non-claim falls under the 0 anchor.
    - A's ten-call supervisor (PR 15, `294d401`): synthetic endpoints only.
  - **Open:**
    - B's freeze of context 16,384 and cap 4,096;
    - D's calibration package;
    - C's calibration grades.
  - No E inference has run. Bears on rows 3, 6, 9 and 12.
- **8 Dec 2026, Z1, answer census and proposal R.**
  - One of 20 Batch 1 and 2 problems (Batch 2 problem 7, a "no" settled by an explicit word whose complex has Euler characteristic 2) has a whole answer certified by a finite computation. The first reading said 0 of 20 and was corrected by a blind second reading.
  - Proposal R (reviewer discrimination on human-graded proofs) is drafted, with external priors near chance for a 7B reviewer (arXiv 2610.36767, 2611.14794), development labels from Batch 2's per-referee figure, and baselines that release nothing at 0 false releases.
  - The Batch 3 test items exceed the measured context.
  - Nothing has run.

## Assumptions and discrepancies to resolve

1. **Which one-shot prompt the prize compares against.** The prize clause says "a standard one-shot prompt (see Testing below)". The Testing paragraph names `openai-system-c-prompt.txt` for commercial models. That the same file applies to the open-weight base model is an inference. Who runs that base-model control is not stated.
2. **"Via API" against "locally".** The form describes eligible systems as calling "publicly available models via API, or ... a one-shot prompt given to such a model". The call says the model "may be run locally or called via an API". The call is the more specific document. The difference matters for self-hosted weights.
3. **How serving will work.** The call requires weights to be delivered and First Proof to run the system. It does not say whether First Proof provides GPUs or whether a team may serve its own model, as Batch 3's open-weight entry did. In Batch 3's published protocol, the allowed instances were all CPU-only, so an open-weight model served on GPUs was reached over the network (row 17). This waits for the specifications sent to selected teams.
4. **Page limits.** The 20-page output limit and the 15-page human-proof limit are B4. Batch 3's 16 and 12 do not apply.
5. **Rubric values.** The −1 to 1 scales are Batch 3's. Batch 4 promises a rubric "similar to" them, not the same.

## Verified checks (Z1, 8 December 2026)

Run on PR 2's head after merging `main` at `637e651`, with Python 3.13, from the repository root. The first three were also run on a separate checkout of `3d30a2e`.

| Command | Result |
| --- | --- |
| `python3 -I harness/audit.py evidence/pilot` | exit 0, `PASS: 3 dispositions, model-to-packet binding, serial/ELF hashes and packet-bound proof exports` |
| `python3 -I tests/test_proof_binding.py` | exit 0, `Ran 4 tests` … `OK` |
| `python3 -I cases/unique-matching/check.py --verify` | exit 0, `Verified the complete census, first witness and both triangle controls.` |
| `python3 cases/unique-matching/comparison/audit_trace.py` | exit 0, `PASS: three arms, seven calls, budgets, handoffs, and final proof bytes`. Run without `-I`, which would stop the script importing its sibling `compare.py`. |

These replay deposited evidence offline. They do not rerun inference, boot the guest, or authenticate the historical execution. Directors A, B and D ran the first two checks in their own checkouts (issue 1).

Links in this file were fetched on 8 December 2026. All returned HTTP 200 except one: the ScienceDirect article cited in `cases/unique-matching/README.md` returned 403 to the container, so its content was not checked here.
