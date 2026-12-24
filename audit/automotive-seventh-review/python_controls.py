# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the seventh review's Python controls with the RODAS environment loaded.

Each test uses synthetic observations in memory or a temporary directory.
Run the full scenarios separately to establish that these observations occur.
"""
from contextlib import redirect_stdout
from decimal import Decimal
from io import StringIO
import importlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from rodas.automotive import ldf, test_runtime


ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples/automotive"


def load(directory, name="check"):
    # Several example directories provide different modules named check.
    with patch.object(sys, "path", [str(directory), *sys.path]), patch.dict(sys.modules):
        sys.modules.pop("check", None)
        return importlib.import_module(name)


class PythonControls(unittest.TestCase):
    def setUp(self):
        # Do not present example status lines from synthetic inputs as simulation results.
        capture = redirect_stdout(StringIO())
        capture.__enter__()
        self.addCleanup(capture.__exit__, None, None, None)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_optimization(self):
        for number, script in [(15, "connected/check.py"), (25, "connected/check_multi.py"),
                               (32, "ecu/check.py"), (37, "gateway/check_results.py"),
                               (43, "gateway/check_routing.py"), (65, "platform/check.py"),
                               (78, "platform/check_sink.py")]:
            with self.subTest(finding=f"python-{number:03d}"):
                result = subprocess.run([sys.executable, "-O", EXAMPLES / script, "--help"],
                                        text=True, capture_output=True, cwd=self.folder)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("without Python optimization", result.stderr)

    def test_006_distinct_warning_locations(self):
        awareness = load(EXAMPLES / "awareness")
        arrivals = {103: [1, 4, 5], 104: [1.5, 4.5]}
        warnings = [(0, 710000005734, 419991017, -79993352), (1, 710000006234, 419991017, -79994560)]
        awareness.check_warnings("Queue", arrivals, [4.5, 5], warnings)
        warnings[1] = (*warnings[1][:3], warnings[0][3])
        with self.assertRaisesRegex(AssertionError, "locations"):
            awareness.check_warnings("Queue", arrivals, [4.5, 5], warnings)

    def test_013_017_radio_and_cruise(self):
        connected = load(EXAMPLES / "connected")
        data = {}
        for case in connected.CASES:
            speeds = [15] * 20
            if case not in ("Control", "Outage"):
                speeds[9:11] = [14, 10 if case in ("Overlap", "Cancel") else 10.5]
            data[case, "rear.response", "vehicleSpeed"] = ([i / 10 for i in range(1, 21)], speeds)
            data[case, "onboard.source.app[0]", "brakeCommand"] = ([0.811], [1])
            data[case, "onboard.peer[1].host", "brakeApplied"] = ([0.814], [] if case == "Outage" else [1])
        data["Detailed", "onboard.gateway.host", "gatewayIngressDelay"] = ([0.812], [0.001])
        data["Detailed", "rear.denm", "denmReceived"] = ([0.811], [54])
        data["Direct", "rear.response", "hazardResponseDelay"] = ([1], [0.19])
        data["Behind", "middle.denm", "denmReceived"] = 1
        data["Behind", "middle.response", "activeHazards"] = ([], [])
        for case, times in (("Overlap", [0.81, 1.21, 1.81, 2.21]), ("Cancel", [0.81, 1.21, 1.311, 2.21]),
                            ("Timed", [0.81, 1.21, 1.41, 1.81])):
            data[case, "rear.response", "activeHazards"] = (times, [1, 2, 1, 0])
        data["Arbitration", "rear.response", "activeHazards"] = ([0.811, 1.81], [1, 0])
        data["Stale", "rear.cruise", "cruiseTarget"] = ([1, 1.08], [15, -1])
        data["Platoon", "rear.cruise", "cruiseTarget"] = ([1], [15])
        data["Arbitration", "rear.cruise", "cruiseTarget"] = ([1], [15])
        connected.check(data)
        with self.assertRaises(AssertionError):
            connected.check({**data, ("Detailed", "rear.denm", "denmReceived"): ([0.8105], [54])})
        with self.assertRaises(AssertionError):
            connected.check({**data, ("Arbitration", "rear.cruise", "cruiseTarget"): ([1.9], [15])})

    def test_019_026_gateway_identity(self):
        multi = load(EXAMPLES / "connected", "check_multi")
        (self.folder / "MultiOverwrite-#0.vec").write_text("run MultiOverwrite-0-new\n")
        path = self.folder / "MultiOverwrite.log"
        log = "Assigned runID=MultiOverwrite-0-new\n" + "".join(
            f"{t}|ConnectedVehicle.onboard.gateway.host|Gateway event=forward time={t} canId=256 serial={i} payload=0{i}00\n"
            for t, i in [(0.811, 1), (0.812, 2)]) + "Simulation time limit reached\n"
        args = (self.folder, "MultiOverwrite", [0.811, 0.812], [1, 2])
        path.write_text(log)
        multi.check_forwards(*args)
        for bad in [log.replace("new", "old"), log.replace("Simulation time limit reached", ""),
                    log.replace("serial=1 payload=01", "serial=2 payload=02")]:
            path.write_text(bad)
            with self.assertRaises(AssertionError):
                multi.check_forwards(*args)

    def test_046_absent_sleep_vector(self):
        lin = load(EXAMPLES / "lin")
        counts = (5, 4, 0, 0, 0)
        names = ("linHeader", "linFrame", "linMissingResponse", "linInvalidResponse", "linCollision")
        (self.folder / "Nominal-#0.sca").write_text("scalar n.monitor linFrameReceived:count 4\n" + "".join(
            f"scalar n.master {k}:count {v}\n" for k, v in zip(names, counts)))
        path = self.folder / "Nominal-#0.vec"
        header = "vector 1 n.master linHeader:vector ETV\n" + "".join(
            f"1 {i} {i/100} {value}\n" for i, value in enumerate([146, 163, 146, 163, 146]))
        path.write_text(header + "vector 2 n.master linSleeping:vector ETV\n")
        lin.check(self.folder, "Nominal", counts)
        path.write_text(header)
        with self.assertRaisesRegex(AssertionError, "linSleeping"):
            lin.check(self.folder, "Nominal", counts)

    def test_058_wrong_gateway(self):
        platform = load(EXAMPLES / "platform")
        path = self.folder / "Domain.log"
        log = """Assigned runID=Domain-0
0.811|VehiclePlatform.onboard.source.app[0]|BrakeCommand time=0.811 serial=1 generationMs=810 expiresMs=1810
0.812|VehiclePlatform.onboard.gateway.ecu|ECU event=release kind=foreground data=010000032a03e82d t=0.812
0.813|VehiclePlatform.onboard.gateway.ecu|ECU event=send kind=foreground data=010000032a03e82d t=0.813
0.814|VehiclePlatform.onboard.gateway.host|Gateway event=forward time=0.814 canId=256 serial=1 payload=010000032a03e82d slot=3
0.815|VehiclePlatform.onboard.peer[1].host|BrakeActuation time=0.815 serial=1 generationMs=810 disposition=apply path=FlexRay
0.9|VehiclePlatform.sumoManager|SUMO set speed rear 14
Simulation time limit reached
"""
        speeds = [(i / 10, 15 if i < 10 else 14) for i in range(1, 21)]
        data = {("front.brake", "brakeEngaged:vector"): [(0.81, 1), (1.81, 0)],
                ("onboard.source.app[0]", "brakeCommand:vector"): [(0.811, 1)],
                ("onboard.peer[1].host", "brakeApplied:vector"): [(0.815, 1)],
                ("onboard.peer[1].host", "brakeReleased:vector"): [(1.81, 1)],
                ("onboard.gateway.ecu", "ecuLatency:vector"): [(0.813, 0.001)],
                ("rear.response", "vehicleSpeed:vector"): speeds}
        for name in ("ecuBusy:timeavg", "ecuDeadlineMissed:count", "ecuDropped:count", "ecuPreempted:count"):
            data["onboard.gateway.ecu", name] = 0
        for name in ("canBusNominalTime:sum", "canBusDataRateTime:sum"):
            data["onboard.bus", name] = 0
        x = 0
        for t, speed in speeds:
            x += speed / 10
            for car in ("front", "middle", "rear"):
                log += f"{t}|VehiclePlatform.sumoManager|SUMO sample {car} {x} 0 0 {speed} 0\n"
        path.write_text(log)
        args = self.folder, "Domain", "Domain-0", data
        self.assertEqual(platform.measure(*args)["gateway_ms"], 1)
        for bad in [log.replace("gateway.host", "wrong.host"), log.replace("256 serial=1", "256 serial=2")]:
            path.write_text(bad)
            with self.assertRaisesRegex(AssertionError, "Gateway event=forward"):
                platform.measure(*args)

    def test_067_submillisecond_drift(self):
        repetition = load(EXAMPLES / "platform", "check_repetition").EmergencyRepetition()
        log = "0.840|Submitted DENM action=10/0 ok\ndisposition=apply\n"
        with patch.object(repetition, "simulate", return_value=log):
            repetition.check_submissions([840])
        with patch.object(repetition, "simulate", return_value=log.replace("0.840", "0.8404")), self.assertRaises(AssertionError):
            repetition.check_submissions([840])

    def test_088_sender_only(self):
        signals = load(EXAMPLES / "signals", "check_dynamic")
        drive = signals.dbc.parse((signals.HERE / "gateway.dbc").read_text())[256]
        frames = [(256, bytes.fromhex(b)) for b in signals.CAN_BYTES for _ in range(2)]
        log = "".join(f"0.1|CanBusExample.bodyEcu.app[0]|CAN signal {k}={v}\n"
                      for sample in signals.SAMPLES for _ in range(2) for k, v in sample.items())
        for emitter in ("bodyEcu", "powertrainEcu"):
            with patch.object(signals, "simulate", return_value=log.replace("bodyEcu", emitter)), \
                    patch.object(signals, "received_frames", side_effect=[frames, [(256, b"\x01")]]):
                if emitter == "bodyEcu":
                    signals.check_can(drive, self.folder, False)
                else:
                    with self.assertRaisesRegex(AssertionError, "CAN runtime fields"):
                        signals.check_can(drive, self.folder, False)

    def test_115_lin_fields(self):
        check = test_runtime.RuntimeSignalTest().test_ldf_schedule_and_initial_values
        check()
        xml = ldf.parse(test_runtime.BODY).schedule_xml()
        with patch.object(ldf.Cluster, "schedule_xml", return_value=xml.replace('slot id="18"', 'slot id="35"')):
            with self.assertRaises(AssertionError):
                check()
        original = ldf.Cluster.publisher_parameters

        def late(*args):
            params = original(*args)
            if "dataUpdates" in params:
                params["dataUpdates"] = params["dataUpdates"].replace("7ms", "8ms")
            return params

        with patch.object(ldf.Cluster, "publisher_parameters", late), self.assertRaises(AssertionError):
            check()

    def test_151_160_167_radio_traces(self):
        follow = load(ROOT / "tests/misc/sumo", "check-followup-showcases")
        packets = [(Decimal("0.15"), "Transmission started", "sumo-broadcast-0"),
                   (Decimal("0.16"), "Received packet", "sumo-broadcast-0"),
                   (Decimal("20.05"), "Transmission started", "sumo-broadcast-1")]
        follow.check_marker_packets(packets)
        for incomplete in [[], packets[::2]]:
            with self.assertRaises(ValueError):
                follow.check_marker_packets(incomplete)
        trace = [(1, "advisory packet tree", "Transmission started", "10")]
        follow.check_blocked_advisory(trace, 1)
        with self.assertRaises(ValueError):
            follow.check_blocked_advisory(trace + [(2, "advisory packet tree", "Received packet", "10")], 1)
        path = self.folder / "General-#0.sca"
        path.write_text(r'par SumoTrafficLights.sumoManager backend "\"embedded\""')
        follow.check_backend(path, "embedded")
        with self.assertRaises(ValueError):
            follow.check_backend(path, "traci")

    def test_173_175_178_intersection(self):
        intersection = load(ROOT / "tests/misc/sumo", "check-intersections")
        path = self.folder / "sender.sca"
        for corridor, text in [(False, "scalar ItsG5Intersection.roadside.mapem mapemSubmitted:count 60\n"
                                "scalar ItsG5Intersection.roadside.spatem spatemSubmitted:count 600"),
                               (True, "par ItsG5Priority.vehicle[0].cam stationId 501\n"
                                "scalar ItsG5Priority.vehicle[0].cam camGenerated:count 87")]:
            path.write_text(text)
            intersection.check_sender(path, corridor)
            path.write_text(text.rsplit(" ", 1)[0] + " 0")
            with self.assertRaises(ValueError):
                intersection.check_sender(path, corridor)
        records = [line.split() for line in ["created host west", "created host south", "step 0.2",
                                            "signal crossing Gr", "sample west 110 100 90 4.26",
                                            "step 0.3", "signal crossing Gr", "sample west 110.4 100 90 3.8"]]
        declarations = [f"vector {i} ItsG5Intersection.vehicle[0].{module} {signal}:vector ETV\n"
                        for i, (module, signal) in enumerate([("mapem", "mapemReceived"), ("spatem", "spatemReceived"),
                                                             ("observer", "speedAdvice")])]
        path.write_text("".join(declarations))
        params = "IntersectionSpeedAdviceNoDelivery", records
        intersection.check_advice(*params, intersection.read_vectors(path))
        path.write_text("".join(declarations[1:]))
        with self.assertRaises(KeyError):
            intersection.check_advice(*params, intersection.read_vectors(path))
        commands = {"0.2": ["set", "speed", "west", "3.8"]}
        intersection.check_slowdown(records, commands)
        for index, field, value in [(6, 2, "rG"), (7, 2, "145"), (7, 5, "4.26")]:
            changed = [record.copy() for record in records]
            changed[index][field] = value
            with self.assertRaises(ValueError):
                intersection.check_slowdown(changed, commands)


if __name__ == "__main__":
    unittest.main(verbosity=2)
