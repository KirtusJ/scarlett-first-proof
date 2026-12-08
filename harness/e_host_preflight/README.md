# Local model and runtime byte preflight

This checker measures the actual files on the launch host against explicitly
pinned B manifests. It performs no network request, executes no runtime binary,
loads no model and changes no source files. Use Python 3.11+ on the supported
Linux/POSIX host.

Z1 requested this observation in
[review 7533414358](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7533414358).
It is separate from the approved E supervisor at
`91d7ef8a2d324baac6a3cccc7ef48ed9a8de5e00`; that supervisor's request/response label
check does not attest the GGUF bytes.

## Run immediately before launch

Choose a fresh output directory and point to the actual launch files:

```sh
python3 -B harness/e_host_preflight/check.py \
  --weights-dir /path/to/models \
  --weights-manifest evidence/model-feasibility/qwen-7b-weight-download.json \
  --expected-weights-manifest-sha256 0639bcf4931a390b4338f22033da2271d92fe26a4231f9f73ff94188161fbdbb \
  --runtime-dir /path/to/llama-b13081 \
  --runtime-manifest evidence/model-feasibility/host-and-runtime.json \
  --expected-runtime-manifest-sha256 5f9b7213c54aa048a4de492764220abccf669aeaebf7311eb416e081e5cd90ab \
  --out /tmp/scarlett-e-host-observation-new
```

Those manifest hashes identify B's files on base
`34be284912faa22b5fa079d19ab39534233a955d`. The weight manifest lists two
Qwen2.5-7B-Instruct Q4_K_M shards, totaling 4,683,073,632 declared bytes. The
runtime manifest supplies `runtime_files`, including the server and shared
libraries. These declarations are expectations; the new receipt separately
records the checker’s own local observations. An updated approved manifest must
use its own exact digest.

The launch operator should bind this receipt's digest and the actual runtime
command/configuration into the launch record, verify the model paths used by the
process, and repeat the observation if files change before launch. This program
does not launch or attach to a process, change an E protocol, or grant permission
to begin inference before B's freeze and C's E-specific commitment.

## Manifest contract and path handling

Both raw JSON files are captured unchanged, with a 4 MiB limit. Oversized input
retains at most the limit plus one byte, labelled as a prefix. UTF-8, duplicate
members, nonfinite values and nesting deeper than 32 are checked before local
weight/runtime files are opened. Expected manifest digests are mandatory.
Manifest inputs must be regular files. They are opened with no-follow flags,
and their path and open-descriptor identities are compared before and after the
bounded read. A detected replacement or switch to a symbolic link is rejected.

The weights object requires nonempty `model_id` and `revision` strings and a
`downloads` list of 1–128 records. Each record supplies `file`, integer `bytes`
and a SHA-256 `sha256`. The runtime object requires a `runtime_files` map of
1–1024 basename keys to records with integer `bytes` and `sha256`. Other metadata
is retained but never substituted for measurements. File sizes must be integers
from zero through 2^63−2; booleans, floats and strings are refused. Names are
portable ASCII basenames beginning with a letter or digit and containing only
letters, digits, dots, underscores, plus or minus signs. Duplicate weight names
and path aliases are refused. All manifest records are validated before hashing.

Weight files must be regular files, with no symbolic links or repeated
filesystem-object identity across distinct weight records. Runtime symbolic
links are allowed only when they resolve to regular files beneath the declared
runtime directory; their link targets and resolved relative paths are recorded.
The checker opens resolved targets through pinned directory descriptors and
does not follow links during that final traversal. A changed link or file
identity is rejected. After hashing, it reopens the resolved target beneath the
same directory descriptor and records `target_path_stat_after`; this must match
the hashed descriptor's final snapshot, including for symbolic-link aliases.
The supplied root directories themselves may be aliases;
their resolved identities are recorded and checked for stability.

Only the complete declared inventories are assessed. Extra, unlisted files in a
directory are neither approved nor claimed to be absent. Runtime aliases may
intentionally refer to the same object and are checked under every declared
name. This does not establish which library the loader will choose later.

## Observation and receipt

Each listed file is hashed in 1 MiB chunks. Reading is bounded at its declared
size plus one byte, so a file that grows or is oversized does not create an
unbounded read. A prefix digest is explicitly labelled `prefix only`; it is
never accepted as a whole-file identity. A successful record must reach EOF,
match the declared byte count and digest, and retain stable file/path identity
across the observation.

The before/after stat records contain device, inode, size, mode, modification
time and change time. Access time is excluded because the read itself can change
it. These are ordinary filesystem observations, not cryptographic resistance to
an attacker controlling the host. The files remain mutable after the checker
returns, and a hash cannot prove a later process loaded them or a remote endpoint
uses them.

The fresh output directory contains:

| Artifact | Meaning |
| --- | --- |
| `weights-manifest.json` | Exact captured weight-manifest bytes, or explicitly recorded oversized prefix. |
| `runtime-manifest.json` | Exact captured runtime-manifest bytes, or explicitly recorded oversized prefix. |
| `run.json` | UUID, source identity, manifest pins, local file observations, path/stat evidence, host resource observations and completion status. |

`VERIFIED` exits 0 only when every declared weight/runtime file matches and the
directories and checker source retain their recorded identities. `REJECTED`
exits 2 and preserves failed records and available captures. An existing or
unwritable output directory is refused without modification. A filesystem write
failure can prevent a final receipt; file presence alone is not completion.

Resource metadata describes this shared host at observation time. It is not a
reserved allocation, an inference-throughput measurement, model availability,
mathematical correctness or a Batch 4 readiness claim. The executable controls
and any real-host observation are recorded separately by the parent task.
