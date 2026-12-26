# SPDX-License-Identifier: LGPL-3.0-or-later
"""Print the independent ASN.1 fixtures used by VamCodec_1.test.

Pass the v2.4.1 checkout with its cdd submodule. The rich fixture stresses
the wire layout, without assuming these operations occur together in service.
"""

import re
import sys
from pathlib import Path

import asn1tools


def fixtures():
    point = dict(latitude=478096357, longitude=130640181,
                 positionConfidenceEllipse=dict(semiMajorAxisLength=4095, semiMinorAxisLength=4095,
                                                semiMajorAxisOrientation=3601),
                 altitude=dict(altitudeValue=0, altitudeConfidence="unavailable"))
    motion = dict(heading=dict(value=1125, confidence=127), speed=dict(speedValue=698, speedConfidence=127),
                  longitudinalAcceleration=dict(longitudinalAccelerationValue=161,
                                                longitudinalAccelerationConfidence=102))
    parameters = dict(basicContainer=dict(stationType=2, referencePosition=point), vruHighFrequencyContainer=motion)

    def message(containers):
        return dict(header=dict(protocolVersion=3, messageId=16, stationId=0xABCDEF01),
                    vam=dict(generationDeltaTime=65535, vamParameters=containers))

    yield "basic", message(parameters)

    # Keep the new choices independent of the rich optional fields below.
    pedestrian = dict(parameters, basicContainer=dict(stationType=1, referencePosition=point),
                      vruLowFrequencyContainer=dict(profileAndSubprofile=("pedestrian", 2)))
    yield "pedestrian", message(pedestrian)

    rectangle = dict(semiLength=73, semiBreadth=19, orientation=1275, height=28)
    group = dict(clusterId=23, clusterBoundingBoxShape=("rectangular", rectangle), clusterCardinalitySize=5)
    rectangular = dict(parameters, vruClusterInformationContainer=dict(vruClusterInformation=group))
    yield "rectangular", message(rectangular)

    motion = motion.copy()
    parameters = dict(parameters, vruHighFrequencyContainer=motion)
    motion.update(curvature=dict(curvatureValue=-3, curvatureConfidence="unavailable"),
                  curvatureCalculationMode="yawRateNotUsed",
                  yawRate=dict(yawRateValue=35, yawRateConfidence="degSec-001-00"),
                  lateralAcceleration=dict(lateralAccelerationValue=-9, lateralAccelerationConfidence=2),
                  verticalAcceleration=dict(verticalAccelerationValue=2, verticalAccelerationConfidence=4),
                  vruLanePosition=dict(lanePositionBased=("simpleLaneType", 4), mapBased=dict(laneId=9),
                                       confidence=dict(usedDetectionInformation=(b"\x80\x02", 16),
                                                       usedStoredInformation=(b"\x04", 8), confidenceValue=85)),
                  environment=1, movementControl=3, orientation=dict(value=850, confidence=4),
                  rollAngle=dict(value=23, confidence=5), deviceUsage=2)
    parameters["vruLowFrequencyContainer"] = dict(
        profileAndSubprofile=("bicyclistAndLightVruVehicle", 1), sizeClass=3,
        exteriorLights=dict(vehicular=(b"\x81", 8), vruSpecific=(b"\x42", 8)))
    cluster = dict(clusterId=17, clusterBoundingBoxShape=("circular", dict(radius=65)),
                   clusterCardinalitySize=4, clusterProfiles=(b"\xc0", 4))
    parameters["vruClusterInformationContainer"] = dict(vruClusterInformation=cluster)
    parameters["vruClusterOperationContainer"] = dict(
        clusterJoinInfo=dict(clusterId=12, joinTime=3), clusterLeaveInfo=dict(clusterId=11, clusterLeaveReason=1),
        clusterBreakupInfo=dict(clusterBreakupReason=2, breakupTime=4), clusterIdChangeTimeInfo=9)
    parameters["vruMotionPredictionContainer"] = dict(
        pathHistory=[dict(pathPosition=dict(deltaLatitude=-30, deltaLongitude=7, deltaAltitude=0),
                          pathDeltaTime=65536)],
        pathPrediction=[dict(deltaLatitude=-4, deltaLongitude=12),
                        dict(deltaLatitude=8, deltaLongitude=24, deltaAltitude=6, altitudeConfidence="alt-000-10",
                             pathDeltaTime=("deltaTimeHighPrecision", 5), symmetricAreaOffset=12, asymmetricAreaOffset=9)],
        safeDistance=[dict(subjectStation=10, safeDistanceIndicator=True, timeToCollision=12)],
        trajectoryInterceptionIndication=[dict(subjectStation=10, trajectoryInterceptionProbability=33,
                                               trajectoryInterceptionConfidence=2)],
        accelerationChangeIndication=dict(accelOrDecel="decelerate", actionDeltaTime=4),
        headingChangeIndication=dict(direction="right", actionDeltaTime=6),
        stabilityChangeIndication=dict(lossProbability=5, actionDeltaTime=12))
    yield "rich", message(parameters)


if __name__ == "__main__":
    checkout = Path(sys.argv[1])
    sources = [checkout / "cdd/ETSI-ITS-CDD.asn", checkout / "VAM-PDU-Descriptions.asn"]
    source = "\n".join(path.read_text() for path in sources)
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S).replace("WITH SUCCESSORS", "")
    codec = asn1tools.compile_string(source, codec="uper")
    for name, value in fixtures():
        print(name, codec.encode("VAM", value).hex())
