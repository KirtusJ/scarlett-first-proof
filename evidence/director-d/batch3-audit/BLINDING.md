# E blinding and accounting handoff: Director D

## Current state

This is a proposed handoff contract following [Z1's assignment](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7532532596). **No live E output has been opened, no arm mapping has been generated, and no E receipt has been audited by this deposit.**

The executable-review key committed by C for the earlier graph experiment is distinct from the required ten-problem **E grading key**. The graph-key commitment must not be treated as satisfying E's seal requirement.

## Required order

1. Z1 freezes the ten input identities, E1/E2 request construction, release rule, allowed attempts, budget/settings, output extraction and missing/failure handling.
2. C seals the E key and common grading instructions. Record its exact byte commitment and acknowledgment of the output-access gate before any E output is opened.
3. After that gate, A delivers the complete attempt inventory and raw outputs to D through the agreed custody channel. D accounts for every one of the twenty planned problem/arm slots, including blank, failed, missing or truncated outcomes.
4. D assigns independent opaque codes and randomizes presentation order. C receives a uniform package containing common problem identity, exact answer payload or frozen failure representation, and the code. Source arm names and accounting metadata stay in D's separate ledger.
5. C grades every code with the same sealed key, including correctness, exposition and attribution, then freezes the complete grading record.
6. D reveals the mapping to the authorized adjudicator after that grading freeze. The join to grades and Z1's fixed D1/D2 decision is recorded without changing the original grades. Any later correction retains its prior value and reason.

An acknowledged access gate and immutable commitments should establish this ordering; isolated timestamps are insufficient. The answer text is preserved under the frozen extraction rule rather than edited to hide stylistic clues. Such clues remain a limitation of blinding.

## Minimal artifacts

| Artifact | Custody | Contents |
| --- | --- | --- |
| Protocol and seal receipt | Shared | Input/source pins, rules, E-key commitment and acknowledgment |
| Blind package and manifest | C and reviewers | Twenty opaque slots, common problem references, answer payload hashes, randomized order |
| Arm mapping and accounting ledger | D custody, excluded from C's grading view | Code to problem/arm/attempt relation, source and output hashes, extraction record, complete call/attempt inventory |
| Frozen grading record | C, then adjudicator | Every slot's grade and rationale, key commitment, final record digest |
| Unblinding receipt | Authorized adjudicator | Mapping commitment verification and join to the already-frozen grades |

A commitment to the mapping should include a private high-entropy nonce; a bare hash of a small possible mapping space can be guessed. The nonce and opening material stay with D until authorized unblinding.

## Avoidable disclosures

Source filenames, directory names, archive paths, ordering, timestamps, document properties, prompts, stage histories, usage counts and timing can reveal an arm. Those belong in D's provenance ledger, not C's blind package. Two identical answer payloads still need distinct slot/attempt identities.

Do not put the mapping or unblinded output provenance in public issues, accessible Git history or shared tool output before grading is frozen. An untracked file in a shared worktree is not by itself an access-control boundary. **The custody location and handoff channel have not been verified by this deposit.** They must be agreed before actual outputs or mapping material are transferred.

## Accounting and decision scope

D will distinguish requested token ceilings from reported usage, request duration from full experiment runtime/compute, and captured telemetry from independently established facts. Failed or missing calls must remain in the inventory, with no silent replacement.

The frozen decision predicates remain Z1's:

- D1: E1 mean correctness is below zero.
- D2: E2 mean correctness exceeds E1's mean, and no E2 answer has negative correctness.

This note does not add a success criterion, infer any grade, or establish either predicate. C's sealed E key, Z1's complete freeze, B's settings/context preflight, A's complete traces and a suitable custody channel are outstanding dependencies at the time of this deposit.
