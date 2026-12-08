# Linux HTTP response boundary and declared seed

Director A prepared this change from `9d21162d397db1f000112d85c574f3978d468f4f` after the [auditor's transport findings](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7532573923). Scope was checked in at [comment 7532754301](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7532754301). All endpoints in these controls are local synthetic fixtures. No model was loaded or called.

## Observed results

- Before the fix, the expanded 20-method HTTP test suite failed 16 subcases. It reproduced acceptance of HTTP 206 and 201, duplicate/comma-joined Content-Length, several invalid length values, and conflicting/unsupported Transfer-Encoding. The failing log and source identities are preserved in `validation-baseline.json` and `baseline-tests.stderr.txt`. `baseline-test-source.txt` is the exact byte snapshot of that test source; its hash matches the baseline receipt.
- After the fix and the optional seed addition, all 22 test methods passed. This includes the earlier partial-body, malformed-chunk, invalid-status, timeout, redirect, authentication and artifact controls. New successful controls cover one whitespace-padded decimal length, chunked framing and close-delimited framing.
- The unchanged four-case synthetic replay also passed: success, length cutoff, HTTP 429 and socket timeout. Its raw request/response artifacts and receipts are under `replay-01/`.
- `validation-final.json` records the actual commands, process exits, wall times, log hashes, and identical source hashes before and after the final test/replay execution.

Run the same checks from the repository root, using a fresh replay directory:

```sh
python3 -B harness/linux_runner/test_runner.py
python3 -B harness/linux_runner/replay.py --out /tmp/scarlett-http-boundary-replay-new
```

The updated runner accepts only HTTP 200 for answer extraction. It checks every parsed Content-Length and Transfer-Encoding occurrence, refuses repeated or joined lengths and ambiguous/unsupported transfer framing, and records the framing values in the receipt. All bytes exposed by Python's HTTP body decoder are captured before rejection. This is not a wire capture: an invalid framing choice can prevent the decoder from exposing some server bytes. A rejected framing cannot create an answer and does not claim a complete response.

The optional `--seed` argument is an Experiment E prerequisite. The seed17 control verifies that the endpoint receives an integer 17 and that the retained request is identical. With no seed option, the request omits the member. Negative and above-range values stop before any HTTP request. These controls establish request construction, not deterministic behavior of a model service.

The runner still has a per-operation socket timeout rather than a total request deadline. A response's model identity, token counters and termination reason still need the experiment supervisor's contract and independent accounting. These checks do not settle mathematical correctness, authenticate historical runs, or establish portable behavior for every HTTP implementation.
