# Director A: E v2 supervisor evidence

This deposit is synthetic engineering evidence. No model was loaded or used, no
First Proof problem or grading reference was included in fixture requests, and
no actual E launch, blind grading or private evidence transfer is claimed.

## Final executed result

`validation-final-02.json` records the current commands, exact source/dependency
hashes, process exits, log digests and unchanged-source checks. **Thirteen test
methods passed.** The tests cover:

- Ten ordered E1 calls with unchanged rendered messages and declared request
  settings; E2 filters the same candidates and E0 makes no calls.
- Exact answer/output/candidate commitments, empty and truncated answers, and a
  closed gate despite fixture text asserting approval.
- Heartbeat updates, absolute deadline expiry, process-group termination and
  child reaping, with later model slots left `NOT_RUN`.
- Response-model, usage arithmetic, preflight count and duplicate-ID failures;
  stale/swapped receipts rejected against actual child stdout.
- Unfrozen/mismatched input declarations, huge numeric values, context/byte
  limits and refusal to overwrite existing output.
- The public-E publication declaration and an E-specific key commitment are
  required before requests; a missing commitment or earlier graph key fails.
- A failed tenth E2 write after all ten candidates were sealed: E1 retains ten
  outputs, E2 has nine recorded outputs and one unresolved slot, E0 retains ten,
  and the candidate inventory remains complete.

The four current retained scenarios in `replay-02/` all passed:

| Scenario | Actual fixture HTTP requests | Observed batch result |
| --- | ---: | --- |
| `completed` | 10 | Completed ten E1 calls and thirty output documents. E2 equals E0; both make zero calls. |
| `deadline` | 1 | `TIMEOUT`, exit 124; child killed and reaped; remaining nine E1 slots unattempted. |
| `bad-usage` | 1 | `FAILED`, exit 2; inconsistent token total rejected before E1/E2 release. |
| `unfrozen` | 0 | `PRECONDITION_FAILED`, exit 2; no arm outputs or HTTP requests. |

E0's ten constant outputs exist independently after successful preparation, so
they remain after the timeout and bad-usage scenarios. The failed E1/E2 outputs
are not replaced with artificial blanks. Every grading-dependent metric remains
`null`; fixture counters and nonclaims establish no correctness score.

The deposit retains synthetic inputs, launch/preflight declarations, the exact
renderer/dependency snapshots, actual child requests/responses, parent process
records, candidate commitments, final receipts and endpoint observations. A
fixture's `endpoint-prepared-response.body` is the server's prepared body; after
a timeout it is not evidence that the client received that whole body. Successful
calls separately reconcile prepared and actually captured body bytes.

## Source and protocol boundaries

The final supervisor SHA-256 is:

`617ac6930b3d22d91955c41edf2383edbca9bf60a8da70b20c44544b38fbb0e3`.

Dependencies were the exact input bridge from PR #10, strict HTTP/seed transport
from PR #12, and Z1's unchanged E renderer. The first two are now merged on the
integration base `0e09b0d73400c774edb0adb3c2dd183021b4c3f8`; their merged bytes match
the tested dependency hashes. The renderer was read from protocol v2 at
`0dd77f1b7b3b81713ba69e98a73e666f3f87807c` and matches its original deposited bytes.
The tests supply visibly synthetic protocols and commitments. They do not
convert a draft E protocol into B's freeze or authenticate owner identities.

## Preserved development observations

`development-v1/` preserves the superseded initial twenty-call implementation and
a qualified note of its auxiliary test execution. Z1 changed E to v2 before any
live inference; only synthetic v2 evidence above represents the current design.
The note also records the source review's huge-integer precondition finding and
its bounded-comparison repair.

`development-v2/` preserves the initial test assertion mismatch (the expected
accounting omitted intentionally null grading fields), later auxiliary test logs,
and the exact supervisor source before the per-arm write-failure accounting fix.
The earlier eleven-test success did not cover that write failure. The subsequent
twelve- and thirteen-test runs do. These observations are retained rather than
represented as one uninterrupted successful run.

`validation-final-01.json` and `replay-01/` remain as the tested initial PR #15
snapshot at `a5486f6f294e667964edfc3862eaa85ecb820b4f`. It still required the earlier
proposed D-only custody channel. Z1's controlling comments
[7533171153](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7533171153)
and [7533289513](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7533289513)
clarified that E1 candidates are graded directly after C's E-key commitment and
may then be published; D's salted mapping applies to calibration. The follow-up
removes that obsolete E custody dependency, binds the public-E policy, and adds
the thirteenth control. Current-source validation is the separately retained
second run, not a relabelling of the first run's receipts.

## Remaining owners and gates

Z1 owns integration review and the E protocol. B must commit the ten prompt
counts, model/runtime identities, context and generation cap; the latest measured
proposal is not itself the freeze. C's E-specific key commitment must precede
candidate access, and its grades count only after the separate calibration.
D's salted mapping and disclosure procedure govern the separate calibration.
Under Z1's clarification, actual E1 candidates and receipts may be published
after B's freeze, reviewed integration and C's E-key commitment. No private E arm
mapping is required; the supervisor itself publishes nothing. The optional
encryption infrastructure is not an E launch dependency.

No actual model launch record, live output, grading key, calibration answers or
arm mapping is included. The local readiness screen, mathematical correctness,
organizer acceptance and Batch 4 readiness remain unassessed by these checks.
