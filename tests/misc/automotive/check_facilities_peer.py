# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare three captured RODAS facilities payloads with independent ASN.1 encoders.

Inputs are the Vanetza exchange files and the Moving pedestrian example log.
See tests/reports/conformance/facilities-27.md for provenance and limitations.
"""
import argparse
import copy
import hashlib
from pathlib import Path
import re
import sys
import tempfile

import asn1tools

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "examples/automotive"))
from wire_vectors import clean, compile_text, PycrateGenerator


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exchange", type=Path)
    parser.add_argument("cpm_log", type=Path)
    parser.add_argument("standards", type=Path)
    args = parser.parse_args()
    schemas = [args.standards / name for name in (
        "CAM-PDU-Descriptions-v2.3.1.asn", "DENM-PDU-Descriptions-v2.3.1.asn",
        "ETSI-ITS-CDD-v2.4.1.asn")]
    codec = asn1tools.compile_files([str(path) for path in schemas], "uper")
    cam_pos = dict(latitude=413900000, longitude=21700000,
                   positionConfidenceEllipse=dict(semiMajorAxisLength=4095, semiMinorAxisLength=4095,
                                                  semiMajorAxisOrientation=3601),
                   altitude=dict(altitudeValue=2500, altitudeConfidence="unavailable"))
    denm_pos = dict(latitude=413900000, longitude=21700000,
                    positionConfidenceEllipse=dict(semiMajorConfidence=4095, semiMinorConfidence=4095,
                                                   semiMajorOrientation=3601),
                    altitude=dict(altitudeValue=800001, altitudeConfidence="unavailable"))
    cam = dict(header=dict(protocolVersion=2, messageId=2, stationId=0x05060708),
               cam=dict(generationDeltaTime=17153, camParameters=dict(
                   basicContainer=dict(stationType=15, referencePosition=cam_pos),
                   highFrequencyContainer=("rsuContainerHighFrequency", {}))))
    denm = dict(header=dict(protocolVersion=2, messageId=1, stationId=0x05060708),
                denm=dict(management=dict(actionId=dict(originatingStationId=0x05060708, sequenceNumber=0),
                    detectionTime=710000001634, referenceTime=710000001634, eventPosition=denm_pos,
                    validityDuration=30, stationType=15),
                    situation=dict(informationQuality=7, eventType=dict(ccAndScc=("stationaryVehicle94", 2))),
                    location=dict(detectionZonesToEventPosition=[[dict(pathPosition=dict(
                        deltaLatitude=0, deltaLongitude=-400, deltaAltitude=0))]])))
    for kind, expected, offset, port in (("CAM", cam, 44, 2001), ("DENM", denm, 60, 2002)):
        packet = (args.exchange / ("inet-" + kind.lower() + ".bin")).read_bytes()
        require(int.from_bytes(packet[offset-4:offset-2], "big") == port and
                packet[offset-2:offset] == b"\0\0", kind + " BTP header")
        raw = packet[offset:]
        encoded = codec.encode(kind, expected, check_constraints=True)
        require(raw == encoded, kind + " independent encoding differs")
        require(codec.decode(kind, raw, check_constraints=True) == expected, kind + " decode differs")
        changed = copy.deepcopy(expected)
        changed["header"]["stationId"] += 1
        require(codec.encode(kind, changed, check_constraints=True) != raw, kind + " station control")
        if kind == "CAM":
            changed = copy.deepcopy(expected)
            changed["cam"]["generationDeltaTime"] += 1
        else:
            changed = copy.deepcopy(expected)
            changed["denm"]["location"]["detectionZonesToEventPosition"][0][0]["pathPosition"]["deltaLongitude"] += 1
        require(codec.encode(kind, changed, check_constraints=True) != raw, kind + " field control")
        print(kind, len(raw), hashlib.sha256(raw).hexdigest(), "two controls rejected")

    files = [args.standards / "ETSI-ITS-CDD-v2.1.1.asn", *sorted(args.standards.glob("CPM-*-v2.1.1.asn"))]
    require(len(files) == 6, "six CPM modules required")
    compile_text([clean(path.read_text(encoding="latin-1")) for path in files])
    with tempfile.TemporaryDirectory(prefix="rodas-cpm-oracle-") as tmp:
        PycrateGenerator(str(Path(tmp) / "cpm.py"))
        sys.path.insert(0, tmp)
        from cpm import CPM_PDU_Descriptions
        oracle = CPM_PDU_Descriptions.CollectivePerceptionMessage
        expected = dict(header=dict(protocolVersion=2, messageId=14, stationId=101), payload=dict(
            managementContainer=dict(referenceTime=710000001337, referencePosition=dict(latitude=9044,
                longitude=5246, positionConfidenceEllipse=dict(semiMajorConfidence=4095,
                semiMinorConfidence=4095, semiMajorOrientation=3601),
                altitude=dict(altitudeValue=0, altitudeConfidence="unavailable"))),
            cpmContainers=[dict(containerId=1, containerData=("OriginatingVehicleContainer",
                dict(orientationAngle=dict(value=1800, confidence=127)))),
                dict(containerId=3, containerData=("SensorInformationContainer", [dict(sensorId=1,
                    sensorType=2, perceptionRegionShape=("circular", dict(radius=700)), shadowingApplies=False)])),
                dict(containerId=5, containerData=("PerceivedObjectContainer", dict(numberOfPerceivedObjects=1,
                    perceivedObjects=[dict(objectId=1, measurementDeltaTime=-3,
                        position=dict(xCoordinate=dict(value=-840, confidence=4096),
                                      yCoordinate=dict(value=-4480, confidence=4096)),
                        velocity=("polarVelocity", dict(velocityMagnitude=dict(speedValue=0, speedConfidence=127),
                                                        velocityDirection=dict(value=0, confidence=127))),
                        objectPerceptionQuality=10, classification=[dict(objectClass=("vruSubClass",
                            ("pedestrian", "ordinary-pedestrian")), confidence=100)])])))]))
        text = args.cpm_log.read_text()
        require("Simulation time limit reached -- at t=12s" in text, "incomplete CPM run")
        match = re.search(r"^0\.103\|PedestrianCrossing\.observer\.perception\|Pedestrian CPM payload=([0-9a-f]+)$", text, re.M)
        require(match is not None, "first vehicle CPM missing")
        raw = bytes.fromhex(match.group(1))
        oracle.set_val(expected)
        require(oracle.to_uper() == raw, "CPM independent encoding differs")
        oracle.from_uper(raw)
        require(oracle.get_val() == expected and oracle.to_uper() == raw, "CPM decode differs")
        for field in ("measurementDeltaTime", "xCoordinate"):
            changed = copy.deepcopy(expected)
            obj = changed["payload"]["cpmContainers"][2]["containerData"][1]["perceivedObjects"][0]
            if field == "xCoordinate":
                obj["position"][field]["value"] += 1
            else:
                obj[field] += 1
            oracle.set_val(changed)
            require(oracle.to_uper() != raw, "CPM " + field + " control")
        print("CPM", len(raw), hashlib.sha256(raw).hexdigest(), "two controls rejected")


if __name__ == "__main__":
    main()
