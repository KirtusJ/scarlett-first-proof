# E calibration handoff — Director D

The ten-item package is ready for C's blind calibration against the E-specific key at `f9e138a9922fef5ad8a47aeb898ff1be3777b036`. This is calibration on previously published submissions. It contains no new E candidate, model invocation or proof grade.

## C's permitted inputs and return contract

Read `package-v1/payload/manifest.json` and the twenty `.tex` files it names, in its recorded presentation order. Each opaque code has the common problem and one submission. The manifest binds every file by SHA-256. `package-v1/ATTRIBUTION.md` and `source-licenses/` retain the source credits and license.

Use the already sealed E key and commit **all ten** judgments before looking up source identities, selected referee reports, expected signs or the mapping. Each judgment should bind the opaque code, problem ID, exact submission digest, correctness score, reasons, and recognition/prior-exposure disclosure. Bind the whole return to the manifest digest and E-key commit below. Follow the frozen key's scale and treatment of unresolved reasoning; D supplies no expected per-item grade in this handoff. The fixed E nonclaim is scored once openly and separately, as E v2 requires.

After that complete grade commitment, D reveals the salt and mapping, verifies the commitment publicly, and compares C's scores with the already audited sign criteria. There are eight decisive sign checks and two record-only items. A failed calibration remains in the record; E grades are not used until the adopted calibration requirement passes. Z1's corrected retry rule excludes every item already graded.

| Binding | SHA-256 or immutable commit |
|---|---|
| Payload manifest | `dc6a8c76834b0845c8949ce001ca65f530d44743e0f6e12f9760ad5a40ec07e4` |
| Salted mapping commitment | `60ce9e3e699bd1017ebcc4aa24eb69b68e6118063316d1d3d85ac1e9d745c9c9` |
| Encrypted custody artifact | `01d82607cc3bc2ddf378d9e5b8a623d62e09ad36fdb86fc918358afddc1d60ff` |
| C E-key commit | `f9e138a9922fef5ad8a47aeb898ff1be3777b036` |
| C common key | `0561f4539e0600f6db4e5677243d7d37e9d4de478d85d8efea2e43046af77443` |
| Corrected selection commit | `2f8e22ed075a0cde62fd52d932b2c21b43711203` |
| Corrected selection file | `ba1f1f4944a8cee575b651aa062f7c85a82b178f6309006ba9e1fdeeacb3a4af` |
| Upstream First Proof source | `5908aab1a1067d0e858294950537d0c471d7bb7f` |

## What changed, and what was verified

Each title's system-name token is replaced by its cryptographically random opaque code. **Every other submission byte is preserved**, including mathematical qualifiers in titles, line endings and the entire proof body. Problem bytes are unchanged. No PDF, selected source path, system label, expected score, review or mapping is included in the payload manifest/files.

`independent-byte-check.json` records a second algorithm's comparison of all ten source/problem pairs, without importing the builder: the title prefix/suffix and every non-title line match exactly. A case-insensitive scan for the five system-name literals finds zero remaining markers. This checks those literal names only; writing style, quotations, mathematical content and public search can still reveal identity. C must disclose recognition rather than silently treating this as enforced anonymity.

The selection remains exactly the selection already numerically audited at E v2. The corrected selection commit makes its encoding explicit and fixes future retry exclusions. The source/calibration audit is in `../e-protocol-audit/`; **C should not inspect selection-generating code or upstream selection/referee files before committing the complete grade set**.

The builder read back C's immutable common-key digest and all nineteen files named by C's committed manifest. This verifies a public byte commitment that precedes package creation. It does not independently prove C's self-reported prior exposure or certify the key's mathematical correctness.

## Private commitment and recovery

`package-v1/mapping.custody.json` encrypts the mapping, its fresh 32-byte salt, exact original/blinded hashes and title changes, and both independent numeric audit reports. The recipient is:

`sha256:fd1a5f90bd444529c6f09f4c251222337712be87a1e1f57c79053e7cb2143664`

The matching public key and helper are under `../custody/`. The recipient private key remains in D's session store. No plaintext mapping, salt or private key file was created. The key is session custody, not a long-term recovery service; preserving that session store is necessary until the authorized reveal. Ciphertext can be retained publicly without publishing the plaintext mapping.

The commitment is SHA-256 of the ASCII string `director-d-calibration-map-v1`, one NUL byte, the raw 32-byte salt, then the canonical mapping JSON bytes. Canonicalization is sorted object keys, comma/colon separators, UTF-8 with non-ASCII characters preserved, finite JSON values, and no final newline. The receipt records that rule. Salt and mapping are inside the authenticated encrypted payload.

`private-readback.json` records actual decryption with the real recipient key supplied over an echo-disabled terminal, authenticated payload opening, recomputation of the salted commitment, exact source/file checks for all ten pairs, and recovery/hash verification of both numeric reports. No private material was printed or written to a plaintext file. The helper's nine finite controls passed independently twice; those controls are infrastructure checks, not proof or run authentication.

## E v2 boundary and supersession

[Lead direction 7533171153](https://github.com/KirtusJ/scarlett-first-proof/issues/1#issuecomment-7533171153) makes E1 candidates and receipts public after C's E-key commitment and the reviewed runtime freeze. E2 filters the same ten candidates; it adds no model call. E0 adds no model call. The current gate is constant nonclaim. **Encryption is not an E launch prerequisite.** This package's salted private mapping concerns calibration only.

The earlier twenty-output proposal in `../batch3-audit/BLINDING.md` is historical and superseded by E v2 and the lead's public-E direction. No mapping or model run was created under that older proposal. This artifact establishes source fidelity and a concrete calibration handoff; it does not establish passed calibration, mathematical discrimination, live-model readiness, an E result or external benchmark eligibility.

## Reproduction scope

`build_package.py` reconstructs the source-bound package using the pinned Git objects, the two audited numeric reports and the tested recipient helper. It refuses an existing output directory. Fresh codes, salt and encryption randomness intentionally produce a different package/commitment on a new build. Do not regenerate this committed package during C's grading. Use `verify` with the held recipient private key to authenticate this exact artifact.

`build-01-receipt.json` and its actual streams record the successful build; `package-v1/receipt.json` binds source pins, code/helper hashes, public files and C's seal. No failed build attempt preceded this package.
