"""Secret keys and digital signatures.

A key pair has two halves:
- the private key stays with its holder and creates signatures
- the public key is shared and can only check signatures
"""

import json

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)


def to_bytes(data: dict) -> bytes:
    """Turn a dict into bytes. The same dict always gives the same bytes."""
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


class KeyPair:
    def __init__(self) -> None:
        self._private_key = Ed25519PrivateKey.generate()
        self.public_key = self._private_key.public_key().public_bytes_raw().hex()

    def sign(self, data: dict) -> str:
        return self._private_key.sign(to_bytes(data)).hex()


def is_valid_signature(public_key: str, data: dict, signature: str) -> bool:
    """True only if the owner of public_key signed exactly this data."""
    try:
        key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key))
        key.verify(bytes.fromhex(signature), to_bytes(data))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False
