# SPDX-License-Identifier: LGPL-3.0-or-later
"""Tabulate coordinator indications and states around the first sleep transition."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]


def observe(request):
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([ROOT / "bin/rodas", "--release", "-u", "Cmdenv", "-f", "distributed30.ini",
                        "-c", "Distributed", "-r", "0", f"--result-dir={folder}",
                        f"--*.body.app[0].secondRequestAt={request}ps"],
                       cwd=ROOT / "examples/automotive/management", check=True, stdout=subprocess.DEVNULL)
        lines = next(Path(folder).glob("*.vec")).read_text().splitlines()
    ids = {fields[1]: (fields[2].split(".")[1], fields[3].split(":")[0]) for line in lines
           if (fields := line.split()) and fields[0] == "vector"}
    for line in lines:
        fields = line.split()
        if fields and fields[0] in ids:
            node, name = ids[fields[0]]
            if name in ("nmCoordinatorReady", "nmState"):
                yield [request, node, name, fields[2], fields[3]]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["second_request_ps", "node", "signal", "time_s", "value"])
    for time in (44239999999, 44240000000, 44240000001):
        writer.writerows(observe(time))
