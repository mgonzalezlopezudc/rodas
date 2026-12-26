# SPDX-License-Identifier: LGPL-3.0-or-later
"""Generate independent unaligned PER examples from the indexed ASN.1 modules.

Pycrate 0.8.1 needs syntax adaptations. Drop WITH COMPONENT(S) presence and
value restrictions for these preselected values, retain the resulting effective
size for the constrained CPM container list, spell out a constrained
sequence and expand a named integer range. This generator checks encoding
choices only. It cannot validate arbitrary inputs against those restrictions.
"""

import argparse
from pathlib import Path
import re
import struct
import sys
import tempfile

from pycrate_asn1c.asnproc import compile_text
from pycrate_asn1c.generator import PycrateGenerator


def clean(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    # X.691 (2021) 10.3.20. The final WITH COMPONENT constraint on
    # ConstraintWrappedCpmContainers removes the earlier size extension.
    # Preserve this effect before erasing that constraint for Pycrate.
    s = re.sub(
        r"(WrappedCpmContainers\s*::=\s*SEQUENCE SIZE\(1\.\.8),\.\.\.",
        r"\1",
        s,
    )
    while m := re.search(r"\(\s*\(?\s*WITH COMPONENT", s):
        end = m.start() + 1
        level = 1
        while level:
            level += (s[end] == "(") - (s[end] == ")")
            end += 1
        s = s[: m.start()] + s[end:]
    return s.replace(
        "SequenceOfCartesianPosition3d (SIZE(3..16,...))",
        "SEQUENCE (SIZE(3..16,...)) OF CartesianPosition3d",
    ).replace("passengerCar..tram", "5|6|7|8|9|10|11")


def cpm():
    from cpm import CPM_PDU_Descriptions as M

    p = M.CollectivePerceptionMessage
    pos = dict(
        latitude=0,
        longitude=0,
        positionConfidenceEllipse=dict(
            semiMajorConfidence=4095,
            semiMinorConfidence=4095,
            semiMajorOrientation=3601,
        ),
        altitude=dict(altitudeValue=800001, altitudeConfidence="unavailable"),
    )

    def obj(bike):
        a = dict(value=900, confidence=127)
        return dict(
            objectId=12,
            measurementDeltaTime=-40,
            position=dict(
                xCoordinate=dict(value=-123, confidence=4096),
                yCoordinate=dict(value=456, confidence=4096),
            ),
            velocity=(
                "polarVelocity",
                dict(
                    velocityMagnitude=dict(speedValue=698, speedConfidence=127),
                    velocityDirection=a,
                ),
            ),
            angles=dict(zAngle=a),
            objectDimensionX=dict(value=20, confidence=32),
            objectPerceptionQuality=10,
            classification=[
                dict(
                    objectClass=(
                        ("vruSubClass", ("bicyclistAndLightVruVehicle", "bicyclist"))
                        if bike
                        else ("vehicleSubClass", 5)
                    ),
                    confidence=100,
                )
            ],
        )

    for bike in [True, False]:
        v = dict(
            header=dict(protocolVersion=2, messageId=14, stationId=100),
            payload=dict(
                managementContainer=dict(referenceTime=1000, referencePosition=pos),
                cpmContainers=[
                    dict(containerId=2, containerData=("OriginatingRsuContainer", {})),
                    dict(
                        containerId=3,
                        containerData=(
                            "SensorInformationContainer",
                            [
                                dict(
                                    sensorId=1,
                                    sensorType=2,
                                    perceptionRegionShape=(
                                        "circular",
                                        dict(radius=400),
                                    ),
                                    shadowingApplies=False,
                                )
                            ],
                        ),
                    ),
                    dict(
                        containerId=5,
                        containerData=(
                            "PerceivedObjectContainer",
                            dict(
                                numberOfPerceivedObjects=2, perceivedObjects=[obj(bike)]
                            ),
                        ),
                    ),
                ],
            ),
        )
        p.set_val(v)
        print(p.to_uper().hex())


def signals():
    from signals import SREM_PDU_Descriptions as R, SSEM_PDU_Descriptions as S

    h = dict(protocolVersion=2, messageId=9, stationId=101)
    v = ("stationID", 101)
    i = dict(id=42)
    t = dict(minute=1, second=5000, duration=1000)
    r = R.SREM
    r.set_val(
        dict(
            header=h,
            srm=dict(
                timeStamp=1,
                second=1000,
                sequenceNumber=3,
                requests=[
                    dict(
                        request=dict(
                            id=i,
                            requestID=7,
                            requestType="priorityRequest",
                            inBoundLane=("lane", 1),
                            outBoundLane=("lane", 2),
                        ),
                        **t,
                    )
                ],
                requestor=dict(id=v),
            ),
        )
    )
    s = S.SSEM
    s.set_val(
        dict(
            header=dict(h, messageId=10, stationId=50),
            ssm=dict(
                timeStamp=1,
                second=1100,
                sequenceNumber=4,
                status=[
                    dict(
                        sequenceNumber=5,
                        id=i,
                        sigStatus=[
                            dict(
                                requester=dict(id=v, request=7, sequenceNumber=3),
                                inboundOn=("lane", 1),
                                outboundOn=("lane", 2),
                                status="granted",
                                **t,
                            )
                        ],
                    )
                ],
            ),
        )
    )
    for x in r, s:
        print(x.to_uper().hex())


def inspect_capture(path):
    """Read the little-endian pcapng layout emitted by Salzburg CpmCapture."""
    from cpm import CPM_PDU_Descriptions

    message = CPM_PDU_Descriptions.CollectivePerceptionMessage
    data = path.read_bytes()
    pos = 0
    while pos < len(data):
        kind, size = struct.unpack_from("<II", data, pos)
        if size < 12 or size % 4 or size > len(data) - pos:
            raise ValueError("Invalid pcapng block length")
        if kind == 6:
            length, original = struct.unpack_from("<II", data, pos + 20)
            if length != original or length + 32 > size:
                raise ValueError("Incomplete pcapng packet")
            packet = data[pos + 28 : pos + 28 + length]
            # QoS data header (26), LLC (8), GeoNetworking SHB (40),
            # BTP-B (4), CPM and computed four-byte FCS.
            if packet[32:34].hex() == "8947" and packet[74:78].hex() == "07d90000":
                raw = packet[78:-4]
                message.from_uper(raw)
                containers = message()["payload"]["cpmContainers"]
                print(
                    len(raw),
                    raw == message.to_uper(),
                    [c["containerId"] for c in containers],
                )
        pos += size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=("cpm", "signals"))
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--capture", type=Path, help="Inspect a Salzburg CpmCapture pcapng file"
    )
    args = parser.parse_args()
    if args.capture and args.family != "cpm":
        parser.error("--capture needs the cpm family")
    root = args.directory
    if args.family == "cpm":
        files = [
            root / "ETSI-ITS-CDD-v2.1.1.asn",
            *sorted(root.glob("CPM-*-v2.1.1.asn")),
        ]
    else:
        files = [
            root / "ETSI-ITS-CDD-v2.4.1.asn",
            root / "DSRC.asn",
            *sorted(root.glob("DSRC-*-v2.3.1.asn")),
            *sorted(root.glob("S[RS]EM-*-v2.3.1.asn")),
        ]
    compile_text([clean(p.read_text(encoding="latin-1")) for p in files])
    with tempfile.TemporaryDirectory() as output:
        PycrateGenerator(str(Path(output) / (args.family + ".py")))
        sys.path.insert(0, output)
        try:
            if args.family == "cpm":
                if args.capture:
                    inspect_capture(args.capture)
                else:
                    cpm()
            else:
                signals()
        finally:
            sys.path.pop(0)


if __name__ == "__main__":
    main()
