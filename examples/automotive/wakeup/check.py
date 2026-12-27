# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check a LIN wake pulse, door response, and numbered CAN unlock."""
from pathlib import Path
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_communications import AUTO, Run, require

with tempfile.TemporaryDirectory(prefix="rodas-wakeup-") as temp:
    base = Path(temp)
    for config in ("Door", "NoDoor"):
        run = Run(base, AUTO / "wakeup", config)
        require(run.samples["lin", "linWake"] == [(0.01525, 1)], config)
        require(run.samples["lin", "linSleeping"] == [(0.006458333333, 1), (0.01525, 0)], config)
        request = run.samples["trigger", "doorRequest"]
        unlock = run.samples["body.app[0]", "unlockDelay"]
        require(request == ([(0.020583333333, 42)] if config == "Door" else []), request)
        require(unlock == ([(0.024075333333, 0.003492)] if config == "Door" else []), unlock)
        data = (base / run.name / "wakeup.pcap").read_bytes()
        if not data:
            require(config == "NoDoor", config)
            print(config, "no request or captured command")
            continue
        endian = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">"}[data[:4]]
        require(struct.unpack_from(endian + "I", data, 20)[0] == 227, config)
        frames = []
        pos = 24
        while pos < len(data):
            _, _, length, original = struct.unpack_from(endian + "4I", data, pos)
            require(length == original == 16, pos)
            frames.append(struct.unpack_from(">IB3x8s", data, pos + 16))
            pos += 16 + length
        require(pos == len(data), pos)
        for ident in (0x500, 0x501):
            require([f for f in frames if f[0] == ident] == ([(ident, 8, b"\x2a" + b"\0" * 7)] if config == "Door" else []), (config, ident))
        print(config, "wake", 0.01525, "request", request, "confirmation", unlock)
