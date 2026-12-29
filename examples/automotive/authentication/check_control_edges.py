# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check simultaneous CanNm requests and a malformed freshness reservation."""
from decimal import Decimal
from pathlib import Path
import struct
import subprocess
import tempfile

from check_autosar27 import AUTO, file_run, require


def check_combined(base, detection):
    folder = base / detection
    folder.mkdir()
    subprocess.run(["rodas", "--release", "-u", "Cmdenv", "-c", "CoordinatorWait",
                    "-r", "0", f"--result-dir={folder}", "--*.body.app[0].coordinatorSetAt=0ms",
                    "--*.body.app[0].cycleTime=50ms", "--*.body.app[0].nmTimeout=70ms",
                    "--*.body.app[0].repeatRequestAt=35ms", f"--*.lock.app[0].nodeDetection={detection}"],
                   cwd=AUTO / "management", check=True, stdout=subprocess.DEVNULL)
    data = (folder / "management.pcap").read_bytes()
    require(data[:4] == bytes.fromhex("d4c3b2a1") and int.from_bytes(data[20:24], "little") == 227, folder)
    pos = 24
    combined = []
    while pos < len(data):
        sec, us, size, original = struct.unpack_from("<IIII", data, pos)
        frame = data[pos+16:pos+16+size]
        require(len(frame) == size == original and size >= 8 + frame[4], pos)
        if int.from_bytes(frame[:4], "big") == 0x600 and frame[4] >= 2 and frame[9] & 9 == 9:
            combined.append((sec, us, frame[8:8+frame[4]].hex()))
        pos += 16 + size
    require(combined == [(0, 35240, "1019000000000000")], combined)
    path, = folder.glob("*.vec")
    ids, states = set(), []
    for line in path.read_text().splitlines():
        parts = line.split()
        if line.startswith("vector ") and parts[2].endswith(".lock.app[0]") and parts[3] == "nmState:vector":
            ids.add(parts[1])
        elif parts and parts[0] in ids:
            states.append((Decimal(parts[2]) * 1000000, int(parts[3])))
    expected = [(0, 0), (1244, 1), (21244, 3)]
    if detection == "true":
        expected.extend([(35240, 1), (55240, 3), (58240, 4), (68240, 0)])
    else:
        expected.extend([(35240, 4), (45240, 0)])
    require(states == expected, (detection, states))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as output:
        root = Path(output)
        check_combined(root, "true")
        check_combined(root, "false")
        # Unsigned stream extraction can wrap this signed token to a small positive integer.
        token = b"-18446744073709551615\n"
        fence = root / "broken.txt"
        fence.write_bytes(token)
        file_run(root, "negative", fence, error="Invalid freshness reservation file")
        require(fence.read_bytes() == token, "malformed reservation changed")
