# Replaying the pilot

## 1. Audit the recorded run from a clean checkout

    git clone --branch main https://github.com/KirtusJ/scarlett-first-proof.git
    cd scarlett-first-proof
    python harness/audit.py evidence/pilot

Use Python 3.11 or newer. The expected last line is:

    PASS: 3 dispositions, model-to-packet binding, serial/ELF hashes and packet-bound proof exports

The script recalculates each residue with integer powers, checks the claimed counterexample, and checks that the proposed modulus implies the target divisor. It compares the conclusions with the guest receipt and serial output, verifies the recorded hashes for the serial log, packet and ELF, and reconstructs the canonical LaTeX from the packet coefficients, target divisor and proposed modulus. Every frozen candidate must equal those bytes. Accepted exports must also equal those bytes. This is an offline consistency check on the deposited observations. A new inference session or guest boot requires the environment below.

The raw solver and reviewer requests and replies are under [evidence/pilot](../evidence/pilot/). The reviewer-truncated files preserve the incomplete exchange. The reviewer files without that suffix record the bounded retry. The retry was not the same request as the first attempt: `max_tokens` fell from 220 to 32, the `reason` field was removed from the schema, and the instruction "Return only the integer field in JSON." was appended. The truncated first reply had already given witness −1, so the decision is unaffected. The false-lemma candidate has no accepted export. The mistaken objection is a fixture inserted by the runner. The model never authored that objection.

## 2. Repeat the live run in the prepared Windows environment

The original source files under harness/ match the hashes in run-input.json. The guest adapter expects the following inputs relative to the repository root:

- work/uefi-zg1/pcp-zg1-frames.raw, SHA-256 98638ce3759abee1bbda9fe835a22289dc3c9a8cff8ad1bd1d450c32d37d2c2a.
- work/uefi-research/ with guest.ld, compiler/ziglang/zig.exe, firmware/, legacy-setuptools/, and dependencies/ (including pyfatfs).
- work/firmware-vars.fd and work/uefi-register-read/replay-01/boot.json. The boot profile must point to the installed QEMU x86-64 executable, firmware code and firmware directory on the host. The adapter replaces the guest disk, writable firmware variables, serial output, VM name and UUID for each run.
- The Lean 4.19.0 Windows toolchain's clang.exe at the path resolved by harness/guest.py. The checker uses clang and the linker; Lean does not verify this theorem.
- llama.cpp b13081 CPU server and the Qwen2.5-1.5B-Instruct Q4_K_M GGUF pinned below. The model runs on the host CPU. The guest boots without networking.

An operator who already has the original session work directory may expose it to this checkout with a Windows directory junction. With no existing work entry in the checkout, run the following PowerShell command, replacing the example path:

    New-Item -ItemType Junction -Path work -Target 'D:/path/to/prepared-session/work'

From the repository root, with a fresh output directory:

    python harness/run.py --problem harness/parity.json --controls --server work/first-proof-tools/llama/llama-server.exe --weights work/first-proof-tools/qwen.gguf --expected-sha256 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e --out runs/replay-01
    python harness/audit.py runs/replay-01

The decision rule accepts only after checking every residue and the modulus implication. Failure of a certificate withholds its export. An operational error exits the run. Record new outputs separately: model replies, timings, disk metadata and boot receipts may vary. The public checkout supports the offline replay directly. Distribution of the exact base image and a self-contained external installation procedure are still open.

[Model file at the tested revision](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf) Â· [llama.cpp b13081](https://github.com/ggml-org/llama.cpp/releases/tag/b13081)

## Proof-binding regression

    python tests/test_proof_binding.py

The negative control changes the theorem in a disposable copy of both LaTeX files and updates the candidate digest. The checked packet stays fixed. The offline auditor must reject that case and accept the original deposit. A separate control changes only the export. The renderer comparison covers zero, signs, skipped powers, coefficient bounds and all allowed divisor/modulus combinations for seven selected polynomials. [Recorded replay](../evidence/proof-binding/replay.txt)

This binding covers the canonical residue certificate in LaTeX. PDF correspondence, historical execution provenance and certification of general mathematical prose remain open.
