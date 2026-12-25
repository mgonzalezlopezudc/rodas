"""Rebuild the A Coruña SUMO network and INET obstacles from a local OSM extract."""

import argparse
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from pyproj import Transformer
from shapely import LineString, Polygon, box, set_precision

# Metres east and north of the municipal location of stop 526.
PROJECT = Transformer.from_crs(
    "EPSG:4326", "+proj=aeqd +lat_0=43.367657 +lon_0=-8.406388 +ellps=WGS84", always_xy=True
)
WINDOW = box(-240, -110, 90, 70)
# Surface streets only. The underground carriageway has no junction with the square.
STREETS = {
    250414447, 55199641, 167246074, 1418343312, 1418343315, 1380318688,  # Rubine and the square
    636037692, 636037696, 342388040, 39313591, 295537233, 360177006,  # Juana de Vega
    55199639, 1418343314, 762213009, 168731369, 366879170, 166979848,  # westbound and return
    1351844668, 55199622, 166709758, 32129889, 39309407, 1461655480, 1461655479,
    32129916, 342388042, 39313509, 55199630, 1433438482, 1392542692,
}
CREDIT = ("Map data © OpenStreetMap contributors, https://www.openstreetmap.org/copyright "
          "under ODbL 1.0, https://opendatacommons.org/licenses/odbl/1-0/")


def street(nodes, edges, way_id, tags, points):
    line = LineString(points).intersection(WINDOW)
    coords = [(f"{x:.2f}", f"{y:.2f}") for x, y in line.coords]
    for xy in (coords[0], coords[-1]):
        nodes.setdefault(xy, f"n{len(nodes)}")
    one_way = tags.get("oneway") == "yes"
    lanes = int(tags.get("lanes", 1))
    # A two-way street needs at least one lane in each direction in SUMO.
    for reverse in ([False] if one_way else [False, True]):
        path = coords[::-1] if reverse else coords
        ET.SubElement(edges, "edge", {
            "id": str(-way_id if reverse else way_id), "name": tags["name"],
            "from": nodes[path[0]], "to": nodes[path[-1]],
            "numLanes": str(lanes if one_way else max(1, lanes // 2)),
            "spreadType": "center" if one_way else "right",
            "speed": f'{int(tags["maxspeed"]) / 3.6:.2f}',
            "shape": " ".join(f"{x},{y}" for x, y in path),
        })


def building(environment, way_id, tags, points):
    # INET's prism intersection uses convex faces. Keep one hull per building.
    clipped = Polygon(points).intersection(WINDOW)
    hull = set_precision(clipped, 0.01).convex_hull.simplify(0.25)
    if hull.area < 1:
        return
    coords = list(hull.exterior.coords)[:-1]
    x, y = hull.envelope.centroid.coords[0]
    height = 3 * int(tags.get("building:levels", 3))
    # INET centers the input points in XY. The antenna plane is 1.5 m above the base.
    ET.SubElement(environment, "object", {
        "id": str(way_id), "position": f"center {x:.3f} {y:.3f} -1.5",
        "shape": f"prism {height} " + " ".join(f"{a:.2f} {b:.2f}" for a, b in coords),
        "material": "concrete", "fill-color": "212 224 228", "line-color": "168 187 196",
    })


def build(source):
    osm = ET.parse(source)
    positions = {n.get("id"): PROJECT.transform(float(n.get("lon")), float(n.get("lat")))
                 for n in osm.iter("node")}
    nodes = {}
    edges = ET.Element("edges")
    environment = ET.Element("environment")
    environment.append(ET.Comment(f" {CREDIT} "))
    for way in osm.iter("way"):
        way_id = int(way.get("id"))
        tags = {t.get("k"): t.get("v") for t in way.iter("tag")}
        if way_id not in STREETS and "building" not in tags:
            continue
        points = [positions[n.get("ref")] for n in way.iter("nd")]
        if way_id in STREETS:
            street(nodes, edges, way_id, tags, points)
        elif points[0] == points[-1]:
            building(environment, way_id, tags, points)

    missing = STREETS - {int(edge.get("id")) for edge in edges}
    if missing:
        raise ValueError(f"Missing OSM ways {sorted(missing)}. Check the extract and date.")
    junctions = ET.Element("nodes")
    for (x, y), name in nodes.items():
        ET.SubElement(junctions, "node", id=name, x=x, y=y)
    with tempfile.TemporaryDirectory() as tmp:
        ET.ElementTree(junctions).write(Path(tmp, "streets.nod.xml"))
        ET.ElementTree(edges).write(Path(tmp, "streets.edg.xml"))
        subprocess.run(["netconvert", "-n", "streets.nod.xml", "-e", "streets.edg.xml",
                        "--offset.disable-normalization", "--no-turnarounds", "--output.street-names",
                        "--write-metadata", "false", "-o", "coruna.net.xml"], cwd=tmp, check=True)
        network = Path(tmp, "coruna.net.xml").read_text()
    # Discard netconvert's timestamp so identical inputs give a stable diff.
    Path("coruna.net.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<!-- {CREDIT} -->\n'
                                      + network[network.index("<net "):])
    ET.indent(environment)
    Path("buildings.xml").write_text(ET.tostring(environment, encoding="unicode") + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extract", type=Path, help="Local .osm XML covering the square")
    build(parser.parse_args().extract)
