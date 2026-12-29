# SPDX-License-Identifier: LGPL-3.0-or-later
"""Reconcile the 150 ms zonal experiment at the switch and both receivers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal
from pathlib import Path
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MS = 10**9  # picoseconds
INGRESS = "zone.bridging.streamFilter.ingress."
GATE = INGRESS + "gateFilter[0]."
FILTER = INGRESS + "filter[0]."
ARRIVAL = "zone.eth[5].macLayer.inboundEmitter.incomingPacketLengths"
QUEUE = "zone.eth[0].macLayer.queue.queueLength"
MIXED = ("MixedImmediate", "MixedFixed", "MixedBudget", "MixedTight", "MixedExhausted")
GATED = ("IngressGate", "ShiftGate", "Boundary", "AfterClose")
SINGLE = ("Quiet", "Load", "Meter", "Priority", "PriorityMeter", "Gates", "GatesMeter",
          "LateMeter", "Shift", "ShiftMeter", "Boundary", "AfterClose", "IngressGate", "Oversize", "Refill", "ShortBurst", "LowerLoad", "ShiftGate") + MIXED
WAITS = (0, 250, 500, 1000, 4000)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def vectors(folder):
    path, = folder.glob("*.vec")
    ids, samples = {}, {}
    with path.open() as f:
        for line in f:
            if line.startswith("vector "):
                _, index, module, signal, columns = line.split()
                key = module.partition(".")[2] + "." + signal.partition(":")[0]
                if key.startswith(("server.app[0].", "actuator.app[0].", "client.app[", "burst.app[0].",
                                   GATE, FILTER, "camera.app[0].", "radar.app[0].", "source.app[0].",
                                   "target.app[0].", "source.app[1].", "talker.ingress", "talker.gateway.")) or key in (QUEUE, ARRIVAL):
                    require(columns == "ETV", line)
                    samples[key] = ids[index] = []
            elif line[0].isdigit():
                index, _, time, value = line.split()
                if index in ids:
                    ids[index].append((int(Decimal(time) * 10**12), float(value)))
    return samples


def can_frames(path):
    data = path.read_bytes()
    require(data[:4] == b"\xd4\xc3\xb2\xa1" and int.from_bytes(data[20:24], "little") == 227, path)
    result = []
    pos = 24
    while pos < len(data):
        _, _, captured, size = struct.unpack_from("<IIII", data, pos)
        require(captured == size == 16, path)
        result.append(data[pos + 16:pos + 32])
        pos += 32
    return result


def check_mixed(folder, config, v):
    frames = [bytes.fromhex(frame) for frame in (
        "00000100080000000001020304050607", "0000010108000000aaaaaaaaaaaaaaaa",
        "00000100080000000102030405060708")]
    # The second 0x100 wins CAN arbitration over 0x101 when all three leave together.
    delivered = can_frames(folder / "target.pcap")
    order = [0, 2, 1] if config == "MixedFixed" else [0, 1, 2]
    require(can_frames(folder / "source.pcap") == frames and delivered == [frames[i] for i in order], "mixed CAN")
    us = MS // 1000
    release = [60000 * us, 60400 * us, 60800 * us]
    require(v["source.app[0].packetSent"] == [(release[0], 8), (release[2], 8)]
            and v["source.app[1].packetSent"] == [(release[1], 8)], "mixed releases")
    ingress = [t for t, _ in v["talker.ingress"]]
    require(len(ingress) == 3 and all(a < b for a, b in zip(release, ingress)), "mixed ingress")
    first, urgent, last = ingress
    expected = {
        "MixedImmediate": [(t, 1) for t in ingress],
        "MixedFixed": [(first + MS, 3)],
        "MixedBudget": [(urgent + 100 * us, 2), (last + MS, 1)],
        "MixedTight": [(urgent + 250 * us, 2), (last + MS, 1)],
        "MixedExhausted": [(urgent, 2), (last + MS, 1)],
    }[config]
    require(v["talker.gateway.batchSize"] == expected, (config, "mixed closure", expected))
    received = [t for t, _ in v["target.app[0].packetReceived"]]
    require(len(received) == 3, "mixed receipt count")
    received = [received[delivered.index(frame)] for frame in frames]
    require(all(a < b for a, b in zip(ingress, received)), "mixed delivery")
    # Use the same scoring thresholds for every policy, including the exhausted control.
    late = [i for i, (a, b, limit) in enumerate(zip(ingress, received, (1500, 750, 1500)))
            if b - a > limit * us]
    require(late == ([1] if config in ("MixedFixed", "MixedTight") else []), (config, "mixed deadlines", late))
    return len(late)


def inspect(folder, config, quiet, wait):
    v = vectors(folder)

    def times(key):
        return [t for t, _ in v[key]]

    def values(key):
        return [int(value) for _, value in v[key]]

    generated = "server.app[0].sampleCreated"
    applied = "actuator.app[0].actuated"
    ids = list(range(1, 14))
    require(values(generated) == values(applied) == ids, "wheel identities")
    require(times(generated) == [(15 + i * 10) * MS for i in ids], "wheel times")
    delays = [t - start for t, start in zip(times(applied), times(generated))]
    late = [i for i, d in zip(ids, delays) if d > 2 * MS]
    require(values("actuator.app[0].late") == late, "deadline accounting")
    if config == "LateMeter":
        require(late == ids, "late schedule")
    elif config in ("Load", "Shift") or (config == "Joint" and not quiet):
        require(late, "expected overload")
    else:
        require(not late, (config, late))

    def offered(module):
        return [size for t, size in v[module + ".app[0].io.packetSent"] if t < 150 * MS]

    require(offered("radar") == values("client.app[2].io.packetReceived")
            == [300] * 150, "radar")
    require(offered("camera") == [1200] * 750, "baseline camera release")
    baseline = values("client.app[1].io.packetReceived")
    require(baseline == [1200] * 749, "baseline camera receipts at cutoff")
    arrivals = [] if quiet else times("burst.app[0].packetSent")
    size = 1201 if config == "Oversize" else 1200
    counts = {"Boundary": 1, "AfterClose": 1, "Refill": 7, "ShortBurst": 91, "LowerLoad": 100}
    count = 0 if quiet else counts.get(config, 182)
    require(len(arrivals) == count, "burst release count")
    if config in ("ShortBurst", "LowerLoad", "ShiftGate", "Meter", "IngressGate") or config in MIXED:
        interval = 200 if config == "LowerLoad" else 110
        require(arrivals == [53 * MS + i * interval * 10**6 for i in range(count)], "burst spacing")
    if not quiet:
        require(values("burst.app[0].packetSent") == [size] * count, "burst payload bytes")
    wire = [(t + 100370000 + 80000 * (size - 1200), (size + 46) * 8) for t in arrivals]
    require(v[ARRIVAL] == wire, "burst switch ingress before admission")
    rejected = []
    if GATE + "incomingPacketLengths" in v:
        incoming = v[GATE + "incomingPacketLengths"]
        require(incoming == [(t + 100370000 + 80000 * (size - 1200), (size + 28) * 8)
                             for t in arrivals], "switch ingress timing or length")
        passed, gated, red = [], [], []
        tokens, previous = 2456, 0
        offset = MS // 4 if config == "ShiftGate" else 0
        for t, bits in incoming:
            if bits > 1228 * 8 or (config in GATED and (t + offset) % MS >= MS // 2):
                gated.append(t)
                rejected.append((t, "size" if bits > 1228 * 8 else "gate"))
                continue
            # 32 Mbit/s supplies one byte every 250000 ps. The gate-only control uses 100 Mbit/s.
            period = 80000 if config in GATED else 250000
            tokens = min(2456, tokens + (t - previous) / period)
            previous = t
            if tokens >= 1228:
                tokens -= 1228
                passed.append(t)
            else:
                red.append(t)
                rejected.append((t, "meter"))
        observed = sorted([(t, {1: "size", 2: "gate"}[code]) for t, code in v[GATE + "admissionDrop"]]
                          + [(t, {1: "meter"}[code]) for t, code in v[FILTER + "labelRejected"]])
        require(observed == rejected, (config, "observed drop reasons"))
        require(times(GATE + "droppedPacketLengths") == gated, "size or gate drops")
        require(times(FILTER + "droppedPacketLengths") == red, "meter drops")
        require(times(FILTER + "outgoingPacketLengths") == passed, "admitted packet times")
        if config in ("Boundary", "AfterClose"):
            require(incoming[0][0] == 53500000000 + (-1 if config == "Boundary" else 1), "gate edge")
        if config == "Refill":
            require(passed == [incoming[i][0] for i in (0, 1, 2, 4, 6)], "token refill")
        with (folder / "drops.csv").open("w") as f:
            writer = csv.writer(f)
            writer.writerow(["stream", "ingress_ps", "reason"])
            writer.writerows(("extra", t, why) for t, why in observed)
    elif config not in ("Load", "Shift", "Priority", "Gates", "Quiet", "Joint"):
        raise ValueError("missing stream filter")
    admitted = count - len(rejected)
    require(values("client.app[3].io.packetReceived") == [size] * admitted, "burst delivery")
    peak = max(values(QUEUE))
    require(max(x for t, x in v[QUEUE] if t < 50 * MS or t > 120 * MS) < 10, "queue did not drain")
    if config in ("Load", "Shift", "Gates", "Priority"):
        require(peak > 70, "no switch backlog")
    if config in ("Meter", "PriorityMeter", "ShiftMeter", "GatesMeter"):
        require(peak < 10 and admitted == 66, "policing effect")
    misses = check_mixed(folder, config, v) if config in MIXED else None
    if wait is not None:
        source = can_frames(folder / "source.pcap")
        require(source == can_frames(folder / "target.pcap") ==
                [bytes.fromhex("0000010008000000") + bytes(range(i, i + 8)) for i in range(10)], "CAN data")
        tx = times("source.app[0].packetSent")
        rx = times("target.app[0].packetReceived")
        require(tx == [60 * MS + i * 400000000 for i in range(10)] and len(rx) == 10, "CAN timing")
        require(values("talker.gateway.batchSize") == {0: [1]*10, 250: [1]*10, 500: [2]*5,
                1000: [3, 3, 3, 1], 4000: [10]}[wait], "batch policy")
        require(all(a < b for a, b in zip(tx, rx)), "nonpositive transit time")
        misses = sum(b - a > 2 * MS for a, b in zip(tx, rx))
        require(misses == (10 if wait == 4000 or (config == "Joint" and not quiet) else 0),
                (folder, "late CAN", misses))
    return (folder.name, admitted, len(rejected), round(admitted * size / .15), peak, len(late),
            round(max(delays) / 10**6, 3), misses)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("debug", "release"), default="release")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    base = HERE.parents[2] / "out"
    base.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=base, prefix="policing-"))
    print(root, flush=True)

    def run(case):
        config, quiet, wait = case
        folder = root / (config if wait is None else f"{config}-{'quiet' if quiet else 'burst'}-{wait}")
        folder.mkdir()
        cmd = ["rodas", "--" + args.mode, "-u", "Cmdenv", "-c", config, "-r", "0", "--result-dir=" + str(folder)]
        if wait is not None:
            cmd += [f"--*.talker.gateway.maxWait={wait}us", f"--*.burst.numApps={int(not quiet)}"]
        with (folder / "run.log").open("w") as f:
            subprocess.run(cmd, check=True, cwd=HERE, stdout=f, stderr=subprocess.STDOUT)
        require("Simulation time limit reached" in (folder / "run.log").read_text(), folder)
        return inspect(folder, config, quiet, wait)

    cases = [(name, name == "Quiet", None) for name in SINGLE]
    cases += [(name, quiet, wait) for name in ("Joint", "JointMeter") for quiet in (True, False) for wait in WAITS]
    with ThreadPoolExecutor(args.jobs) as pool, (root / "results.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow("case admitted dropped extra_Bps peak_frames late_wheels max_wheel_us late_CAN".split())
        for row in pool.map(run, cases):
            print(*row, flush=True)
            writer.writerow(row)


if __name__ == "__main__":
    main()
