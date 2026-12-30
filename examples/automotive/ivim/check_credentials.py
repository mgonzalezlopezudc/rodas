# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise two synthetic station credentials across the same signed IVIM lifecycle."""
from pathlib import Path
import struct
import subprocess
import tempfile

from Cryptodome.Signature import eddsa
from check_peer import HERE, record


def key(index):
    # Deterministic public test material, confined to this simulation.
    return eddsa.import_private_key(bytes([index]) * 32)


def sign(private, data):
    return eddsa.new(private, "rfc8032").sign(data)


def issue(issuer, station, start, end):
    body = struct.pack(">4sIQQ", b"RIV1", 100, start, end) + station.public_key().export_key(format="raw")
    return body + sign(issuer, body)


def exercise(rotate):
    authority, first, second = key(1), key(2), key(3)
    old = issue(authority, first, 0, 1000)
    new = issue(authority, second, 1000, 3400)
    with tempfile.TemporaryDirectory() as output:
        root = Path(output)
        peer = root / "peer.hex"
        with peer.open("w") as trace:
            for i, (status, speed) in enumerate([(0, 18), (1, 9), (2, 9), (1, 9)]):
                payload = bytes.fromhex(record(status, speed, 0, "inside"))[120:-64]
                cert, signer = (new, second) if rotate and i else (old, first)
                body = cert + payload
                trace.write((body + sign(signer, body)).hex() + "\n")
        for vehicle, issuer in (("west", authority), ("east", key(4))):
            (root / vehicle).write_text(issuer.public_key().export_key(format="raw").hex())
        cmd = ["rodas", "--release", "-u", "Cmdenv", "-c", "PeerIvim", "-r", "0",
               "--result-dir=" + output, f'--*.sign.advice.ivimPeerFile="{peer}"',
               f'--*.west.advice.ivimTrustRoot="{root / "west"}"',
               f'--*.east.advice.ivimTrustRoot="{root / "east"}"']
        result = subprocess.run(cmd, cwd=HERE, capture_output=True, check=True, text=True)
        if 'Simulation time limit reached -- at t=6s' not in result.stdout:
            raise AssertionError(result.stdout[-500:])
        ids, vectors = {}, {}
        for line in (root / "PeerIvim-#0.vec").read_text().splitlines():
            fields = line.split()
            if line.startswith("vector "):
                ids[fields[1]] = (fields[2], fields[3].partition(':')[0])
                vectors[ids[fields[1]]] = []
            elif fields and fields[0] in ids:
                vectors[ids[fields[0]]].append((float(fields[2]), float(fields[3])))
        for vehicle in ("west", "east"):
            name = f"Roadwork.{vehicle}.advice"
            accepted = vectors[name, "accepted"]
            rejected = vectors[name, "ivimTrustRejected"]
            limits = vectors[name, "activeLimit"]
            print(rotate, vehicle, accepted, rejected, limits)
            expected = [] if vehicle == "east" else [0, 0, 1] if rotate else [0]
            actions = [] if vehicle == "east" else [5, 2.5, -1] if rotate else [5, -1]
            if [x for t, x in accepted] != expected or [x for t, x in limits] != actions:
                raise AssertionError((vehicle, accepted, limits))
            if [x for t, x in rejected] != [1] * (4 - len(expected)):
                raise AssertionError((vehicle, rejected))
            times = [0.5, 1.5, 3.0, 3.5]
            for (t, _), start in zip(accepted + rejected, times):
                if not start <= t < start + .05:
                    raise AssertionError((vehicle, t, start))


if __name__ == "__main__":
    exercise(True)
    exercise(False)
