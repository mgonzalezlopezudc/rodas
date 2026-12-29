# SPDX-License-Identifier: LGPL-3.0-or-later
"""Collect PC5 timing, link and delivery observations from two live models."""

import argparse
import csv
import json
from math import log10
import os
from pathlib import Path
import re
import subprocess

from paired import reference, simulate


def timings(paired, candidates):
    offsets_by_bitmap = {}
    with paired.open() as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        if not row["data_slot"] or row["selector"] != "RODAS":
            continue
        data = int(row["data_slot"])
        bitmap = row["bitmap"]
        period = int(row["case"].rsplit("-", 1)[1])
        gap = 2
        if bitmap not in offsets_by_bitmap:
            # These fixtures have no unavailable slots and no bitmap remainder.
            if 10240 % len(bitmap):
                raise ValueError(f"Unsupported timing fixture bitmap {bitmap}")
            offsets_by_bitmap[bitmap] = [slot for slot in range(10240) if bitmap[slot % len(bitmap)] == "1"]
        offsets = offsets_by_bitmap[bitmap]
        earliest = offsets.index(data) + gap
        clause_slot = offsets[next(index for index in range(earliest, len(offsets)) if index % period == 0)]
        slot = int(row["feedback_slot"])
        if clause_slot != slot:
            raise ValueError(f"{row['case']}: slot {slot} differs from TS expectation {clause_slot}")
        kind, native_slot = reference(candidates, [f"{bitmap} {data} 2 12 50 1 -80 3",
                                                   f"profile 0 20 {period} {gap}" + " -80" * 64])[0]
        if kind != "feedback":
            raise ValueError(f"Unexpected native output {kind}")
        yield dict(bitmap=bitmap, period=period, data_slot=data, ts_slot=clause_slot,
                   rodas_slot=slot, lena_slot=int(native_slot))


def rodas(folder, name, data_threshold, feedback_threshold=-4, block=96, transmit_power=20):
    events = simulate(folder, name, "Pc5Harq", dict(poolBitmap='"1"', sourcePreference=0,
                      dataSinrDb=data_threshold, feedbackSinrDb=feedback_threshold,
                      transportBlockBytes=block, transmitPowerDbm=transmit_power))
    run = folder / name
    log = (run / "run.log").read_text()
    sent, = re.findall(r"\|CellularBraking\.front\.denm\|denmSubmitted payload=([0-9a-f]+)$", log, re.M)
    accepted = re.findall(r"^([^|]+)\|CellularBraking\.rear\.denm\|denmReceived payload=([0-9a-f]+)$", log, re.M)
    if any(received != sent for _, received in accepted):
        raise ValueError(f"{name}: submitted and accepted DENM differ")
    vector_file = run / "vehicle.csv"
    subprocess.run(["opp_scavetool", "export", "-F", "CSV-R", "-f",
                    'type =~ vector AND (name =~ "brakeApplied:vector*" OR name =~ "brakeCommand:vector*")',
                    "-o", vector_file, run / "Pc5Harq-#0.vec"], check=True, stdout=subprocess.DEVNULL)
    with vector_file.open() as stream:
        brake = {row["name"].split(":")[0]: list(map(float, row["vectime"].split()))
                 for row in csv.DictReader(stream) if row["type"] == "vector"}
    target_rx = [row for row, _ in events["receive"] if row["rx"] == "destination"]
    return dict(case=name, data_threshold_db=data_threshold, feedback_threshold_db=feedback_threshold,
                tx_power_dbm=transmit_power, block_bytes=block, submitted_bytes=len(bytes.fromhex(sent)),
                data_slots=[int(row["physical"]) for row, _ in events["attempt"]],
                data_decoded=[int(row["data"]) for row in target_rx],
                combined_sinr_db=[float(row["combinedSinrDb"]) for row in target_rx],
                feedback_slots=[int(row["physical"]) for row, _ in events["feedback"]],
                feedback_sent=[int(row["sent"]) for row, _ in events["feedback"]],
                feedback_received=[int(row["received"]) for row, _ in events["feedback"]],
                dropped=[row["reason"] for row, _ in events["drop"]],
                accepted_seconds=[float(time) for time, _ in accepted], brake=brake), events


def lena(binary, folder, distance):
    log = subprocess.check_output([binary, "--castType=unicast", "--numerologyBwpSl=0",
                                   "--slSubchannelSize=10", "--psfchPeriod=2", "--writeTraces=false",
                                   "--numPackets=3", f"--interUeDistance={distance}"], cwd=folder,
                                  text=True, stderr=subprocess.STDOUT,
                                  env=os.environ | {"NS_LOG": "NrSlUeMacHarq=level_info|prefix_time:"
                                                               "NrSlSpectrumPhy=level_debug|prefix_time"})
    (folder / f"lena-{distance}.log").write_text(log)
    tx, = re.findall(r"^Total Tx packets = (\d+)$", log, re.M)
    rx, = re.findall(r"^Total Rx packets = (\d+)$", log, re.M)
    return dict(distance_m=distance, application_tx=int(tx), application_rx=int(rx),
                feedback=re.findall(r"(Positive|Negative) feedback for dstL2Id 224", log),
                data_rv=[int(rv) for rv in re.findall(r"(?:rv from MAC: |Reset SL process: .* rv )(\d+)", log)],
                tbler=[float(t) for t in re.findall(r"Decoding TB; .* TBLER (\S+)", log)],
                sinr_db=sorted({float(s) for s in re.findall(r"Decoding TB; .* sinr\(dB\) (\S+)", log)}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("paired", "candidates", "link", "example", "folder"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    folder = args.folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    timing = list(timings(args.paired, args.candidates.resolve()))
    cases = [rodas(folder, "rodas-ack", 2), rodas(folder, "rodas-recovered", 39),
             rodas(folder, "rodas-nack", 100), rodas(folder, "rodas-missed-ack", 2, 100),
             rodas(folder, "rodas-block61", 2, block=61), rodas(folder, "rodas-block62", 2, block=62)]
    native = [lena(args.example.resolve(), folder, distance) for distance in (100, 10000, 20000)]
    powers, sizes, errors = [], [], []
    observed = {float(row["distanceM"]): float(row["sinrDb"]) - 105
                for row, _ in cases[0][1]["receive"]}
    for line in subprocess.check_output([args.link.resolve()], text=True).splitlines():
        kind, *fields = line.split()
        if kind == "power":
            distance, power = map(float, fields)
            powers.append(dict(distance_m=distance, ns3_dbm=power, rodas_dbm=observed.get(distance)))
        elif kind == "tbs":
            psfch, mcs, width, size = map(int, fields)
            sizes.append(dict(psfch=bool(psfch), mcs=mcs, subchannels=width, bytes=size))
        elif kind == "error":
            sinr, sci1, sci2, one, two = map(float, fields)
            errors.append(dict(sinr_db=sinr, sci1=sci1, sci2=sci2, lena_failure=[one, two],
                               rodas_failure=[int(sinr < 2), int(sinr + 10 * log10(2) < 2)]))
    native_power_at_100_m, = [entry["ns3_dbm"] for entry in powers if entry["distance_m"] == 100]
    for native_case in native[1:]:
        sinr, = native_case["sinr_db"]
        # Match the per-attempt SINR by reducing RODAS power at a fixed 100 m.
        transmit_power = 20 + sinr - (native_power_at_100_m + 105)
        cases.append(rodas(folder, f"rodas-sinr-{sinr}", 2, transmit_power=transmit_power))
    print(json.dumps(dict(timing=timing, power=powers, transport_blocks=sizes,
                          decode=errors, rodas=[row for row, _ in cases], lena=native), indent=2))


if __name__ == "__main__":
    main()
