# Batch JSON to individual LaTeX inputs

Director A provides this small adapter between [Z1's rehearsal builder at `caf20eb33f8d00da158caf2fec7573ef62fb0731`](https://github.com/KirtusJ/scarlett-first-proof/blob/caf20eb33f8d00da158caf2fec7573ef62fb0731/rehearsal/batch3/build_input.py) and the [single-file Linux runner in PR #4](https://github.com/KirtusJ/scarlett-first-proof/pull/4). It makes no model calls and adds no batch scheduler. Python 3.11+ and its standard library are sufficient.

## Input contract

The only supported shape is an object with exactly one field, `problems`. Its value is a list of ten objects, ordered `prob-001` through `prob-010`. Each object contains exactly `id` and `latex`; `latex` must be a nonempty, UTF-8-encodable string. Extra fields, reordered/duplicate/unsafe IDs, wrong counts, duplicate JSON members and malformed text are rejected. This is the declared **Batch 3 compatibility shape**, not a confirmed Batch 4 requirement.

Every record is validated before any problem file is written. Output filenames are fixed by the ordered contract. The adapter writes each decoded `latex` string as UTF-8 bytes, preserving leading/trailing whitespace, CRLF, Unicode, preambles and absence of a final newline. It does not strip, truncate, wrap or compile the text.

The representation boundary matters: Z1's builder reads source files as text and can normalize newlines before making its JSON. The adapter preserves the JSON's decoded strings. It does not automatically claim they equal the original repository bytes. Nor does a valid schema establish that arbitrary LaTeX is free of grader content or has an authentic origin. Use the approved input builder and its separately verified source record.

## Split the pinned rehearsal input

From the repository root, choose a new output directory:

```sh
python3 -B harness/batch_input/split.py \
  --input /path/to/built/input.json \
  --out /tmp/scarlett-batch3-split-01 \
  --expected-input-sha256 d27da07b4e3d53c2df2f7e6a28ef9ea1de0351b46caccefcbbdc02d59d73d2b9
```

That digest identifies Z1's declared input at the cited revision. The optional digest flag checks the complete input bytes against the supplied value; it is not an authentication mechanism. Other inputs must use their own known digest or omit that flag. The default host input limit is 16 MiB, configurable with `--max-input-bytes` from 1 byte through 256 MiB. JSON nesting is limited to 32. These are host resource limits, not organizer submission rules.

On success:

| Artifact | Meaning |
| --- | --- |
| `input.json` | Exact captured original JSON bytes. |
| `problems/prob-001.tex` … `problems/prob-010.tex` | Exact UTF-8 encodings of the decoded LaTeX strings. |
| `manifest.json` | Ordered ID-to-file mapping, per-file lengths/hashes and input identity. |
| `run.json` | Fresh run ID, status, source/runtime identity and artifact hashes. |

An oversized input captures at most the configured limit plus one byte, marks `input_capture.complete: false`, and labels its digest as a prefix digest. Invalid input exits 2 and releases no manifest or problem files. Local write failures are recorded as `IO_ERROR` when the receipt remains writable; any partial files are not a completed split. An existing output directory is refused without modification. Completion exits 0.

## Hand one file to the Linux runner

After selecting a model endpoint, use one mapped path as the runner's `--problem`, for example:

```sh
python3 -B /path/to/linux_runner/runner.py \
  --problem /tmp/scarlett-batch3-split-01/problems/prob-001.tex \
  --endpoint http://127.0.0.1:8080/v1/chat/completions \
  --model local-proof --evidence-kind model \
  --out /tmp/scarlett-prob-001-call-01 \
  --socket-timeout-seconds 30 --max-tokens 1024
```

The adapter checks neither tokenizer/context fit nor model availability. Large preambles remain intact. No real-model use is claimed by this adapter's development checks.

## Offline controls and synthetic handoff

```sh
python3 -B harness/batch_input/test_split.py
python3 -B harness/batch_input/replay.py \
  --out /tmp/scarlett-input-handoff-01 \
  --runner /path/to/PR4/harness/linux_runner/runner.py
```

The replay uses ten clearly labelled synthetic input records and a temporary loopback endpoint that echoes each received problem. It checks all ten file-to-request-to-answer mappings using the actual Linux runner. The endpoint's usage values are fixture constants. These are engineering transport checks, not solutions, model inference, a scored rehearsal or a timed whole-batch supervisor. If PR #4's files are available in the same checkout, `--runner` can be omitted.

The deposited execution notes live under `evidence/director-a/batch-input/`. Published Batch 3 problem, solution and review text is not copied into this change. Attribution and redistribution terms remain in Z1's [source inventory](https://github.com/KirtusJ/scarlett-first-proof/blob/caf20eb33f8d00da158caf2fec7573ef62fb0731/rehearsal/batch3/README.md).
