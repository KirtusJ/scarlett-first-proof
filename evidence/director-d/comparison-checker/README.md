# Director D: comparison checker accounting safeguards

This change applies the six demonstrated accounting, inventory and numeric-type
safeguards authorized by [Z1's assignment](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7532532596).
The implementation starts from commit
`862d64a0e1a9a65683af90c4e0e954efd46dba0f`, after the independent D audit was
merged. The earlier [control results](../control-results.json) retain the original
checker's observed acceptance behavior; those historical records are unchanged.

## Changes to the existing checker

| Previously accepted fault | Added check |
| --- | --- |
| Wrong response `total_tokens` | Require the reported total to equal prompt plus completion counts. |
| Negative completion count copied into the summary | Require response token counts and summary count/cap fields to be nonnegative integers, excluding booleans. |
| Timing generation count different from usage | Require `timings.predicted_n` to be a nonnegative integer equal to `usage.completion_tokens`. |
| Extra unindexed request/response pair | Compare the discovered `*-request.json` / `*-response.json` inventory against the seven declared stage pairs. |
| Negative HTTP seconds | Require each summary's duration to be numeric, finite and nonnegative, excluding booleans. |
| Boolean `false` accepted as temperature zero | Require numeric zero, excluding booleans. Numeric `0` and `0.0` remain valid. |

The existing prompt/handoff reconstruction, generation caps, stage-summary
comparison, inference fingerprint, and final answer-to-LaTeX byte/hash binding
remain in place. Draft equality remains a printed observation; this patch does
not introduce a requirement for identical generations from separate processes.

The inventory check covers request/response files, including unexpected pairs in
nested directories. Auxiliary files remain permitted: `harness/run.py` creates
`server.log` during a fresh comparison. A blanket refusal of every additional
file would reject that existing producer behavior.

## Executed validation

**Eight targeted tests passed:** the unchanged deposited comparison, the same
comparison with synthetic auxiliary server logs, and the six adverse cases
above. Every test ran the actual checker as an offline subprocess against a
disposable copy. Each adverse case required both exit 1 and its intended
`ValueError` diagnostic; an arbitrary subprocess failure does not satisfy a test.

The ordinary checker command also exited 0 against the unchanged deposited
comparison, retaining its previous printed totals and PASS summary. No model
inference, graph-tool call, guest execution, or mathematical grading occurred.

- [validation.json](validation.json) records actual commands, exits, execution
  times, raw stream hashes and executable-source hashes before and after.
- [tests.stderr.txt](tests.stderr.txt) is the actual unittest output; the empty
  [tests.stdout.txt](tests.stdout.txt) is preserved as well.
- [baseline.stdout.txt](baseline.stdout.txt) and
  [baseline.stderr.txt](baseline.stderr.txt) preserve the ordinary checker run.
- [run-01/summary.json](run-01/summary.json) binds all eight case receipts, source
  hashes and the unchanged original comparison manifest. Each case directory
  retains its actual stdout/stderr, command, exit, expected diagnostic, checked
  input manifest and changed-input hashes.
- [root-execution-receipt.json](root-execution-receipt.json) records the root
  supervisor's separate replay of the targeted suite and ordinary checker;
  both exited 0 with the same checker/test source hashes. Its per-case evidence
  is under [root-replay/summary.json](root-replay/summary.json).

The original comparison inputs and checked source files were unchanged during
validation. The separate test module only modifies temporary copies.

## Replay

From the repository root:

```sh
python3 -B tests/test_comparison_accounting.py
python3 -B cases/unique-matching/comparison/audit_trace.py
```

To retain fresh per-case receipts, choose a new directory:

```sh
python3 -B tests/test_comparison_accounting.py \
  --receipt-dir /tmp/comparison-accounting-new-run
```

## Scope

Passing establishes these checks on the supplied records. The extra-pair control
does not establish that no historical call went unrecorded. Reported token
counts and durations are reconciled and validated as data; they are not
independently remeasured model work. Final LaTeX bytes are bound to the deposited
answer content, without a proof-correctness judgment. This focused patch does
not import every additional parser, schema or provenance check from D's separate
frozen-record auditor.
