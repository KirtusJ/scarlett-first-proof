#!/usr/bin/env python3
"""Bounded, single-file encrypted custody. No sender authentication is provided."""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import re
import stat
import struct
import sys
import tempfile
from typing import Any

from cryptography.exceptions import InvalidTag, UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


SCHEMA = "director-d-custody-envelope/v1"
KEY_WRAPPING = "RSA-OAEP-SHA256-MGF1-SHA256"
AEAD = "AES-256-GCM"
OAEP_LABEL = SCHEMA.encode("ascii")
PAYLOAD_MAGIC = b"DIRECTOR-D-CUSTODY-PAYLOAD-V1\x00"
MAX_INPUT_BYTES = 64 * 1024 * 1024
MAX_METADATA_BYTES = 64 * 1024
MAX_PEM_BYTES = 64 * 1024
MIN_RSA_BITS = 3072
MAX_RSA_BITS = 8192
MAX_PLAINTEXT_BYTES = len(PAYLOAD_MAGIC) + 4 + MAX_METADATA_BYTES + MAX_INPUT_BYTES
MAX_CIPHERTEXT_BYTES = MAX_PLAINTEXT_BYTES + 16
MAX_ENVELOPE_BYTES = 4 * ((MAX_CIPHERTEXT_BYTES + 2) // 3) + 8192
HEADER_KEYS = {"schema", "recipient", "key_wrapping", "aead", "nonce_b64", "wrapped_key_b64"}


class CustodyError(ValueError):
    """Rejected input or failed custody operation; messages contain no payload."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=True, allow_nan=False).encode("ascii")
    except (ValueError, TypeError, RecursionError) as exc:
        raise CustodyError("Invalid JSON value") from exc


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise CustodyError("Duplicate JSON member")
        result[key] = value
    return result


def _reject_constant(value: str) -> Any:
    raise CustodyError("Non-finite JSON number")


def _finite_float(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed):
        raise CustodyError("Non-finite JSON number")
    return parsed


def _strict_json(raw: bytes) -> Any:
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_no_duplicates,
                          parse_constant=_reject_constant, parse_float=_finite_float)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise CustodyError("Invalid strict JSON") from exc


def _metadata_bytes(metadata: dict[str, Any] | None) -> bytes:
    value = {} if metadata is None else metadata
    if type(value) is not dict:
        raise CustodyError("Private metadata must be a JSON object")
    pending = [(value, 1)]
    while pending:
        item, depth = pending.pop()
        if depth > 32:
            raise CustodyError("Private metadata nesting exceeds limit")
        if type(item) is dict:
            if any(type(k) is not str for k in item):
                raise CustodyError("Private metadata keys must be strings")
            pending.extend((v, depth + 1) for v in item.values())
        elif type(item) is list:
            pending.extend((v, depth + 1) for v in item)
        elif type(item) not in (str, int, float, bool, type(None)):
            raise CustodyError("Private metadata contains a non-JSON value")
    raw = _canonical(value)
    if len(raw) > MAX_METADATA_BYTES:
        raise CustodyError("Private metadata exceeds limit")
    return raw


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _unb64(value: Any, limit: int, exact: int | None = None) -> bytes:
    if type(value) is not str or len(value) > 4 * ((limit + 2) // 3):
        raise CustodyError("Invalid base64 field")
    try:
        raw = base64.b64decode(value.encode("ascii"), validate=True)
    except (UnicodeError, binascii.Error, ValueError) as exc:
        raise CustodyError("Invalid base64 field") from exc
    if len(raw) > limit or (exact is not None and len(raw) != exact) or _b64(raw) != value:
        raise CustodyError("Noncanonical or invalid-length base64 field")
    return raw


def _check_rsa(key: Any, private: bool = False) -> None:
    kind = rsa.RSAPrivateKey if private else rsa.RSAPublicKey
    if not isinstance(key, kind) or not MIN_RSA_BITS <= key.key_size <= MAX_RSA_BITS:
        raise CustodyError("Recipient must use an RSA key of 3072 through 8192 bits")


def _public_key(pem: bytes) -> rsa.RSAPublicKey:
    if type(pem) is not bytes or len(pem) > MAX_PEM_BYTES:
        raise CustodyError("Invalid public PEM input")
    try:
        key = serialization.load_pem_public_key(pem)
    except (ValueError, TypeError, UnsupportedAlgorithm) as exc:
        raise CustodyError("Invalid public PEM input") from exc
    _check_rsa(key)
    return key


def _key_id(key: rsa.RSAPublicKey) -> str:
    der = key.public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)
    return hashlib.sha256(der).hexdigest()


def recipient_key_id(public_pem: bytes) -> str:
    """SHA-256 of DER SubjectPublicKeyInfo, represented as lowercase hex."""
    return _key_id(_public_key(public_pem))


def _oaep() -> padding.OAEP:
    return padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),
                        algorithm=hashes.SHA256(), label=OAEP_LABEL)


def seal_bytes(data: bytes, public_pem: bytes,
               private_metadata: dict[str, Any] | None = None) -> bytes:
    """Encrypt bytes and private metadata; no original filename is inferred."""
    if type(data) is not bytes or len(data) > MAX_INPUT_BYTES:
        raise CustodyError("Input must be bytes within the 64 MiB limit")
    public = _public_key(public_pem)
    metadata = _metadata_bytes(private_metadata)
    payload = PAYLOAD_MAGIC + struct.pack(">I", len(metadata)) + metadata + data
    key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    header = {
        "schema": SCHEMA,
        "recipient": _key_id(public),
        "key_wrapping": KEY_WRAPPING,
        "aead": AEAD,
        "nonce_b64": _b64(nonce),
        "wrapped_key_b64": _b64(public.encrypt(key, _oaep())),
    }
    ciphertext = AESGCM(key).encrypt(nonce, payload, _canonical(header))
    return _canonical({"header": header, "ciphertext_b64": _b64(ciphertext)}) + b"\n"


def open_bytes(envelope: bytes, private_pem: bytes, *,
               password: bytes | None = None) -> tuple[bytes, dict[str, Any]]:
    """Authenticate entirely in memory, then return original bytes and metadata."""
    if type(envelope) is not bytes or len(envelope) > MAX_ENVELOPE_BYTES:
        raise CustodyError("Envelope exceeds limit or is not bytes")
    value = _strict_json(envelope)
    if type(value) is not dict or set(value) != {"header", "ciphertext_b64"}:
        raise CustodyError("Invalid envelope fields")
    header = value["header"]
    if type(header) is not dict or set(header) != HEADER_KEYS:
        raise CustodyError("Invalid header fields")
    if (header["schema"] != SCHEMA or header["key_wrapping"] != KEY_WRAPPING
            or header["aead"] != AEAD):
        raise CustodyError("Unsupported custody identifiers")
    recipient = header["recipient"]
    if type(recipient) is not str or re.fullmatch(r"[0-9a-f]{64}", recipient) is None:
        raise CustodyError("Invalid recipient identifier")
    nonce = _unb64(header["nonce_b64"], 12, exact=12)
    wrapped = _unb64(header["wrapped_key_b64"], MAX_RSA_BITS // 8)
    ciphertext = _unb64(value["ciphertext_b64"], MAX_CIPHERTEXT_BYTES)
    if len(ciphertext) < 16:
        raise CustodyError("Truncated ciphertext")
    if envelope != _canonical(value) + b"\n":
        raise CustodyError("Envelope must use the canonical JSON encoding and final newline")
    if type(private_pem) is not bytes or len(private_pem) > MAX_PEM_BYTES:
        raise CustodyError("Invalid private PEM input")
    try:
        private = serialization.load_pem_private_key(private_pem, password=password)
    except (ValueError, TypeError, UnsupportedAlgorithm) as exc:
        raise CustodyError("Invalid private PEM input") from exc
    _check_rsa(private, private=True)
    if not hmac.compare_digest(recipient, _key_id(private.public_key())):
        raise CustodyError("Recipient key mismatch")
    if len(wrapped) != (private.key_size + 7) // 8:
        raise CustodyError("Invalid wrapped-key length")
    try:
        key = private.decrypt(wrapped, _oaep())
        if len(key) != 32:
            raise CustodyError("Invalid unwrapped key length")
        payload = AESGCM(key).decrypt(nonce, ciphertext, _canonical(header))
    except (ValueError, InvalidTag) as exc:
        raise CustodyError("Custody authentication failed") from exc
    prefix_len = len(PAYLOAD_MAGIC)
    if len(payload) < prefix_len + 4 or not payload.startswith(PAYLOAD_MAGIC):
        raise CustodyError("Invalid authenticated payload frame")
    meta_len = struct.unpack(">I", payload[prefix_len:prefix_len + 4])[0]
    offset = prefix_len + 4
    if meta_len > MAX_METADATA_BYTES or len(payload) < offset + meta_len:
        raise CustodyError("Invalid authenticated metadata length")
    meta_raw = payload[offset:offset + meta_len]
    metadata = _strict_json(meta_raw)
    if _metadata_bytes(metadata) != meta_raw:
        raise CustodyError("Noncanonical authenticated metadata")
    data = payload[offset + meta_len:]
    if len(data) > MAX_INPUT_BYTES:
        raise CustodyError("Authenticated data exceeds limit")
    return data, metadata


def _read_regular(path: str | os.PathLike[str], limit: int) -> bytes:
    """Bound a regular-file read; reject symlinks, directories and special files."""
    flags = os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0) | os.O_NOFOLLOW
    try:
        fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size > limit:
                raise CustodyError("Input must be a bounded regular file")
            data = stream.read(limit + 1)
            after = os.fstat(stream.fileno())
        if len(data) > limit or len(data) != after.st_size:
            raise CustodyError("File exceeds limit or changed during read")
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise CustodyError("File changed during read")
        return data
    except OSError as exc:
        raise CustodyError("Cannot read regular input file") from exc


def _write_new(path: str | os.PathLike[str], data: bytes) -> None:
    """Write mode 0600 and atomically publish via a same-directory hard link."""
    destination = Path(path)
    temporary = None
    try:
        if os.path.lexists(destination):
            raise CustodyError("Output already exists")
        fd, temporary = tempfile.mkstemp(prefix=".custody-", dir=destination.parent)
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        # link() publishes only if the destination does not exist, including symlinks.
        os.link(temporary, destination, follow_symlinks=False)
    except OSError as exc:
        raise CustodyError("Cannot create new custody output") from exc
    finally:
        if temporary is not None:
            os.unlink(temporary)


def seal_file(input_path: str | os.PathLike[str], output_path: str | os.PathLike[str],
              public_pem: bytes, private_metadata: dict[str, Any] | None = None) -> None:
    """Seal one bounded regular file to a new envelope file."""
    envelope = seal_bytes(_read_regular(input_path, MAX_INPUT_BYTES), public_pem, private_metadata)
    _write_new(output_path, envelope)


def open_file(envelope_path: str | os.PathLike[str], output_path: str | os.PathLike[str],
              private_pem: bytes, *, password: bytes | None = None) -> dict[str, Any]:
    """Authenticate before creating any plaintext file; return private metadata."""
    data, metadata = open_bytes(_read_regular(envelope_path, MAX_ENVELOPE_BYTES),
                                private_pem, password=password)
    _write_new(output_path, data)
    return metadata


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    seal = commands.add_parser("seal", help="Seal one file using the recipient public PEM")
    seal.add_argument("--input", required=True)
    seal.add_argument("--output", required=True)
    seal.add_argument("--public-key", required=True)
    seal.add_argument("--private-metadata-json", help="Optional JSON object, encrypted inside payload")
    opening = commands.add_parser("open", help="Authorized recipient only: decrypt to a NEW mode-0600 file")
    opening.add_argument("--input", required=True)
    opening.add_argument("--output", required=True)
    opening.add_argument("--private-key", required=True,
                         help="Recipient-only local PEM; never put this file in a shared worktree")
    key_id = commands.add_parser("key-id", help="Print SHA-256 of DER SubjectPublicKeyInfo")
    key_id.add_argument("--public-key", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "seal":
            metadata = None
            if args.private_metadata_json:
                metadata = _strict_json(_read_regular(args.private_metadata_json, MAX_METADATA_BYTES))
            seal_file(args.input, args.output, _read_regular(args.public_key, MAX_PEM_BYTES), metadata)
            print("sealed")
        elif args.command == "open":
            open_file(args.input, args.output, _read_regular(args.private_key, MAX_PEM_BYTES))
            print("opened")
        else:
            print(recipient_key_id(_read_regular(args.public_key, MAX_PEM_BYTES)))
        return 0
    except CustodyError as exc:
        print(f"custody: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
