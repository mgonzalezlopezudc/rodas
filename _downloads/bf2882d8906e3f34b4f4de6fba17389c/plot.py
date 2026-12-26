# SPDX-License-Identifier: LGPL-3.0-or-later
"""Draw the recording and speed-sample diagrams from the excerpt and three run-0 vector files."""

import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from omnetpp.scave import results

HERE = Path(__file__).resolve().parent
BLUE, ORANGE, TEAL = "#1269bc", "#bd5008", "#007769"
INK, MUTED, GRID = "#153549", "#496473", "#cddce2"


def add(svg, tag, **attrs):
    return ET.SubElement(svg, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})


def chart(height, title):
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox=f"0 0 960 {height}",
                     width="960", height=str(height), role="img", fill=INK,
                     style="font-family:DejaVu Sans,sans-serif;font-size:19px")
    add(svg, "title").text = title
    add(svg, "rect", width=960, height=height, rx=12, fill="#f3f7f9")
    return svg


def label(svg, x, y, text, color=INK, anchor="middle", weight=400):
    add(svg, "text", x=x, y=y, text_anchor=anchor, fill=color, font_weight=weight).text = text


def line(svg, x1, y1, x2, y2, color=GRID, width=1):
    add(svg, "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=color, stroke_width=width)


def save(svg, filename):
    ET.indent(svg)
    ET.ElementTree(svg).write(HERE / "media" / filename, encoding="unicode")


def recording():
    data = json.loads((HERE.parent / "event.json").read_text())
    svg = chart(468, "SIT-PET event 3236809. Speed estimates and time in the shared area.")
    label(svg, 26, 35, "Recorded speed (km/h)", anchor="start", weight=700)
    for i, (name, color) in enumerate([("Car", BLUE), ("Rider", ORANGE)]):
        x = 672 + 135 * i
        line(svg, x, 28, x+35, 28, color, 5)
        label(svg, x+45, 35, name, color, "start", 700)
    for v in (0, 5, 10, 15, 20, 25):
        y = 282 - 8*v
        line(svg, 90, y, 916, y)
        label(svg, 68, y+7, str(v), MUTED, "end")
    for t in range(8):
        x = 90 + t*118
        line(svg, x, 65, x, 382)
        label(svg, x, 408, str(t), MUTED)
    for name, color, role in (("car", BLUE, "encroaching"), ("rider", ORANGE, "priority")):
        points = " ".join(f"{90 + ms*0.118:.1f},{282 - 8*speed*3.6:.1f}"
                          for ms, _, _, _, speed in data[name]["samples"])
        add(svg, "polyline", points=points, fill="none", stroke=color, stroke_width=5, stroke_linejoin="round")
        left, right = [round(90 + 0.118*(int(data["event"][f"ts_{key}_{role}_ms"]) - data["startMs"]), 2)
                       for key in ("enter", "leave")]
        add(svg, "rect", x=left, y=303, width=round(right-left, 2), height=38, rx=4, fill=color)
        label(svg, (left+right)/2, 329, name.title(), "white", weight=700)
    label(svg, 90, 329, "In the shared area", anchor="start", weight=700)
    left, right = [90 + 0.118*(int(data["event"][key]) - data["startMs"])
                   for key in ("ts_leave_encroaching_ms", "ts_enter_priority_ms")]
    add(svg, "path", d=f"M{left:.1f} 343 V355 H{right:.1f} V343", stroke=INK, fill="none", stroke_width=2)
    label(svg, (left+right)/2, 379, data["event"]["pet_s"] + " s", weight=700)
    label(svg, 503, 447, "Seconds since the first observation", weight=700)
    save(svg, "salzburg-recording.svg")


def rider_reports():
    player = (HERE / "replay.html").read_text()
    marker = '<script id="salzburg-data" type="application/json">'
    runs = json.loads(player.split(marker)[1].split("</script>")[0])["runs"]
    svg = chart(386, "Next report after the roadside alarm and the car's distance short at 2.95 seconds")
    label(svg, 26, 40, "Report interval", anchor="start", weight=700)
    label(svg, 520, 40, "Submission time (s)", weight=700)
    label(svg, 927, 40, "Car stops", anchor="end", weight=700)

    def x(t):
        return round(200 + (t - 0.65) * 950, 1)

    for tick in range(65, 126, 10):
        pos = x(tick / 100)
        line(svg, pos, 93, pos, 301)
        label(svg, pos, 80, f"{tick/100:.2f}", MUTED)
    reference = x(runs["Onboard"]["events"]["send"])
    line(svg, reference, 90, reference, 306, BLUE, 3)
    for i, (case, period) in enumerate([("D2D", 100), ("D2D200", 200), ("D2D500", 500)]):
        run = runs[case]
        y = 131 + i*74
        label(svg, 26, y+7, f"{period} ms", anchor="start", weight=700)
        line(svg, x(0.65), y, x(1.25), y, GRID, 2)
        line(svg, reference, y, x(run["events"]["fix"]), y, ORANGE, 5)
        for t, _ in run["reports"]:
            if 0.65 <= t <= 1.25:
                add(svg, "circle", cx=x(t), cy=y, r=8, fill=ORANGE if t == run["events"]["fix"] else "white",
                    stroke=ORANGE, stroke_width=3)
        label(svg, 927, y+7, f'{run["motion"][58][0]:.2f} m short', TEAL, "end", 700)
    add(svg, "circle", cx=34, cy=348, r=8, fill="white", stroke=ORANGE, stroke_width=3)
    label(svg, 54, 355, "Rider VAM", anchor="start")
    line(svg, 209, 334, 209, 362, BLUE, 3)
    label(svg, 227, 355, "Roadside alarm at 0.90 s", anchor="start")
    line(svg, 552, 348, 598, 348, ORANGE, 5)
    add(svg, "circle", cx=598, cy=348, r=8, fill=ORANGE)
    label(svg, 620, 355, "Wait for the next rider VAM", anchor="start")
    save(svg, "salzburg-vam.svg")


def samples(inputs):
    results.set_inputs(inputs)
    vectors = results.get_vectors('name =~ "turningSpeed:vector" OR name =~ "brakeApplied:vector" OR '
                                  'name =~ "hazardReactionTriggered:vector"', include_attrs=True, include_runattrs=True)
    svg = chart(392, "Stop request, next SUMO step and first lower speed for three configurations, run 0.")
    label(svg, 26, 35, "Simulation time (s)", anchor="start", weight=700)
    for tick in range(900, 1151, 50):
        x = 215 + (tick - 900)*2.8
        label(svg, x, 78, f"{tick/1000:.2f}", MUTED)
        line(svg, x, 90, x, 319)
    for i, case in enumerate(("Direct", "Onboard", "Delayed")):
        y = 131 + 78*i
        selected = vectors[vectors.configname == case]
        speed, = selected[selected["name"] == "turningSpeed:vector"].itertuples()
        command, = selected[(selected["name"] != "turningSpeed:vector") &
                            selected.vectime.map(len).gt(0)].itertuples()
        request, = command.vectime
        step = next(t for t in speed.vectime if t > request)
        slower = next(t for t, v in zip(speed.vectime, speed.vecvalue) if v < speed.vecvalue[0] - 1e-8)
        x, u, v = [round(215 + (t - 0.9)*2800, 1) for t in (request, step, slower)]
        label(svg, 26, y+7, case, anchor="start", weight=700)
        line(svg, x, y, u, y, BLUE, 4)
        line(svg, u, y, v, y, TEAL, 4)
        add(svg, "circle", cx=x, cy=y, r=8, fill=BLUE)
        add(svg, "rect", x=u-7, y=y-7, width=14, height=14, fill=INK)
        add(svg, "path", d=f"M{v} {y-11} l11 11 -11 11 -11 -11Z", fill=TEAL)
        label(svg, x+12, y-15, f"{request:.6f}", BLUE, "start")
        label(svg, v+19, y+7, f"{slower:.2f} s", TEAL, "start", 700)
    add(svg, "circle", cx=36, cy=354, r=8, fill=BLUE)
    label(svg, 56, 361, "Stop request", anchor="start")
    add(svg, "rect", x=299, y=347, width=14, height=14, fill=INK)
    label(svg, 325, 361, "Next SUMO step", anchor="start")
    add(svg, "path", d="M629 343 l11 11 -11 11 -11 -11Z", fill=TEAL)
    label(svg, 650, 361, "First lower speed sample", anchor="start")
    save(svg, "salzburg-steps.svg")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vectors", nargs=3, help="Direct, Onboard and Delayed .vec paths")
    args = parser.parse_args()
    recording()
    rider_reports()
    samples(args.vectors)
