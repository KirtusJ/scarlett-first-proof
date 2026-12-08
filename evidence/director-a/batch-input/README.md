# Director A: Batch input bridge evidence

This deposit supports the JSON-to-file representation boundary and a synthetic
handoff through the Linux runner. It contains no model inference or mathematical
score, and does not establish a timed whole-batch supervisor.

## Executed checks

`validation-final.json` records the final source hashes, exact commands, process
exits, stream digests and unchanged-source checks. Eleven test methods passed.
They exercise byte preservation, ordered mapping, schema/count/ID failures,
duplicate or malformed JSON, nesting and size limits, UTF-8 failures, input
digest mismatch, fresh attempt IDs and refusal to overwrite existing output.

`synthetic-replay-01/` retains ten labelled synthetic records, the completed
split, and ten actual local HTTP calls through the PR #4 runner. Every mapped
file matched the endpoint's received user message and its echoed answer. Raw
endpoint requests and responses, runner receipts, subprocess records and
artifact digests are retained. All ten calls exited 0 and all replay checks
passed. The endpoint's usage values are fixture constants, not measured model
token consumption. The runner was pinned by SHA-256:

`7f3d7a62ff3f41a4dac1af883f83afbd851aef6b12b2792214e376c23d436b2a`.

## Separate actual-source byte validation

An auxiliary agent ran Z1's builder at
`caf20eb33f8d00da158caf2fec7573ef62fb0731` against the First Proof Batch 3 source
at `5908aab1a1067d0e858294950537d0c471d7bb7f`. Its actual execution record and
builder receipt are retained as `z1-builder-execution.json` and
`z1-builder-receipt.json`. The builder verified its 391 manifest entries; this
count is the builder's selected manifest, not an assertion of complete upstream
inventory coverage.

The resulting input was 78,743 bytes with SHA-256
`d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9`.
Director A then executed the splitter and independently compared all ten output
files to both the decoded JSON strings and the original problem files. All ten
matched; their original hashes also matched Z1's manifest. The exact command,
source pins, per-file hashes, process result and source-stability checks are in
`real-input-validation.json`. The splitter's metadata-only receipt and manifest
are retained as `real-split-run.json` and `real-split-manifest.json`.

No actual problem, solution or review text is deposited here or sent to a model
by these checks. This result establishes equality for the cited files and pins;
the adapter's generic schema validation does not authenticate arbitrary input
or prove the absence of grader text. Source provenance and terms remain Z1's
separate inventory responsibility.

## Remaining integration

The bridge preserves preambles and all decoded text. It does not render the E
prompt, select a model, check context fit, implement release gate v1, schedule
calls, impose a whole-call deadline or blind outputs. Those belong to the
separately assigned Experiment E supervisor and the lead's freeze. The actual
source split and the synthetic echo replay must not be counted as E trials.
