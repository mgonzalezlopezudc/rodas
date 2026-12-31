# SPDX-License-Identifier: LGPL-3.0-or-later
"""Measure concurrent transmit and receive intervals at both ends of a TSN link."""

import argparse
from decimal import Decimal

from check_tsn27 import PREFIX, run

US = Decimal("0.000001")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def check(mode, offset):
    vectors = run(mode, "tsn29", "omnetpp.ini", "Allowed",
                  [f"--*.server.app[0].source.initialProductionOffset={offset}us"])

    def interval(port, transmit, bits):
        path = PREFIX + port + ".phyLayer."
        signal = ("transmitter", "transmissionTime") if transmit else ("receiver", "receptionTime")
        (end, duration), = vectors[path + signal[0], signal[1] + ":vector"]
        require(duration * 100_000_000 == bits, (port, signal, duration))
        start = end - duration
        if transmit:
            require(vectors[path + "outboundEmitter", "outgoingPacketLengths:vector"] == [(start, bits)], port)
        else:
            require(vectors[path + "inboundEmitter", "incomingPacketLengths:vector"] == [(end, bits)], port)
        return start, end

    # 100 and 110 payload bytes plus UDP, IPv4, tagged Ethernet, FCS and preamble.
    bridge = "switch.eth[1]"
    station = "server.eth[0]"
    forward = interval(bridge, True, 1264)
    reverse = interval(station, True, 1344)
    require(reverse[0] == offset * US, "server launch time")
    for tx, rx in [(forward, interval(station, False, 1264)), (reverse, interval(bridge, False, 1344))]:
        require(rx == tuple(t + 50 * Decimal("1e-9") for t in tx), ("propagation", tx, rx))
    for node, size in (("client", 110), ("server", 100)):
        (_, received), = vectors[PREFIX + node + ".app[1].io", "packetReceived:vector(packetBytes)"]
        require(received == size, (node, received))
    overlap = min(forward[1], reverse[1]) - max(forward[0], reverse[0])
    require(overlap > 12 * US if offset == 1013 else overlap < 0, (offset, forward, reverse))
    print(f"PASS server offset {offset} us, signed overlap {overlap / US} us")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    mode = parser.parse_args().mode
    for offset in (1013, 1040):
        check(mode, offset)
