# SPDX-License-Identifier: LGPL-3.0-or-later
"""Generate reference bytes with udsoncan 1.26.1 and doipclient 1.3.0.

Run in an isolated Linux network namespace with a fresh vcan0 device.
The peers exchange UDS through two kernel ISO-TP sockets. The raw socket
records the Classical CAN frames. No simulation timing is inferred.
"""
import socket
import struct
from doipclient import messages
from udsoncan import Response
from udsoncan.services import ReadDataByIdentifier as Read


def doip(message):
    body = message.pack()
    return struct.pack("!BBHI", 3, 252, message.payload_type, len(body)) + body


def endpoint(rx, tx):
    sock = socket.socket(socket.AF_CAN, socket.SOCK_DGRAM, socket.CAN_ISOTP)
    sock.settimeout(1)
    sock.bind(("vcan0", rx, tx))
    return sock


def main():
    codec = {0xF190: "17s"}
    request = Read.make_request([0xF190], codec).get_payload()
    print("activation", doip(messages.RoutingActivationRequest(0xE00, 0)).hex())
    print("diagnostic", doip(messages.DiagnosticMessage(0xE00, 0x1000, request)).hex())
    print("ack", doip(messages.DiagnosticMessagePositiveAcknowledgement(0x1000, 0xE00, 0)).hex())
    with socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW) as trace, \
            endpoint(0x7E8, 0x7E0) as client, endpoint(0x7E0, 0x7E8) as ecu:
        trace.bind(("vcan0",))
        client.send(request)
        query = ecu.recv(4096)
        ecu.send(bytes([query[0] + 0x40]) + query[1:] + b"RODAS000000000001")
        reply = client.recv(4096)
        print("reply", reply.hex())
        result = Read.interpret_response(Response.from_payload(reply), [0xF190], codec)
        print("decoded", result.service_data.values)
        trace.settimeout(0.1)
        while True:
            try:
                can_id, size, data = struct.unpack("=IB3x8s", trace.recv(16))
            except TimeoutError:
                break
            print(f"{can_id:03x}", data[:size].hex())


if __name__ == "__main__":
    main()
