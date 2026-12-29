# SPDX-License-Identifier: LGPL-3.0-or-later
"""Reproduce the public simulation fixtures. Never use these keys outside the example."""

import hashlib
from pathlib import Path
import struct

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def key(name):
    seed = hashlib.sha256(f"RODAS public simulation fixture {name}".encode()).digest()
    signer = Ed25519PrivateKey.from_private_bytes(seed)
    public = signer.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return signer, public, seed + public  # libsodium Ed25519 secret key format


def write(filename, data):
    Path(__file__).with_name(filename).write_text(data.hex() + "\n", encoding="ascii")


def issue(name, station, end_ms):
    _, public, secret = key(name)
    body = struct.pack(">4sIQQ32s", b"RCP1", station, 0, end_ms, public)
    write(name + ".cred", body + root.sign(body) + secret)


if __name__ == "__main__":
    root, anchor, _ = key("root")
    write("root.pub", anchor)
    issue("roadside", 100, 60000)
    issue("observer", 101, 60000)
    issue("expired", 100, 1)
    issue("wrong", 999, 60000)
