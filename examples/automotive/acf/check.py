# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the ACF gateway experiments and compare both CAN traces with Ethernet."""
import argparse
from decimal import Decimal
from pathlib import Path
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PS = 10**12
US = 10**6
SINGLES = [1] * 10
TIMER = [3, 3, 3, 1]
# Counts at the sender before any channel loss.
CASES = {
    "Immediate": SINGLES, "Timer": TIMER, "Size": [2] * 5, "Deadline": SINGLES,
    "HalfMillisecond": [2] * 5, "FullBatch": [10], "Competing": TIMER,
    "Switched": TIMER, "Overflow": SINGLES, "TooSmall": [], "ExtendedFd": TIMER,
    "Loss": TIMER, "Wrap": SINGLES, "Restart": [3, 3, 2], "Presentation": SINGLES,
    "ListenerRestart": SINGLES, "Duplex": SINGLES, "Before": [2], "Boundary": [1, 1],
    "After": [1, 1], "TimestampWrap": [1, 1], "WrongBus": SINGLES,
    "Capacity": SINGLES, "Padded": SINGLES, "MaximumFd": SINGLES,
}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def capture(path, link):
    buf = path.read_bytes()
    if not buf:  # INET opens empty files without writing a global header.
        return []
    require(buf[:4] == b"\xd4\xc3\xb2\xa1" and int.from_bytes(buf[20:24], "little") == link, path)
    frames = []
    pos = 24
    while pos < len(buf):
        _, _, size, original = struct.unpack_from("<IIII", buf, pos)
        pos += 16
        require(0 < size == original <= len(buf) - pos, path)
        frames.append(buf[pos:pos + size])
        pos += size
    return frames


def events(path):
    ids, samples = {}, {}
    for line in path.read_text().splitlines():
        if line.startswith("vector "):
            _, index, module, signal, columns = line.split()
            require(columns == "ETV", line)
            ids[index] = module.partition(".")[2] + "." + signal.partition(":")[0]
            samples[ids[index]] = []
        elif line and line[0].isdigit():
            index, _, time, value = line.split()
            samples[ids[index]].append((int(Decimal(time) * PS), float(value)))
    return samples


def acf_record(frame, arrival):
    identifier, size, flags = struct.unpack_from(">IBB", frame)
    data = frame[8:8 + size]
    pad = -size % 4
    bits = pad << 6 | 0x20 | (identifier >> 31) << 3 | (flags & 1) << 2 | (flags & 4) >> 1
    return struct.pack(">HBBQI", 0x204 + (size + pad) // 4, bits, 1, arrival // 1000,
                       identifier & 0x1fffffff) + data + bytes(pad)


def check_frame(frame, expected, peer, reverse=False):
    addresses = "020000000001020000000002" if reverse else "020000000002020000000001"
    require(frame[:14] == bytes.fromhex(addresses + "22f0") and
            frame[14:-4] == expected.ljust(46, b"\0"), ("Ethernet", frame.hex()))
    if peer:
        actual = subprocess.check_output([peer, "--read"], input=frame[14:14 + len(expected)])
        require(bytes.fromhex(actual.decode()) == expected, "Open1722 re-encoding")


def verify(folder, peer):
    name = folder.name
    sizes = CASES[name]
    n = 2 if name in ("Before", "Boundary", "After", "TimestampWrap") else 10
    sca, = folder.glob("*.sca")
    vec, = folder.glob("*.vec")
    log = (folder / "run.log").read_text()
    require("Simulation time limit reached" in log and "<!> Error" not in log, name)
    scalars = {}
    for line in sca.read_text().splitlines():
        if line.startswith("scalar "):
            _, module, signal, value = line.split(maxsplit=3)
            scalars[module.partition(".")[2] + "." + signal] = value
    samples = events(vec)

    def values(key):
        return [v for _, v in samples[key]]

    def times(key):
        return [t for t, _ in samples[key]]

    def scalar(key, expected):
        require(int(scalars[key]) == expected, (name, key, scalars[key], expected))

    # Each source frame has its index in byte zero. Check all data bytes.
    source = capture(folder / "source.pcap", 227)
    target = capture(folder / "target.pcap", 227)
    sent = capture(folder / "sent.pcap", 1)
    received = capture(folder / "received.pcap", 1)
    require(sent == received, (name, "Ethernet captures differ"))
    if name == "Duplex":
        reverse = bytes.fromhex("0000020008000000") + b"\xaa" * 8
        require(source.pop() == reverse and target.pop() == reverse, "reverse CAN")
        arrival, = times("listener.ingress")
        record = acf_record(reverse, arrival)
        header = struct.pack(">BBBBQIIHH", 5, 0x81, 0, 0, 2, arrival // 1000, 0, len(record), 0)
        check_frame(sent.pop(), header + record, peer, reverse=True)
        scalar("source.app[0].packetReceived:count", 1)
        scalar("talker.confirmed:count", 1)
    if name in ("Competing", "Switched"):
        rival = bytes.fromhex("0000005008000000") + b"\xaa" * 8
        require(target.count(rival) == 5, "competing CAN traffic")
        target = [frame for frame in target if frame != rival]
    can_id, length, flags = {
        "ExtendedFd": (0x81234567, 12, 5), "MaximumFd": (0x100, 64, 5), "Padded": (0x100, 3, 0)
    }.get(name, (0x100, 8, 0))
    require(len(source) == n, (name, "source count"))
    for i, frame in enumerate(source):
        header = struct.pack(">IBBxx", can_id, length, flags)
        require(frame == (header + bytes(range(i, i + length))).ljust(72 if flags else 16, b"\0"),
                (name, "source", i, frame.hex()))

    arrivals = times("talker.ingress")
    generated = times("source.app[0].packetSent")
    closed = times("talker.gateway.batchSize")
    require(len(arrivals) == len(generated) == n, (name, "ingress"))
    require(values("talker.gateway.batchSize") == sizes, (name, "aggregation"))
    seq = [(i + (254 if name == "Wrap" else 0)) % 256 for i in range(len(sizes))]
    if name == "Restart":
        seq = [0, 0, 1]
    require(values("talker.gateway.batchSequence") == seq, (name, "sequence"))
    scalar("talker.gateway.batchOverflow:count", 9 if name == "Overflow" else 0)
    scalar("talker.gateway.recordRejected:count", n if name == "TooSmall" else 0)
    scalar("talker.gateway.recordDiscarded:sum", 2 if name == "Restart" else 0)
    scalar("listener.gateway.recordDiscarded:sum", {"Capacity": 5, "ListenerRestart": 1}.get(name, 0))
    scalar("listener.gateway.batchRejected:count", n if name == "WrongBus" else 0)
    shift = {"Before": -1, "Boundary": 0, "After": 1}
    if name in shift:
        require(arrivals[1] - arrivals[0] == 400 * US + shift[name], (name, "ingress spacing"))

    # Reconstruct each TSCF payload from the input CAN capture and actual ingress times.
    indices = [i for i in range(n) if name != "Restart" or i not in (3, 4)]
    if name == "TooSmall":
        indices = []
    offset = 0
    delivered, expected_seq, wire, departures = [], [], [], []
    presentation = {"Presentation": 100, "ListenerRestart": 100, "TimestampWrap": 100, "Capacity": 600}.get(name, 0)
    for k, size in enumerate(sizes):
        group = indices[offset:offset + size]
        offset += size
        start = arrivals[group[0]]
        if name == "Size":
            end = arrivals[group[-1]]
        elif name == "Overflow" and k + 1 < n:
            end = arrivals[k + 1]
        elif name in shift:
            end = start + 400 * US
        elif name == "Deadline":
            end = start + 250 * US
        elif name == "HalfMillisecond":
            end = start + 500 * US
        elif name == "FullBatch":
            end = start + 4000 * US
        elif name in ("Timer", "Competing", "Switched", "ExtendedFd", "Loss", "Restart", "Overflow"):
            end = start + 1000 * US
        else:
            end = start
        require(closed[k] == end, (name, k, "closure", closed[k], end))
        if name == "Loss" and k == 1:
            continue
        departures.append(end)
        records = b"".join(acf_record(source[i], arrivals[i]) for i in group)
        timestamp = (end // 1000 + presentation * 1000) % (1 << 32)
        wire.append(struct.pack(">BBBBQIIHH", 5, 0x81, seq[k], 0, 1, timestamp, 0, len(records), 0) + records)
        if name == "WrongBus":
            continue
        expected_seq.append(seq[k])
        if (name == "ListenerRestart" and k == 0) or (name == "Capacity" and k % 2):
            continue
        delivered.extend(group)
    require(offset == len(indices) and len(sent) == len(wire), (name, "wire count"))
    for frame, expected in zip(sent, wire):
        check_frame(frame, expected, peer)
    require(times("talker.ethernetStart")[1:] == departures, (name, "Ethernet departure"))
    require(values("listener.gateway.batchReceived") == expected_seq, (name, "accepted sequences"))
    require(values("listener.gateway.sequenceGap") == {"Loss": [2], "Restart": [0]}.get(name, []),
            (name, "sequence gaps"))
    require(target == [source[i] for i in delivered], (name, "destination CAN"))
    require(values("listener.gateway.canSubmitted") == [can_id & 0x1fffffff] * len(delivered), name)
    submissions = times("listener.gateway.canSubmitted")
    receipts = times("target.app[0].packetReceived")
    scalar("listener.confirmed:count", len(delivered))
    scalar("target.app[0].packetReceived:count", len(delivered))
    wins = times("listener.can.mac.canArbitrationWon")
    confirmations = times("listener.confirmed")
    require(len(receipts) == len(wins) == len(confirmations) == len(delivered), name)
    for submitted, won, confirmed in zip(submissions, wins, confirmations):
        require(submitted <= won < confirmed, (name, "destination arbitration"))
    delays = []
    for i, submitted, received_at in zip(delivered, submissions, receipts):
        require(generated[i] < arrivals[i] <= submitted < received_at, (name, i, "delivery order"))
        if presentation:
            require(submitted == arrivals[i] + presentation * US, (name, i, "presentation"))
        delays.append((received_at - generated[i]) / US)
    maximum = f"{max(delays):.3f}" if delays else "-"
    late = sum(delay > 2000 for delay in delays)
    require(late == (10 if name == "FullBatch" else 0), (name, "2 ms misses", delays))
    # Forward traffic at 100 Mbit/s, including preamble, SFD and an IFG per frame.
    service = sum(len(frame) + 20 for frame in sent) * 8 / 100
    print(f"{name:18} {len(wire):2} packets  {len(target):2} updates  {late:2} late  "
          f"max {maximum} us  Ethernet {service:.2f} us")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["release", "debug"], default="release")
    parser.add_argument("--peer", type=Path, help="Open1722 reference executable")
    args = parser.parse_args()
    base = HERE.parents[2] / "out"
    base.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="acf-", dir=base))
    print("Results", root, flush=True)
    for name in CASES:
        folder = root / name
        folder.mkdir()
        with (folder / "run.log").open("w") as log:
            subprocess.run(["rodas", "--" + args.mode, "-u", "Cmdenv", "-c", name, "-r", "0",
                            "--result-dir=" + str(folder)], cwd=HERE, stdout=log, stderr=subprocess.STDOUT, check=True)
        verify(folder, args.peer.resolve() if args.peer else None)


if __name__ == "__main__":
    main()
