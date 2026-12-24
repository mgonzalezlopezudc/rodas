# SPDX-License-Identifier: LGPL-3.0-or-later
"""Challenge the position checks with four independent edits of each completed trace."""

import argparse
import re
from pathlib import Path

from rodas.automotive.cam_trace import held_fixes


def check(path, sender, receiver, epoch):
    trace = path.read_text()
    fixes = held_fixes(trace, sender, receiver, epoch)
    generated, acquired = next(iter(fixes.items()))
    first = re.search(
        rf"(?m)^[0-9.]+\|{re.escape(receiver)}\.cam\|CAM payload treeId=\d+ hex=(02020000000b[0-9a-f]+)$", trace
    )
    if not first:
        raise ValueError(f"No station 11 payload in {path}")
    original = first[1]
    mark = (epoch + int(generated * 1000)) % 65536
    restamped = original[:12] + f"{mark:04x}" + original[16:]
    shifted = original[:26] + f"{int(original[26], 16) ^ 4:x}" + original[27:]
    for change, old, new, diagnostic in [
        ("time", first[0], first[0].replace(original, restamped), "disagrees with position fix"),
        ("latitude", first[0], first[0].replace(original, shifted), "disagrees with position fix"),
        ("acquisition", f"{acquired / 1000}|{sender}.position|Position fix", "removed", "Missing position fix"),
        ("reception", first[0], "", "unmatched reception"),
    ]:
        try:
            held_fixes(trace.replace(old, new, 1), sender, receiver, epoch)
        except ValueError as error:
            if diagnostic not in str(error):
                raise
            print(path, change, error)
        else:
            raise ValueError(f"{path} accepted a changed {change}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("connected", type=Path)
    parser.add_argument("merge", type=Path)
    args = parser.parse_args()
    check(args.connected / "HeldPosition.log", "ConnectedVehicle.middle", "ConnectedVehicle.rear", 710000001234)
    check(args.merge / "HeldPosition.log", "CooperativeMerge.ramp", "CooperativeMerge.main", 64000)
