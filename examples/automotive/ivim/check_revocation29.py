# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare the same independent signed IVIM inputs under two revocation policies."""
from pathlib import Path
import subprocess
import tempfile

from pycrate_asn1dir import ITS_IS
from check_credentials import HERE, issue, key, record, sign


def exercise(restricted, replace):
    issuer, original, replacement = key(1), key(2), key(3)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        peer = path / "peer.hex"
        (path / "root").write_text(issuer.public_key().export_key(format="raw").hex())
        (path / "subject").write_text(original.public_key().export_key(format="raw").hex())
        with peer.open("w") as stream:
            for index, (status, speed) in enumerate([(0, 18), (1, 36), (2, 36), (1, 36)]):
                signer = replacement if replace and index >= 2 else original
                pdu = ITS_IS.IVIM_PDU_Descriptions.IVIM
                pdu.from_uper(bytes.fromhex(record(status, speed, 0, "inside"))[120:-64])
                fields = pdu.get_val()
                fields["ivi"]["optional"][1][1][0]["direction"] = 2
                pdu.set_val(fields)
                body = issue(issuer, signer, 0, 6000) + pdu.to_uper()
                print((body + sign(signer, body)).hex(), file=stream)
        args = ["rodas", "--release", "-u", "Cmdenv", "-c", "PeerIvim", "-r", "0",
                f"--result-dir={path}", f'--*.sign.advice.ivimPeerFile="{peer}"',
                f'--*.west.advice.ivimTrustRoot="{path / "root"}"',
                f'--*.east.advice.ivimTrustRoot="{path / "root"}"',
                f'--*.{restricted}.advice.ivimRevokedKey="{path / "subject"}"',
                f'--*.{restricted}.advice.ivimRevokeAt=1s']
        result = subprocess.run(args, cwd=HERE, capture_output=True, check=True, text=True)
        if "Simulation time limit reached -- at t=6s" not in result.stdout:
            raise AssertionError(result.stdout[-500:])
        ids, vectors = {}, {}
        for line in (path / "PeerIvim-#0.vec").read_text().splitlines():
            f = line.split()
            if line.startswith("vector "):
                ids[f[1]] = (f[2], f[3].partition(":")[0])
                vectors[ids[f[1]]] = []
            elif f and f[0] in ids:
                vectors[ids[f[0]]].append((float(f[2]), float(f[3])))
        for vehicle in ("east", "west"):
            name = f"Roadwork.{vehicle}.advice"
            expected = [(0.5, 0), (1.5, 0), (3, 1)]
            rejected = []
            limits = [5, 10, -1]
            if restricted == vehicle:
                expected = [(0.5, 0), (3, 1)] if replace else [(0.5, 0)]
                rejected = [(1.5, 3)] if replace else [(1.5, 3), (3, 3), (3.5, 3)]
                limits = [5, -1]
            for signal, events in (("accepted", expected), ("ivimTrustRejected", rejected)):
                samples = vectors[name, signal]
                if len(samples) != len(events) or any(v != w or not u <= t < u + .05
                        for (t, v), (u, w) in zip(samples, events)):
                    raise AssertionError((restricted, replace, vehicle, signal, samples))
            actual = vectors[name, "activeLimit"]
            if [v for t, v in actual] != limits:
                raise AssertionError((restricted, replace, vehicle, actual))
            end = 5 if restricted == vehicle and not replace else 3
            if not end <= actual[-1][0] < end + .05:
                raise AssertionError((restricted, replace, vehicle, actual))
        print("PASS", restricted, replace)


if __name__ == "__main__":
    for side in ("east", "west"):
        for rollover in (False, True):
            exercise(side, rollover)
