# Experiment E batch supervisor

Director A's supervisor executes the lead's Experiment E v2 after its
protocol, context settings and grading commitments are fixed. It depends on the
Batch 3 input bridge and the Linux transport with strict HTTP framing and optional
seed support. It uses Python 3.11+ and the standard library on Linux.

## Invocation

```sh
python3 -B harness/e_batch_runner/run.py \
  --input /data/input/input.json --prompt /path/to/one-shot-prompt.txt \
  --protocol-dir /path/to/repository/experiments/e-batch3 \
  --launch /path/to/frozen-launch.json --preflight /path/to/B-preflight.json \
  --endpoint http://127.0.0.1:8080/v1/chat/completions \
  --out /data/output
```

`--transport` and `--splitter` can name the corresponding scripts from their
reviewed checkouts before integration; by default they are the sibling Linux
runner and Batch input bridge. `--token-env` forwards an environment-variable
name to the transport. Credentials are not written by the supervisor. Raw
endpoint replies remain unredacted evidence and must be reviewed before sharing.

All input and dependency bytes are snapshotted before execution. The lead's
renderer runs unchanged against those snapshots. The bridge first validates all
ten records; the rendered manifest, messages and raw request fields are checked.

## Launch record

The required JSON object has exactly these keys:

| Key | Required value |
| --- | --- |
| `schema` | `scarlett.e-launch/1` |
| `evidence_kind` | `model` or `synthetic` |
| `protocol_commit` | Full Git commit for model use; `null` for synthetic fixtures |
| `protocol_sha256` | SHA-256 of the exact protocol file |
| `render_manifest_sha256` | SHA-256 of the exact renderer's `renders.json` |
| `model` | Object with nonempty `request_alias`, `response_alias`, `runtime_identity`, and 64-hex `weights_manifest_sha256` and `runtime_sha256` |
| `preflight` | Object with raw source `sha256`, nonempty `reference`, and `prompt_tokens` mapping all ten ordered IDs to nonnegative integers |
| `c_key_commitment` | Object with `experiment: "E"`, 64-hex `sha256`, and nonempty `reference` |
| `publication` | Object with `mode: "public-e1-after-key-commitment"` and nonempty `lead_reference` identifying the lead's publication direction |
| `per_problem_timeout_seconds` | Positive finite total client wall deadline, at most 86,400 seconds |
| `heartbeat_seconds` | Interval from 0.01 through 60 seconds, no greater than the total deadline; 5 seconds proposed for live use |
| `socket_timeout_seconds` | Positive finite timeout no greater than the total deadline |
| `max_response_bytes` | Positive integer no larger than 64 MiB |

The launch record normalizes B's counts while retaining and hashing B's raw
preflight file unchanged. It must be reviewed against that source before model
use. References and model/runtime identity are operator declarations; the
supervisor does not authenticate roles, access controls or remotely served model
weights. The weights digest identifies the declared manifest, allowing a model
with multiple weight shards. The runtime digest identifies B's pinned runtime.
For model use, it verifies the protocol, renderer and nonclaim against the supplied Git commit
for model use. The protocol must contain positive context and generation limits,
temperature 0 and seed 17. Context/cap integers must fit the host's signed 32-bit
range. Each preflight count plus the generation reserve must
fit that context. A local non-null value alone does not constitute B's approval.

Synthetic launches require a loopback HTTP endpoint and retain an explicit
synthetic label. Their fake preflight, publication and commitment references
confer no live authorization. No actual model launch record is supplied with
this change. The required E-key commitment is distinct from C's earlier graph
key; the operator must verify the actual public commitment before a model launch.

## Calls, outputs and failures

The fixed order is prob-001 through prob-010: **ten E1 calls**, no retries and no
resume. Each receives its unchanged rendered one-user message and the frozen
model alias, cap, temperature and seed. E2 filters those same E1 candidates;
E0 is a constant comparator. Neither E2 nor E0 makes a model call. The seed's
transmission does not prove deterministic generation. No tools, retrieval or
search are supplied in the model request; this is not independent inspection of
a remote endpoint's implementation.

The parent enforces the total deadline, updates `progress.json` atomically while
the transport runs, and kills and waits for the child process group on expiry.
A client timeout does not establish server cancellation. Any operational or
response-contract failure stops the batch; later trials remain `NOT_RUN`.
Missing E1 answers are not replaced with blanks. Existing output directories are
refused without modification.

Once all preconditions pass, E0 writes ten exact copies of the pinned nonclaim
to `E0/prob-NNN.tex` before the first request. This completed constant comparator
remains recorded even if E1 later fails.

Each validated E1 candidate is retained under `calls/prob-NNN-E1/transport/`.
Its hash and trial/transport/response identities are recorded in `candidate.json`
before output release. E1 writes the decoded answer unchanged to
`E1/prob-NNN.tex`; a `length` finish is retained as truncation. E2 binds that same
candidate commitment and writes the pinned nonclaim to `E2/prob-NNN.tex`.
No whole-claim checker is supplied
for these problems, so this implementation exposes no flag or model-text path
that can open gate v1. Transport success is never proof validation.

Each completed call binds batch/trial/transport IDs, problem, source hashes,
raw request/response hashes, response ID, reported model and usage, actual process
exit and output decision. Response IDs must be unique. Reported token counts
must be nonnegative integers with exact arithmetic, agree with B's declared
prompt count, and fit the frozen cap/context. These are checks on endpoint
reports, not independent token measurement.

`run.json` summarizes the batch; `progress.json` remains a heartbeat rather than
proof of completion. `calls/` retains each transport's raw artifacts and parent
execution record. `inputs/` and `sources/` retain the exact preparation bytes.
`candidates.json` records the sealed candidate inventory, including partial
runs. Per-arm output counts use independently recorded successful writes: an E2
write failure cannot erase an E1 output or a sealed candidate from the ledger.
Remaining model slots stay `NOT_RUN`; a failed call stays visible. E1/E2
unresolved counts include failed or unattempted outputs, while E0 remains an
independent constant comparator.

A completed ten-call run has ten outputs in each of the three arms. E2 releases
zero candidates and withholds ten, so it equals E0 byte for byte. This is zero
proof coverage and no demonstrated gate discrimination. Correctness means,
valid-proof retention and false-release scores remain `null` until C's calibrated
blind grading exists; the supervisor does not compute S1/S2 from synthetic data.

Under Z1's [public-E clarification](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7533171153),
C first publishes its E-key commitment. After B's freeze and the reviewed launch,
A may run and publish E1 candidates with receipts for C's direct grading. E0/E2
are recognizable constant nonclaims, so E has no hidden arm mapping requirement.
The nonclaim is scored once. D's salted private mapping concerns the separate
calibration package; it is not an additional E launch gate. This program itself
transfers or publishes nothing, and does not claim access-controlled blinding.

The three executed dependencies are pinned by source digest: the input splitter
from PR #10, the HTTP/seed transport from PR #12, and Z1's unchanged E renderer at
`0dd77f1b7b3b81713ba69e98a73e666f3f87807c`. A changed dependency requires an explicit
reviewed pin update. The actual child's captured completion announcement is
checked against its receipt identity and path before output release.

## Synthetic controls

In an integrated checkout containing the three pinned dependencies:

```sh
python3 -B harness/e_batch_runner/test_run.py
python3 -B harness/e_batch_runner/replay.py --out /tmp/scarlett-e-v2-replay-new
```

Before integration, the tests accept `E_TRANSPORT`, `E_SPLITTER` and `E_RENDERER`
environment variables pointing to the exact reviewed files. The replay accepts
the corresponding `--transport`, `--splitter` and `--renderer` paths.

The suite checks ten calls and three arms, exact request/output/candidate binding,
empty and truncated answers, heartbeat and total-deadline behavior, response
model/usage/identity failures, stale receipts, preconditions, no overwrite and a
failure writing the tenth E2 output after all ten E1 candidates were sealed. The
retained replay covers completion, deadline, bad usage and an unfrozen protocol.
All fixtures use explicit synthetic problem text, usage counts and commitments.
Server-prepared response files are identified separately from bodies actually
captured by the transport. The evidence is under
`evidence/director-a/e-batch-runner/`.

## Scope

The deposited tests use synthetic responses. They do not establish model
availability, mathematical correctness, E's decision predicates, organizer
acceptance of the nonclaim, Batch 4 readiness or complete server-side accounting.
Live E remains conditional on the lead's integration review, B's committed
freeze and C's E-specific commitment. E grades count only after the separate
calibration; its source/mapping discipline belongs to C and D.
