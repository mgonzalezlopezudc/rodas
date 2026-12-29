# SPDX-License-Identifier: LGPL-3.0-or-later
"""Run the optional Simu5G examples and check their recorded event sequences."""

from concurrent.futures import ThreadPoolExecutor
import csv
import re
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "integrations/simu5g/examples"
METRICS = (
    "servingCell cbrRcvdPkt brakeEngaged hazardSent hazardAtRelay hazardRelayed "
    "hazardReceived denmReceived brakeCommand brakeApplied vehicleSpeed"
).split()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(directory, case, folder, *options):
    folder.mkdir()
    log = folder / f"{case}.log"
    logging = ["--cmdenv-express-mode=false"] if case in ("NrEdge", "Hybrid") and not options else []
    with log.open("w") as stream:
        result = subprocess.run(
            [ROOT / "bin/rodas", "--release", "--simu5g", "-u", "Cmdenv", "-c", case,
             "-r", "0", f"--result-dir={folder}", *logging, *options],
            cwd=EXAMPLES / directory, stdout=stream, stderr=subprocess.STDOUT,
        )
    trace = log.read_text()
    require(result.returncode == 0 and "Simulation time limit reached" in trace, trace[-2000:])
    if case in ("NrEdge", "Hybrid") and not options:
        sent, = re.findall(r"^.+?\|CellularBraking\.front\.denm\|denmSubmitted payload=([0-9a-f]+)$", trace, re.M)
        accepted, = re.findall(r"^.+?\|CellularBraking\.rear\.denm\|denmReceived payload=([0-9a-f]+)$", trace, re.M)
        require(sent == accepted, f"{case} DENM bytes changed")
    query = "type =~ vector AND (" + " OR ".join(f'name =~ "{name}:vector*"' for name in METRICS) + ")"
    output = folder / "vectors.csv"
    subprocess.run(["opp_scavetool", "export", "-F", "CSV-R", "-f", query,
                    "-o", output, folder / f"{case}-#0.vec"], check=True)
    data = {}
    with output.open() as stream:
        for row in csv.DictReader(stream):
            if row["type"] != "vector":
                continue
            require(f"Assigned runID={row['run']}\n" in trace, "Unexpected vector run")
            key = row["module"].split(".", 1)[1], row["name"].split(":")[0]
            require(key not in data, f"Duplicate vector {key}")
            data[key] = list(zip(map(float, row["vectime"].split()),
                                 map(float, row["vecvalue"].split()), strict=True))
    return data


def radio(case, folder):
    data = run("radio", case, folder)
    cells = data["ue[0].cellularNic.rrc.nrConnectionControl", "servingCell"]
    expected = [1] if case == "Stationary" else [1, 2]
    require([cell for _, cell in cells] == expected, f"{case} serving cells {cells}")
    boundary = cells[-1][0] if case == "Handover" else 3
    for receiver in ("ue[0].app[0]", "server.app[1]"):
        packets = data[receiver, "cbrRcvdPkt"]
        require(packets[0][0] < boundary < packets[-1][0], f"{case} missing traffic at {receiver}")
    print(case, cells)


def braking(case, folder, *options):
    data = run("braking", case, folder, *options)
    start, value = data["front.brake", "brakeEngaged"][0]
    require(value == 1 and start == 0.81, f"{case} lead brake")
    accepted = data["rear.denm", "denmReceived"]
    commands = data["onboard.source.app[0]", "brakeCommand"]
    applied = data["onboard.peer[1].host", "brakeApplied"]
    if case == "Control" or options:
        require(not (accepted or commands or applied), f"{case} unexpected response")
        if options:
            require(len(data["server.app[0]", "hazardAtRelay"]) == 1 and
                    not data["server.app[0]", "hazardRelayed"], "Expected a discarded uplink")
        return
    (received, size), = accepted
    (command, _), = commands
    (actuation, _), = applied
    require(size > 0 and start < received <= command < actuation, f"{case} warning and actuation order")
    speeds = data["rear.response", "vehicleSpeed"]
    require(any(t > actuation and speed < 15 for t, speed in speeds), f"{case} rear speed")
    if case != "ItsG5Only":
        relay = "mecHost.independentMecApp[0]" if case == "NrMec" else "server.app[0]"
        (sent, _), = data["ue[0].app[0]", "hazardSent"]
        (uplink, _), = data[relay, "hazardAtRelay"]
        (forwarded, _), = data[relay, "hazardRelayed"]
        (downlink, _), = data["ue[1].app[0]", "hazardReceived"]
        require(start == sent < uplink < forwarded < downlink, f"{case} cellular order")
        require(abs(forwarded - uplink - 0.001) < 1e-12, f"{case} relay delay")
        if case == "NrHandover":
            (initial, first_cell), (transfer, second_cell) = data["ue[0].cellularNic.rrc.nrConnectionControl", "servingCell"]
            require((initial, first_cell, second_cell) == (0, 1, 2) and start < transfer < uplink,
                    "Expected the lead UE to change cells between brake onset and relay ingress")
        if case == "NrCongested":
            traffic = data["ue[1].app[1]", "cbrRcvdPkt"]
            require(traffic[0][0] < start < downlink < traffic[-1][0], "Expected competing traffic")
        if case == "Hybrid":
            require(received < downlink, "Expected early acceptance before cellular arrival")
        else:
            require(received == downlink, f"{case} cellular acceptance time")
    print(case, "acceptance and actuation (ms after lead brake)", (received - start) * 1000, (actuation - start) * 1000)
    return received


def main():
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        # Each process has its own output files and embedded SUMO session.
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs = {case: pool.submit(radio, case, root / case) for case in ("Stationary", "Handover")}
            for case in ("Control", "ItsG5Only", "Hybrid", "NrMec", "NrEdge", "NrCloud", "NrHandover", "NrCongested"):
                jobs[case] = pool.submit(braking, case, root / case)
            jobs["outside"] = pool.submit(braking, "NrEdge", root / "outside", "--*.server.app[0].relevanceRadius=10m")
            jobs["expired"] = pool.submit(braking, "NrEdge", root / "expired", "--*.server.app[0].processingDelay=1100ms")
            arrivals = {case: job.result() for case, job in jobs.items()}
        require(arrivals["NrCloud"] - arrivals["NrEdge"] >= 0.035, "Expected additional round-trip delay")


if __name__ == "__main__":
    main()
