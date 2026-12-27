# SPDX-License-Identifier: LGPL-3.0-or-later
"""Follow one authenticated command through both CAN buses, the uplink and SUMO."""
import argparse
import csv
import importlib.util
from pathlib import Path
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
CASES = ("Awake", "Loaded", "Policed", "Sleeping", "SleepingLoaded", "SleepingPoliced", "Batched", "BadTag")


def helper(scenario):
    spec = importlib.util.spec_from_file_location(scenario, HERE.parent / scenario / "check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


acf = helper("acf")
auth = helper("authentication")
require = acf.require
MS = acf.PS // 1000


def check_wire(folder, ingress, departure):
    # Serial 1, generation time 110 ms, validity 1 s, deceleration 4.5 m/s^2.
    data = auth.reference(True, False, "")[0]
    if folder.name == "BadTag":
        data = data[:-1] + bytes([data[-1] ^ 1])
    frame = struct.pack(">IBBxx", 0x100, len(data), 5) + data.ljust(64, b"\0")
    for filename in ("can.pcap", "target.pcap"):
        require(acf.capture(folder / filename, 227) == [frame], (folder.name, filename))
    record = acf.acf_record(frame, ingress)
    header = struct.pack(">BBBBQIIHH", 5, 0x81, 0, 0, 1, departure // 1000, 0, len(record), 0)
    # ARP is visible on the same links.
    for filename in ("sent.pcap", "received.pcap"):
        acf_frame, = [f for f in acf.capture(folder / filename, 1) if f[12:14] == b"\x22\xf0"]
        acf.check_frame(acf_frame, header + record, None)


def inspect(folder):
    case = folder.name
    sleeping = case.startswith("Sleeping") or case in ("Batched", "BadTag")
    loaded = case in ("Loaded", "SleepingLoaded")
    policed = case in ("Policed", "SleepingPoliced", "Batched", "BadTag")
    corrupted = case == "BadTag"
    log = (folder / "run.log").read_text()
    require("Simulation time limit reached -- at t=0.5s" in log and "<!> Error" not in log, log[-1000:])
    vec, = folder.glob("*.vec")
    v = acf.events(vec)

    def one(key, expected=None):
        require(len(v[key]) == 1, (case, key, v[key]))
        time, value = v[key][0]
        require(expected is None or value == expected, (case, key, value))
        return time

    def packets(key, count, size=1200):
        require(len(v[key]) == count and all(n == size for _, n in v[key]), (case, key, len(v[key])))

    packets("camera.app[0].packetSent", 700)
    packets("client.app[0].io.packetReceived", 700)
    if loaded or policed:
        packets("burst.app[0].packetSent", 182)
    packets("client.app[1].io.packetReceived", 66 if policed else 182 if loaded else 0)
    if policed:
        packets("zone.bridging.streamFilter.ingress.filter[0].droppedPacketLengths", 116, 1228 * 8)
    queue = v["zone.eth[0].macLayer.queue.queueLength"]
    require(queue[-1][1] == 0, (case, "uplink did not drain"))

    warning = one("front.brake.brakeEngaged")
    admitted = one("source.app[0].brakeCommandSerial", 1)
    generated = one("generate.cpu.ecuSent")
    ingress = one("talker.ingress", 12)
    departure = one("talker.gateway.batchSize", 1)
    submitted = one("listener.gateway.canSubmitted", 0x100)
    confirmed = one("listener.confirmed")
    received = one("verify.cpu.ecuReleased")
    decision = one("sink.authenticationResult", 2 if corrupted else 0)
    require(warning == 110 * MS < admitted == one("generate.cpu.ecuReleased"), case)
    require(generated == admitted + 50 * acf.US == one("source.app[0].brakeCommand", 1), case)
    require(generated < ingress <= departure < submitted < received < confirmed < decision, case)
    require(departure - ingress == (1250 * acf.US if case == "Batched" else 0), (case, "batch wait"))
    require(decision == received + 80 * acf.US == one("verify.cpu.ecuSent"), case)
    check_wire(folder, ingress, departure)

    ready = v["receiver.can.mac.canControllerReady"]
    asleep = v["receiver.can.mac.canControllerSleeping"]
    attempts = [t for t, _ in v["listener.can.mac.canArbitrationAttempt"]]
    require(attempts[0] == submitted and attempts[-1] < received, (case, attempts))
    if sleeping:
        require(asleep == [(0, 1), (submitted, 0)] and ready == [(0, 0), (submitted + 500 * acf.US, 1)], (case, asleep, ready))
        require(len(attempts) == 5 and attempts[-2] < ready[-1][0] < attempts[-1], (case, attempts))
        require([n for _, n in v["listener.can.mac.canTec"]] == [8, 16, 24, 32, 31], case)
    else:
        require(asleep == [(0, 0)] and ready == [(0, 1)] and attempts == [submitted], case)

    speed = v["rear.response.vehicleSpeed"]
    require([t for t, _ in speed] == [i * 100 * MS for i in range(1, 6)], (case, speed))
    changed = [t for t, value in speed if value < 15]
    require([n for _, n in speed[:2]] == [15, 15], (case, speed))
    elapsed = decision - admitted
    if corrupted:
        require(not v["sink.brakeApplied"] and not v["sink.brakeSerial"] and all(n == 15 for _, n in speed), case)
        outcome = "rejected"
    else:
        require(decision == one("sink.brakeApplied", 1) == one("sink.brakeSerial", 1), case)
        require(changed[0] == 300 * MS, (case, speed))
        outcome = "late" if elapsed > 2 * MS else "on time"
        require((outcome == "late") == (loaded or case == "Batched"), (case, elapsed))

    trace = dict(warning=warning, admission=admitted, generated=generated, ingress=ingress,
                 departure=departure, submitted=submitted, ready=ready[-1][0], final_attempt=attempts[-1],
                 verify_start=received, confirmed=confirmed, decision=decision, elapsed=elapsed)
    row = {"case": case, **{key + "_ms": f"{t / MS:.9f}" for key, t in trace.items()},
           "slower_ms": changed[0] // MS if changed else "", "attempts": len(attempts),
           "peak_queue": int(max(n for _, n in queue)), "outcome": outcome}
    print(case, f"{elapsed / MS:.6f} ms", outcome, flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    args = parser.parse_args()
    output = HERE.parents[2] / "out"
    output.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="vehicle-", dir=output))
    print(root, flush=True)
    with (root / "timeline.csv").open("w", newline="") as stream:
        for case in CASES:
            folder = root / case
            folder.mkdir()
            with (folder / "run.log").open("w") as log:
                subprocess.run(["rodas", "--" + args.mode, "-u", "Cmdenv", "-c", case, "-r", "0",
                                "--result-dir=" + str(folder)], cwd=HERE, stdout=log, stderr=subprocess.STDOUT, check=True)
            row = inspect(folder)
            if case == CASES[0]:
                writer = csv.DictWriter(stream, row.keys())
                writer.writeheader()
            writer.writerow(row)


if __name__ == "__main__":
    main()
