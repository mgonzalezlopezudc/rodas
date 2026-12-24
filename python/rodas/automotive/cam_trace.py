# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check station 11 in the connected and merge HeldPosition scenarios."""

from math import floor
import re


def held_fixes(trace, sender, receiver, epoch_ms):
    """Match provider fixes to received UPER bytes and return fix times by CAM generation time."""
    fixes = {}
    sent = {}
    received = set()
    for line in trace.splitlines():
        time, _, rest = line.partition("|")
        module, _, message = rest.partition("|")
        if module == sender + ".position" and message.startswith("Position fix "):
            match = re.fullmatch(r"Position fix latitudeE7=(-?\d+) longitudeE7=(-?\d+)", message)
            if not match:
                raise ValueError(f"Malformed position fix at {time}")
            fixes[float(time)] = tuple(map(int, match.groups()))
        elif module == sender + ".cam" and message.startswith("Generated CAM "):
            match = re.match(r"Generated CAM treeId=(\d+) stationId=11 ", message)
            if not match or match[1] in sent:
                raise ValueError(f"Invalid or duplicate sender identity at {time}")
            # Sampling starts at zero and is independent of generation checks.
            acquired_ms = floor(float(time) * 1000 / 37) * 37
            if acquired_ms / 1000 not in fixes:
                raise ValueError(f"Missing position fix at {acquired_ms} ms")
            sent[match[1]] = float(time), acquired_ms, fixes[acquired_ms / 1000]
        elif module == receiver + ".cam" and message.startswith("CAM payload "):
            match = re.fullmatch(r"CAM payload treeId=(\d+) hex=([0-9a-f]+)", message)
            if not match:
                raise ValueError(f"Malformed CAM payload at {time}")
            tree = match[1]
            payload = bytes.fromhex(match[2])
            if tree not in sent and int.from_bytes(payload[2:6], "big") != 11:
                continue  # The connected scenario also has a lead vehicle.
            if tree not in sent or tree in received or payload[:6] != bytes.fromhex("02020000000b"):
                raise ValueError(f"Unexpected CAM tree or ITS header at {time}")
            received.add(tree)
            generated, acquired_ms, position = sent[tree]
            # TS 103 900 V2.3.1 CAM UPER. After the ITS header and time mark,
            # skip four flags and the eight-bit station type to get latitude and longitude.
            mark = int.from_bytes(payload[6:8], "big")
            bits = int.from_bytes(payload[8:18], "big")
            latitude = ((bits >> 37) & 0x7fffffff) - 900000000
            longitude = ((bits >> 5) & 0xffffffff) - 1800000000
            if mark != (epoch_ms + acquired_ms) % 65536 or (latitude, longitude) != position:
                raise ValueError(f"CAM tree {tree} disagrees with position fix at {acquired_ms} ms")
            if float(time) <= generated:
                raise ValueError(f"CAM tree {tree} arrived before transmission")
    if received != sent.keys() or not any(floor(t * 1000) > ms for t, ms, _ in sent.values()):
        raise ValueError("Missing delayed CAM or unmatched reception")
    return {t: ms for t, ms, _ in sent.values()}
