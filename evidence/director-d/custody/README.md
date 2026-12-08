# D encrypted custody helper

This helper seals **one supplied opaque regular file** for the pinned recipient. Public transport may carry the resulting ciphertext, including through Git. The authorized recipient opens it using private PEM bytes obtained from a recipient-only store. The calibration mapping is retained privately while C receives the separately prepared blind calibration package. Under E v2, E1 candidates and receipts are public after C's E key commitment and the reviewed runtime freeze; this helper is not an E launch dependency.

The helper provides recipient encryption and authenticated ciphertext/header integrity. It does **not** authenticate a sender, the origin of a mapping, a proof run, model execution, grading correctness, or compliance with the blinding protocol. Anyone possessing the public key can create a valid envelope. Sender authorization and the expected envelope commitment must therefore be established through the separately agreed handoff.

No actual E output, blinded mapping or real recipient private key is included in these controls. `recipient-public-key.pem` and `recipient.json` are maintained separately by the session owner; this helper does not generate or replace them. Verify that their independently pinned key identifier agrees with `key-id` before sealing.

## Runtime and scope

The recorded controls use Python 3.12.16 and `cryptography` 50.0.0. The bytes API uses Python and the installed `cryptography` package. The file wrappers require a POSIX host with `O_NOFOLLOW` and same-directory hard-link support for atomic, non-overwriting publication. This is a small in-memory format, not a streaming archive or a directory-transfer utility. It never extracts archives.

Limits are 64 MiB of original file data, 64 KiB of canonical private metadata, metadata nesting depth 32, and RSA keys from 3072 through 8192 bits. The encrypted payload and encoded envelope have corresponding fixed upper bounds in `custody.py`. Key PEM inputs are limited to 64 KiB. Regular input files must remain unchanged while read; directories, symlinks and special files are rejected. All output paths must be new, with existing parent directories. Both file wrappers publish mode-0600 files; they refuse existing files and symlinks.

The private PEM, decrypted data and metadata are held in Python memory during use. Python does not guarantee their secure erasure. Filesystem mode 0600 does not separate agents or processes running under the same OS identity. Keep the recipient key and decrypted custody material in the actual recipient-only store; never use this shared repository as that store.

## Public envelope and private payload

The complete envelope is canonical ASCII JSON followed by one LF, with exactly two members: `header` and `ciphertext_b64`. Canonical JSON means sorted keys, no insignificant whitespace, ASCII escaping, and no NaN or infinity. Duplicate members, unknown fields, alternate encodings and noncanonical base64 are rejected.

The header has exactly these six fields:

| Field | Value |
|---|---|
| `schema` | `director-d-custody-envelope/v1` |
| `recipient` | Lowercase hexadecimal SHA-256 of DER SubjectPublicKeyInfo |
| `key_wrapping` | `RSA-OAEP-SHA256-MGF1-SHA256` |
| `aead` | `AES-256-GCM` |
| `nonce_b64` | Canonical base64 of a fresh 12-byte nonce |
| `wrapped_key_b64` | Canonical base64 of the RSA-wrapped fresh 32-byte AES key |

RSA-OAEP uses SHA-256 for both OAEP and MGF1, and the ASCII bytes of the schema identifier as its fixed label. AES-GCM authenticates the **entire canonical header** as associated data. Its ciphertext includes the 16-byte authentication tag. A fresh AES-256 key and nonce are generated for every seal operation.

The encrypted plaintext frame contains, in order:

1. The literal bytes `DIRECTOR-D-CUSTODY-PAYLOAD-V1` followed by one NUL.
2. A four-byte unsigned big-endian length for the private metadata.
3. Exactly that many bytes of canonical JSON metadata, whose root is an object.
4. The original file bytes, unchanged, including any binary data or final newline.

No original filename, item identity, plaintext digest or private metadata is added to the public header. No filename is inferred automatically. If a private filename or provenance field is needed, the caller may place it in `private_metadata`. Public observers can still see the recipient key identifier, algorithm identifiers and ciphertext size; this format does not pad lengths or provide sender anonymity.

## APIs

```python
from custody import seal_bytes, open_bytes, seal_file, open_file, recipient_key_id

# Public PEM bytes are safe to obtain from the pinned public artifact.
envelope = seal_bytes(original_bytes, public_pem_bytes,
                      private_metadata={"private_note": "recipient-only context"})

# Obtain private_pem_bytes directly from the authorized recipient's store.
original_bytes, private_metadata = open_bytes(envelope, private_pem_bytes)

# File wrappers accept PEM bytes; they do not require a private-key file.
seal_file(opaque_input_path, new_envelope_path, public_pem_bytes)
private_metadata = open_file(envelope_path, new_plaintext_path, private_pem_bytes)
```

`open_bytes` and `open_file` also accept `password=b"..."` for an encrypted private PEM. Obtain that value privately; do not place it in commands, logs or this repository. `open_bytes` returns only after authentication and private-frame validation. `open_file` completes those same checks **before creating any plaintext file**, then writes mode 0600 to a same-directory temporary file, flushes it, and atomically links it to the new destination. It never replaces an existing destination. Temporary files are removed on normal completion and handled exceptions; process or machine termination may leave a mode-0600 temporary file in the recipient's private output directory. File content is fsynced; directory-entry crash durability is not promised.

Expected failures raise `CustodyError`. The CLI prints a content-free status or error and returns 0 on success or 2 on a rejected operation. It never prints decrypted metadata. The CLI `open` option reads an unencrypted private PEM from an already-authorized recipient-only location; use the bytes API for secure-store access or encrypted PEMs.

## CLI examples

Run from the repository root. The `/private-transfer` and `/public-transfer` paths below are placeholders, not directories created by the helper.

```sh
python -B evidence/director-d/custody/custody.py key-id \
  --public-key evidence/director-d/custody/recipient-public-key.pem

python -B evidence/director-d/custody/custody.py seal \
  --public-key evidence/director-d/custody/recipient-public-key.pem \
  --input /private-transfer/opaque.bin \
  --output /public-transfer/deposit.custody.json
```

Optional `--private-metadata-json /private-transfer/metadata.json` encrypts that JSON object inside the payload. Keep both that file and the original input out of the public transport. Do not put arm names or item identities in public ciphertext filenames, commands retained as public receipts, or public commit messages.

The optional authorized-recipient CLI is:

```sh
python -B evidence/director-d/custody/custody.py open \
  --private-key /recipient-only/private-key.pem \
  --input /public-transfer/deposit.custody.json \
  --output /recipient-only/new-opaque.bin
```

## Finite controls and evidence

The retained agent control record precedes the clarification that E v2 uses public candidate receipts. The helper and control code are unchanged. D's separate `root-control-report.json` and `root-execution-receipt.json` record a second actual 9/9 run and bind the documentation snapshot preserved as `root-run-README.md`. This paragraph was added afterward. The adjacent calibration package subsequently exercised authenticated opening with the actual 4096-bit recipient; the helper controls use disposable keys.

Run the following with a **new** report path:

```sh
python -B evidence/director-d/custody/test_custody.py \
  --report evidence/director-d/custody/control-report.json
```

The control runner creates two disposable 3072-bit RSA keys and one deliberately rejected 2048-bit key in memory only. It never writes private PEMs. Temporary binary fixtures and ciphertexts stay under a temporary directory within this custody directory and are removed afterward. The retained report records actual outcomes, runtime, source hashes and scope; the execution receipt additionally binds actual command, exit and stdout/stderr.

Controls cover exact binary and metadata round-trip, plaintext mode 0600, ciphertext/header/wrapped-key tampering with no plaintext creation, wrong recipient, fresh key/nonce/ciphertext on repeated input, strict parser rejection, no overwrite, input/metadata/envelope limits, weak-key rejection and authenticated malformed-payload rejection. These finite controls establish observed local behavior only; they are not a cryptographic certification or an observed E handoff.

## Handoff dependencies

This helper is optional custody infrastructure, not a prerequisite for E v2 execution (lead directions 7533171153 and 7533289513). C's E key must be sealed before C accesses any E candidate. The sender and D must agree on the recipient key ID and expected envelope commitment. D's private store must remain separate from C and other reviewers. D authenticates and validates the custody payload there, maintains the private mapping/accounting ledger there, and releases only the agreed blind package. This helper neither constructs that ledger nor unblinds it. For E v2, A publishes the complete accounting/provenance inventory with the candidate receipts. For the calibration package, the salted mapping is retained privately until C commits all ten blind grades, then revealed. Z1's frozen grading and S1/S2 rules remain outside this helper's authority.

## Primary API references

- [cryptography: AESGCM and authenticated associated data](https://cryptography.io/en/stable/hazmat/primitives/aead/)
- [cryptography: RSA-OAEP and key serialization](https://cryptography.io/en/stable/hazmat/primitives/asymmetric/rsa/)
- [cryptography: DER SubjectPublicKeyInfo](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/serialization/)

Repository licensing follows the owner's release decision. No Enterprise module text is copied here.
