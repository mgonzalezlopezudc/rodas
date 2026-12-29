# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the crossing study and export measured timelines for the offline replay."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal
import importlib.util
import json
import math
from pathlib import Path
import struct
import subprocess
import tempfile

from Cryptodome.Cipher import AES
from Cryptodome.Hash import CMAC

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("acf", HERE.parent / "acf/check.py")
acf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(acf)
require = acf.require
PS, US = acf.PS, acf.US
MS = 1000 * US
CASES = """Reference Near Clear Local Direct Cooperative Moving MovingOnly Fine Coarse
Loaded Policed Scheduled Preempted Sleeping SleepingLoaded SleepingPoliced Batched Reserved
SlowVerification BadTag Interrupted ExpirePending Late Weak Dense Sparse Processing
Segments Lost Delayed""".split()
PAIRED = ("Matched", "Miss", "Error", "Noise")
RUNS = [(case, 0) for case in CASES] + [(case, seed) for case in PAIRED for seed in range(4)]


def simulate(root, mode, run):
    case, seed = run
    folder = root / f"{case}-{seed}"
    folder.mkdir()
    with (folder / "run.log").open("w") as log:
        subprocess.run(["rodas", "--" + mode, "-u", "Cmdenv", "-c", case, "-r", str(seed),
                        "--result-dir=" + str(folder)], cwd=HERE, stdout=log, stderr=subprocess.STDOUT, check=True)
    print(folder.name, flush=True)


DESCRIPTIONS = {
    "Cooperative": "The roadside station sees the walker while the van blocks the car’s sensor.",
    "Reference": "Both inputs to the predictor are disabled. The driver maintains 10 m/s.",
    "Local": "The car relies on its own sensor until the walker clears the van.",
    "Direct": "The same risk signal reaches an ideal controller without network or verification delay.",
    "Near": "The walker starts 2.1 m farther south and passes behind the car.",
    "Clear": "The walker starts 8.4 m farther south.",
    "Loaded": "A second camera competes with the brake frame in one FIFO queue.",
    "Policed": "An ingress meter limits the second camera to 32 Mbit/s with a two-packet burst.",
    "Scheduled": "The switch serves the brake frame ahead of waiting camera frames.",
    "Preempted": "An express frame interrupts a camera transmission on the uplink.",
    "Sleeping": "The receiving CAN controller needs 500 µs to wake up.",
    "Batched": "The gateway holds the command for 1.25 ms before transmission to a sleeping receiver.",
    "Reserved": "A 900 µs downstream allowance shortens the gateway hold to 600 µs.",
    "BadTag": "The receiver rejects the command after a bit changes in its authentication tag.",
    "Interrupted": "The verification CPU crashes mid-job. The command is never retried.",
    "Late": "The actuator takes 1.1 s to respond after acceptance.",
    "Weak": "The command requests only 2 m/s² of deceleration.",
    "Sparse": "The roadside sensor samples every 800 ms.",
    "Processing": "The roadside sensor takes 90 ms to prepare each report.",
}


def write_replay(root, cases):
    data = dict(scene=dict(station=[60, 65], roadY=58.4, crossingX=55), cases=cases)
    (root / "data.js").write_text("window.EMERGENCY=" + json.dumps(data, separators=(",", ":")) + ";\n")


def check_wire(folder, case, times):
    frames, payload = [], None
    if "can1" in times:
        generation = times["command"] // MS
        lifetime = 150 if case == "ExpirePending" else 5000
        unit = struct.pack(">BIHB", 1, generation, lifetime, 20 if case == "Weak" else 45)
        auth = CMAC.new(bytes(range(16)), ciphermod=AES)
        auth.update(bytes.fromhex("3210") + unit + bytes.fromhex("00000001"))
        data = unit + b"\x01" + auth.digest()[:3]
        if case == "BadTag":
            data = data[:-1] + bytes([data[-1] ^ 1])
        frame = struct.pack(">IBBxx", 0x100, len(data), 5) + data.ljust(64, b"\0")
        frames.append(frame)
        record = acf.acf_record(frame, times["gateway"])
        timestamp = times["ethernet"] // 1000 % (1 << 32)
        payload = struct.pack(">BBBBQIIHH", 5, 0x81, 0, 0, 1, timestamp, 0, len(record), 0) + record
    for name in ("can", "target"):
        require(acf.capture(folder / (name + ".pcap"), 227) == frames, (folder, name))
    for name in ("sent", "received"):
        tunnel = [f for f in acf.capture(folder / (name + ".pcap"), 1) if f[12:14] == b"\x22\xf0"]
        require(len(tunnel) == len(frames), (folder, name))
        if tunnel:
            acf.check_frame(tunnel[0], payload, None)


def check_path(folder, case, v, times):
    risk = times.get("risk")
    control = case in ("Reference", "Near", "Clear")
    require((risk is None) == control and times.get("command") == risk, (folder, times))
    require(not v["car.perception.brake"], (folder, "perception actuated directly"))
    check_wire(folder, case, times)
    decision = v["sink.authenticationResult"]
    if control or case == "Direct":
        require(not decision and not v["generate.cpu.ecuReleased"] and not v["verify.cpu.ecuReleased"]
                and "can1" not in times and times.get("apply") == risk, (folder, times))
    else:
        require(risk + 50 * US == times["can1"] < times["gateway"] <= times["ethernet"] <
                times["can2"] < times["verify"], (folder, times))
        wait = {"Batched": 1250, "Reserved": 600}.get(case, 0)
        require(times["ethernet"] - times["gateway"] == wait * US, (folder, times))
        attempts = [t for t, _ in v["listener.can.mac.canArbitrationAttempt"]]
        sleeping = case.startswith("Sleeping") or case in ("Batched", "Reserved", "BadTag")
        ready = v["receiver.can.mac.canControllerReady"]
        expected = [(0, 0), (times["can2"] + 500 * US, 1)] if sleeping else [(0, 1)]
        require(ready == expected and attempts[0] == times["can2"] and len(attempts) == (5 if sleeping else 1)
                and ready[-1][0] <= attempts[-1] < times["verify"], (folder, ready, attempts))
        if case == "Interrupted":
            require(times["verify"] < times["abort"] == 3101594 * US < times["verify"] + 80 * US
                    and not decision and "apply" not in times, folder)
        else:
            finish = times["verify"] + (3000 if case == "SlowVerification" else 80) * US
            require(decision == [(finish, 2 if case == "BadTag" else 0)] and
                    times.get("apply") == (None if case == "BadTag" else finish), (folder, times, decision))
    latency = times["apply"] - risk if "apply" in times else None
    if latency is not None:
        require((latency > 2 * MS) == (case in ("Loaded", "SleepingLoaded", "Batched", "SlowVerification")),
                (folder, latency))
    return latency


def check_traffic(case, v):
    loaded = case in ("Loaded", "SleepingLoaded", "Scheduled", "Preempted")
    policed = case in ("Policed", "SleepingPoliced", "Batched", "Reserved", "BadTag")
    require(len(v["camera.app[0].packetSent"]) == len(v["client.app[0].io.packetReceived"]) == 800, case)
    require(len(v["client.app[1].io.packetReceived"]) == (182 if loaded else 66 if policed else 0), case)
    if loaded or policed:
        require(len(v["burst.app[0].packetSent"]) == 182, case)
    if policed:
        require(len(v["zone.bridging.streamFilter.ingress.filter[0].droppedPacketLengths"]) == 116, case)
    if case == "Preempted":
        lengths = [bits for _, bits in v["backbone.eth[0].phyLayer.inboundEmitter.incomingPacketLengths"]]
        require(any(lengths[i:i+3] == [5344, 624, 4784] for i in range(len(lengths))), case)


def geometry(log, case):
    # Front positions and the walker centre are logged in SUMO metres.
    car, van, walker, visibility, accepted, detections = {}, {}, {}, [], [], {}
    for line in log.splitlines():
        if line.count("|") != 2 or not line[0].isdigit():
            continue
        time, module, message = line.split("|")
        t = int(Decimal(time) * PS)
        fields = message.split()
        if message.startswith("SUMO sample car "):
            require(t not in car and fields[5] == "90", line)
            car[t] = tuple(map(float, (fields[3], fields[4], fields[6])))
        elif message.startswith("SUMO sample van "):
            require(t not in van, line)
            van[t] = tuple(map(float, fields[3:5]))
        elif message.startswith("SUMO person sample walker "):
            require(t not in walker, line)
            walker[t] = tuple(map(float, fields[5:7]))
        elif module.endswith(".car.perception") and message.startswith("Sensor walker "):
            visibility.append([t / PS, int(fields[2])])
        elif module.endswith(".roadside.perception") and message.startswith("Detection walker "):
            detections[t] = int(fields[2])
        elif module.endswith(".car.perception") and message.startswith("Accepted 100 "):
            measured = int(Decimal(fields[3]) * PS)
            if detections.get(measured) == int(fields[2]):
                accepted.append((measured, t, int(fields[2])))

    step = {"Fine": 5, "Coarse": 100}.get(case, 10) * MS
    grid = list(range(step, 8 * PS + 1, step))
    require(list(car) == list(van) == list(walker) == grid, (case, "incomplete grid"))
    samples, gaps = [], []
    y0 = {"Near": 49.3, "Clear": 43}.get(case, 51.4)
    for t in grid:
        x, y, speed = car[t]
        px, py = walker[t]
        require(y == 58.4 and px == 55 and abs(py - y0 - 1.4 * t / PS) < 1e-6 and
                van[t] == (53, 55.8) and 0 <= speed <= 10, (case, t))
        gaps.append(math.hypot(max(x - 4.5 - px, px - x, 0), max(abs(py - y) - 0.9, 0)) - 0.3)
        samples.append([t / PS, x, y, speed, px, round(py, 6), *van[t]])
    return samples, min(gaps), visibility, accepted


def queue_trace(v, case):
    prefix = "zone.eth[0].macLayer."
    layers = ["expressMacLayer.", "preemptableMacLayer."] if case == "Preempted" else [""]
    changes = {}
    for layer in layers:
        depth = 0
        data = v[prefix + layer + "queue.queueLength"]
        for t, value in data:
            changes[t] = changes.get(t, 0) + int(value) - depth
            depth = int(value)
        require(data and depth == 0, (case, layer))
    result, total = [], 0
    for t, delta in sorted(changes.items()):
        total += delta
        if not result or delta:
            result.append([t / PS, total])
    return result


def inspect(root, run):
    case, seed = run
    folder = root / f"{case}-{seed}"
    log = (folder / "run.log").read_text()
    require("Simulation time limit reached -- at t=8s" in log and "<!> Error" not in log, log[-1000:])
    for ext in ("sca", "vec"):
        path, = folder.glob("*." + ext)
        with path.open() as stream:
            header = [next(stream).strip() for _ in range(25)]
        run_id, = [s[4:] for s in header if s.startswith("run ")]
        require("Assigned runID=" + run_id + "\n" in log and f"attr configname {case}" in header and
                f"attr seedset {seed}" in header, (folder, header))
    v = acf.events(path)
    samples, gap, visibility, accepted = geometry(log, case)
    queue = queue_trace(v, case)
    reports = []
    sends = [t for t, _ in v["roadside.perception.submitted"]]
    for measured, received, track in accepted:
        sent = max(t for t in sends if measured <= t <= received)
        reports.append([measured / PS, sent / PS, received / PS, track])
    stages = {"risk": "car.perception.risk", "command": "source.app[0].brakeCommandSerial",
              "can1": "source.app[0].brakeCommand", "gateway": "talker.ingress",
              "ethernet": "talker.gateway.batchSize", "can2": "listener.gateway.canSubmitted",
              "verify": "verify.cpu.ecuReleased", "abort": "verify.cpu.ecuAborted",
              "apply": "sink.brakeSerial", "brake": "sink.brakeApplied"}
    if case == "BadTag":
        stages["reject"] = "sink.authenticationResult"
    times = {}
    for name, signal in stages.items():
        if v[signal]:
            (time, value), = v[signal]
            if name in ("risk", "command", "can1", "apply", "brake"):
                require(value == 1, (folder, signal, value))
            times[name] = time
    response = next((s for s in samples if s[3] < 10), None)
    if response:
        times["response"] = round(response[0] * PS)
    events = []
    risk = times.get("risk")
    for measured, sent, received, track in reports:
        if round(received * PS) == risk:
            events.extend([[measured, "sense"], [sent, "send"], [received, "receive"]])
    events.extend([t / PS, key] for key, t in times.items())
    replay = dict(name=case, description=DESCRIPTIONS.get(case, case), samples=samples, events=events,
                  clearance=round(gap, 6), overlap=gap <= 0, queue=queue, visibility=visibility, reports=reports)
    check_traffic(case, v)
    latency = check_path(folder, case, v, times)
    if case in ("Segments", "Lost", "Delayed"):
        require(len(sends) == (1 if case == "Lost" else 2) and len(accepted) == int(case == "Segments"), folder)
    if case in ("Local", "Lost", "Delayed"):
        require(risk == 4700 * MS and not accepted, folder)
    if case == "Cooperative":
        require(events[:3] == [[3.1, "sense"], [3.101, "send"], [risk / PS, "receive"]] and
                3101 * MS < risk < 3102 * MS and [3.1, 0] in visibility, folder)
    if case == "Moving":
        require(any("|Estimate 1 0 100/" in line and " 101/" in line for line in log.splitlines()), folder)
    if case == "MovingOnly":
        require(not sends and 3103 * MS < risk < 3104 * MS and "|Estimate 1 0 101/" in log, folder)
    step = samples[0][0]
    onset = times.get("brake")
    actuates = "apply" in times and case != "ExpirePending"
    require((onset is not None) == actuates == bool(response), (folder, times))
    if actuates:
        require(onset == times["apply"] + (1100 if case == "Late" else 200) * MS and
                onset < times["response"] <= onset + round(2 * step * PS), (folder, times))
    stop = next((s for s in samples if s[3] == 0), None)
    expected_x = 5
    for t, x, _, speed, *_ in samples:
        if t > step:
            expected_x += speed * step
        require(abs(x - expected_x) < 0.0002, (folder, t, x, expected_x))
        if not actuates or t < response[0]:
            require(speed == 10 and abs(x - (5 + 10 * (t - step))) < 0.0001, (folder, t, x))
        elif step == 0.01:
            deceleration = 2 if case == "Weak" else 4.5
            expected = max(0, 10 - deceleration * (t - response[0] + step))
            require(abs(speed - expected) < 0.0001, (folder, t, expected, speed))
    if case not in PAIRED:
        contact = case in ("Reference", "Local", "Lost", "Delayed", "Late", "Weak", "BadTag",
                           "Interrupted", "ExpirePending")
        require((gap <= 0) == contact, (folder, gap))
    if case == "Near":
        require(0.25 < gap < 0.26, folder)
    if case in ("Cooperative", "Fine", "Coarse"):
        require(stop and 5.5 < gap < 6.2, folder)
    busy = v["car.wlan.localBusyRatio.localChannelBusyRatio"]
    require(len(busy) == 80, folder)
    # Reference front reaches x=54.7 while the walker is alongside the car.
    ttc = 4.97 + step - risk / PS if risk else None
    distance = stop[1] - (5 + 10 * (onset / PS - step)) if stop and onset else None
    row = dict(case=case, seed=seed, step_ms=round(step * 1000), submitted=len(sends),
               accepted_walker=len(accepted), mean_busy=round(sum(n for _, n in busy) / len(busy), 7),
               peak_queue=max(n for _, n in queue), risk_s=risk / PS if risk else "",
               reference_ttc_s=round(ttc, 6) if ttc is not None else "",
               delivery_ms=round(latency / MS, 9) if latency is not None else "",
               brake_s=onset / PS if onset else "", response_s=response[0] if response else "",
               stop_s=stop[0] if stop else "", stopping_m=round(distance, 5) if distance is not None else "",
               clearance_m=replay["clearance"], overlap=replay["overlap"])
    return row, replay


def summarize(root):
    results = [inspect(root, run) for run in RUNS]
    rows = [row for row, _ in results]
    by_case = {row["case"]: row for row in rows}
    require(by_case["Dense"]["mean_busy"] > by_case["Cooperative"]["mean_busy"], "channel load")
    require(by_case["Preempted"]["delivery_ms"] < by_case["Scheduled"]["delivery_ms"] <
            by_case["Loaded"]["delivery_ms"], "uplink")
    require(by_case["Sparse"]["submitted"] < by_case["Cooperative"]["submitted"], "report count")
    with (root / "comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    cases = {item["name"]: item for _, item in results}
    write_replay(root, [cases[name] for name in DESCRIPTIONS])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    output = HERE.parents[2] / "out"
    output.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="emergency-", dir=output))
    print(root, flush=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(lambda run: simulate(root, args.mode, run), RUNS))
    summarize(root)
    print(f"Passed {len(RUNS)} runs", flush=True)


if __name__ == "__main__":
    main()
