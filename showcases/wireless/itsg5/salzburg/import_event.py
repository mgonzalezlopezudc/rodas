# SPDX-License-Identifier: LGPL-3.0-or-later
"""Extract SIT-PET event 3236809 from the public v1.1 examples.zip."""

import csv
import gzip
import hashlib
import io
import json
import math
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

# https://doi.org/10.5281/zenodo.19231310, Steinmaßl, Rehrl & Vornberger.
EVENT = "3236809"
START = 1748789282989  # First common sample in the seven-second excerpt, UTC ms
END = 1748789289988
STEP = 0.05  # SUMO inserts the vehicles on its first step
HERE = Path(__file__).resolve().parent


def rows(archive, name):
    with archive.open(name + ".csv.gz") as source, gzip.GzipFile(fileobj=source) as raw:
        yield from csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8"))


def one(records):
    record, = records
    return record


def extract(archive):
    event = one(r for r in rows(archive, "pet_events/pet_events") if r["event_id"] == EVENT)
    mapping = one(r for r in rows(archive, "signals/scenario_signal_mapping")
                  if r["scenario_id"] == event["scenario_id"])
    group = mapping["encroaching_signal_group_id"]
    if group != mapping["priority_signal_group_id"]:
        raise ValueError("The pair does not share a signal group")
    signal = one(r for r in rows(archive, "signals/signal_states") if r["signal_group_id"] == group
                 and int(r["start_timestamp_ms"]) <= START and int(r["end_timestamp_ms"]) > END)
    if signal["signal_state"] != "green":
        raise ValueError("No continuous green for this excerpt")

    users = {event["encroaching_object_id"]: "car", event["priority_object_id"]: "rider"}
    objects = list(rows(archive, "objects/objects"))
    data = {"event": event, "signal": signal, "startMs": START, "step": STEP}
    for key, name in users.items():
        obj = one(r for r in objects if r["object_id"] == key)
        data[name] = dict(length=float(obj["length_m_static"]), width=float(obj["width_m_static"]), samples=[])

    # Linearize WGS-84 at the published conflict point. SUMO uses east and north.
    lat, lon = float(event["conflict_lat_deg"]), float(event["conflict_lon_deg"])
    phi = math.radians(lat)
    e2 = 0.0066943799901413165
    scale = 1 - e2 * math.sin(phi)**2
    east = math.radians(6378137 * math.cos(phi) / math.sqrt(scale))
    north = math.radians(6378137 * (1 - e2) / scale**1.5)
    for row in rows(archive, "tracks/tracks_2025-06-01"):
        name = users.get(row["object_id"])
        if not name or row["tracking_status"] != "TRACKING":
            continue
        t = int(row["timestamp_ms"])
        if START <= t <= END:
            x = round((float(row["lon_deg"]) - lon) * east, 4)
            y = round((float(row["lat_deg"]) - lat) * north, 4)
            data[name]["samples"].append([t - START, x, y, float(row["heading_deg"]), float(row["speed_ms"])])
    times = [s[0] for s in data["car"]["samples"]]
    if (times != sorted(set(times)) or times[0] != 0 or times[-1] != END - START or
            times != [s[0] for s in data["rider"]["samples"]]):
        raise ValueError("Expected synchronized, distinct samples covering the clip")
    return data


def write_xml(root, filename):
    ET.indent(root)
    (HERE / filename).write_text(ET.tostring(root, encoding="unicode") + "\n")


def write_inputs(data):
    net = ET.Element("net", version="1.20")
    routes = ET.Element("routes")
    lines = []
    site = [f'*.coordinateSystem.sceneLatitude = {data["event"]["conflict_lat_deg"]}deg',
            f'*.coordinateSystem.sceneLongitude = {data["event"]["conflict_lon_deg"]}deg']
    for name, role in (("car", "turning"), ("rider", "through")):
        user = data[name]
        samples = user["samples"]
        lines.append(" ".join(f"{STEP + t / 1000:.3f} {x} {y}" for t, x, y, _, _ in samples))
        points = [(s[1], s[2]) for s in samples]
        # Locate the crossing on the nearest segment, including the fraction along it.
        offsets = [0.0]
        closest = []
        for (x, y), (xx, yy) in zip(points, points[1:]):
            dx, dy = xx - x, yy - y
            length = math.hypot(dx, dy)
            f = min(1, max(0, -(x * dx + y * dy) / length**2))
            closest.append((math.hypot(x + f * dx, y + f * dy), offsets[-1] + f * length))
            offsets.append(offsets[-1] + length)
        error, crossing = min(closest)
        if error > 0.01:
            raise ValueError(f"{name} misses the conflict point by {error} m")
        user["crossing"] = round(crossing, 5)
        site.append(f"*.detector.{role}Crossing = {crossing:.5f}m")

        # Keep both users in the simulation. Only the through rider needs the long run-out.
        dx, dy = points[-1][0] - points[-6][0], points[-1][1] - points[-6][1]
        scale = (28 if name == "rider" else 10) / math.hypot(dx, dy)
        points.append((round(points[-1][0] + scale * dx, 4), round(points[-1][1] + scale * dy, 4)))
        edge = ET.SubElement(net, "edge", {"id": name, "from": name + "In", "to": name + "Out", "priority": "1"})
        ET.SubElement(edge, "lane", id=name + "_0", index="0", speed="10", width="3.2" if name == "car" else "1.5",
                      length=f"{offsets[-1] + math.dist(*points[-2:]):.5f}",
                      shape=" ".join(f"{x},{y}" for x, y in points))
        speed = str(samples[0][-1])
        ET.SubElement(routes, "vType", id=name, speedFactor="1", sigma="0", accel="2.6", decel="4.5",
                      maxSpeed=speed, length=str(user["length"]), width=str(user["width"]),
                      vClass="passenger" if name == "car" else "bicycle")
        vehicle = ET.SubElement(routes, "vehicle", id=name, type=name, depart="0", departSpeed=speed,
                                departPos=str(user["length"] / 2))
        ET.SubElement(vehicle, "route", edges=name)
    for edge in net.findall("edge"):
        shape = edge.find("lane").get("shape").split()
        for attr, point in (("from", shape[0]), ("to", shape[-1])):
            x, y = point.split(",")
            ET.SubElement(net, "junction", id=edge.get(attr), type="dead_end", x=x, y=y, intLanes="",
                          incLanes="" if attr == "from" else edge.get("id") + "_0", shape="")
    write_xml(net, "paths.net.xml")
    write_xml(routes, "pair.rou.xml")
    (HERE / "site.ini").write_text("\n".join(site) + "\n")
    (HERE / "recorded.movements").write_text("\n".join(lines) + "\n")
    (HERE / "event.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    path = Path(sys.argv[1])
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "md5").hexdigest() != "b551f5215417e71d4c76b2fcd2f5b871":
            raise SystemExit("Expected the SIT-PET v1.1 examples.zip")
    with zipfile.ZipFile(path) as archive:
        write_inputs(extract(archive))
