# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the connected-vehicle comparisons and check exported OMNeT++ vectors."""

import argparse
import csv
import os
import re
from pathlib import Path
import subprocess
import tempfile

from rodas.automotive.cam_trace import held_fixes

if not __debug__:
    raise SystemExit("Run this check without Python optimization (-O or -OO)")

CASES = "Control Direct Detailed Outage Overlap Timed Cancel Behind Platoon Stale HeldPosition Arbitration StopActuator CrashActuator".split()
METRICS = "vehicleSpeed activeHazards hazardReceptionDelay hazardResponseDelay brakeCommand brakeApplied gatewayIngressDelay cruiseTarget camPositionSampled".split()


def read_vectors(folder, cases=CASES, metrics=METRICS):
    query = "type =~ vector AND (" + " OR ".join(f'name =~ "{name}:vector"' for name in metrics) + ")"
    if "Detailed" in cases:
        query += ' OR name =~ "denmReceived:vector(packetBytes)"'
    files = [folder / f"{case}-#0.vec" for case in cases]
    vectors = {}
    runs = {}
    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp) / "samples.csv"
        subprocess.run(["opp_scavetool", "export", "-F", "CSV-R", "-f", query, "-o", output, *files], check=True)
        with output.open() as stream:
            for row in csv.DictReader(stream):
                if row["type"] != "vector":
                    continue
                case = row["run"].split("-")[0]
                if runs.setdefault(case, row["run"]) != row["run"]:
                    raise ValueError(f"Mixed runs for {case}")
                key = (case, row["module"].removeprefix("ConnectedVehicle."), row["name"].split(":")[0])
                if key in vectors:
                    raise ValueError(f"Duplicate series {key}")
                vectors[key] = tuple([float(x) for x in row[col].split()] for col in ("vectime", "vecvalue"))
    if "Behind" in cases:
        # Reception is recorded as a scalar even when the response rejects the geometry.
        scalar = folder / "Behind-#0.sca"
        lines = scalar.read_text().splitlines()
        if [line[4:] for line in lines if line.startswith("run ")] != [runs["Behind"]]:
            raise ValueError("Behind scalar and vectors belong to different runs")
        matches = [line.split() for line in lines
                   if line.startswith("scalar ConnectedVehicle.middle.denm denmReceived:count ")]
        if len(matches) != 1:
            raise ValueError("Missing or duplicate Behind DENM reception count")
        vectors["Behind", "middle.denm", "denmReceived"] = float(matches[0][3])
    if "Arbitration" in cases:
        trace = (folder / "Arbitration.log").read_text()
        assert f"Assigned runID={runs['Arbitration']}\n" in trace and "Simulation time limit reached" in trace
        pattern = r"^([0-9.]+)\|ConnectedVehicle\.sumoManager\|SUMO ((?:set|released) speed rear(?: \S+)?)$"
        vectors["Arbitration", "sumoManager", "commands"] = [
            (float(t), command) for t, command in re.findall(pattern, trace, re.M)]
    return vectors


def check_radio_delay(data, folder):
    """Match the direct front-to-rear broadcast, excluding relayed copies."""
    received, = data["Detailed", "rear.denm", "denmReceived"][0]
    with (folder / "Detailed-#0.vec").open() as stream:
        run = next(line.split()[1] for line in stream if line.startswith("run "))
    modules = {}
    packets = []
    with (folder / "Detailed.elog").open() as stream:
        header = next(stream).split()
        assert header[0] == "SB" and header[header.index("rid") + 1] == run, "Detailed eventlog belongs to another run"
        for line in stream:
            if not (line.startswith("MC ") or (line.startswith("ES ") and " n DENM " in line)):
                continue
            fields = line.split()
            entry = dict(zip(fields[1::2], fields[2::2], strict=True))
            if fields[0] == "MC":
                modules[entry["id"]] = modules.get(entry.get("pid"), ()) + (entry["n"],)
            else:
                packets.append(entry)

    def endpoint(field, *path):
        return [p for p in packets if modules[p[field]][-len(path):] == path]

    origin, = endpoint("sm", "front", "denm")
    direct, = [p for p in endpoint("sm", "front", "wlan", "radio")
               if modules[p["am"]][-3:] == ("rear", "wlan", "radio")]
    delivery, = endpoint("am", "rear", "denm")
    # The signal has its own tree ID. Its encapsulated packet retains the DENM tree.
    assert direct["c"].endswith("::WirelessSignal") and direct["l"] == "1272"
    assert direct["etid"] == origin["tid"] == delivery["tid"], "Wrong DENM tree"
    start, arrival = float(direct["st"]), float(direct["at"])
    assert 0.81 <= float(origin["st"]) <= start < arrival < received
    assert abs(float(delivery["at"]) - received) < 1e-12
    # In this 6 Mb/s case the 152-byte frame takes 40 + 26 * 8 microseconds.
    assert abs(received - arrival - 248e-6) < 1e-12, "Unexpected Detailed frame duration"
    print(f"Direct radio transmission start to rear DENM receipt (ms) {(received - start) * 1000:.6f}")


def check_stale(data, folder, case):
    log = folder / f"{case}.log"
    if not log.exists() or (case, "middle.cam", "camPositionSampled") not in data:
        raise ValueError(f"Missing {case} CAM evidence. Run check.py without --reuse to record it.")
    trace = log.read_text()
    with (folder / f"{case}-#0.vec").open() as stream:
        run_id = next(line.split()[1] for line in stream if line.startswith("run "))
    assert f"Assigned runID={run_id}\n" in trace and "Simulation time limit reached" in trace

    # The middle vehicle is station 11. Its CAMs are farther apart than the 80 ms lifetime.
    epoch_ms = 710000001234
    held = case == "HeldPosition"
    if held:
        fixes = held_fixes(trace, "ConnectedVehicle.middle", "ConnectedVehicle.rear", epoch_ms)
    times, stamps = data[case, "middle.cam", "camPositionSampled"]
    samples = dict(zip(times, stamps, strict=True))
    sent = {}
    expected = []
    pattern = (r"(?m)^([0-9.]+)\|ConnectedVehicle\.(middle|rear)\.cam\|"
               r"(Generated|Received) CAM treeId=(\d+) stationId=11 generationDeltaTime=(\d+)")
    for time, car, event, tree, mark in re.findall(pattern, trace):
        if (car, event) == ("middle", "Generated"):
            stamp = samples[float(time)]
            assert stamp == epoch_ms + (fixes[float(time)] if held else int(float(time) * 1000))
            assert tree not in sent and stamp % 65536 == int(mark)
            sent[tree] = stamp
        elif (car, event) == ("rear", "Received"):
            stamp = sent[tree]
            assert stamp % 65536 == int(mark)
            expiry = (stamp - epoch_ms + 80) / 1000
            assert float(time) < expiry
            expected.extend([(float(time), True), (expiry, False)])
    times, targets = data[case, "rear.cruise", "cruiseTarget"]
    assert expected and len(expected) == len(times)
    for (time, active), actual, target in zip(expected, times, targets, strict=True):
        assert abs(actual - time) < 1e-9 and (target >= 0 if active else target == -1), (time, actual, target)


def check(data):
    def speed(case):
        times, values = data[case, "rear.response", "vehicleSpeed"]
        ticks = 20 if case in ("StopActuator", "CrashActuator") else 30
        assert times == [i / 10 for i in range(1, ticks + 1)], (case, times)
        return dict(zip(times, values, strict=True))

    control = speed("Control")
    direct = speed("Direct")
    assert min(control.values()) == 15
    assert speed("Detailed") == direct == speed("Arbitration")
    assert speed("Outage") == control
    assert direct[0.9] == 15 and direct[1.0] < 15 and abs(min(direct.values()) - 10.5) < 1e-6
    assert data["Direct", "rear.response", "hazardResponseDelay"][1] == [0.19]
    for case in ("Detailed", "Outage", "StopActuator", "CrashActuator"):
        assert data[case, "onboard.source.app[0]", "brakeCommand"][1] == [1]
        applied = data[case, "onboard.peer[1].host", "brakeApplied"][1]
        assert applied == ([] if case == "Outage" else [1])
    for case in ("StopActuator", "CrashActuator"):
        samples = speed(case)
        assert samples[1.0] < 15 and samples[1.2] > samples[1.1] and samples[2.0] == 15
    assert data["Behind", "middle.denm", "denmReceived"] == 1
    assert not data["Behind", "middle.response", "activeHazards"][1]
    for case in ("Overlap", "Timed", "Cancel"):
        times, counts = data[case, "rear.response", "activeHazards"]
        assert counts == [1, 2, 1, 0]
        if case == "Timed":
            assert all(abs(times[i + 2] - times[i] - 0.6) < 1e-9 for i in range(2))
        else:
            assert times[-1] == 2.21
            assert times[2] == 1.81 if case == "Overlap" else 1.31 < times[2] < 1.32
    assert speed("Cancel") == speed("Overlap")
    assert min(speed("Overlap").values()) < min(direct.values())
    assert min(speed("Platoon").values()) < 15
    stale = data["Stale", "rear.cruise", "cruiseTarget"][1]
    platoon = data["Platoon", "rear.cruise", "cruiseTarget"][1]
    cruise_times, arbitration = data["Arbitration", "rear.cruise", "cruiseTarget"]
    (start, end), counts = data["Arbitration", "rear.response", "activeHazards"]
    assert counts == [1, 0] and start < 0.9 < end
    # SUMO retains the last command between updates. The emergency limit
    # survives each intervening cruise target until the tick after release.
    assert 1.8 < end < 1.9
    commands = data["Arbitration", "sumoManager", "commands"]
    assert commands[:2] == [(0.9, "set speed rear 0"), (1.9, "set speed rear 15")]
    requests = [(t, target) for t, target in zip(cruise_times, arbitration, strict=True) if start < t < end]
    assert requests and requests[-1][1] == 15
    for t, target in requests:
        held = max(tick for tick in direct if tick <= t)
        following = min(tick for tick in direct if tick > t)
        assert 0.9 <= held < following <= 1.8 and target > direct[held] > direct[following], (t, target)
    assert any(a >= 0 and b == -1 for a, b in zip(stale, stale[1:]))
    assert platoon and all(value >= 0 for value in platoon)
    (received,), (length,) = data["Detailed", "rear.denm", "denmReceived"]
    command, = data["Detailed", "onboard.source.app[0]", "brakeCommand"][0]
    ingress = data["Detailed", "onboard.gateway.host", "gatewayIngressDelay"][0][0]
    applied = data["Detailed", "onboard.peer[1].host", "brakeApplied"][0][0]
    assert length > 0 and 0.81 < received == command < ingress < applied < 0.9
    print(f"From brake engagement (ms): radio {(received-0.81)*1000:.6f}, gateway {(ingress-0.81)*1000:.6f}, actuator {(applied-0.81)*1000:.6f}")


def plot(data, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    navy, blue, teal, amber = "#172b43", "#2563a6", "#008477", "#bb511e"
    plt.rcParams.update({"font.size": 10, "text.color": navy, "axes.labelcolor": navy,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.3), layout="constrained")
    fig.suptitle("Electronic braking   /   Three vehicles on a straight road", fontsize=17, weight="bold")
    a, b, c, d = axes.flat
    for axis, title in zip(axes.flat, ("A   Command path inside the first 3 ms", "B   Rear vehicle response",
                                      "C   Two warnings sharing sequence zero", "D   Cruise control via predecessor CAMs")):
        axis.set_title(title, loc="left", weight="bold", color=navy, pad=10)
        axis.grid(axis="y", alpha=0.18)
        axis.set_axisbelow(True)
        axis.set_xlabel("Simulation time (s)")
        axis.set_xlim(0, 3)
    delays = [(data["Detailed", module, name][0][0] - 0.81) * 1000 for module, name in
              [("rear.denm", "denmReceived"), ("onboard.gateway.host", "gatewayIngressDelay"),
               ("onboard.peer[1].host", "brakeApplied")]]
    a.barh([2, 1, 0], delays, height=0.48, color=[blue, teal, amber])
    a.set_yticks([2, 1, 0], ["Radio receipt", "CAN ingress", "FlexRay actuator"])
    for y, value in zip([2, 1, 0], delays):
        a.text(value + 0.06, y, f"{value:.3f} ms", va="center")
    a.set_xlabel("Elapsed since brake engagement (ms)")
    for case, label, color, style in [("Control", "No warning", navy, "-"), ("Outage", "Gateway outage", amber, "--"),
                                       ("Detailed", "Onboard buses", teal, "-"), ("Direct", "Direct", navy, ":")]:
        b.plot(*data[case, "rear.response", "vehicleSpeed"], label=label, color=color, ls=style,
               lw=4 if case == "Detailed" else 1.8)
    for case, color, style in [("Overlap", blue, "-"), ("Timed", teal, "--"), ("Cancel", amber, ":")]:
        times, counts = data[case, "rear.response", "activeHazards"]
        c.step([0, *times, 3], [0, *counts, 0], where="post", label=case, color=color, ls=style, lw=2)
    c.set_yticks([0, 1, 2])
    c.set_ylabel("Active warnings")
    c.set_ylim(-0.15, 2.7)
    for vehicle, color in zip(("front", "middle", "rear"), (navy, amber, teal)):
        d.plot(*data["Platoon", vehicle + ".response", "vehicleSpeed"], label=vehicle.title(), color=color, lw=2)
    for axis in (b, d):
        axis.set_ylabel("Speed (m/s)")
        axis.set_ylim(9.8, 16.9)
    for axis in (b, c, d):
        axis.legend(frameon=False, loc="upper center", ncol=2 if axis == b else 3, fontsize=9)
    fig.savefig(output, dpi=155)
    plt.close(fig)


def check_cancellation(folder, reuse):
    # The two actions share sequence zero. Assign each an 800 ms lifetime
    # from reception so swapping the erased origin shifts the final release.
    if not reuse:
        subprocess.run(["rodas", "--" + os.environ.get("RODAS_MODE", "debug"), "-u", "Cmdenv", "-c", "Cancel", "-r", "0",
                        "--*.rear.response.releaseDelay=800ms", "--result-dir=" + str(folder)], check=True)
    data = read_vectors(folder, ["Cancel"], ["activeHazards", "hazardReceptionDelay"])
    times, counts = data["Cancel", "rear.response", "activeHazards"]
    arrivals, delays = data["Cancel", "rear.response", "hazardReceptionDelay"]
    assert counts == [1, 2, 1, 0] and arrivals == times[:2]
    assert len(delays) == 2 and all(abs(t - delay - brake) < 1e-9
                                    for t, delay, brake in zip(arrivals, delays, (0.81, 1.21)))
    assert 1.31 < times[2] < 1.32
    assert abs(times[3] - arrivals[1] - 0.8) < 1e-9, "Cancellation removed the wrong reaction"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--reuse", action="store_true", help="Check previously recorded run 0 files")
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    if not args.reuse:
        for case in CASES:
            command = ["rodas", "--" + os.environ.get("RODAS_MODE", "debug"), "-u", "Cmdenv", "-c", case, "-r", "0",
                       "--result-dir=" + str(args.results)]
            if case == "Detailed":
                command += ["--*.rear.denm.denmReceived.result-recording-modes=+vector(packetBytes)",
                            "--record-eventlog=true", "--eventlog-recording-intervals=0.809..0.900",
                            "--eventlog-file=" + str(args.results / "Detailed.elog")]
            if case in ("Stale", "HeldPosition", "Arbitration"):
                command += ["--cmdenv-express-mode=false", "--cmdenv-event-banners=false", "--cmdenv-log-prefix=%t|%M|",
                            "--*.sumoManager.cmdenv-log-level=detail"]
                if case in ("Stale", "HeldPosition"):
                    command.append("--*.middle.cam.camPositionSampled.result-recording-modes=vector")
                if case == "HeldPosition":
                    command.append("--**.cmdenv-log-level=detail")
                else:
                    command.append("--**.cam.cmdenv-log-level=info")
                    if case == "Stale":
                        command.append("--**.cmdenv-log-level=warn")
                with (args.results / f"{case}.log").open("w") as log:
                    subprocess.run(command, check=True, stdout=log)
            else:
                subprocess.run(command, check=True)
    data = read_vectors(args.results)
    check(data)
    check_radio_delay(data, args.results)
    for case in ("Stale", "HeldPosition"):
        check_stale(data, args.results, case)
    check_cancellation(args.results / "cancel-timed", args.reuse)
    if args.plot:
        plot(data, args.plot)
    print(f"Verified {len(CASES)} configurations")
