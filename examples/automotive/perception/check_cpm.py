# SPDX-License-Identifier: LGPL-3.0-or-later
"""Decode selected pedestrian CPMs with Pycrate and compare them to the SUMO samples."""
import argparse
from decimal import Decimal
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from wire_vectors import clean, compile_text, PycrateGenerator


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def check(folder, case, decoder):
    text = (folder / "run.log").read_text()
    require("Simulation time limit reached -- at t=12s" in text, case)
    walkers, vehicles = {}, {}
    emitted = {100: [], 101: []}
    for line in text.splitlines():
        if "|PedestrianCrossing." not in line:
            continue
        t, module, message = line.split("|", 2)
        ms = Decimal(t) * 1000
        if message.startswith("SUMO person sample walker "):
            walkers[ms] = list(map(float, message.split()[5:7]))
        elif message.startswith("SUMO sample observer "):
            vehicles[ms] = list(map(float, message.split()[3:6]))
        elif message.startswith("Pedestrian CPM payload="):
            raw = bytes.fromhex(message.partition("=")[2])
            decoder.from_uper(raw)
            require(decoder.to_uper() == raw, "CPM re-encoding")
            data = decoder.get_val()
            vehicle = module == "PedestrianCrossing.observer.perception"
            station = 101 if vehicle else 100
            require(data["header"] == dict(protocolVersion=2, messageId=14, stationId=station), "header")
            payload = data["payload"]
            management = payload["managementContainer"]
            require(management["referenceTime"] == 710000001234 + ms, "generation")
            containers = payload["cpmContainers"]
            ids = [c["containerId"] for c in containers]
            expected = [1 if vehicle else 2] + ([3] if len(emitted[station]) % 2 == 0 else []) + [5]
            require(ids == expected, "container selection")
            if 3 in ids:
                sensor, = containers[1]["containerData"][1]
                require(sensor["perceptionRegionShape"] == ("circular", {"radius": 700}), "radius")
            if vehicle:
                origin = vehicles[ms // 100 * 100]
                angle = containers[0]["containerData"][1]["orientationAngle"]
                require(abs(angle["value"] - origin[2]*10) <= .51, "vehicle orientation")
            else:
                origin = [58, 50]
            ref = management["referencePosition"]
            # Equatorial approximation within this 120 m scene, including E7 quantization.
            require(abs(ref["longitude"] * .01113195 - origin[0]) < .02 and
                    abs(ref["latitude"] * .01105743 - origin[1]) < .02, "report origin")
            obj, = containers[-1]["containerData"][1]["perceivedObjects"]
            kind, = obj["classification"]
            require(kind["objectClass"] == ("vruSubClass", ("pedestrian", "ordinary-pedestrian"))
                    and obj["objectId"] == 1, "pedestrian track")
            lag = 103 if case == "Shifted" else 3 if vehicle else 1
            require(obj["measurementDeltaTime"] == -lag, "measurement delta")
            measured = walkers[ms-lag]
            for i, axis in enumerate(("xCoordinate", "yCoordinate")):
                offset = obj["position"][axis]["value"]
                require(abs(offset - 100*(measured[i] - origin[i])) <= .51, (case, ms, axis))
            emitted[station].append(ms)

    sources = {"Combined": [100, 101], "Moving": [101], "RoadsideCpm": [100],
               "Blocked": [], "Shifted": [101]}[case]
    for station in emitted:
        start = 203 if case == "Shifted" else 101 if station == 100 else 103
        require(emitted[station] == (list(range(start, 12000, 500)) if station in sources else []),
                (case, station, "refresh"))
    vec, = folder.glob("*.vec")
    values, ids = {}, {}
    for line in vec.read_text().splitlines():
        match = re.match(r"vector (\d+) PedestrianCrossing\.car\.perception (received|risk|brake):vector ", line)
        if match:
            values[match[2]] = ids[match[1]] = []
        elif line and line[0].isdigit():
            index, _, time, value = line.split()
            if index in ids:
                ids[index].append((Decimal(time)*1000, int(value)))
    expected = sorted((t, source) for source in sources for t in emitted[source])
    for (sent, source), (rx, observed) in zip(expected, values["received"], strict=True):
        require(source == observed and sent < rx < sent+1, "reception")
    if sources:
        trigger = values["received"][8*len(sources)][0]
        require(values["risk"] == [(trigger, 1)] and
                values["brake"] == [(trigger, 1), (trigger+2000, 0)], "response")
    else:
        require(not values["risk"] and not values["brake"], "blocked")
    print(case, len(expected), "reports, risk", values["risk"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("standards", type=Path)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    args = parser.parse_args()
    files = [args.standards / "ETSI-ITS-CDD-v2.1.1.asn", *sorted(args.standards.glob("CPM-*-v2.1.1.asn"))]
    compile_text([clean(p.read_text(encoding="latin-1")) for p in files])
    with tempfile.TemporaryDirectory(prefix="rodas-cpm-") as tmp:
        PycrateGenerator(str(Path(tmp) / "cpm.py"))
        sys.path.insert(0, tmp)
        from cpm import CPM_PDU_Descriptions
        for case in ("Moving", "Shifted", "RoadsideCpm", "Combined", "Blocked"):
            folder = Path(tmp) / case
            folder.mkdir()
            with (folder / "run.log").open("w") as log:
                subprocess.run(["rodas", "--"+args.mode, "-u", "Cmdenv", "-f", "cpm.ini", "-c", case,
                                "-r", "0", "--result-dir="+str(folder)], cwd=HERE, stdout=log,
                               stderr=subprocess.STDOUT, check=True)
            check(folder, case, CPM_PDU_Descriptions.CollectivePerceptionMessage)


if __name__ == "__main__":
    main()
