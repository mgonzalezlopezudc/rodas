// SPDX-License-Identifier: LGPL-3.0-or-later

package rodas.applications.canapp;

//
// Sends one Classical CAN frame per J1939 message using a 29-bit identifier.
//
// The parameter group number (`pgn`) identifies the type of data. For an
// addressed message (PDU1), leave the low byte of `pgn` zero. The destination
// address occupies that byte in the transmitted identifier. For a global
// message (PDU2), the byte is part of the group number.
//
// @see ~CanApp
//
simple J1939App extends CanApp
{
    parameters:
        @class(::inet::can::J1939App);
        @display("i=rodas/can_app");
        int priority = default(6);
        int pgn;
        int sourceAddress;
        int destinationAddress = default(255);
        frameFormat = "ceff";
        useIsoTp = false;
}
