# SPDX-License-Identifier: LGPL-3.0-or-later
"""Extract the monitor's CAN frames and application events for the replay."""

import struct

CASES = ("AfterAnnouncement", "AfterSevenBytes", "AfterCompletion")


def _frames(path):
    data = path.read_bytes()
    if len(data) < 24:
        raise ValueError(f"Truncated pcap: {path}")
    endian = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">"}.get(data[:4])
    if endian is None or struct.unpack_from(endian + "I", data, 20)[0] != 227:
        raise ValueError(f"Expected a microsecond SocketCAN pcap: {path}")
    frames = []
    pos = 24
    while pos < len(data):
        if pos + 16 > len(data):
            raise ValueError("Truncated pcap record header")
        sec, usec, captured, original = struct.unpack_from(endian + "4I", data, pos)
        pos += 16
        if usec >= 1000000 or captured != 16 or original != 16 or pos + captured > len(data):
            raise ValueError("Invalid SocketCAN frame record")
        identifier, length, payload = struct.unpack_from(">IB3x8s", data, pos)
        pos += captured
        if length != 8:
            raise ValueError("Expected an eight-byte CAN frame")
        family = identifier & 0xffffff00
        address = identifier & 0xff
        sequence = None
        payload_bytes = 0
        if family == 0x98eeff00:
            kind = "claim"
            description = f"NAME {int.from_bytes(payload, 'little')} claims 0x{address:02x}"
        elif family == 0x98ecff00 and payload[0] == 0x20:
            kind = "announcement"
            description = "Broadcast announcement: 10 bytes in two packets"
        elif family == 0x98ebff00:
            sequence = payload[0]
            payload_bytes = {1: 7, 2: 3}.get(sequence, 0)
            kind = "data"
            description = f"Data packet {sequence}: {payload_bytes} record bytes"
        else:
            kind = "other"
            description = "Other CAN frame"
        frames.append(dict(time_s=sec + usec / 1e6, identifier=f"0x{identifier & 0x1fffffff:08x}",
                           data=payload.hex(), kind=kind, description=description,
                           address=address, sequence=sequence, payload_bytes=payload_bytes))
    return frames


def extract(case, vectors, folder):
    """Return captured frames and recorded events. Times are seconds, values are floats."""
    if case not in CASES:
        raise ValueError(f"Unknown case: {case}")

    def series(node, name):
        # Indexing, rather than a default, distinguishes a missing vector from zero events.
        return [list(sample) for sample in vectors[(f"TrailerShowcase.{node}.app[0]", name)]]

    source = {name: series("source", name) for name in
              ("dynamicAddress", "transferFailed", "transferComplete")}
    listeners = {node: {name: series(node, name) for name in
                        ("dynamicAddress", "transferFailed", "reassembled")}
                 for node in ("target", "second")}
    sca, = folder.glob("*.sca")
    times = {}
    for line in sca.read_text().splitlines():
        if line.startswith("par TrailerShowcase.source.app[0] "):
            _, _, name, value = line.split(maxsplit=3)
            if name in {"disconnectAt", "reconnectAt", "inactivityTimeout"}:
                times[name] = float(value.removesuffix("s"))
    return dict(case=case, disconnect_s=times["disconnectAt"], reconnect_s=times["reconnectAt"],
                timeout_s=times["inactivityTimeout"], frames=_frames(folder / "reconnect.pcap"),
                source=source, listeners=listeners)
