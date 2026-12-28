# SPDX-License-Identifier: LGPL-3.0-or-later
"""Extract the unlock race from the monitor capture and recorded signals."""
import struct

from measurements import vectors

CONFIGS = (
    "Always", "Full3", "Selective3", "Full4", "Selective4",
    "Full4_3", "Selective4_3", "Full4_35", "Selective4_35", "Full4_5", "Selective4_5",
    "Full5", "Selective5", "Full6", "Selective6", "Full8", "Selective8",
)


def frames(path):
    """Return monitor reception timestamps and CAN identifiers (pcap microseconds)."""
    data = path.read_bytes()
    endian = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">"}.get(data[:4])
    if endian is None or struct.unpack_from(endian + "I", data, 20)[0] != 227:
        raise ValueError(f"Expected a classic CAN pcap: {path}")
    result = []
    offset = 24
    while offset < len(data):
        sec, usec, length, original = struct.unpack_from(endian + "4I", data, offset)
        if length != 16 or original != 16 or offset + 16 + length > len(data):
            raise ValueError(f"Unexpected CAN capture record: {path}")
        ident, dlc, payload = struct.unpack_from(">IB3x8s", data, offset + 16)
        result.append((sec + usec / 1e6, ident, dlc, payload))
        offset += 16 + length
    return result


def rows(config, directory):
    samples = vectors(directory, 'name =~ "doorRequest:vector" OR name =~ "serviceConfirmation:vector" OR '
                                 'name =~ "canControllerReady:vector" OR name =~ "canRetransmissions:vector"')

    def series(module, name):
        return samples[(f"UnlockNetwork.{module}", name + ":vector")]

    request = series("trigger", "doorRequest")
    confirm = series("body.app[0]", "serviceConfirmation")
    if len(request) != 1 or request[0][1] != 42 or len(confirm) != 1 or confirm[0][1] != 42:
        raise ValueError(f"Expected exactly one request and confirmation of 42: {config}")
    request_time, confirmation_time = request[0][0], confirm[0][0]
    ready = series("lock.can[0].mac", "canControllerReady")
    ready_time = next(t for t, value in ready if value == 1)
    unrelated = series("unrelated.can[0].mac", "canControllerReady")
    retry = series("body.can[0].mac", "canRetransmissions")
    capture = frames(directory / "unlock.pcap")

    def first(ident, after, numbered=False):
        matches = [t for t, frame_id, dlc, payload in capture
                   if frame_id == ident and t >= after - 1e-6
                   and (not numbered or (dlc == 8 and payload[0] == 42))]
        if not matches:
            raise ValueError(f"Missing frame {ident:#x} in {config}")
        return matches[0]

    previous_nm = [t for t, frame_id, _, _ in capture if frame_id == 0x601 and t < request_time - 1e-6]
    fresh_nm = first(0x601, request_time)
    command = first(0x500, fresh_nm, True)
    reply = first(0x501, command, True)
    if abs(reply - confirmation_time) > 1e-6:
        raise ValueError(f"Capture and confirmation disagree: {config}")
    # The first CAN wake indication coincides with the body request in this setup.
    startup = "already awake" if ready_time == 0 else f"{(ready_time - request_time) * 1000:g}"
    mode = "always awake" if config == "Always" else ("full wake" if config.startswith("Full") else "selective wake")
    other_state = "woke" if any(value == 1 for _, value in unrelated) else "stayed asleep"
    return [{
        "Configuration": config,
        "Wake policy": mode,
        "Lock startup delay (ms)": startup,
        "Handle time (ms)": 15.0,
        "Request 42 time (ms)": round(request_time * 1000, 6),
        "Lock ready time (ms)": round(ready_time * 1000, 6),
        "Previous 0x601 completion (ms)": round(previous_nm[-1] * 1000, 3) if previous_nm else "none",
        "First fresh 0x601 completion (ms)": round(fresh_nm * 1000, 3),
        "0x500 completion (ms)": round(command * 1000, 3),
        "0x501 completion (ms)": round(reply * 1000, 3),
        "Confirmation time (ms)": round(confirmation_time * 1000, 6),
        "Handle to confirmed (ms)": round((confirmation_time - 0.015) * 1000, 6),
        "Unrelated controller": "already awake" if config == "Always" else other_state,
        "Body retries through confirmation": sum(1 for t, _ in retry if t <= confirmation_time),
    }]
