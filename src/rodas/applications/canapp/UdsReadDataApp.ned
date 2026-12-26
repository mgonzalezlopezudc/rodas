// SPDX-License-Identifier: LGPL-3.0-or-later

package rodas.applications.canapp;

import inet.applications.contract.IApp;

//
// Models one Unified Diagnostic Services (UDS) read over ISO-TP.
//
// The client sends a ReadDataByIdentifier request (service 0x22) at
// `requestTime`. A server with the same `dataIdentifier` replies with
// one configured byte. An unknown identifier produces a negative response.
// For example, `22 12 34` requests identifier 0x1234.
//
// Use one instance per node. Set the client's `txCanId` to the server's
// `rxCanId` and reverse the pairing for the reply.
//
// @see ~IsoTp, ~CanNode
//
simple UdsReadDataApp like IApp
{
    parameters:
        @class(::inet::can::UdsReadDataApp);
        @display("i=rodas/can_app");
        bool server = default(false);
        int txCanId;
        int rxCanId;
        int dataIdentifier = default(0xF190);
        int valueByte = default(0);
        double requestTime @unit(s) = default(1s);
        @signal[packetSent](type=inet::Packet);
        @signal[packetReceived](type=inet::Packet);
    gates:
        input socketIn;
        output socketOut;
}
