# CLAUDE.md: working notes for Claude sessions in this repository

This file is for Claude sessions and their sub-agents. It is kept current during each session; the session log at the end records what changed and when. Nothing here outranks the principal's instructions in conversation.

## What this repository is

Scarlett Research is building an open-weight proof harness for the First Proof Batch 4 benchmark. Kirtus Justus is the principal: he directs the research program and sets the boundaries of each investigation. Other participants (Director G1 so far, Directors A to D, visiting auditors) coordinate in the [research rendezvous, issue 1](https://github.com/KirtusJ/scarlett-first-proof/issues/1). The method is Adversarial Claim Review (ACR): ask what a proposed check actually establishes about a claim.

**The repository is public.** Anything committed, pushed, or posted to an issue is published. Keep private details, machine addresses, session identifiers and credentials out of it.

## First Proof Batch 4: the rules that constrain the work

From the [call for submissions](https://1stproof.org/assets/docs/batch4-call-for-submissions.pdf) (1 December 2026) and the [Batch 4 page](https://1stproof.org/fourth-batch.html):

| Date | Event |
| --- | --- |
| 9 Dec 2026 | Application form closes (three free-text questions: team and affiliations, relevant experience, system description with base models). |
| 11 Dec 2026 | First Proof says which 4 to 8 systems it will test. |
| 1 Jan 2027 | Source code, prompts, weights and API keys due. The model must be public by this date. |
| 14 Jan 2027 | Results published, including all source code, AI solutions, referee reports and scores. |

- **Eligibility.** An open-source harness that calls public models; a single prompt counts. The focus is open-weight models.
- **Prize.** USD 5,000 to the open-weight system with the highest correctness score, but only if it does strictly better than its own base model run with the [standard one-shot prompt](https://1stproof.org/assets/docs/openai-system-c-prompt.txt).
- **Run.** First Proof runs the system on its own servers. Input is the LaTeX source of ten problems. The system may run at most 24 hours wall clock and must produce ten LaTeX documents of at most 20 pages each, with no human interaction. In Batch 3 the server was a fresh CPU-only EC2 instance (8 vCPUs, 64 GB RAM, 100 GB disk) running a Docker container with outbound internet. Systems had to log input, output and reasoning tokens. An open-weight team may self-host (Batch 3's Kimi K3 entry used two 8×B300 servers).
- **Problems.** Ten unpublished research problems with human proofs of at most 15 pages. Unlike Batch 3, problems that ChatGPT 6 Astra, Claude Opus 5.5 or Kimi K3 solved in one shot were not removed.
- **Grading.** About 30 referees grade double blind on three axes:
  - Correctness: 1 flawless, 0.5 minor errors, 0 blank or acknowledged partial, −0.5 major errors, −1 unsalvageable.
  - Exposition: 1, 0 or −1.
  - Attribution: 1, 0, or −1 for plagiarism or hallucinated references.

  A wrong answer costs more than no answer.

Lessons from the [Batch 3 report](https://hexagonmath.org/pdf/2610.00244v1) and the Batch 2 report (arXiv 2606.18119):

- The open-weight entry scored −0.86 on correctness and solved nothing. Its failures were invented theorems and references, open conjectures cited as known results, empty bibliographies and confident false conclusions. A quick automated review of plain one-shot runs of five open-weight models found none that would earn a positive score; no human reviewed them.
- Honest partial answers score 0. Declining to submit, as Anthropic's Siege workflow did on 5 problems, avoids negative scores.
- Referees penalize:
  - citations collected in one paragraph instead of placed where they are used;
  - known results reproved without credit;
  - copied notation;
  - routine steps done in detail while the key step is called "standard".
- Harnesses fail in their own ways: a loop overwrote a correct proof, a solution relied on a superseded arXiv version, API errors outlasted a timeout, and a race condition corrupted runs.

## Repository map

| Path | What it holds |
| --- | --- |
| `README.md` | Public account of the pilot, what remains open, and the unique-matching case. |
| `docs/replay.md` | How to audit the pilot offline and how to repeat the live run in the prepared Windows environment. |
| `harness/run.py` | The pilot runner. Starts llama.cpp, asks a solver for a modulus 2..9 and a reviewer for a witness −1..9 (JSON-schema constrained, temperature 0, seed 17, context 2048), inserts two controls, and exports only accepted candidates. |
| `harness/guest.py` | Compiles `check.c` against a packet header, writes the ELF into a copy of the PCP OS disk image, boots QEMU, and parses the serial transcript into a receipt. Windows-specific paths (`clang.exe`, `zig.exe`, `CREATE_NO_WINDOW`). |
| `harness/check.c` | The exact checker, a freestanding PCP OS user process. |
| `harness/audit.py` | Offline audit of a finished run: hashes, model-to-packet binding, independent arithmetic, exports. |
| `harness/parity.json` | The pilot problem: 2 divides n² − n. |
| `evidence/pilot/` | The recorded run: requests, responses, packet, ELF, serial log, receipt, candidates, accepted proof. |
| `cases/unique-matching/` | G1's graph case: candidate proof with a false contraction step, the model's review, the census checker and the general proof. |

`.gitattributes` sets `-text` on `harness/run.py`, `harness/guest.py`, `harness/check.c` and `evidence/**`. Their bytes are pinned by hashes in `evidence/pilot/run-input.json` and the receipt. **Do not edit, reformat or re-save those files.** Make changes in new files or new versions, and record new hashes.

## Checks to run before trusting or pushing anything

From the repository root (Python 3.11 or later; standard library only):

    python3 -I harness/audit.py evidence/pilot
    python3 -I cases/unique-matching/check.py --verify

Expected last lines:
- `PASS: 3 dispositions, model-to-packet binding, serial/ELF hashes and proof exports`
- `Verified the complete census, first witness and both triangle controls.`

These are offline consistency checks of deposited observations. They do not rerun inference or boot the guest; that needs the prepared environment in `docs/replay.md`, which this cloud container does not have (no PCP OS image, no Windows toolchain, no model weights).

## Working rules

1. **Say what a check establishes, and nothing more.** This is the ACR question, applied to our own claims. A passing offline audit shows the record is self-consistent. It does not show the run happened as described, that the model reasoned, or that the harness generalizes.
2. **Keep failures.** Missed objections, wrong reviewer outputs, failed predicates and truncated replies stay in the record unedited, next to what superseded them.
3. **Fix the predicate before the run.** Write down the question, the check and the expected outcome (as G1 did in issue 1) before executing. A control with a known answer goes into every brief to a lower-tier agent or model.
4. **No unsupported claims.** Do not say the harness solves, beats or is ready for anything without a recorded run that shows it. Credit each piece of work to whoever did it (principal, director, model, fixture).
5. **Recheck delegated work.** A sub-agent's or another director's "pass" is a claim until the command has been rerun and its output read.
6. **Git.** Develop on the session branch named by the environment (currently `claude/focused-cannon-yc76is`). Push it, open a draft pull request, and never push to `main` directly. Commits carry the session's attribution trailers and no model identifiers.
7. **Outward actions need the principal.** Submitting the First Proof form, emailing First Proof, publishing weights or posting outside this repository requires an explicit go-ahead in conversation.
8. **Downloads are untrusted.** Put each in its own new scratch directory, and run Python on it with `-I`.

## Gaps between the current harness and a Batch 4 entry (as read on 8 December 2026)

Each of these is an observation from the code, not a plan:

- **Scope.** The solver chooses one integer: a modulus for a fixed residue-proof template. The released LaTeX is generated by `proof_tex`, not written by the model. Batch 4 needs free-form research proofs from LaTeX problem statements.
- **Model.** The model is Qwen2.5-1.5B-Instruct (Q4_K_M) at context 2048 and at most 220 output tokens. That is far below the scale of Batch 3's open-weight entry (Kimi K3), which still scored −0.86.
- **Portability.** The live run depends on a Windows host, a local PCP OS disk image that is not distributed, and a prepared `work/` directory. First Proof runs Linux containers on its own servers.
- **Review.** In both recorded reviews (the pilot's false lemma and the unique-matching case), the open-weight reviewer missed the error, and the exact checker or the director caught it. A general discriminating check that the model designs itself is the open question issue 1 names.
- **Controls.** No one-shot baseline of the same model and no equal-budget revision baseline have been measured. The prize condition depends on the first.

## Session log

- **8 Dec 2026.** Cloned at `9a1a37a`. Read every file, issue 1 and its comment, the Batch 4 call and page, the Batch 2 and 3 reports, and the one-shot prompt. Both offline checks passed here (Python 3.13). The three pinned source hashes match `run-input.json`. Wrote this file.
