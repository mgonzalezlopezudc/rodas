# SPDX-License-Identifier: LGPL-3.0-or-later
"""Generate one immutable SUMO trace and offer list for all radio paths."""

import csv
import math
from pathlib import Path
import random
import subprocess
import xml.etree.ElementTree as ET

# Length per inbound road, lanes per direction, speed limit in m/s.
ROADS = {"highway": (2400, 3, 28), "urban": (1250, 2, 13),
         "rural": (4200, 1, 17), "tunnel": (2600, 2, 20)}
LOAD = (("CAM", 200), ("DENM", 300), ("CPM", 500), ("PLATOON", 100))


def write_csv(path, header, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header.split(","))
        writer.writerows(rows)


def run(folder, cmd):
    with (folder / (cmd[0] + ".log")).open("w") as log:
        subprocess.run(cmd, check=True, cwd=folder, stdout=log, stderr=subprocess.STDOUT)


def prepare(folder: Path, environment, n, seed, periods):
    folder.mkdir(parents=True)
    rng = random.Random(seed)
    length, lanes, speed = ROADS[environment]
    urban = environment == "urban"
    arms = 4 if urban else 2
    nodes = ET.Element("nodes")
    edges = ET.Element("edges")
    routes = ET.Element("routes")
    ET.SubElement(routes, "vType", id="car", sigma="0", tau="0.5", minGap="1.5",
                  maxSpeed=str(speed), speedFactor="1", length="4.5")
    points = [(0, 100), (length, 100)]
    if urban:
        points = [(0, length), (2*length, length), (length, 0), (length, 2*length), (length, length)]
    for i, (x, y) in enumerate(points):
        ET.SubElement(nodes, "node", id=str(i), x=str(x), y=str(y),
                      type="traffic_light" if i == 4 else "priority")
    for a in range(arms):
        for start, end in ([(a, 4), (4, a)] if urban else [(a, 1-a)]):
            ET.SubElement(edges, "edge", {"id": f"e{start}{end}", "from": str(start), "to": str(end),
                                          "numLanes": str(lanes), "speed": str(speed)})
        path = f"e{a}4 e4{a ^ 1}" if urban else f"e{a}{1-a}"
        ET.SubElement(routes, "route", id=str(a), edges=path)
    # Pack traffic in a platoon near the junction, or around mid-road.
    per_lane = math.ceil(n / (arms * lanes))
    gap = min(45, (length - 220) / max(1, per_lane))
    front = length - 85 if urban else (length + (per_lane - 1) * gap) / 2
    for i in range(n):
        pos = front - i // (arms * lanes) * gap + rng.uniform(-.35, .35)
        ET.SubElement(routes, "vehicle", id=str(i), type="car", route=str(i % arms),
                      depart="0", departPos=f"{pos:.3f}", departLane=str(i // arms % lanes),
                      departSpeed=str(round(.75 * speed, 2)))
    for tree, name in ((nodes, "nodes.xml"), (edges, "edges.xml"), (routes, "routes.xml")):
        ET.ElementTree(tree).write(folder / name)
    run(folder, ["netconvert", "-n", "nodes.xml", "-e", "edges.xml", "-o", "road.net.xml",
                 "--offset.disable-normalization", "true"])
    horizon = 800 + periods * 100
    run(folder, ["sumo", "-n", "road.net.xml", "-r", "routes.xml", "--seed", str(seed),
                 "--step-length", "0.1", "--end", str(horizon / 1000 + .1),
                 "--fcd-output", "positions.xml", "--collision-output", "collisions.xml"])
    samples = [[] for _ in range(n)]
    positions = []
    for step in ET.parse(folder / "positions.xml").findall("timestep"):
        time = round(float(step.get("time")) * 1000)
        cars = step.findall("vehicle")
        if len(cars) != n:
            raise ValueError(f"{folder} has {len(cars)} of {n} cars at {time} ms")
        for car in sorted(cars, key=lambda x: int(x.get("id"))):
            i = int(car.get("id"))
            x, y, v = (float(car.get(k)) for k in ("x", "y", "speed"))
            samples[i].extend((time/1000, x, y))
            positions.append((time, i, x, y, v))
    if any(len(row) != 3 * (horizon // 100 + 1) for row in samples):
        raise ValueError("Incomplete SUMO timeline")
    write_csv(folder / "mobility.csv", "time_ms,id,x_m,y_m,speed_mps", positions)
    with (folder / "motion.txt").open("w") as out:
        for row in samples:
            print(*row, file=out)
    offers = []
    for i in range(n):
        # Prefer following vehicles on the same lane. At a lane boundary
        # choose the preceding car, then a neighboring lane on that approach.
        step = arms * lanes
        peer = next(j for j in (i + step, i - step, i + arms, i - arms) if 0 <= j < n)
        phase = rng.randrange(100)
        for k in range(periods):
            kind, size = LOAD[(i + k) % len(LOAD)]
            offers.append((500 + phase + k*100, i, peer, size, kind))
    write_csv(folder / "traffic.csv", "time_ms,seq,src,dst,bytes,kind",
              ((t, seq, *fields) for seq, (t, *fields) in enumerate(sorted(offers), 1)))
