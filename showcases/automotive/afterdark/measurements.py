# SPDX-License-Identifier: LGPL-3.0-or-later
"""Read one run's OMNeT++ vectors, including those with no samples."""

import csv
import io
import subprocess


def vectors(directory, selection=None):
    expression = "type =~ vector"
    if selection:
        expression += f" AND ({selection})"
    export = subprocess.run(
        ["opp_scavetool", "export", "-F", "CSV-R", "-f", expression,
         "-o", "-", str(directory / "run.vec")],
        check=True, capture_output=True, text=True,
    )
    result = {}
    for row in csv.DictReader(io.StringIO(export.stdout)):
        if row["type"] == "vector":
            times = map(float, row["vectime"].split())
            values = map(float, row["vecvalue"].split())
            result[row["module"], row["name"]] = list(zip(times, values, strict=True))
    if not result:
        raise ValueError(f"No vectors in {directory} matched {expression}")
    return result
