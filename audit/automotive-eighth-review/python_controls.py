# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the eighth review's Python mutation controls with the RODAS environment loaded."""
from decimal import Decimal
import importlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples/automotive"


def load(directory, name="check"):
    with patch.object(sys, "path", [str(directory), *sys.path]), patch.dict(sys.modules):
        sys.modules.pop("check", None)
        return importlib.import_module(name)


class PythonControls(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_python_024(self):
        check = load(EXAMPLES / "connected", "check_multi").check_braking
        speeds = {(start + i) / 10: speed for start in (5, 13)
                  for i, speed in enumerate((15, 14.82, 14.62, 14.88, 15))}
        check("MultiSequential", speeds)
        for changes in ({1.4: 15, 1.5: 15, 1.6: 15}, {1.6: 14.61}):
            with self.assertRaises(AssertionError):
                check("MultiSequential", speeds | changes)
        speeds = {i / 10: 14.595 - (i - 10) * .45 for i in range(10, 24)}
        speeds.update({.9: 15, 2.4: 9.005})
        check("MultiEvent", speeds)
        with self.assertRaises(AssertionError):
            check("MultiEvent", speeds | {1.4: speeds[1.3]})

    def test_python_053(self):
        merge = load(EXAMPLES / "merge")
        vectors = """vector 1 CooperativeMerge.main.advice mergeTarget:vector ETV
vector 2 CooperativeMerge.main.advice mergeCamAge:vector ETV
vector 3 CooperativeMerge.main.advice mergeApproachSpeed:vector ETV
vector 4 CooperativeMerge.ramp.advice mergeApproachSpeed:vector ETV
vector 5 CooperativeMerge.ramp.cam camGenerated:vector(packetBytes) ETV
3 1 1 15
4 1 1 15
5 2 1 50
"""
        log = ("1|CooperativeMerge.ramp.cam|Generated CAM treeId=43 stationId=11 generationDeltaTime=65000 ms\n"
               "1.001|CooperativeMerge.main.cam|Received CAM treeId=43 stationId=11 generationDeltaTime=65000 ms\n")
        for config, peer, age in (("Stale", 11, "1e-06s"), ("WrongPeer", 12, "0.5s")):
            (self.folder / f"{config}.sca").write_text(f"""par CooperativeMerge.main.advice peerStationId {peer}
par CooperativeMerge.main.advice maxCamAge {age}
par CooperativeMerge.main.advice cooperate true
scalar CooperativeMerge.main.advice mergeCrossing:last 9.6
scalar CooperativeMerge.ramp.advice mergeCrossing:last 11.3
scalar CooperativeMerge.main.cam camReceived:count 1
""")

            def replay(data=vectors, trace=log):
                (self.folder / f"{config}.vec").write_text(data)

                def simulate(*args, stdout, **kwargs):
                    stdout.write(trace)
                    return merge.subprocess.CompletedProcess(args, 0)
                with patch.object(merge.subprocess, "run", side_effect=simulate):
                    merge.measure(config, self.folder, "embedded")

            replay()
            for signal in ("mergeTarget", "mergeCamAge"):
                with self.assertRaisesRegex(ValueError, signal):
                    replay(vectors.replace(signal, "other"))
            wrong_time = "1.0000005" if config == "Stale" else "1.6"
            with self.assertRaisesRegex(ValueError, "rejection condition"):
                replay(trace=log.replace("1.001", wrong_time))
            with self.assertRaisesRegex(ValueError, "Unknown CAM"):
                replay(trace=log.replace("Received CAM treeId=43", "Received CAM treeId=44"))

    def test_python_062(self):
        platform = load(EXAMPLES / "platform")
        for case in ("DomainCut", "ZonalSurvivor"):
            domain = case == "DomainCut"
            prefix = "onboard." if domain else ""
            sink = "onboard.peer[1].host" if domain else "sink"
            ecu = "onboard.gateway.ecu" if domain else "ecu"
            data = {
                ("front.brake", "brakeEngaged:vector"): [(.81, 1), (1.81, 0)],
                (prefix + "source.app[0]", "brakeCommand:vector"): [(.811, 1)],
                (sink, "brakeApplied:vector"): [(.815, 1)],
                (sink, "brakeReleased:vector"): [(1.81, 1)],
                (ecu, "ecuLatency:vector"): [(.813, .001)],
                (ecu, "ecuBusy:timeavg"): .1,
                (ecu, "ecuDeadlineMissed:count"): 0,
                (ecu, "ecuDropped:count"): 0,
                (ecu, "ecuPreempted:count"): 0,
                (prefix + "bus", "canBusNominalTime:sum"): .1,
                (prefix + "bus", "canBusDataRateTime:sum"): 0,
                ("onboard.starA", "branchStateChanged:vector"): [(.805, 4)],
                ("onboard.starB", "branchStateChanged:vector"): [],
            }
            if not domain:
                data["uplink.rx.socket", "packetReceived:count"] = 1
                for port in (0, 1):
                    socket = f"downlink[{port}].rx.socket"
                    data[socket, "packetReceived:count"] = port
                    data[socket, "packetReceived:vector(packetBytes)"] = [(.815, 46)] if port else []
            path = "FlexRay channel=B slot=3" if domain else "Ethernet"
            log = f"""Assigned runID=trial
0.811|VehiclePlatform.{prefix}source.app[0]|BrakeCommand time=0.811 serial=1 generationMs=810 cancel=0
0.8115|VehiclePlatform.inputStage|Platform CAN serial=1 payload=010000032a03e82d port=0
0.812|VehiclePlatform.{ecu}|ECU event=release job=1 kind=foreground data=010000032a03e82d remaining=0
0.813|VehiclePlatform.{ecu}|ECU event=send job=1 kind=foreground data=010000032a03e82d remaining=0
0.813|VehiclePlatform.outputStage|Platform Ethernet serial=1 payload=010000032a03e82d port=0
0.813|VehiclePlatform.outputStage|Platform Ethernet serial=1 payload=010000032a03e82d port=1
0.814|VehiclePlatform.onboard.gateway.host|Gateway event=forward time=0.814 canId=256 serial=1 payload=010000032a03e82d slot=3
0.815|VehiclePlatform.{sink}|BrakeActuation time=0.815 serial=1 generationMs=810 expiresMs=1810 disposition=apply path={path}
0.9|VehiclePlatform.sumoManager|SUMO set speed rear 14
"""
            speeds = data["rear.response", "vehicleSpeed:vector"] = []
            x = 0
            for i in range(1, 21):
                speed = 15 if i < 10 else 14
                speeds.append((i / 10, speed))
                x += speed / 10
                for offset, car in enumerate(("rear", "middle", "front")):
                    log += f"{i / 10}|VehiclePlatform.sumoManager|SUMO sample {car} {x + offset * 10} 0 0 {speed} m/s\n"
            log += "Simulation time limit reached\n"

            def replay(text, observations=data):
                (self.folder / f"{case}.log").write_text(text)
                platform.measure(self.folder, case, "trial", observations)

            replay(log)
            if domain:
                with self.assertRaises(AssertionError):
                    replay(log.replace("channel=B", "channel=A") + "other channel=B slot=3\n")
            else:
                with self.assertRaises(AssertionError):
                    replay(log.replace("2d port=1", "ff port=1"))
                with self.assertRaises(AssertionError):
                    replay(log, data | {(socket, "packetReceived:vector(packetBytes)"): [(.816, 46)]})

    def test_python_069(self):
        trial = load(EXAMPLES / "platform", "check_repetition").EmergencyRepetition()
        for states in (("active", "active", "cancellation"), ("active", "cancellation", "active")):
            log = "".join(f"0.{t}|VehiclePlatform.front.denm|Submitted DENM treeId={t} action=10/0 "
                          f"referenceTime=1 ms detectionTime=1 ms, {state}, expires at 1.81 s\n"
                          for t, state in zip((810, 840, 855), states))
            with patch.object(trial, "simulate", return_value=log + "disposition=apply\nreason=cancel\n"):
                if states[-1] == "cancellation":
                    trial.test_cancellation_stops_repetitions()
                else:
                    with self.assertRaises(AssertionError):
                        trial.test_cancellation_stops_repetitions()

    def test_python_172(self):
        check = load(ROOT / "tests/misc/sumo", "check-intersections").check_advice
        records = [line.split() for line in """created host west
created host south
step 0.2
signal crossing Gr
sample west 10 0 0 15
set speed west 5
step 0.3
signal crossing Gr
sample west 10.5 0 0 5
released speed west""".splitlines()]
        west = "ItsG5Intersection.vehicle[0]"

        def replay(time, value):
            event = (10, Decimal(time))
            vectors = {(west + ".mapem", "mapemReceived"): [(*event, 50)],
                       (west + ".spatem", "spatemReceived"): [(*event, 50)],
                       (west + ".observer", "movementPhase"): [(*event, 3)],
                       (west + ".observer", "speedAdvice"): [(*event, Decimal(value)), (20, Decimal(".2"), 2)]}
            check("IntersectionSpeedAdvice", records, vectors)

        replay(".15", "5.000001")
        with self.assertRaisesRegex(ValueError, "differs"):
            replay(".15", "2")
        with self.assertRaisesRegex(ValueError, "missed"):
            replay(".099", "5")


if __name__ == "__main__":
    unittest.main()
