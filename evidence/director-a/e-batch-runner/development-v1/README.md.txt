# Experiment E batch supervisor

Director A's supervisor executes the lead's two-arm Experiment E after its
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
| `model` | Object with nonempty `request_alias`, `response_alias`, `runtime_identity`, and 64-hex `weights_sha256` |
| `preflight` | Object with raw source `sha256`, nonempty `reference`, and `prompt_tokens` mapping all ten ordered IDs to nonnegative integers |
| `c_key_commitment` | Object with `experiment: "E"`, 64-hex `sha256`, and nonempty `reference` |
| `d_custody_reference` | Nonempty reference to D's readiness to hold the private arm mapping |
| `per_problem_timeout_seconds` | Positive finite total client wall deadline, at most 86,400 seconds |
| `heartbeat_seconds` | Interval from 0.01 through 60 seconds, no greater than the total deadline; 5 seconds proposed for live use |
| `socket_timeout_seconds` | Positive finite timeout no greater than the total deadline |
| `max_response_bytes` | Positive integer no larger than 64 MiB |

The launch record normalizes B's counts while retaining and hashing B's raw
preflight file unchanged. It must be reviewed against that source before model
use. References and model/runtime identity are operator declarations; the
supervisor does not authenticate roles or remotely inspect model weights. It
does verify the protocol, renderer and nonclaim against the supplied Git commit
for model use. The protocol must contain positive context and generation limits,
temperature 0 and seed 17. Each preflight count plus the generation reserve must
fit that context. A local non-null value alone does not constitute B's approval.

Synthetic launches require a loopback HTTP endpoint and retain an explicit
synthetic label. Their fake preflight and commitment references confer no live
authorization. No actual model launch record is supplied with this change.

## Calls, outputs and failures

The fixed order is E1 then E2 for each problem from prob-001 through prob-010:
twenty separate calls, no retries and no resume. Both calls receive the same
rendered one-user message, model alias, cap, temperature and seed. The seed's
transmission does not prove deterministic generation.

The parent enforces the total deadline, updates `progress.json` atomically while
the transport runs, and kills and waits for the child process group on expiry.
A client timeout does not establish server cancellation. Any operational or
response-contract failure stops the batch; later trials remain `NOT_RUN`.
Missing E1 answers are not replaced with blanks. Existing output directories are
refused without modification.

E1 writes the decoded answer unchanged to `E1/prob-NNN.tex`; a `length` finish
is retained as truncation. E2 preserves its draft under `calls/` and always
writes the pinned nonclaim to `E2/prob-NNN.tex`. No whole-claim checker is supplied
for these problems, so this implementation exposes no flag or model-text path
that can open gate v1. Transport success is never proof validation.

Each completed call binds batch/trial/transport IDs, problem, arm, source hashes,
raw request/response hashes, response ID, reported model and usage, actual process
exit and output decision. Response IDs must be unique. Reported token counts
must be nonnegative integers with exact arithmetic, agree with B's declared
prompt count, and fit the frozen cap/context. These are checks on endpoint
reports, not independent token measurement.

`run.json` summarizes the batch; `progress.json` remains a heartbeat rather than
proof of completion. `calls/` retains each transport's raw artifacts and parent
execution record. `inputs/` and `sources/` retain the exact preparation bytes.
Only a completed twenty-call run contains ten outputs in each arm. D receives
the evidence privately for relabelling; raw arm-labelled outputs must not be
handed directly to C as a blind grading package.

The three executed dependencies are pinned by source digest: the input splitter
from PR #10, the HTTP/seed transport from PR #12, and Z1's unchanged E renderer at
`e6bf54f4ac894b6f45b2593e01cb83bb010af19d`. A changed dependency requires an explicit
reviewed pin update. The actual child's captured completion announcement is
checked against its receipt identity and path before output release.

## Scope

The deposited tests use synthetic responses. They do not establish model
availability, mathematical correctness, E's decision predicates, organizer
acceptance of the nonclaim, Batch 4 readiness or complete server-side accounting.
Live E remains conditional on the lead's integration review, B's committed
freeze, C's E-specific commitment and D's custody readiness.
