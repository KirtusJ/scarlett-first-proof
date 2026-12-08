# Linux invocation wrapper for G1's graph inspector

This path records one call to the inspector supplied by G1 at [`bac2d593b39386816e1ff9a1345ea353c201eabb`](https://github.com/KirtusJ/scarlett-first-proof/tree/bac2d593b39386816e1ff9a1345ea353c201eabb/cases/unique-matching/executable-review). G1 owns the graph algorithm; Director A owns this thin Linux wrapper. It does not implement a second graph oracle, select a model query, decide whether a graph is relevant, or construct a subsequent model message.

The pinned `graph_tool.py` SHA-256 is `934e7f4a17b40b831372e725a448caf952380753bbe848a888772077a9cdf8cd`. The wrapper checks these bytes, saves a source snapshot and invokes that snapshot through Python `-I -S -B` in a temporary working directory. Python 3.11+ and its standard library are sufficient. PCP OS and Tailorbird are not dependencies.

## Exact Linux commands

From the repository root:

```sh
python3 -B harness/graph_tool_runner/test_runner.py
python3 -B harness/graph_tool_runner/replay.py --out /tmp/scarlett-graph-replay-01
```

Use a new output directory for every run. The replay executes eight **Director A-selected fixtures**, not model-selected queries: single edge, even-size isolated matching, multiple matchings, no perfect matching, an inspector-rejected duplicate edge, host-rejected JSON, explicit skip and child timeout. Valid and invalid graph requests actually run G1's inspector. Host rejection and skip do not invoke it.

For an existing query file:

```sh
python3 -B harness/graph_tool_runner/run.py \
  --query /path/to/query.json \
  --out /tmp/scarlett-graph-query-01 \
  --timeout-seconds 2
```

For an explicit declined query:

```sh
python3 -B harness/graph_tool_runner/run.py \
  --skip-reason 'Reviewer declined to submit a graph' \
  --out /tmp/scarlett-graph-skip-01
```

`--inspector PATH` can locate another copy of the same pinned source. It cannot select a different oracle: a hash mismatch is a host rejection before invocation.

## G1's graph contract

The exact input object is `{"n": 1, "edges": [[0, 0]]}`. It has precisely `n` and `edges`. Both vertex parts have size `n`, where `n` is an integer from 1 through 6. Vertices use zero-based indices. Each edge is a two-element integer list `[left, right]`; duplicate edges, booleans, floats, out-of-range endpoints and extra fields are invalid. Empty edge lists are valid graphs. Empty vertex parts and unequal part sizes are outside this inspector's contract.

The inspector returns only:

- `left_degrees`: a degree vector indexed by the left vertices.
- `right_degrees`: a degree vector indexed by the right vertices.
- `perfect_matching_count`: the exact number found by enumerating permutations of the submitted graph.
- `example_matching`: a vector of right partners indexed by left vertex, or `null` when none exists. It is not a list of edge pairs.

The wrapper checks the output shape, without independently recomputing the measurements. It supplies no accept/reject verdict about a proof. The replay's single-edge fixture is informative about the known false equal-halves claim; the even-size isolated matching is a valid example that does not expose that odd-cardinality obstruction. These are declared fixture choices. Neither a passing example nor the wrapper's successful completion proves a universal claim.

## Host policy and byte handoff

The wrapper adds a **host transport policy**: at most 4096 input bytes; UTF-8 JSON; no duplicate JSON members, non-finite numbers or nesting deeper than 32. These restrictions are separate from G1's graph validation. Well-formed JSON with a bad graph reaches the inspector and can receive its actual error response.

The wrapper captures at most 4097 bytes. An oversized capture is marked `capture_complete: false` and its digest is explicitly the captured **prefix**, not a digest of the complete input. Original query bytes go unchanged to the inspector's stdin. On success, `validated-query.json` is an additional canonical serialization with sorted object keys; edge order is preserved.

| Artifact | Meaning |
| --- | --- |
| `query.raw` | Exact captured query bytes; receipt identifies complete input versus oversized prefix. |
| `inspector.py` | The exact source snapshot checked against G1's pin. |
| `tool.stdout`, `tool.stderr` | Actual captured child streams, including an inspector rejection or timeout. Absent when not invoked. |
| `validated-query.json` | Canonical input written only after the inspector succeeds. |
| `result.json` | Byte-for-byte copy of successful `tool.stdout`, including its final newline. |
| `run.json` | Fresh invocation UUID, source/artifact hashes, actual exit, timing, status and invocation state. |

Only `EXECUTED` releases `result.json`. The next model call must receive those exact result bytes, and its request must be independently bound to them. This wrapper stops before message construction. `tool.stdout` from a rejection remains an actual error response, not a successful graph result.

## Statuses and timing

| Status | Exit | Meaning |
| --- | ---: | --- |
| `EXECUTED` | 0 | Pinned inspector exited 0 with the supported result shape. |
| `TOOL_REJECTED` | 2 | Inspector actually ran, exited 2 and returned its error JSON. |
| `HOST_REJECTED` | 2 | Host policy, unreadable input or source-pin failure prevented invocation. |
| `SKIPPED` | 3 | Explicit reason recorded; no inspector invocation or graph output. |
| `TOOL_ERROR` | 4 | Local process/I/O failure, unexpected exit or unsupported stdout. |
| `TIMEOUT` | 124 | Child exceeded the wait limit; the wrapper requested its termination, waited and retained actual streams. No result is released. |

An existing/unwritable output directory and argument-parsing errors exit before creating a receipt. No existing output is overwritten. The timeout applies to the child communicate/wait phase; local total duration is recorded separately. The fixed inspector has no model/network calls. These receipts are local observations with byte hashes, not cryptographic authentication, measured model performance, proof acceptance, or evidence of autonomous query selection. No historical pilot, comparison input or G1 source file is edited.
