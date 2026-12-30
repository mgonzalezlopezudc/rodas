# SPDX-License-Identifier: LGPL-3.0-or-later
"""Send signed IVIMs and independent revocation notices over the same simulated link."""
from pathlib import Path
import subprocess
import tempfile

from pycrate_asn1dir import ITS_IS
from check_credentials import HERE, issue, key, record, sign


def exercise(case):
    issuer, original, replacement = key(1), key(2), key(3)

    def message(signer, status, speed):
        pdu = ITS_IS.IVIM_PDU_Descriptions.IVIM
        pdu.from_uper(bytes.fromhex(record(status, speed, 0, "inside"))[120:-64])
        value = pdu.get_val()
        value["ivi"]["optional"][1][1][0]["direction"] = 2
        pdu.set_val(value)
        body = issue(issuer, signer, 0, 6000) + pdu.to_uper()
        return body + sign(signer, body)

    def notice(subject, authority):
        body = b"RVR1" + subject.public_key().export_key(format="raw")
        return body + sign(authority, body)

    first = notice(original, key(4) if case == "unauthorized" else issuer)
    second = notice(replacement, issuer) if case == "cumulative" else first
    sender = replacement if case == "replacement" else original
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        peer = folder / "peer.hex"
        root = folder / "root"
        root.write_text(issuer.public_key().export_key(format="raw").hex())
        peer.write_text("".join(p.hex() + "\n" for p in (message(original, 0, 18), first, second, message(sender, 1, 36))))
        command = ["rodas", "--release", "-u", "Cmdenv", "-c", "PeerIvim", "-r", "0",
                   f"--result-dir={folder}", f'--*.sign.advice.ivimPeerFile="{peer}"']
        for car in ("east", "west"):
            command.extend([f'--*.{car}.advice.ivimTrustRoot="{root}"', f"--*.{car}.advice.receiveRevocations=true"])
        result = subprocess.run(command, cwd=HERE, capture_output=True, text=True, check=True)
        if "Simulation time limit reached -- at t=6s" not in result.stdout:
            raise AssertionError(result.stdout[-1000:])
        ids, vectors = {}, {}
        for line in (folder / "PeerIvim-#0.vec").read_text().splitlines():
            f = line.split()
            if line.startswith("vector "):
                ids[f[1]] = (f[2], f[3].partition(":")[0])
                vectors[ids[f[1]]] = []
            elif f and f[0] in ids:
                vectors[ids[f[0]]].append((float(f[2]), float(f[3])))
        outcomes = {"unauthorized": [0, 0], "cumulative": [1, 1], "replay": [1, 2], "replacement": [1, 2]}
        blocked = case in ("replay", "cumulative")
        for car in ("east", "west"):
            name = f"Roadwork.{car}.advice"
            expected = {"accepted": [(0.5, 0)] + ([] if blocked else [(3.5, 0)]),
                        "ivimTrustRejected": [(3.5, 3)] if blocked else [],
                        "revocationResult": list(zip([1.5, 3], outcomes[case]))}
            for signal, events in expected.items():
                samples = vectors[name, signal]
                if len(samples) != len(events) or any(v != w or not u <= t < u + .05
                                                      for (t, v), (u, w) in zip(samples, events)):
                    raise AssertionError((case, name, signal, samples, events))
            limits = [v for _, v in vectors[name, "activeLimit"]]
            if limits != ([5, -1] if blocked else [5, 10, -1]):
                raise AssertionError((case, car, limits))
        print("PASS", case)


if __name__ == "__main__":
    for scenario in ("unauthorized", "replay", "cumulative", "replacement"):
        exercise(scenario)
