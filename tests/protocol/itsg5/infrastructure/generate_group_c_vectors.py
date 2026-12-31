#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Generate and round-trip selected ETSI TS 103 301 V2.3.1 Group C UPER vectors."""

import argparse
from copy import deepcopy
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
import re
import runpy
from tempfile import TemporaryDirectory

from pycrate_asn1c.asnproc import compile_text
from pycrate_asn1c.generator import PycrateGenerator


SCHEMAS = {
    "ETSI-ITS-CDD-v2.4.1.asn": "4759290c600cd2cf273849654eb49bf278564db307e480455dc8b485d5a6803b",
    "DSRC.asn": "c6c1de963ec43302da11aa491d8936d924e70a11f0d4732e23bcefde2e33339d",
    "DSRC-region-v2.3.1.asn": "55b2592f630a0104a2d03db7faebd387c50a4345471969585faafa621b67c55a",
    "DSRC-addgrp-C-v2.3.1.asn": "a5a97244c826797fc7dab4cf506a04fd1ec6a6369c31a9315b4d6ee5a4146da5",
    "MAPEM-PDU-Descriptions.asn": "b5c0d28ae238d905bd2d0b54b74291ea9fbf5d4093ddf27b367ac4a99fe8f040",
    "SPATEM-PDU-Descriptions.asn": "f41b051f9703e16d80fd45cec47b5359fd257a071cca4e18f2795b473ad5a144",
    "SREM-PDU-Descriptions-v2.3.1.asn": "8381a329ed5259679bacc1919b8de16976d057828217d04a10a3b6946aa59596",
    "SSEM-PDU-Descriptions-v2.3.1.asn": "9b71acfcd8d193892da1f9bc9e3e238269366d030ac11fcaf48cfd0b9b230658",
}


def header(message_id, station_id):
    return dict(protocolVersion=2, messageId=message_id, stationId=station_id)


def node(x, y):
    return ("node-XY4", dict(x=x, y=y))


def lane(lane_id, direction, nodes):
    return dict(
        laneID=lane_id,
        laneAttributes=dict(directionalUse=(direction, 2), sharedWith=(0, 10), laneType=("vehicle", (0, 8))),
        nodeList=("nodes", [dict(delta=offset) for offset in nodes]),
    )


def group_c(payload_type, **payload):
    return dict(regionId=3, regExtValue=(payload_type, payload))


def fixtures():
    intersection = dict(region=23, id=42)
    inbound = lane(1, 2, [node(-10, 30), node(250, 500)])
    inbound["connectsTo"] = [dict(connectingLane=dict(lane=2), signalGroup=1)]
    outbound = lane(2, 1, [node(50, 10), node(200, 300)])
    mapem = dict(
        header=header(5, 16523),
        map=dict(msgIssueRevision=4, intersections=[
            dict(id=intersection, revision=9, refPoint={"lat": 420000000, "long": -80000000},
                 laneSet=[inbound, outbound])
        ]),
    )
    map_data = deepcopy(mapem)
    map_data["map"]["regional"] = [
        group_c("MapData-addGrpC", signalHeadLocations=[dict(nodeXY=node(12, -15), nodeZ=300, signalGroupID=1)])
    ]
    lane_attributes = deepcopy(mapem)
    lane_attributes["map"]["intersections"][0]["laneSet"][0]["laneAttributes"]["regional"] = (
        group_c("LaneAttributes-addGrpC", maxVehicleHeight=30)
    )

    movement = dict(eventState="protected-Movement-Allowed", timing=dict(minEndTime=17))
    spatem = dict(
        header=header(4, 16523),
        spat=dict(timeStamp=1, intersections=[
            dict(id=intersection, revision=9, status=(0x0400, 16), timeStamp=1000,
                 states=[{"signalGroup": 1, "state-time-speed": [movement]}])
        ]),
    )
    intersection_state = deepcopy(spatem)
    intersection_state["spat"]["intersections"][0]["regional"] = [
        group_c("IntersectionState-addGrpC", activePrioritizations=[
            dict(stationID=101, priorState="granted", signalGroup=1)
        ])
    ]
    movement_event = deepcopy(spatem)
    movement_event["spat"]["intersections"][0]["states"][0]["state-time-speed"][0]["regional"] = [
        group_c("MovementEvent-addGrpC", stateChangeReason="publicTransportPriority")
    ]

    requester = ("stationID", 101)
    arrival = dict(minute=1, second=5000, duration=1000)
    srem = dict(
        header=header(9, 101),
        srm=dict(timeStamp=1, second=1000, sequenceNumber=3, requests=[
            dict(request=dict(id=dict(id=42), requestID=7, requestType="priorityRequest",
                              inBoundLane=("lane", 1), outBoundLane=("lane", 2)), **arrival)
        ], requestor=dict(id=requester)),
    )
    requestor_description = deepcopy(srem)
    requestor_description["srm"]["requestor"]["regional"] = [
        group_c("RequestorDescription-addGrpC", batteryStatus="low")
    ]

    status = dict(requester=dict(id=requester, request=7, sequenceNumber=3),
                  inboundOn=("lane", 1), outboundOn=("lane", 2), status="granted", **arrival)
    ssem = dict(
        header=header(10, 50),
        ssm=dict(timeStamp=1, second=1100, sequenceNumber=4,
                 status=[dict(sequenceNumber=5, id=dict(id=42), sigStatus=[status])]),
    )
    status_package = deepcopy(ssem)
    status_package["ssm"]["status"][0]["sigStatus"][0]["regional"] = [
        group_c("SignalStatusPackage-addGrpC", synchToSchedule=10)
    ]

    return {
        "mapemControl": ("MAPEM", mapem),
        "mapemMapData": ("MAPEM", map_data),
        "mapemLaneAttributes": ("MAPEM", lane_attributes),
        "spatemControl": ("SPATEM", spatem),
        "spatemIntersectionState": ("SPATEM", intersection_state),
        "spatemMovementEvent": ("SPATEM", movement_event),
        "sremControl": ("SREM", srem),
        "sremRequestorDescription": ("SREM", requestor_description),
        "ssemControl": ("SSEM", ssem),
        "ssemSignalStatusPackage": ("SSEM", status_package),
    }


def adapt_cdd(text):
    # These CDD constraints concern types outside the selected PDUs.
    while match := re.search(r"\(\s*\(?\s*WITH COMPONENT", text):
        end = match.start() + 1
        depth = 1
        while depth:
            depth += (text[end] == "(") - (text[end] == ")")
            end += 1
        text = text[:match.start()] + text[end:]
    return text.replace(
        "SequenceOfCartesianPosition3d (SIZE(3..16,...))",
        "SEQUENCE (SIZE(3..16,...)) OF CartesianPosition3d",
    ).replace("passengerCar..tram", "5|6|7|8|9|10|11")


def generate(archive, wrappers):
    modules = []
    for name, digest in SCHEMAS.items():
        directory = wrappers if name in {"MAPEM-PDU-Descriptions.asn", "SPATEM-PDU-Descriptions.asn"} else archive
        source = (directory / name).read_bytes()
        if sha256(source).hexdigest() != digest:
            raise ValueError(f"Unexpected schema digest for {name}")
        text = re.sub(r"/\*.*?\*/", "", source.decode("latin-1"), flags=re.S)
        modules.append(adapt_cdd(text) if name == "ETSI-ITS-CDD-v2.4.1.asn" else text)
    compile_text(modules)
    with TemporaryDirectory() as directory:
        module = str(Path(directory) / "infrastructure.py")
        PycrateGenerator(module)
        schemas = runpy.run_path(module)

    lines = [
        "// SPDX-License-Identifier: LGPL-3.0-or-later",
        f"// Generated by infrastructure/generate_group_c_vectors.py with Pycrate {version('pycrate')}.",
        "#pragma once",
        "",
        "namespace inet::protocoltest::groupc {",
        "",
    ]
    for name, (pdu_type, value) in fixtures().items():
        pdu = getattr(schemas[f"{pdu_type}_PDU_Descriptions"], pdu_type)
        pdu.set_val(value)
        encoded = pdu.to_uper()
        pdu.from_uper(encoded)
        if pdu.get_val() != value:
            raise ValueError(f"UPER round trip changed {name} to {pdu.get_val()!r}")
        lines.append(f'constexpr char {name}[] = "{encoded.hex()}";')
    return "\n".join(lines + ["", "} // namespace inet::protocoltest::groupc", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="directory with the RODAS ETSI ASN.1 archive files")
    parser.add_argument("wrappers", type=Path, help="directory with the released MAPEM and SPATEM wrappers")
    parser.add_argument("output", type=Path, help="generated C++ header path")
    args = parser.parse_args()
    args.output.write_text(generate(args.archive, args.wrappers), encoding="utf-8")
