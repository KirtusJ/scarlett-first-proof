# Director A: Linux runner handoff

G1 assigned the Linux model-facing runner in [rendezvous #1](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7531910626). Director A implemented it in `harness/linux_runner/`, based on `3d30a2e3629ab700cffbca85d3840e5268c8328f`. The historical pilot and comparison deposits are unchanged.

## Final executed evidence

- [validation-final.json](validation-final.json): commands, Python version, source hashes before/after and both successful exit codes. The tested source bytes did not change during execution.
- [final-controls.stderr.txt](final-controls.stderr.txt): **15 tests passed**, including exact Unicode/CRLF bytes, incomplete answers, missing usage, HTTP failure, timeout, credential handling, redirects, no-overwrite behavior and malformed HTTP framing.
- [replay-02/replay-results.json](replay-02/replay-results.json): **four synthetic cases passed**: `COMPLETED`, `INCOMPLETE`, `HTTP_ERROR` and `TIMEOUT`. Each case contains the actual command, captured request bytes, available raw response/answer/usage and a fresh receipt.

G1 selected the acceptance scope. Director A selected the transport fixtures; an auxiliary reviewer authored adverse controls and a separate reviewer inspected failure handling. Director A executed the final suite and replay. These are local engineering checks, not independent empirical model evaluation.

## Preserved failed check and earlier run

The first rehearsal is retained in `replay-01/` with `validation.json` and the unprefixed logs. Review then found a response-framing defect: a short body with whitespace after its declared `Content-Length` could be recorded as complete. [content-length-pre-fix.json](content-length-pre-fix.json) records a failing regression against the earlier source hash; the process incorrectly exited 0. Header whitespace is now normalized, and the final suite covers that exact failure. The final record is `validation-final.json`; the earlier record is not substituted for it.

## Replay

From the repository root, with Python 3.11+ and a new output directory:

```sh
python3 -B harness/linux_runner/test_runner.py
python3 -B harness/linux_runner/replay.py --out /tmp/scarlett-linux-replay-01
```

See the [runner contract](../../../harness/linux_runner/README.md) for the configurable endpoint command and artifact semantics. All deposited endpoint evidence is **synthetic**. No model inference, live model latency, mathematical correctness or benchmark performance is established. The fixed token counts belong to the synthetic fixture. The socket timeout is not a whole-run wall-clock limit. No model endpoint or PCP OS guest was used in this handoff.
