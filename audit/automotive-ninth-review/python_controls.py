#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run paired positive and negative checks against saved ninth-review scenarios.

Source the simulation environment, then pass --campaign out/nine/campaign-release
and optionally one or more python-NNN IDs. All changes use private copies.
"""

import argparse
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path
import re
import runpy
import shutil
import sys
import tempfile
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
AUTO = ROOT / "examples/automotive"
SUMO = ROOT / "tests/misc/sumo"
IDS = [f"python-{i:03}" for i in (7, 9, 13, 17, 57, 73, 77, 81, 92, 141, 152, 165, 170, 173, 175, 176)]


@contextmanager
def rejected(identifier, diagnostic=""):
    try:
        yield
    except (AssertionError, ValueError) as error:
        if diagnostic not in str(error):
            raise
        print(identifier, "rejected", (str(error) or "assertion failed").splitlines()[0][:130], flush=True)
    else:
        raise AssertionError(f"{identifier} accepted altered evidence")


def connected(identifier, source, tmp):
    module = runpy.run_path(str(AUTO / "connected/check.py"))
    read = module["read_vectors"]
    if identifier == "python-013":
        data = read(source, ["Detailed"])
        check = module["check_radio_delay"]
        check(data, source)
        shutil.copy(source / "Detailed-#0.vec", tmp)
        trace = (source / "Detailed.elog").read_text()
        # WirelessSignal has a separate message tree. Lose its association
        # with the DENM, preserving both endpoints, all times and the run ID.
        trace, count = re.subn(r"(?m)^(ES .*? etid )\d+( c inet::physicallayer::WirelessSignal n DENM )",
                               r"\g<1>0\2", trace)
        assert count > 0
        (tmp / "Detailed.elog").write_text(trace)
        with rejected(identifier, "Wrong DENM tree"):
            check(data, tmp)
    elif identifier == "python-009":
        for ext in ("sca", "vec", "vci"):
            shutil.copy(source / f"Behind-#0.{ext}", tmp)
        read(tmp, ["Behind"])
        scalar = tmp / "Behind-#0.sca"
        scalar.write_text(scalar.read_text().replace("\nrun ", "\nrun stale-", 1))
        with rejected(identifier, "different runs"):
            read(tmp, ["Behind"])
    else:
        data = read(source)
        module["check"](data)
        if identifier == "python-007":
            for series in data["Control", "rear.response", "vehicleSpeed"]:
                series.append(series[-1])
        else:
            data["Arbitration", "sumoManager", "commands"].insert(1, (1.1, "set speed rear 14.6979"))
        with rejected(identifier):
            module["check"](data)


def repetition(identifier, tmp):
    check = runpy.run_path(str(AUTO / "platform/check_repetition.py"))["check_warning_transmissions"]
    (tmp / "Study-#0.sca").write_text("version 3\nrun test\n")
    (tmp / "trial.log").write_text("Assigned runID=test\n" + "".join(
        f"0.9|X.front.denm|Submitted DENM treeId={i} action=10/0 active\n" for i in range(1, 4)))
    (tmp / "Study-#0.vec").write_text(
        "version 3\nrun test\nvector 1 AdaptiveBraking.front.wlan.radio transmissionState:vector ETV\n" +
        "".join(f"1 {i} {i} 2\n1 {i} {i}.000248 1\n" for i in range(1, 4)))
    eventlog = tmp / "trial.elog"
    header = ("SB ov 1 rid test\nMC id 1 c X pid 0 n front\nMC id 2 c X pid 1 n wlan\n"
              "MC id 3 c X pid 2 n radio\nMC id 4 c X pid 0 n radioMedium\n")
    events = [f"E # {i} t {i} m 3 ce 0 msg 9\nCMB sm 3 tm 4 m transmitPacket\n" for i in range(1, 4)]
    clones = [f"CL id {i} tid {i} eid {i} m 3 pe -1 cid 9\n" for i in range(1, 4)]
    eventlog.write_text(header + "".join(a + b for a, b in zip(events, clones)))
    check(tmp)
    eventlog.write_text(header + events[0] + "".join(clones))
    with rejected(identifier, "lacks its own"):
        check(tmp)


def platform(identifier, source, tmp):
    if identifier == "python-057":
        module = runpy.run_path(str(AUTO / "platform/check.py"))
        case = "DistributedCut"
        # Reuse the campaign export including declared zero-length vectors.
        log = Path(shutil.copy(source / (case + ".log"), tmp))
        shutil.copy(source / "observations.csv", tmp)
        with patch("subprocess.run"):
            runs, data = module["export"](tmp, module["CASES"] + [
                f"Step{n}ms{suffix}" for n in module["STEPS"] for suffix in ("", "Late")])
        module["measure"](tmp, case, runs[case], data[case])
        with log.open("a") as stream:
            stream.write("0.811|VehiclePlatform.ecu|ECU event=release job=1 kind=foreground data=bad0 \n")
        with rejected(identifier, "foreground"):
            module["measure"](tmp, case, runs[case], data[case])
    elif identifier == "python-073":
        repetition(identifier, tmp)
    elif identifier == "python-077":
        check = runpy.run_path(str(AUTO / "platform/check_sink.py"))["check"]
        traces = {case: check.__globals__["simulate"](case, tmp)
                  for case in ("SinkStop", "SinkCrash", "SenderRestart", "SenderActivation")}
        with patch.dict(check.__globals__, simulate=lambda case, _: traces[case]):
            check(tmp)
            traces["SenderActivation"] = [re.sub(r"^[\d.]+", "1.1", line) if "|BrakeCommand " in line else line
                                          for line in traces["SenderActivation"]]
            with rejected(identifier, "SenderActivation"):
                check(tmp)
    else:
        module = runpy.run_path(str(AUTO / "platform/test_experiments.py"))
        test = module["StudyPlanTest"]().test_inventory
        test()
        with patch.dict(module["experiments"].TABLES, braking=[]), rejected(identifier, "braking"):
            test()


def signals(identifier):
    # The signal and platform scripts each import a local module named check.
    sys.modules.pop("check", None)
    sys.path.insert(0, str(AUTO / "signals"))
    check = runpy.run_path(str(AUTO / "signals/check_dynamic.py"))["check_cycles"]
    starts = [(.06204105 + i * .005, 8 + i) for i in range(12)]
    slots = [t + .000105 for t, _ in starts]
    check(starts, slots)
    with rejected(identifier, "FlexRay"):
        check([(t - .005, cycle) for t, cycle in starts], slots)
    sys.path.pop(0)
    sys.modules.pop("check", None)


def replay(identifier):
    folder = ROOT / "showcases/wireless/itsg5/replay"
    sys.path.insert(0, str(folder))
    module = runpy.run_path(str(folder / "test_connected.py"))
    test = module["ReplayTest"]().test_control_path_and_parallel_monitor
    test()
    altered = re.sub(r"^.*ECU event=start.*\n", "", module["FORWARD"], flags=re.M)
    with patch.dict(test.__globals__, FORWARD=altered), rejected(identifier, "Lists differ"):
        test()
    sys.path.pop(0)


def follow(identifier, source, tmp):
    module = runpy.run_path(str(SUMO / "check-followup-showcases.py"))
    if identifier == "python-152":
        check = module["check_receiver_ready"]
        vector = Path(shutil.copy(source / "sampled-radio-embedded-stale/General-#0.vec", tmp))
        check(vector)
        lines = vector.read_text().splitlines()
        index, = [l.split()[1] for l in lines if " SumoVehicles.follow.wlan[0].radio radioMode:vector " in l]
        with vector.open("a") as stream:
            stream.write(f"{index} 1 0.19 0\n")
        with rejected(identifier, "radioMode"):
            check(vector)
    else:
        check = module["check_passive_detector"]
        traces = {path.stem: module["read_trace"](path) for path in source.glob("detector-*-*.elog")}
        def run(directory, name, **kwargs):
            return traces[name]
        check(run, ROOT, tmp)
        for key, records in traces.items():
            traces[key] = [row for row in records if row[1:3] != ("traffic", "sample")]
        with rejected(identifier, "passive detector"):
            check(run, ROOT, tmp)


def intersection(identifier, source, tmp):
    module = runpy.run_path(str(SUMO / "check-intersections.py"))
    if identifier == "python-170":
        check = module["read_trips"]
        config = "IntersectionSpeedAdviceNoDelivery"
        trips = Path(shutil.copy(source / config / "trips.xml", tmp))
        check(tmp, config, False)
        text = trips.read_text()
        trip = re.search(r"<tripinfo .*?</tripinfo>", text, re.S)[0]
        trips.write_text(text.replace(trip, trip + trip))
        with rejected(identifier, "Duplicate trip"):
            check(tmp, config, False)
    elif identifier in ("python-173", "python-175"):
        check = module["check_sender"]
        corridor = identifier == "python-175"
        config = "CorridorPriority" if corridor else "IntersectionSpeedAdvice"
        directory = source / (config + "NoDelivery")
        scalar = tmp / f"{config}-#0.sca"
        for name in (scalar.name, "radio.elog", "simulation.log", "observations.vec"):
            shutil.copy(directory / name, tmp)
        check(scalar, corridor)
        log = tmp / "radio.elog"
        kind = "CAM" if corridor else "MAPEM"
        host = "vehicle[0]" if corridor else "roadside"
        start = f".{host}.wlan.radio|Transmission started: (inet::physicallayer::WirelessSignal){kind} "
        log.write_text(log.read_text().replace(start, "missing ", 1))
        with rejected(identifier, f"Missing {kind} radio transmission"):
            check(scalar, corridor)
    else:
        check = module["check_priority"]
        config = "CorridorPriority"
        records = []
        cams = {}
        for line in (source / config / "simulation.log").read_text().splitlines():
            if match := re.search(r"\bSUMO (.*)$", line):
                records.append(match[1].split())
            elif ".roadside.cam|Received CAM " in line:
                event, time, *_ = line.split("|")
                cams[int(event), Decimal(time)] = int(re.search(r"stationId=(\d+)", line)[1])
        vectors = module["read_vectors"](source / config / "observations.vec")
        check(config, records, vectors, cams)
        # Delay only the first light by one tick, preserving a full clearance.
        previous = "Gr"
        for fields in records:
            if fields[:2] == ["signal", "first"]:
                fields[2], previous = previous, fields[2]
        with rejected(identifier, "step following"):
            check(config, records, vectors, cams)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", type=Path, default=ROOT / "out/nine/campaign-release")
    parser.add_argument("ids", nargs="*")
    args = parser.parse_args()
    source = args.campaign.resolve()
    sys.path.insert(0, str(AUTO / "platform"))
    for identifier in args.ids or IDS:
        if identifier not in IDS:
            parser.error(f"Unknown control {identifier}")
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder)
            if identifier <= "python-017":
                connected(identifier, source / "examples-automotive-connected-check.py-out", tmp)
            elif identifier <= "python-081":
                platform(identifier, source / "examples-automotive-platform-check.py-out", tmp)
            elif identifier == "python-092":
                signals(identifier)
            elif identifier == "python-141":
                replay(identifier)
            elif identifier <= "python-165":
                follow(identifier, source / "follow", tmp)
            else:
                intersection(identifier, source / "intersections", tmp)


if __name__ == "__main__":
    main()
