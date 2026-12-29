# SPDX-License-Identifier: LGPL-3.0-or-later
"""Record Linux ISO-TP receiver behavior on a private vcan0 interface."""
import csv
import platform
import socket
import struct
import sys
import time


def exchange(mode, fd, interruption):
    dl = 12 if fd else 8
    prefix = b"" if mode == "normal" else b"\x55"
    length = 2 * dl - 2 * len(prefix)
    with socket.socket(socket.AF_CAN, socket.SOCK_DGRAM, socket.CAN_ISOTP) as rx, \
            socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW) as raw:
        # linux/can/isotp.h. Require length and content checks on padded frames.
        flags = 0x04 | 0x08 | 0x10 | 0x20
        if prefix:
            flags |= 0x02 | 0x200
        tx_address = 0x33 if mode == "extended" else 0x55
        rx.setsockopt(106, 1, struct.pack("=IIBBBB", flags, 0, tx_address, 0xcc, 0xcc, 0x55))
        if fd:
            rx.setsockopt(106, 5, bytes([72, dl, 0]))
            raw.setsockopt(socket.SOL_CAN_RAW, socket.CAN_RAW_FD_FRAMES, 1)
        rx.bind(("vcan0", 0x7e0, 0x7e8))
        raw.bind(("vcan0",))
        rx.settimeout(0.1)
        raw.settimeout(0.02)
        frames = []

        def send(body, size, filler=0, address=prefix):
            data = (address + bytes(body)).ljust(size, bytes([filler]))
            raw.send(struct.pack("=IB3x", 0x7e0, size) + data.ljust(64 if fd else 8, b"\0"))
            frames.append(data.hex())
            time.sleep(0.003)

        send([0x10, length], dl, 0x11)
        if interruption in ("truncated", "combined"):
            send([0x10, 0, 0, 0], 4 + len(prefix))
        if interruption in ("escape", "combined"):
            send([0x10, 0, 0, 0, 0, length], dl, 0x99)
        if interruption in ("small", "combined"):
            send([0x10, 5], dl, 0x99)
        if prefix and interruption == "combined":
            send([0x21], dl, 0x99, b"\x56")
        if interruption in ("short", "combined"):
            send([0x21], 8 if fd else 7, 0x99)
        send([0x21], dl, 0x22)
        if interruption in ("unpadded", "combined"):
            send([0x22, 1, 2, 3], 4 + len(prefix))
        send([0x22, 4, 5, 6], 8, 0xcc)
        try:
            result = rx.recv(4096).hex()
        except TimeoutError:
            result = "no delivery within 100 ms"
        except OSError as error:
            result = error.strerror
        replies = []
        while True:
            try:
                reply = raw.recv(72)
            except TimeoutError:
                break
            replies.append(f"{int.from_bytes(reply[:4], sys.byteorder):x}:" + reply[8:8 + reply[4]].hex())
        return " ".join(frames), " ".join(replies), result


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["kernel", "prefix", "link_bytes", "stimulus", "frames", "replies", "result"])
    for mode in ("normal", "extended", "mixed"):
        for fd in (False, True):
            for case in ("clean", "truncated", "escape", "small", "short", "unpadded", "combined"):
                writer.writerow([platform.release(), mode, 12 if fd else 8, case, *exchange(mode, fd, case)])
