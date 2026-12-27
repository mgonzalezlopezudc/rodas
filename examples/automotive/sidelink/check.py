# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare warning payloads, resource use, reception and vehicle response."""
import argparse
from decimal import Decimal
from itertools import groupby
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MS = Decimal("0.001")
TIMES = [(210 + 100*i)*MS for i in range(10)]


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def vectors(folder):
    samples, ids = {}, {}
    path, = folder.glob("*.vec")
    for line in path.read_text().splitlines():
        if line.startswith("vector "):
            _, i, module, signal, _ = line.split()
            key = module.partition(".")[2] + "." + signal.partition(":")[0]
            samples[key] = ids[i] = []
        elif line and line[0].isdigit():
            i, _, time, value = line.split()
            ids[i].append((Decimal(time), Decimal(value)))
    return samples


def grid(config, v):
    source = v["pool.resource"]
    competing = config in ("Visible", "Hidden", "DriveHidden", "Seeded", "HalfDuplex")
    other = v["pool.otherResource"]
    require([t for t, _ in source] == TIMES, "source releases")
    require([t for t, _ in other] == ([110*MS] + TIMES if competing else []), "other releases")
    for stream in (source, other):
        for i, (_, resource) in enumerate(stream):
            require(resource in range(8) and resource == stream[i - i % 5][1], "reservation length")
    require(v["pool.reservation"] == source[::5], "source reservation")
    if config != "Seeded":
        # The first visible reservation excludes resource zero. While transmitting
        # on subchannel one the source cannot refresh this observation.
        expected = [1]*5 + [0]*5 if config == "Visible" else [0]*10
        require([r for _, r in source] == expected, "source selection")
        require(all(r == int(config == "HalfDuplex") for _, r in other), "rival selection")
    reference = []
    overlap = []
    ranges = v["pool.range"]
    require(len(ranges) == len(TIMES), "distance count")
    for i, (start, r) in enumerate(source):
        end = start + (2 + int(r)//2)*MS
        t, distance = ranges[i]
        require(t == end and (distance == (250 if config == "Far" else 100)
                if config != "Drive" else 100 <= distance < 110), "distance")
        rival = other[i+1][1] if competing else -1
        overlap.append((end, int(rival == r)))
        transmitting = config == "HalfDuplex" and int(rival)//2 == int(r)//2
        beyond = distance > (80 if config == "ShortRange" else 200)
        reference.append((end, 2 if transmitting else 1 if rival == r else 3 if beyond else 0))
    require(v["pool.overlap"] == overlap and v["pool.outcome"] == reference, "grid decisions")
    return [(t, i) for i, (t, result) in enumerate(reference) if result == 0]


def inspect(folder, config, baseline):
    v = vectors(folder)
    log = (folder / "run.log").read_text()
    require("Simulation time limit reached" in log, "incomplete run")

    def payloads(station, signal):
        pattern = rf"^([0-9.]+)\|RadioComparison\.{station}\.denm\|{signal} payload=([0-9a-f]+)$"
        return [(Decimal(t), bytes.fromhex(payload)) for t, payload in re.findall(pattern, log, re.M)]

    sent = payloads("front", "denmSubmitted")
    require([(t, len(p)) for t, p in sent] == [(t, 54) for t in TIMES] ==
            v["front.denm.denmSubmitted"], "offered load")
    require(sent == baseline.setdefault(config.startswith("Far"), sent), "different warning bytes")
    received = payloads("rear", "denmReceived")
    accepted = [(Decimal(t), int(i)) for t, i in re.findall(
        r"^([0-9.]+)\|RadioComparison\.rear\.denm\|Accepted DENM treeId=\d+ action=10/(\d+) ", log, re.M)]
    if config.endswith("G5"):
        require([i for _, i in accepted] == list(range(10)) and
                all(0 < t - TIMES[i] < MS for t, i in accepted), "ITS-G5 reception")
    else:
        require(accepted == grid(config, v), "grid to receiver")
    require(received == [(t, sent[i][1]) for t, i in accepted], "received bytes")
    require(v["rear.denm.denmReceived"] == [(t, 54) for t, _ in accepted], "response sizes")
    speed = v["rear.response.vehicleSpeed"]
    require([t for t, _ in speed] == [100*i*MS for i in range(1, 14)], "speed samples")
    reaction = v["rear.response.hazardReactionTriggered"]
    if config in ("Drive", "DriveG5"):
        require(reaction == [(accepted[0][0], 0)], "first response")
        require([t for t, s in speed if s < 15] == [t for t, _ in speed[3:]] and
                abs(speed[-1][1] - Decimal("10.5")) < Decimal("1e-10"), "driving response")
    else:
        require(not reaction and all(s == 15 for _, s in speed), "unexpected response")
    ids = {i for _, i in accepted}
    longest = max((len(list(group)) for lost, group in groupby(i not in ids for i in range(10))
                   if lost), default=0)
    age = (1300*MS - TIMES[max(ids)]) / MS if ids else "unknown"
    misses = 10 - sum(t - TIMES[i] <= 3*MS for t, i in accepted)
    print(folder.name, "received", len(ids), "longest loss", longest, "age ms", age,
          "misses", misses, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    args = parser.parse_args()
    base = HERE.parents[2] / "out"
    base.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=base, prefix="sidelink-"))
    print(root, flush=True)
    baseline = {}
    configs = ("Clear", "G5", "Far", "FarG5", "Visible", "Hidden", "HalfDuplex",
               "ShortRange", "Drive", "DriveG5", "DriveHidden", "Seeded")
    for config in configs:
        for seed in range(8 if config == "Seeded" else 1):
            folder = root / f"{config}-{seed}"
            folder.mkdir()
            cmd = ["rodas", "--" + args.mode, "-u", "Cmdenv", "-c", config, "-r", "0",
                   "--result-dir=" + str(folder), "--seed-set=" + str(seed)]
            with (folder / "run.log").open("w") as log:
                subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT, cwd=HERE)
            inspect(folder, config, baseline)


if __name__ == "__main__":
    main()
