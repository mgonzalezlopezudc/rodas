# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check opt-in NM confirmations and multicast on the example networks."""
from pathlib import Path
import sys
import struct
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_communications import AUTO, Run, require


def udp_multicast_payloads(path):
    data = path.read_bytes()
    order = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">"}[data[:4]]
    require(struct.unpack_from(order + "I", data, 20)[0] == 1, "expected Ethernet pcap")
    pos, payloads = 24, []
    while pos < len(data):
        _, _, captured, original = struct.unpack_from(order + "IIII", data, pos)
        require(captured == original, "truncated frame")
        frame = data[pos + 16:pos + 16 + captured]
        if len(frame) >= 42 and frame[12:14] == b"\x08\x00":
            ip = frame[14:]
            ihl = (ip[0] & 15) * 4
            if ip[9] == 17 and ip[16:20] == bytes([224, 0, 0, 100]):
                udp = ip[ihl:]
                if struct.unpack_from(">H", udp, 2)[0] == 30490:
                    size = struct.unpack_from(">H", udp, 4)[0]
                    payloads.append(udp[8:size])
        pos += 16 + captured
    require(pos == len(data), "incomplete pcap")
    return payloads


def main():
    with tempfile.TemporaryDirectory(prefix="rodas-nm-next-") as temp:
        base = Path(temp)
        confirmed = Run(base, AUTO / "management", "ConfirmedNm")
        require(len(confirmed.values("body.app[0]", "nmTxConfirmed")) == 9, "missing CAN confirmations")
        require(not confirmed.values("body.app[0]", "nmTxTimeout"), "unexpected CAN confirmation timeout")
        missing = Run(base, AUTO / "management", "UnconfirmedNm")
        require(not missing.values("body.app[0]", "nmTxConfirmed"), "unacknowledged CAN frame confirmed")
        require(len(missing.values("body.app[0]", "nmTxTimeout")) == 9, "missing CAN confirmation timeout")
        coordinator = Run(base, AUTO / "management", "CoordinatorReady")
        transitions = coordinator.samples["lock.app[0]", "nmCoordinatorReady"]
        require(len(transitions) == 2 and transitions[0][1] == 1 and transitions[1][1] == 0 and
                .024 <= transitions[0][0] < .027 and .027 <= transitions[1][0] < .030, transitions)
        multicast = Run(base, AUTO / "recovery", "UdpMulticast")
        peer = multicast.values("peer.app[0]", "udpState")
        require(1 in peer, ("multicast receiver did not enter repeat", peer))
        require(len(multicast.values("gateway.app[0]", "udpSent")) > 0, "multicast sender did not transmit")
        payloads = udp_multicast_payloads(base / multicast.name / "udp-nm.pcap")
        require(any(len(p) == 8 and p[0] == 16 for p in payloads), payloads)
        print("CAN confirmation, timeout, coordinator transitions and multicast destination observed")


if __name__ == "__main__":
    main()
