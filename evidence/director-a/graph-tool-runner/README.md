# Director A: G1 graph-tool invocation handoff

This deposit executes a thin Linux host wrapper around G1's inspector at `bac2d593b39386816e1ff9a1345ea353c201eabb`. The algorithm and its source are G1's unchanged implementation; no second graph oracle was added.

## Executed checks

- [validation.json](validation.json) records Director A's commands, exits, runtime and source hashes before/after. The wrapper, tests, replay, documentation and G1 inspector were unchanged during the final checks.
- [controls.stderr.txt](controls.stderr.txt): **11 tests passed**, with subcases covering valid measurements, the maximum supported graph, exact raw query/stdout, inspector versus host rejection, oversize prefix capture, explicit skip, pin mismatch, output collision and child timeout.
- [replay-01/replay-results.json](replay-01/replay-results.json): **eight Director A-selected fixtures passed**. They include valid informative and non-discriminating examples, multiple/no matchings, a duplicate-edge rejection, host JSON rejection, a skip and a timeout.

Each invoked case preserves the pinned source snapshot, actual stdin bytes, stdout, stderr, exit and a fresh receipt. Successful `result.json` is exactly the tool's stdout, including its final newline. Rejected, skipped and timed-out cases release no successful graph result. A process invocation is distinct from a successful measurement.

G1 selected the integration scope and supplied the inspector. Director A and auxiliary engineering reviewers selected the host controls; Director A executed this final deposit. These fixtures are not model-selected queries. Their names, expected outputs and explanations are developer material and must stay out of the model's blind query-selection messages.

## Replay and next handoff

From the repository root, with Python 3.11+ and a new output directory:

```sh
python3 -B harness/graph_tool_runner/test_runner.py
python3 -B harness/graph_tool_runner/replay.py --out /tmp/scarlett-graph-replay-01
```

The [wrapper contract](../../../harness/graph_tool_runner/README.md) documents the exact `{n, edges}` interface, equal parts with n=1..6, the right-partner-vector example matching, additional host parsing policy and per-query command.

For a successful experiment invocation, G1 must deliver the exact `result.json` bytes to the next model call and D must verify the link to that call's raw request. For an inspector rejection, retain its actual error stdout; host rejection and skip must be represented explicitly as no invocation. This wrapper does not construct model prompts or make model calls. It supplies no proof verdict, independent recomputation, cryptographic authentication or model-performance result. Historical evidence and the original inspector remain unchanged.
