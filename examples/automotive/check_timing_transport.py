# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check synchronization loss and J1939 transport in release Cmdenv runs."""
from pathlib import Path
import re
import struct
import tempfile

from check_communications import AUTO, ROOT, Run, require

US = 10**6  # picoseconds
MS = 1000 * US


def ps(seconds):
    return round(seconds * 10**12)


def events(run, module, signal):
    return [(ps(t), value) for t, value in run.samples[module, signal]]


def timing(run, interrupted, drift):
    servo = "zone.gptp.clockServo"
    updates = events(run, servo, "syncOffset")
    expected = [n * 125 * MS + 14930 * 1000 for n in range(1, 10)
                if not interrupted or n not in range(3, 7)]
    require([t for t, _ in updates] == expected, (run.name, updates))
    for signal, t in [("syncLost", expected[1] + 375 * MS), ("syncRestored", expected[2])]:
        require(events(run, servo, signal) == ([(t, 1)] if interrupted else []), signal)
    clock = events(run, "zone.clock", "timeChanged")
    errors = {t: ps(local) - t for t, local in clock}
    outage = interrupted and drift
    offsets = [errors[t * MS] for t in (250, 375, 625, 875, 1000, 1125)]
    expected_us = ([0, -7.5, -32.5, -57.5, -1, 0] if outage else
                   [0, -7.5, 0, 0, 0, 0] if drift else [0] * 6)
    require(offsets == [x * US for x in expected_us], (run.name, offsets))
    if outage:
        t, offset = updates[2]
        step = [ps(local) - t for time, local in clock if time == t]
        require(step[0] == ps(offset) == -57510000 and step[-1] == 0, step)

    queue = "zone.eth[0].macLayer.queue."
    entered = events(run, queue + "queue[1]", "incomingPacketLengths")
    left = events(run, queue + "queue[1]", "outgoingPacketLengths")
    created = events(run, "server.app[0]", "sampleCreated")
    accepted = events(run, "client.app[0]", "sampleAccepted")
    actuator = "actuator.app[0]"
    applied = events(run, actuator, "actuated")
    require(created == [((15 + i * 10) * MS, i) for i in range(1, 114)], run.name)
    require(len(entered) == len(left) == len(accepted) == len(applied) == 113, run.name)
    for (t, i), (a, bits), (b, sent), (c, sample), (d, command) in zip(
            created, entered, left, accepted, applied):
        require(t < a <= b < c < d and bits == sent == 576 and sample == command == i, (run.name, i))
    delays = [(d, d - t) for (d, _), (t, _) in zip(applied, created)]
    require([(t, ps(v)) for t, v in events(run, actuator, "delay")] == delays, run.name)
    late = [(d, i) for (d, i), (_, delay) in zip(applied, delays) if delay > 1140 * US]
    require(events(run, actuator, "late") == late == (applied[38:42] if outage else []), late)
    if outage:
        gates = events(run, queue + "transmissionGate[1]", "gateState")
        for index in (41, 42):
            arrival, departure = entered[index][0], left[index][0]
            require([v for t, v in gates if t <= arrival][-1] == 1, index)
            closing, opening = [(t, v) for t, v in gates if t > arrival][:2]
            # 576 bits + 64 PHY bits at 100 Mbit/s, plus 960 ns interframe gap.
            fits = closing[0] - arrival >= 7360000
            require(closing[1] == 0 and opening[1] == 1 and fits == (index == 42) and
                    departure == (arrival if fits else opening[0]), (arrival, departure))
        require(delays[41][1] == 1143921360 and delays[42][1] == 237100000, run.name)
    print(run.name, "clock error (us)", [e / US for e in offsets],
          "max delay (us)", max(v for _, v in delays) / US, "late", [int(i) for _, i in late])


def capture(path):
    data = path.read_bytes()
    endian = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">"}[data[:4]]
    require(struct.unpack_from(endian + "I", data, 20)[0] == 227, path)
    frames = []
    brakes = []
    for pos in range(24, len(data), 32):
        sec, usec, size, original = struct.unpack_from(endian + "4I", data, pos)
        identifier, length, payload = struct.unpack_from(">IB3x8s", data, pos + 16)
        require(size == original == 16 and length == 8, path)
        if identifier == 0x100:
            require(payload == b"\xaa" * 8, path)
            brakes.append(sec * 1000000 + usec)
        else:
            require(identifier >> 29 == 4, path)
            frames.append(f"{identifier & 0x1fffffff:08x} {payload.hex()}")
    return frames, brakes


def transport(run, name, path, peer):
    frames, brakes = capture(path)
    broadcast, directed = peer
    expected = directed
    size = 20
    if name == "BrakeOnly":
        expected = []
    elif name == "Bam":
        expected = broadcast
    elif name == "OutOfOrder":
        expected = broadcast[:1] + ["18ebff80 0202020202020202"] + broadcast[1:]
    elif name == "NoGrant":
        expected = directed[:1]
    elif name == "TwoBlocks":
        expected = [directed[0], "18ec8020 110201ffff00ef00", *directed[2:4],
                    "18ec8020 110103ffff00ef00", *directed[4:]]
    elif name in ("Minimum", "Maximum"):
        size = 9 if name == "Minimum" else 1785
        count = (size + 6) // 7
        expected = (["18ec2080 100900020200ef00", "18ec8020 110201ffff00ef00"] if size == 9 else
                    ["18ec2080 10f906ffff00ef00", "18ec8020 11ff01ffff00ef00"])
        record = bytes(i % 256 for i in range(size))
        for index in range(count):
            chunk = record[7 * index:7 * index + 7].hex().ljust(14, "f")
            expected.append(f"18eb2080 {index + 1:02x}{chunk}")
        expected.append("18ec8020 13090002ff00ef00" if size == 9 else "18ec8020 13f906ffff00ef00")
    require(frames == expected, (name, frames))

    target, source = "target.app[0]", "source.app[0]"
    received = name not in ("BrakeOnly", "NoGrant", "OutOfOrder")
    completed = received or name == "OutOfOrder"
    payload = bytes(i % 256 for i in range(size)).hex()
    require(re.findall(r"J1939 reassembled (\S+)", run.log) == ([payload] if received else []), name)
    require(run.values(target, "reassembled") == ([size] if received else []), name)
    require(run.values(source, "transferComplete") == ([size] if completed else []), name)
    require(events(run, source, "transferFailed") == ([(11282 * US, 1)] if name == "NoGrant" else []), name)
    require(events(run, target, "transferFailed") == ([(10280 * US, 1)] if name == "OutOfOrder" else []), name)
    received_at = [t for t, _ in events(run, target, "reassembled")]
    if received:
        require(received_at[0] < events(run, source, "transferComplete")[0][0], name)
    if name in ("Bam", "Directed"):
        require(received_at == [(152116 if name == "Bam" else 2862) * US], name)

    releases = [(t * US, 8) for t in (1100, 2100, 3100, 4100)]
    require(events(run, "brake.app[0]", "packetSent") == releases, name)
    sink = "actuator.app[0]"
    actual = events(run, sink, "packetReceived")
    require(len(brakes) == 4 and actual == [(t * US, 8) for t in brakes], (name, brakes, actual))
    delays = [t - start // US for t, (start, _) in zip(brakes, releases)]
    missed = [(t * US, d * US) for t, d in zip(brakes, delays) if d > 350]
    require([(t, ps(d)) for t, d in events(run, sink, "canDeadlineMissed")] == missed, name)
    baseline = {"BrakeOnly": [218] * 4, "Bam": [404, 218, 218, 218], "Directed": [406, 482, 270, 218]}
    require(all(0 < d < 1000 for d in delays), (name, delays))
    if name in baseline:
        require(delays == baseline[name], (name, delays))
    print(run.name, "TP frames", len(frames), "reassembled at (us)", [t / US for t in received_at],
          "brake delays (us)", delays)


if __name__ == "__main__":
    (ROOT / "out").mkdir(exist_ok=True)
    base = Path(tempfile.mkdtemp(dir=ROOT / "out", prefix="communications-timing-"))
    print("Results", base, flush=True)
    directory = AUTO / "j1939"
    marker = "received " + bytes(range(20)).hex() + "\n"
    empty, bam, directed = (directory / "linux-7.0.txt").read_text().split(marker)
    peer = bam.splitlines(), directed.splitlines()
    require(not empty and list(map(len, peer)) == [4, 6], "Linux peer capture")
    for name in ("BrakeOnly", "Bam", "Directed", "TwoBlocks", "NoGrant", "Minimum", "Maximum", "OutOfOrder"):
        run = Run(base, directory, name)
        transport(run, name, base / run.name / "transport.pcap", peer)
    for name in ("SyncControl", "SyncOutage", "SyncStable"):
        run = Run(base, AUTO / "diagnostics", name, "timing.ini")
        timing(run, name != "SyncControl", name != "SyncStable")
