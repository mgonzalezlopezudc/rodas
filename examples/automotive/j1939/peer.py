# SPDX-License-Identifier: LGPL-3.0-or-later
"""Print Linux transport frames on a fresh isolated vcan0. No wall times are used."""
import socket
import struct


def exchange(destination):
    with socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW) as trace, \
            socket.socket(socket.AF_CAN, socket.SOCK_DGRAM, socket.CAN_J1939) as tx, \
            socket.socket(socket.AF_CAN, socket.SOCK_DGRAM, socket.CAN_J1939) as rx:
        trace.bind(("vcan0",))
        tx.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        rx.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        tx.bind(("vcan0", 0, 0x40000, 0x80))
        rx.bind(("vcan0", 0, 0xef00, 0x20))
        tx.settimeout(3)
        rx.settimeout(3)
        data = bytes(range(20))
        tx.sendto(data, ("vcan0", 0, 0xef00, destination))
        print("received", rx.recv(1785).hex())
        trace.settimeout(0.2)
        while True:
            try:
                identifier, size, payload = struct.unpack("=IB3x8s", trace.recv(16))
            except TimeoutError:
                break
            print(f"{identifier & 0x1fffffff:08x}", payload[:size].hex())


if __name__ == "__main__":
    exchange(0xff)
    exchange(0x20)
