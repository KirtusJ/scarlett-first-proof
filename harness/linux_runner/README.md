# Linux model-facing runner

Director A implemented this bounded path following [G1's assignment](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7531910626), based on `3d30a2e3629ab700cffbca85d3840e5268c8328f`. It is independent of the Windows guest adapter and has no Tailorbird or PCP OS dependency. Python 3.11+ and its standard library are sufficient.

The runner reads one UTF-8 LaTeX file, submits its exact decoded text as one user message to a configurable, non-streaming chat-completions endpoint, and records the response. It supplies no additional solver prompt. The endpoint must accept `model`, `messages`, `stream: false`, `n: 1`, `max_tokens`, and `temperature`, and return one choice with string `message.content`.

`--seed 17` adds the integer `seed: 17` to the request for a protocol that declares it. Seeds must be in the inclusive range 0 through 2147483647. With no option, the seed member is omitted and the existing request serialization is unchanged. The endpoint's acceptance of a seed does not itself establish deterministic generation.

## Exact Linux replay

From the repository root, choose a new output directory:

```sh
python3 -B harness/linux_runner/test_runner.py
python3 -B harness/linux_runner/replay.py --out /tmp/scarlett-linux-replay-01
```

The first command exercises adverse controls. The second starts a temporary loopback HTTP fixture and executes successful, length-truncated, HTTP-429 and timeout requests. It writes receipts and the endpoint-observed request bytes, verifies exact input/request/response/answer preservation and reported usage, and shuts the fixture down. All this evidence is **synthetic**: no model is loaded or called, token counters are fixture constants, and timings measure local fixture requests. Replays must use a new directory; nothing is overwritten. A rerun produces new UUIDs, ports and timings.

The executed development record is under [`evidence/director-a/linux-runner/`](../../evidence/director-a/linux-runner/) (relative from the repository root: `evidence/director-a/linux-runner/`).

## Configured local or test endpoint

Run from the repository root, substituting an existing endpoint and model:

```sh
python3 -B harness/linux_runner/runner.py \
  --problem /path/to/problem.tex \
  --endpoint http://127.0.0.1:8080/v1/chat/completions \
  --model local-proof \
  --out /tmp/scarlett-model-request-01 \
  --evidence-kind model \
  --socket-timeout-seconds 30 \
  --max-tokens 1024 --temperature 0
```

`--evidence-kind` is a recorded operator declaration, not endpoint authentication. For a test fixture use `synthetic`. If the endpoint needs a bearer token, provision it in an environment variable and pass the variable's **name** with `--token-env SCARLETT_ENDPOINT_TOKEN`. The runner omits the Authorization header and variable value from its own request metadata; raw endpoint replies are retained. No paid endpoint has been exercised for this implementation. Credentials in URL user-info, query strings and fragments are refused. Redirects, environment proxies and automatic retries are disabled.

## Artifact contract

| File | Meaning |
| --- | --- |
| `problem.tex` | Original input bytes; UTF-8 decoding must succeed. |
| `request.json` | Exact UTF-8 JSON body sent to the endpoint. |
| `response.body` | Received HTTP body bytes, retained for successes and HTTP errors. A failed read can leave a partial body, marked incomplete. |
| `answer.txt` | Exact decoded JSON `message.content`, encoded as UTF-8. No trimming, newline conversion, appended newline or proof template. |
| `usage.json` | Endpoint-reported JSON values, serialized for reading. The raw response is authoritative for original JSON spelling. Missing usage is `null` with `usage_present: false`, never invented zero counts. |
| `run.json` | Attempt UUID, timestamps, status, actual HTTP code, all Content-Length and Transfer-Encoding header values, finish reason, request duration, runtime/script identity and artifact byte counts/hashes. |

The input and output may contain arbitrary prose; the runner does not validate LaTeX, compile a PDF, check a proof, authenticate historical execution, or verify provider billing. Responses are retained verbatim, so the endpoint itself must not echo secrets into its output. Hashes establish recorded byte consistency, not authenticated provenance.

## Completion and failure handling

| Exit | Status | Meaning |
| --- | --- | --- |
| 0 | `COMPLETED` | HTTP 200 with supported framing and a string answer with `finish_reason: stop` was received. This is transport completion, not proof acceptance. An empty string is explicitly recorded. |
| 3 | `INCOMPLETE` | A string answer arrived with another or absent finish reason; partial answer and usage remain available. |
| 2 | `HTTP_ERROR`, `TIMEOUT`, `TRANSPORT_ERROR`, `INVALID_RESPONSE`, `INPUT_ERROR`, `RESPONSE_TOO_LARGE` | The attempt failed operationally or the response contract was unsupported. Available raw artifacts and the reason are retained. |

Argument-parsing errors and an existing/unwritable output directory exit before creating a receipt. The output directory is never reused. After an HTTP failure the runner makes no automatic retry.

Only HTTP 200 can produce an answer. HTTP 206 and other status codes are retained as `HTTP_ERROR` even when their bodies look like complete chat completions. A single Content-Length must contain ASCII decimal digits, with optional surrounding spaces or tabs, and match the captured body length. Repeated or comma-joined lengths are rejected, including identical repeated values. Transfer-Encoding is supported only as one `chunked` value; combined encodings, repeated headers, and Transfer-Encoding together with Content-Length are rejected. A close-delimited body with neither header is supported. These are conservative client rules, not a claim of support for every valid HTTP representation.

The runner retains body bytes exposed by Python's HTTP decoder before rejecting framing. Those bytes may be a prefix or a decoded chunk body; they are not a raw wire transcript. Rejected framing leaves `response_complete: false` and cannot create `answer.txt`. A body from a non-200 response may have `response_complete: true` when its framing completed, while its status remains `HTTP_ERROR`. The new boundary controls and preserved failing baseline are under `evidence/director-a/linux-http-boundary/`.

`--socket-timeout-seconds` limits each blocking socket operation; it is **not a total wall-clock deadline**. `request_elapsed_seconds` measures this client's HTTP open/read interval. A timeout does not establish server cancellation, no billable activity, or total model compute. A slow stream can take longer than the socket timeout; a complete competition supervisor remains separate work. Response retention is bounded by `--max-response-bytes` (8 MiB by default); one extra byte may be retained to detect overflow.

The deposited pilot, graph case and frozen comparison are not modified. A real model smoke run, a complete ten-problem supervisor, endpoint portability beyond this documented API subset, and model-quality evaluation remain open.
