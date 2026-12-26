#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise the ITS-G5 traffic awareness example with a freshly built RODAS library."""

import argparse
from collections import defaultdict
import math
import re
import struct
from pathlib import Path
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent


def warning_positions(capture):
    """Read the event positions sent on air for this example's unsigned profile 1 DENMs."""
    warnings = []
    with capture.open("rb") as stream:
        magic, _, _, _, _, _, network = struct.unpack("<IHHIIII", stream.read(24))
        if magic != 0xa1b2c3d4 or network != 105:
            raise ValueError("Expected little-endian IEEE 802.11 pcap")
        while record := stream.read(16):
            _, _, length, original = struct.unpack("<IIII", record)
            frame = stream.read(length)
            if len(frame) != length or length != original:
                raise ValueError("Truncated capture")
            # QoS header (26), LLC/SNAP (8), GeoBroadcast (56) and BTP-B (4).
            if frame[39:40] != b"\x40" or frame[90:92] != (2002).to_bytes(2, "big"):
                continue
            if frame[94:100] != bytes([2, 1, 0, 0, 0, 102]):
                raise ValueError("Unexpected DENM version, message ID or roadside station")
            # Active DENM UPER layout: 48 header bits, 9 option bits, 48 ActionId bits
            # and two 42-bit timestamps precede the constrained 31/32-bit coordinates.
            bits = "".join(f"{byte:08b}" for byte in frame[94:])
            if int(bits[57:89], 2) != 102:
                raise ValueError("Unexpected originating station in DENM ActionID")
            sequence = int(bits[89:105], 2)
            detection = int(bits[105:147], 2)
            latitude = int(bits[189:220], 2) - 900000000
            longitude = int(bits[220:252], 2) - 1800000000
            if (latitude, longitude) != struct.unpack("!ii", frame[74:82]):
                raise ValueError("GeoBroadcast centre differs from DENM event position")
            warnings.append((sequence, detection, latitude, longitude))
    return warnings


def run(config, result_dir, debug):
    output = Path(result_dir) / f"{config}.sca"
    capture = output.with_suffix(".pcap")
    command = ["rodas"] + (["--debug"] if debug else [])
    command.extend(["-u", "Cmdenv", "-f", "omnetpp.ini", "-c", config, "-r", "0",
                    f"--result-dir={result_dir}", f"--output-scalar-file={output}",
                    f"--output-vector-file={result_dir}/{config}.vec", "--cmdenv-express-mode=false",
                    "--cmdenv-event-banners=false", "--cmdenv-log-prefix=%t|%M|",
                    '--**.mac.fcsMode="computed"', "--*.roadside.captureEnabled=true",
                    '--*.roadside.pcapRecorder.fileFormat="pcap"', f'--*.roadside.pcapRecorder.pcapFile="{capture}"',
                    "--*.roadside.cam.cmdenv-log-level=info",
                    "--*.roadside.denm.cmdenv-log-level=info",
                    "--**.reportAge.result-recording-modes=vector,min,max"])
    run = subprocess.run(command, cwd=HERE, check=True, text=True, stdout=subprocess.PIPE)
    values = {}
    for line in output.read_text().splitlines():
        if line.startswith("scalar TrafficAwareness."):
            fields = line.split()
            if len(fields) == 4:
                values[fields[1].removeprefix("TrafficAwareness."), fields[2]] = float(fields[3])
    arrivals = defaultdict(list)
    for time, station in re.findall(
            r"(?m)^([0-9.]+)\|TrafficAwareness\.roadside\.cam\|Received CAM .*?stationId=(\d+)", run.stdout):
        arrivals[int(station)].append(float(time))
    values["roadside.cam", "arrivals"] = dict(arrivals)
    values["roadside.denm", "submissions"] = [float(time) for time in re.findall(
        r"(?m)^([0-9.]+)\|TrafficAwareness\.roadside\.denm\|Submitted DENM ", run.stdout)]
    values["roadside.denm", "positions"] = warning_positions(capture)
    vectors = {}
    for line in output.with_suffix(".vec").read_text().splitlines():
        fields = line.split()
        if fields[:1] == ["vector"] and fields[2] == "TrafficAwareness.receiver.cpm":
            key = ("receiver.cpm", fields[3])
            vectors[fields[1]] = key
            values[key] = []
        elif fields and fields[0] in vectors:
            values[vectors[fields[0]]].append((float(fields[2]), float(fields[3])))
    return values


def check_reports(config, values):
    reports = values["receiver.cpm", "reportAge:vector"]
    if len(reports) != 12:
        raise AssertionError(f"{config} missing CPM samples")
    expected = defaultdict(list)
    for index, (received, age) in enumerate(reports):
        sample = 0.3 + 0.5 * index
        if abs(received - age - sample) > 1e-9:
            raise AssertionError(f"{config} expected CPM sample at {sample} s")
        # Object IDs follow observedMobilityModules. Both targets travel along y=100 m.
        car_speed = 5 if config == "Moving" else 0
        radius = 1 if config == "NoContinuity" else 10
        objects = [(1, 25 + sample * 1.5), (2, 45 + sample * car_speed)]
        visible = [(ident, round(x, 2)) for ident, x in objects if abs(x - 40) <= radius]
        expected["reportedObjects"].append((received, len(visible)))
        for ident, x in visible:
            expected["objectId"].append((received, ident))
            expected["objectX"].append((received, x))
            expected["objectY"].append((received, 100))
    for name in ("reportedObjects", "objectId", "objectX", "objectY"):
        if values["receiver.cpm", name + ":vector"] != expected[name]:
            raise AssertionError(f"{config} unexpected {name} in received CPM samples")


def check_warnings(config, arrivals, submissions, positions):
    expected = []
    warnings = []
    if config in ("Stopped", "Queue"):
        # A stop needs two observations at least 3 s apart. In Queue both stations
        # must have qualified before the current CAM sender can trigger a warning.
        qualified = set()
        warned = set()
        events = sorted((t, station) for station, times in arrivals.items() for t in times)
        if len(set(t for t, _ in events)) != len(events):
            raise AssertionError(f"{config} simultaneous CAMs make the triggering station ambiguous")
        for t, station in events:
            if t - arrivals[station][0] >= 3:
                qualified.add(station)
            if len(qualified) == len(arrivals) and station not in warned:
                # Station 103 is at x=45 m and 104 at x=55 m. The simple geographic
                # projection uses a 6378137 m radius and a scene origin of 42 N, 8 W.
                x = {103: 45, 104: 55}[station]
                latitude = round(1e7 * (42 - math.degrees(100 / 6378137)))
                longitude = round(1e7 * (-8 + math.degrees(x / (6378137 * math.cos(math.radians(42))))))
                warnings.append((len(expected), 710000001234 + int(t * 1000), latitude, longitude))
                expected.append(t)
                warned.add(station)
    if warnings != positions:
        raise AssertionError(f"{config} expected warning identities and locations {warnings}, got {positions}")
    if submissions != expected:
        raise AssertionError(f"{config} expected warnings at {expected}, got {submissions}")


def check(config, values, objects, peak, alerts):
    expected = {
        ("pedestrian.vam", "reportSubmitted:count"): 12,
        ("receiver.vam", "reportReceived:count"): 12,
        ("receiver.vam", "reportedObjects:sum"): 12,
        ("receiver.vam", "objectSpeed:min"): 1.5,
        ("receiver.vam", "objectSpeed:max"): 1.5,
        ("receiver.vam", "objectX:min"): 25.15,
        ("receiver.vam", "objectX:max"): 33.4,
        ("roadside.cpm", "reportSubmitted:count"): 12,
        ("receiver.cpm", "reportReceived:count"): 12,
        ("receiver.cpm", "reportedObjects:sum"): objects,
        ("receiver.cpm", "reportedObjects:max"): peak,
        ("roadside.denm", "denmSubmitted:count"): alerts,
        ("receiver.denm", "denmReceived:count"): alerts,
    }
    if config in ("Queue", "Separate"):
        expected["roadside.detector", "nearbyStoppedVehicles:max"] = 2 if config == "Queue" else 1
    for key, target in expected.items():
        if values.get(key) != target:
            raise AssertionError(f"{config} {key} expected {target}, got {values.get(key)}")
    arrivals = values["roadside.cam", "arrivals"]
    expected_senders = {103, 104} if config in ("Queue", "Separate") else {103}
    if set(arrivals) != expected_senders:
        raise AssertionError(f"{config} unexpected CAM senders: {set(arrivals)}")
    if sum(map(len, arrivals.values())) != values["roadside.cam", "camReceived:count"]:
        raise AssertionError(f"{config} CAM log does not account for every reception")
    for station, times in arrivals.items():
        if len(times) < 4 or times[-1] - times[0] < 3:
            raise AssertionError(f"{config} station {station} lacks sustained observations")
        gaps = [b - a for a, b in zip(times, times[1:])]
        if any(gap <= 0 for gap in gaps):
            raise AssertionError(f"{config} station {station} has unordered CAMs")
        if config == "NoContinuity":
            if any(gap <= 0.4 for gap in gaps):
                raise AssertionError("NoContinuity does not cross the 400 ms observation timeout")
        elif any(gap > 2 for gap in gaps):
            raise AssertionError(f"{config} station {station} has a gap over the 2 s observation timeout")
    check_reports(config, values)
    check_warnings(config, arrivals, values["roadside.denm", "submissions"], values["roadside.denm", "positions"])
    for service in ("receiver.vam", "receiver.cpm"):
        if not 0 < values[service, "reportAge:min"] <= values[service, "reportAge:max"] < 1:
            raise AssertionError(f"{config} {service} report age outside packet lifetime")
    print(f"{config} passed with {objects} CPM observations and {alerts} warnings", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--debug", action="store_true", help="use the debug runner and library")
    args = parser.parse_args()
    # 12 CPM samples at 0.3, 0.8, ..., 5.8 s. The pedestrian enters at
    # 3.333... s, contributing five observations. A moving car leaves at 1 s.
    cases = {"Stopped": (17, 2, 1), "Moving": (7, 1, 0), "NoContinuity": (0, 0, 0),
             "Queue": (17, 2, 2), "Separate": (17, 2, 0)}
    with tempfile.TemporaryDirectory() as work:
        for config, expected in cases.items():
            check(config, run(config, work, args.debug), *expected)


if __name__ == "__main__":
    main()
