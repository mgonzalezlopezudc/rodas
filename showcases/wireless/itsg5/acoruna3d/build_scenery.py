# SPDX-License-Identifier: LGPL-3.0-or-later
"""Build the A Coruña scenery in metres east and north of stop 526."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

from shapely import LineString, Point, Polygon, constrained_delaunay_triangles, get_parts, union_all
from shapely.affinity import translate

HERE = Path(__file__).resolve().parent
MAP = HERE.parent / "acoruna"
MODELS = HERE.parents[3] / "images/3d/automotive"
GARDEN = HERE / "garden.json"


def extract_features(path):
    # Reuse the projection and clipping bounds of the 2D showcase.
    sys.path.insert(0, str(MAP))
    from build_map import CREDIT, PROJECT, WINDOW

    osm = ET.parse(path)
    positions = {n.get("id"): PROJECT.transform(float(n.get("lon")), float(n.get("lat"))) for n in osm.iter("node")}
    features = {"credit": CREDIT}
    for item in osm.getroot():
        tags = {e.get("k"): e.get("v") for e in item.iter("tag")}
        layer = tags.get("natural") or tags.get("amenity") or tags.get("highway") or tags.get("landuse")
        if item.tag == "node" and layer in ("tree", "bench", "street_lamp", "crossing"):
            point = positions[item.get("id")]
            if WINDOW.contains(Point(point)):
                features.setdefault(layer, []).append([round(v, 2) for v in point])
        elif item.tag == "way" and layer in ("grass", "water"):
            shape = Polygon([positions[r.get("ref")] for r in item.iter("nd")])
            for polygon in get_parts(shape.intersection(WINDOW)):
                if polygon.area > 1:
                    ring = [[round(x, 2), round(y, 2)] for x, y in polygon.exterior.coords]
                    features.setdefault(layer, []).append(ring)
    return features


def shape(element):
    return [tuple(map(float, s.split(","))) for s in element.get("shape").split()]


def scenery(data):
    # The offline OSG tool reads one primitive per line. All points stay in
    # SUMO coordinates, including those used for the building shadows.
    lines = []

    def add(kind, *numbers):
        lines.append(kind + " " + " ".join(f"{v:.4f}" for v in numbers))

    def area(kind, polygon):
        for triangle in constrained_delaunay_triangles(polygon).geoms:
            add(kind, *(v for xy in list(triangle.exterior.coords)[:3] for v in xy))

    # A thin surface below the SUMO lanes fills small gaps at junctions.
    # Place kerbs along the merged outlines, leaving the lane paint visible.
    net = ET.parse(MAP / "coruna.net.xml")
    edges = [e for e in net.iter("lane") if not e.get("id").startswith(":")]
    lanes = [LineString(shape(e)) for e in edges]
    surfaces = [line.buffer(float(edge.get("width", "3.2")) / 2 + .01, cap_style="flat")
                for edge, line in zip(edges, lanes)]
    for junction in net.iter("junction"):
        if junction.get("shape") and len(shape(junction)) >= 3:
            surfaces.append(Polygon(shape(junction)).buffer(0))
    road = union_all(surfaces).buffer(1.25).buffer(-1.22).simplify(.08)
    area("asphalt", road)
    for part in get_parts(road):
        for edge in [part.exterior, *part.interiors]:
            for a, b in zip(edge.coords, list(edge.coords)[1:]):
                add("kerb", *a, *b)

    # Orient stripes across the nearest lane at each mapped crossing.
    for xy in data["crossing"]:
        point = Point(xy)
        if point.distance(road) > 0.6:
            continue
        lane = min(lanes, key=point.distance)
        d = lane.project(point)
        a = lane.interpolate(max(0, d - 1))
        b = lane.interpolate(d + 1)
        if b.distance(a) < .1:
            continue
        dx, dy = (b.x - a.x) / b.distance(a), (b.y - a.y) / b.distance(a)
        for i in range(-10, 11):
            middle = Point(xy[0] + dy * i * .86, xy[1] - dx * i * .86)
            if road.contains(middle) and road.boundary.distance(middle) > .27:
                add("stripe", middle.x, middle.y, dx, dy)

    shadows = []
    for building in ET.parse(MAP / "buildings.xml").iter("object"):
        prism = building.get("shape").split()
        height = float(prism[1])
        points = list(zip(map(float, prism[2::2]), map(float, prism[3::2])))
        # The low building at Praza de Pontevedra 24 has a distinctive curved end.
        kind = "kiosk" if building.get("id") == "761852918" else "block"
        add(kind, height, *(v for xy in points for v in xy))
        polygon = Polygon(points)
        shadows.append(polygon.union(translate(polygon, -.31 * height, .24 * height)).convex_hull)
    area("shadow", union_all(shadows).simplify(.05))
    for path in data["grass"]:
        area("grass", Polygon(path).difference(road.buffer(.25)))
    for kind in ("tree", "street_lamp", "bench"):
        for x, y in data[kind]:
            if road.distance(Point(x, y)) > .25:
                add(kind, x, y)
    for ring in data["water"]:
        pond = Polygon(ring)
        add("fountain", pond.centroid.x, pond.centroid.y, math.sqrt(pond.area / math.pi))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--osm", type=Path, help="refresh garden.json from the original square.osm extract")
    args = parser.parse_args()
    if args.osm:
        features = extract_features(args.osm)
        GARDEN.write_text(json.dumps(features, ensure_ascii=False, indent=2) + "\n")
    geometry = scenery(json.loads(GARDEN.read_text()))
    with tempfile.TemporaryDirectory() as work:
        tool = Path(work) / "generate_coruna"
        subprocess.run(["c++", "-std=c++17", "-O1", str(MODELS / "generate_coruna.cc"), "-o", str(tool),
                        "-losgDB", "-losg", "-lOpenThreads"], check=True)
        subprocess.run([tool], input=geometry, text=True, cwd=MODELS, check=True)


if __name__ == "__main__":
    main()
