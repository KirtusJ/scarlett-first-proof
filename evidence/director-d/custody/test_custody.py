#!/usr/bin/env python3
"""Finite custody controls using memory-only ephemeral RSA keys."""

from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import sys
import tempfile
import time

import cryptography
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import custody


BASE = Path(__file__).resolve().parent


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def encode(value: object) -> bytes:
    return canonical(value) + b"\n"


def public_pem(key: rsa.RSAPrivateKey) -> bytes:
    return key.public_key().public_bytes(serialization.Encoding.PEM,
                                         serialization.PublicFormat.SubjectPublicKeyInfo)


def private_pem(key: rsa.RSAPrivateKey) -> bytes:
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption())


def expect_rejected(call, label: str) -> None:
    try:
        call()
    except custody.CustodyError:
        return
    raise AssertionError(f"Rejection missing: {label}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True, help="New JSON report path")
    args = parser.parse_args(argv)
    if args.report.exists():
        parser.error("report already exists; use a new path")
    started = datetime.now(timezone.utc).isoformat()
    begin = time.perf_counter()
    recipient = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    other = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    weak = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub, priv, wrong_priv = public_pem(recipient), private_pem(recipient), private_pem(other)
    binary = bytes(range(256)) * 7 + b"\x00\xff\xfe\r\n\x00custody-binary-fixture"
    metadata = {"private_note": "synthetic-metadata-marker-91f27", "fixture": [1, None, True]}
    sealed = custody.seal_bytes(binary, pub, metadata)
    results = []

    with tempfile.TemporaryDirectory(prefix=".custody-test-", dir=BASE) as work:
        tmp = Path(work)

        def reject_without_plaintext(raw: bytes, label: str, key: bytes = priv) -> None:
            source = tmp / f"{label}.sealed"
            output = tmp / f"{label}.plain"
            source.write_bytes(raw)
            expect_rejected(lambda: custody.open_file(source, output, key), label)
            require(not output.exists(), f"Plaintext appeared on rejection: {label}")
            require(not list(tmp.glob(".custody-*")), "Temporary plaintext survived rejection")

        def binary_roundtrip() -> dict:
            opened, returned = custody.open_bytes(sealed, priv)
            require(opened == binary and returned == metadata, "Bytes API changed payload")
            source, encrypted, output = tmp / "input.bin", tmp / "file.sealed", tmp / "output.bin"
            source.write_bytes(binary)
            custody.seal_file(source, encrypted, pub, metadata)
            returned = custody.open_file(encrypted, output, priv)
            require(output.read_bytes() == binary and returned == metadata, "File API changed payload")
            require(stat.S_IMODE(output.stat().st_mode) == 0o600, "Plaintext mode is not 0600")
            envelope = json.loads(sealed)
            require(set(envelope) == {"header", "ciphertext_b64"}, "Unexpected public envelope fields")
            require(set(envelope["header"]) == custody.HEADER_KEYS, "Unexpected public header fields")
            require(metadata["private_note"].encode() not in sealed, "Private metadata appears in envelope")
            der = recipient.public_key().public_bytes(serialization.Encoding.DER,
                                                      serialization.PublicFormat.SubjectPublicKeyInfo)
            require(envelope["header"]["recipient"] == hashlib.sha256(der).hexdigest(),
                    "Wrong SPKI-based recipient identity")
            return {"original_bytes": len(binary), "plaintext_mode": "0600",
                    "exact_data_and_private_metadata": True, "public_header_only": True}

        def tamper_rejection() -> dict:
            value = json.loads(sealed)
            cipher = bytearray(base64.b64decode(value["ciphertext_b64"]))
            cipher[0] ^= 1
            value["ciphertext_b64"] = base64.b64encode(cipher).decode()
            reject_without_plaintext(encode(value), "ciphertext-tamper")
            value = json.loads(sealed)
            nonce = bytearray(base64.b64decode(value["header"]["nonce_b64"]))
            nonce[0] ^= 1
            value["header"]["nonce_b64"] = base64.b64encode(nonce).decode()
            reject_without_plaintext(encode(value), "header-nonce-tamper")
            value = json.loads(sealed)
            wrapped = bytearray(base64.b64decode(value["header"]["wrapped_key_b64"]))
            wrapped[0] ^= 1
            value["header"]["wrapped_key_b64"] = base64.b64encode(wrapped).decode()
            reject_without_plaintext(encode(value), "wrapped-key-tamper")
            return {"mutations": ["ciphertext", "authenticated_header_nonce", "wrapped_key"],
                    "rejected_without_plaintext": True}

        def wrong_recipient() -> dict:
            reject_without_plaintext(sealed, "wrong-recipient", wrong_priv)
            return {"rejected_without_plaintext": True}

        def repeated_input() -> dict:
            repeated = custody.seal_bytes(binary, pub, metadata)
            left, right = json.loads(sealed), json.loads(repeated)
            require(sealed != repeated, "Repeated encryption reused envelope")
            require(left["header"]["nonce_b64"] != right["header"]["nonce_b64"], "Nonce reused")
            oaep = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(),
                                label=b"director-d-custody-envelope/v1")
            keys = [recipient.decrypt(base64.b64decode(v["header"]["wrapped_key_b64"]), oaep)
                    for v in (left, right)]
            require(all(len(k) == 32 for k in keys) and keys[0] != keys[1], "AES key reused")
            require(left["ciphertext_b64"] != right["ciphertext_b64"], "Ciphertext reused")
            require(custody.open_bytes(repeated, priv) == (binary, metadata), "Second seal cannot open")
            return {"distinct_envelope_nonce_aes_key_and_ciphertext": True}

        def strict_envelope() -> dict:
            invalid = []
            value = json.loads(sealed)
            value["unexpected"] = "field"
            invalid.append(("extra-envelope-field", encode(value)))
            value = json.loads(sealed)
            value["header"]["filename"] = "synthetic-name"
            invalid.append(("extra-header-field", encode(value)))
            value = json.loads(sealed)
            value["header"]["schema"] = "unsupported/v0"
            invalid.append(("unknown-schema", encode(value)))
            value = json.loads(sealed)
            value["header"]["aead"] = "AES-128-GCM"
            invalid.append(("wrong-aead", encode(value)))
            value = json.loads(sealed)
            value["header"]["nonce_b64"] = base64.b64encode(b"n" * 11).decode()
            invalid.append(("short-nonce", encode(value)))
            value = json.loads(sealed)
            value["header"]["wrapped_key_b64"] += "="
            invalid.append(("extra-base64-padding", encode(value)))
            value = json.loads(sealed)
            value["ciphertext_b64"] = value["ciphertext_b64"][:10] + "\n" + value["ciphertext_b64"][10:]
            invalid.append(("base64-whitespace", encode(value)))
            invalid.append(("duplicate-envelope-member", b'{"header":{},' + sealed[1:]))
            invalid.append(("duplicate-header-member", sealed.replace(
                b'"header":{', b'"header":{"aead":"AES-256-GCM",', 1)))
            invalid.append(("noncanonical-envelope", b" " + sealed))
            invalid.append(("trailing-garbage", sealed + b"x"))
            invalid.append(("nonfinite-json", b'{"header":NaN,"ciphertext_b64":""}\n'))
            for label, raw in invalid:
                reject_without_plaintext(raw, label)
            return {"rejected_cases": [label for label, _ in invalid], "plaintext_files_created": 0}

        def no_overwrite() -> dict:
            source = tmp / "overwrite-input.bin"
            source.write_bytes(binary)
            target = tmp / "existing.bin"
            target.write_bytes(b"keep-existing")
            encrypted = tmp / "overwrite.sealed"
            encrypted.write_bytes(sealed)
            expect_rejected(lambda: custody.seal_file(source, target, pub), "seal-existing")
            expect_rejected(lambda: custody.open_file(encrypted, target, priv), "open-existing")
            require(target.read_bytes() == b"keep-existing", "Existing output was overwritten")
            link = tmp / "existing-link.bin"
            link.symlink_to(target)
            expect_rejected(lambda: custody.open_file(encrypted, link, priv), "open-symlink-output")
            require(target.read_bytes() == b"keep-existing" and link.is_symlink(), "Symlink was replaced")
            return {"existing_output_preserved": True, "symlink_output_preserved": True}

        def bounds_and_file_type() -> dict:
            too_big = tmp / "too-big.bin"
            with too_big.open("wb") as stream:
                stream.truncate(custody.MAX_INPUT_BYTES + 1)
            target = tmp / "too-big.sealed"
            expect_rejected(lambda: custody.seal_file(too_big, target, pub), "oversized-input")
            require(not target.exists(), "Envelope created for oversized input")
            expect_rejected(lambda: custody.seal_file(tmp, target, pub), "directory-input")
            link = tmp / "input-link.bin"
            link.symlink_to(tmp / "input.bin")
            expect_rejected(lambda: custody.seal_file(link, target, pub), "symlink-input")
            oversized_envelope = tmp / "too-big-envelope.sealed"
            with oversized_envelope.open("wb") as stream:
                stream.truncate(custody.MAX_ENVELOPE_BYTES + 1)
            plain = tmp / "too-big-output.bin"
            expect_rejected(lambda: custody.open_file(oversized_envelope, plain, priv), "oversized-envelope")
            require(not plain.exists(), "Plaintext created for oversized envelope")
            expect_rejected(lambda: custody.seal_bytes(b"", pub, {"x": "a" * custody.MAX_METADATA_BYTES}),
                            "oversized-metadata")
            return {"input_limit_bytes": custody.MAX_INPUT_BYTES,
                    "envelope_limit_bytes": custody.MAX_ENVELOPE_BYTES,
                    "oversize_input_envelope_and_metadata_rejected": True,
                    "directory_and_symlink_inputs_rejected": True}

        def weak_key() -> dict:
            expect_rejected(lambda: custody.seal_bytes(binary, public_pem(weak)), "weak-key")
            return {"rsa_2048_rejected": True, "rsa_3072_roundtrip_observed": True}

        def authenticated_malformed_payload() -> dict:
            # Construct a genuine AEAD tag over a malformed inner frame independently.
            value = json.loads(sealed)
            oaep = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(),
                                label=b"director-d-custody-envelope/v1")
            key = AESGCM.generate_key(bit_length=256)
            nonce = os.urandom(12)
            value["header"]["wrapped_key_b64"] = base64.b64encode(recipient.public_key().encrypt(key, oaep)).decode()
            value["header"]["nonce_b64"] = base64.b64encode(nonce).decode()
            malformed = custody.PAYLOAD_MAGIC + struct.pack(">I", 50) + b"{}"
            cipher = AESGCM(key).encrypt(nonce, malformed, canonical(value["header"]))
            value["ciphertext_b64"] = base64.b64encode(cipher).decode()
            reject_without_plaintext(encode(value), "authenticated-invalid-frame")
            return {"valid_tag_invalid_frame_rejected_without_plaintext": True}

        controls = [binary_roundtrip, tamper_rejection, wrong_recipient, repeated_input,
                    strict_envelope, no_overwrite, bounds_and_file_type, weak_key,
                    authenticated_malformed_payload]
        for control in controls:
            control_start = time.perf_counter()
            try:
                details = control()
                result = {"control": control.__name__, "passed": True, "details": details}
            except Exception as exc:
                result = {"control": control.__name__, "passed": False,
                          "error_type": type(exc).__name__, "error": str(exc)}
            result["elapsed_seconds"] = time.perf_counter() - control_start
            results.append(result)
            print(f"{'PASS' if result['passed'] else 'FAIL'} {control.__name__}", flush=True)

    report = {
        "schema": "director-d-custody-control-report/v1",
        "started_utc": started,
        "elapsed_seconds": time.perf_counter() - begin,
        "python": sys.version,
        "cryptography_version": cryptography.__version__,
        "ephemeral_test_rsa_bits": [3072, 3072, 2048],
        "private_keys_written_to_files": False,
        "test_work_directory_removed": not Path(work).exists(),
        "real_recipient_private_key_used": False,
        "actual_mapping_or_E_outputs_used": False,
        "new_model_inference_calls": 0,
        "passed": sum(item["passed"] for item in results),
        "total": len(results),
        "controls": results,
        "source_sha256": {name: hashlib.sha256((BASE / name).read_bytes()).hexdigest()
                          for name in ("custody.py", "test_custody.py", "README.md")},
        "scope": "Finite local encryption, strict parsing and file-output controls; no sender, model-run or proof authentication.",
    }
    custody._write_new(args.report, json.dumps(report, sort_keys=True, indent=2).encode() + b"\n")
    print(f"{report['passed']}/{report['total']} controls passed", flush=True)
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
