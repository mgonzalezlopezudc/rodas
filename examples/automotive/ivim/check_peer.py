# SPDX-License-Identifier: LGPL-3.0-or-later
"""Generate signed station traffic independently and check both receiving vehicles."""
from pathlib import Path
import subprocess
import tempfile

from Cryptodome.Signature import eddsa
from pycrate_asn1dir import ITS_IS

HERE = Path(__file__).resolve().parent
EPOCH = 710000000000


def record(status, speed, offset, fault):
    # The supplied station credential is public simulation material.
    credential = bytes.fromhex((HERE / "credentials/roadside.cred").read_text())
    certificate = credential[:120]
    signer = eddsa.new(eddsa.import_private_key(credential[120:152]), "rfc8032")
    reference = dict(latitude=404000000, longitude=-37000000,
                     positionConfidenceEllipse=dict(semiMajorConfidence=4095, semiMinorConfidence=4095,
                                                    semiMajorOrientation=3601),
                     altitude=dict(altitudeValue=800001, altitudeConfidence="unavailable"))
    points = [dict(deltaLatitude=offset, deltaLongitude=0), dict(deltaLatitude=90, deltaLongitude=23600)]
    area = dict(referencePosition=reference,
                parts=[dict(zoneId=1, zone=("segment", dict(line=("deltaPositions", points))))])
    sign = dict(roadSignClass=2, roadSignCode=14, vcOption=0, value=speed, unit=0)
    rules = [dict(relevanceZoneIds=[1], direction=1, iviType=1,
                  roadSignCodes=[dict(code=("viennaConvention", sign))])]
    management = dict(serviceProviderId=dict(countryCode=(724, 10), providerIdentifier=100),
                      iviIdentificationNumber=1, timeStamp=EPOCH + (500 if status == 0 else 1500),
                      validTo=EPOCH + 5000, iviStatus=status)
    pdu = ITS_IS.IVIM_PDU_Descriptions.IVIM
    pdu.set_val(dict(header=dict(protocolVersion=2, messageID=6, stationID=101 if fault == "identity" else 100),
                     ivi=dict(mandatory=management, optional=[("glc", area), ("giv", rules)])))
    body = certificate + pdu.to_uper()
    signature = signer.sign(body)
    if fault == "signature":
        signature = signature[:-1] + bytes([signature[-1] ^ 1])
    return (body + signature).hex()


def run(case):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        peer = folder / "peer.hex"
        peer.write_text("".join(record(status, speed, 1800 if case == "outside" else 0, case) + "\n"
                                for status, speed in [(0, 18), (1, 9), (2, 9), (1, 9)]))
        cmd = ["rodas", "--release", "-u", "Cmdenv", "-c", "PeerIvim", "-r", "0",
               "--result-dir=" + tmp, f'--*.sign.advice.ivimPeerFile="{peer}"']
        subprocess.run(cmd, cwd=HERE, check=True, stdout=subprocess.DEVNULL)
        vectors = {}
        values = {}
        path, = folder.glob("*.vec")
        for line in path.read_text().splitlines():
            fields = line.split()
            if len(fields) == 5 and fields[0] == "vector":
                key = (fields[2], fields[3].split(":")[0])
                vectors[fields[1]] = key
                values[key] = []
            elif len(fields) == 4 and fields[0] in vectors:
                values[vectors[fields[0]]].append(float(fields[3]))
        invalid = case in ("signature", "identity")
        for vehicle in ("west", "east"):
            expected = dict(accepted=[] if invalid else [0, 0, 1],
                            activeLimit=[5, 2.5, -1] if case == "inside" and vehicle == "west" else [],
                            ivimTrustRejected=[1] * 4 if invalid else [])
            for signal, samples in expected.items():
                key = (f"Roadwork.{vehicle}.advice", signal)
                if values.get(key) != samples:
                    raise AssertionError((case, key, samples, values.get(key)))
        print("PASS", case)


if __name__ == "__main__":
    for scenario in ("inside", "outside", "signature", "identity"):
        run(scenario)
