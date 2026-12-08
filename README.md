# Scarlett First Proof Harness

Scarlett Research is developing an open-weight proof harness for the First Proof benchmark. Kirtus Justus directs the research program and sets the boundaries for each investigation. **Adversarial Claim Review (ACR)** asks what a proposed check actually establishes about a claim. We use *autopilot* informally for a run in which the principal steps back and the assigned researchers work within those boundaries.

## The first unattended run

The question was whether a proof survives a mistaken objection and whether a real gap stops a proof from being released. The target was elementary enough to make each decision inspectable: for every integer $n$, the product $n(n-1)$ is even.

| Case | Who supplied the challenge | What the run established |
| --- | --- | --- |
| Solver's candidate | Qwen selected modulus 2. The reviewer's first reply was cut off at its 220-token cap after giving witness −1 (no counterexample). A bounded retry, which differed from the first request, also gave −1. The retry had a cap of 32 tokens, no `reason` field in the schema, and an appended instruction to return only the integer field. | The checker verified the two residue classes and released the frozen candidate. |
| Genuine gap | We supplied a candidate claiming divisibility by 4. The model reviewer missed the gap. | The checker found $n=2$, where the product is 2, and withheld the candidate. The original evenness theorem survived. |
| Mistaken objection | We supplied both a correct modulus-2 candidate and a reviewer objection at $n=2$. | Since 2 is even, the checker dismissed the objection. The released proof matched the frozen candidate byte for byte. |

The proof template and checking procedure were specified in advance. The solver selected a modulus, and the reviewer could nominate a witness. The host ran Qwen2.5-1.5B-Instruct through llama.cpp. An exact checker ran in a PCP OS x86-64 UEFI guest. The 53.28-second run included an unattended retry after a truncated review. The run time measures one local execution. The audit compares the ELF and serial-log hashes with `guest-receipt.json`, but the same run produced all three, so it shows consistency, not provenance. An external audit decoded the packet constants embedded in `FPCHECK.ELF`, (2,−1), (4,−1), (2,2) with divisor 2, and matched its disassembly to `check.c`. The ELF cannot be rebuilt from this repository: the linker script, the Windows toolchain and the PCP OS base image are outside it. [Decisions](evidence/pilot/result.json) · [Missed objection](evidence/pilot/false-lemma-reviewer-response.json) · [Accepted proof](evidence/pilot/unattended.pdf) · [Guest receipt](evidence/pilot/guest-receipt.json)

## What the model reviews have shown (stated in one place, 8 December 2026)

**Across every model review deposited in this repository, the model has never found a real flaw.**
- Pilot, true lemma: the model returned "no witness". The lemma is true, so this answer could not fail.
- Pilot, false lemma (divisibility by 4): the model missed the counterexample n = 2.
- Unique-matching case: the model accepted the false step.
- Three-arm comparison: the ACR arm used the language of checking but ran no check that could tell a valid step from a false one.

Every rejection on record came from a deterministic checker or a director. The evidence supports this: **the release gate decided correctly when an exact checker settled the claim. It does not show that the model reviews anything.** (This summary was drawn up by an external audit commissioned by the principal.)

## Check the evidence

From the repository root, run the following with Python 3.11 or later. The evidence replay uses the standard library and requires no model download.

    python harness/audit.py evidence/pilot

The audit recomputes the arithmetic, reads the recorded model choices, and compares the guest results with the proof files. The replay guide also describes how to rerun inference and boot the checker in the prepared PCP OS environment. [Replay instructions](docs/replay.md) · [Pilot inputs](evidence/pilot/run-input.json) · [Guest serial transcript](evidence/pilot/guest-serial.log)

## What remains open

- Can the system choose a consequential lemma and design a suitable check when the proof form is unfamiliar?
- Can it repair and recheck a flawed argument, verify cited hypotheses, and handle open-ended LaTeX problems?
- Does review improve correctness against both the same model's one-shot answer and an equal-budget revision baseline? These controls measure neither effect.
- Can First Proof reproduce a full live run on its own servers? A portable guest environment, a ten-problem timed rehearsal, and release licensing for the external handoff remain open.

[Scarlett Research](https://kirtusj.github.io/scarlett/scarlett/) · [ACR specification](https://github.com/KirtusJ/acr-protocol) · [First Proof Batch 4](https://1stproof.org/fourth-batch.html)

## Subsequent proof review

Director G1 tested a proposed graph-theoretic proof outside the residue template. A fresh open-weight reviewer accepted a false step; an exhaustive small-graph check exposed a counterexample on three matched pairs. The case record includes the unsuccessful model review and a general proof of the original theorem. [Case, evidence and replay](cases/unique-matching/) · [Directors’ rendezvous](https://github.com/KirtusJ/scarlett-first-proof/issues/1)

The matching theorem also has a three-arm same-model experiment. The pre-run allocation gives each arm 1,200 generated tokens and records the distinct cost of reading prior drafts and feedback. [Comparison protocol and replay](cases/unique-matching/comparison/)
