# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise the bounded NM and repeated broadcast experiments in Cmdenv."""
from pathlib import Path
import math
import re
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_communications import AUTO, Run, require


def states(run, node):
    return run.samples[node + ".app[0]", "nmState"]


def frame_ids(path):
    data = path.read_bytes()
    endian = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">"}[data[:4]]
    require(struct.unpack_from(endian + "I", data, 20)[0] == 227, path)
    frames = []
    pos = 24
    while pos < len(data):
        _, _, captured, original = struct.unpack_from(endian + "4I", data, pos)
        require(captured == original == 16, (path, pos))
        ident, length, payload = struct.unpack_from(">IB3x8s", data, pos + 16)
        frames.append((ident, length, payload))
        pos += 16 + captured
    require(pos == len(data), path)
    return frames


def check_management(base):
    for config in ("Sleep", "Held", "NoPassiveStartup", "Restart", "WholeWake", "Always"):
        run = Run(base, AUTO / "management", config)
        body, lock = states(run, "body"), states(run, "lock")
        if config == "Always":
            require(body == [(0, 0), (0, 2)] and lock == [(0, 0), (0, 2)], (body, lock))
        else:
            require(body[:3] == [(0, 0), (0.001, 1), (0.021, 2)], (config, body))
        wake = run.samples["lock.app[0]", "nmWakeIndication"]
        require(wake == [] if config == "Always" else wake and wake[0] == (0.00122, 1), (config, wake))
        if config == "Sleep":
            require(body[-3:] == [(0.03, 3), (0.041, 4), (0.051, 0)] and
                    lock[-2:] == [(0.04122, 4), (0.05122, 0)], (body, lock))
        elif config == "Always":
            require(states(run, "unrelated") == [(0, 0), (0, 2)], states(run, "unrelated"))
        elif config == "WholeWake":
            require(states(run, "unrelated")[1][1] == 1, states(run, "unrelated"))
        elif config == "Held":
            require(body[-1][1] == 2 and lock[-1][1] == 3, (body, lock))
        elif config == "NoPassiveStartup":
            require(lock == [(0, 0)] and len(wake) == 6, (lock, wake))
        else:
            require(body[-2:] == [(0.045, 1), (0.065, 2)] and
                    lock[-2:] == [(0.04522, 1), (0.06522, 3)], (body, lock))
        unlock = run.samples["body.app[0]", "unlockDelay"]
        require(unlock == ([] if config == "NoPassiveStartup" else [(0.004494, 0.003494)]), unlock)
        if config not in ("WholeWake", "Always"):
            require(states(run, "unrelated") == [(0, 0)], states(run, "unrelated"))
        frames = frame_ids(base / run.name / "management.pcap")
        ids = {frame[0] for frame in frames}
        require(0x600 in ids and ((0x601 in ids) == (config != "NoPassiveStartup")), ids)
        require((0x500, 8, b"\x01" + b"\x00" * 7) in frames, frames)
        require(((0x501, 8, b"\x01" + b"\x00" * 7) in frames) == (config != "NoPassiveStartup"), ids)
        if config in ("Sleep", "WholeWake", "Always"):
            # Illustrative logical state weights, not measured hardware power.
            seconds = {n: sum((end - start) for (start, state), end in zip(
                states(run, n), [t for t, _ in states(run, n)[1:]] + [0.1]) if state != 0)
                for n in ("body", "lock", "unrelated")}
            energy = sum(0.1 * (0.1 - value) + value for value in seconds.values())
            require(math.isclose(energy, {"Sleep": 0.12, "WholeWake": 0.165, "Always": 0.3}[config], abs_tol=1e-10), energy)
            print(config, "logical active seconds", seconds, "illustrative joules", round(energy, 8))
        print(config, "body", body, "lock", lock, "captured frames", len(frames))


def check_trailer(base):
    single = Run(base, AUTO / "trailer", "SingleDm1")
    for node in ("target", "second"):
        require(single.values(node + ".app[0]", "dm1Received") == [100], node)
        require(re.search(r"\|TrailerNetwork\." + node + r"\.app\[0\]\|.*Single DM1 lamps=0,255 dtc=100:3:1", single.log), node)
    frames = frame_ids(base / single.name / "trailer.pcap")
    require((0x98feca80, 8, bytes.fromhex("00ff64000301ffff")) in frames, frames)
    claim = Run(base, AUTO / "trailer", "Claim")
    require(claim.samples["source.app[0]", "claimedAddress"] == [(0.1, 0x82)], claim.name)
    require(claim.samples["second.app[0]", "claimedAddress"] == [(0.101, 0x80)], claim.name)
    require(claim.samples["target.app[0]", "claimedAddress"] == [(0.105586, 0x81), (0.4, 0x81)], claim.name)
    require(claim.samples["target.app[0]", "directedDelivery"] == [(0.55026, 0x82)], claim.name)
    claim.count("second.app[0]", "directedDelivery", 0)
    frames = frame_ids(base / claim.name / "trailer.pcap")
    require((0x98ef8182, 8, b"\xaa" * 8) in frames, frames)
    print("Claim: target selects 0x81, reconnects and receives directed traffic; holder of 0x80 does not")
    run = Run(base, AUTO / "trailer", "Repeated")
    payloads = ["00ff64000301c8000402", "00ff65000503c9000604"]
    for node in ("target", "second"):
        module = "TrailerNetwork." + node + ".app[0]"
        records = re.findall(r"\|" + re.escape(module) + r"\|.*J1939 reassembled ([0-9a-f]+)", run.log)
        require(records == payloads * 6, (node, records))
        decoded = re.findall(r"\|" + re.escape(module) + r"\|.*DM1 lamps=([^\n]+)", run.log)
        require(decoded == ["0,255 dtc=100:3:1 dtc=200:4:2", "0,255 dtc=101:5:3 dtc=201:6:4"] * 6, (node, decoded))
        run.count(node + ".app[0]", "reassembled", 12)
        run.count(node + ".app[0]", "transferFailed", 0)
    run.count("source.app[0]", "transferComplete", 12)
    run.count("source.app[0]", "transferFailed", 0)
    frames = frame_ids(base / run.name / "trailer.pcap")
    cm = [data for ident, length, data in frames if ident == 0x98ecff80 and length == 8]
    dt = [data for ident, length, data in frames if ident == 0x98ebff80 and length == 8]
    require(len(cm) == 13 and len(dt) == 24, (len(cm), len(dt)))
    require(all(x == bytes.fromhex("200a0002ffcaf e00".replace(" ", "")) for x in cm), cm)
    for i, payload in enumerate(payloads * 6):
        data = bytes.fromhex(payload)
        require(dt[2*i] == b"\x01" + data[:7] and dt[2*i+1] == b"\x02" + data[7:] + b"\xff"*4, i)
    run.count("actuator.app[0]", "canDeadlineMissed", 1)
    print("Repeated: 12 records at both listeners, 24 TP.DT frames, one brake deadline miss")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="rodas-management-") as temp:
        base = Path(temp)
        check_management(base)
        check_trailer(base)
