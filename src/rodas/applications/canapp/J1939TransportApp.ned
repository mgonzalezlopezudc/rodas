// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.canapp;

import inet.applications.contract.IApp;

// One Classical CAN transport session per run. Both endpoints configure
// the same source, destination and PDU1 parameter group. The receiver
// learns the record length from the announcement. See also ~J1939App.
simple J1939TransportApp like IApp
{
    parameters:
        @class(::inet::can::J1939TransportApp);
        @display("i=rodas/can_app");
        @lifecycleSupport;
        string interfaceTableModule = default("^.interfaceTable");
        bool sender = default(false);
        string dynamicName = default("0"); // opt-in bounded claim/reconnect experiment
        int alternateAddress = default(0x81);
        int reconnectAddress = default(0x82);
        double disconnectAt @unit(s) = default(-1s);
        double reconnectAt @unit(s) = default(-1s);
        double reconnectWait @unit(s) = default(100ms); // experimental settling interval
        @signal[dynamicAddress](type=long);
        @statistic[dynamicAddress](record=vector);
        int sourceAddress = default(0x80);
        int destinationAddress = default(0xff); // 255 selects broadcast
        int pgn = default(0xef00);
        int payloadLength @unit(B) = default(20B); // sender generates 00, 01, ..., ff, 00, ...
        string dm1Codes = default(""); // comma-separated SPN:FMI:occurrence values, version-4 encoding
        string dm1AlternateCodes = default(""); // optional equally sized alternate DM1
        bool decodeDm1 = default(false); // decode received version-4 DM1 records in the event log
        string payloadHex = default(""); // optional application bytes as hexadecimal; empty preserves the generated sequence
        string alternatePayloadHex = default(""); // alternate equal-sized payload for repeated transfers
        double repeatInterval @unit(s) = default(0s); // opt in to subsequent transfers after successful completion
        bool connectionAbort = default(false); // Send and process directed TP.CM aborts
        int receiveLimit @unit(B) = default(1785B); // Admission limit for a new directed session
        @signal[peerAbort](type=long);
        @statistic[peerAbort](record=vector);
        int blockSize = default(255); // maximum number of packets per grant
        double startTime @unit(s) = default(1ms);
        double broadcastGap @unit(s) = default(50ms); // after MAC confirmation
        double inactivityTimeout @unit(s) = default(750ms); // local watchdog
        @signal[reassembled](type=long);
        @signal[transferComplete](type=long);
        @signal[transferFailed](type=long);
        @statistic[reassembled](title="Record received"; unit=B; record=count,vector);
        @statistic[transferComplete](title="Sender completed"; unit=B; record=count,vector);
        @statistic[transferFailed](title="Timeout or invalid transfer"; record=count,vector);
    gates:
        input socketIn;
        output socketOut;
}
