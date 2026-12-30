# Flow control, address claims and diagnostic broadcasts

## Extended ISO-TP return addressing

[ExtendedFlowStatus](../../protocol/isotp/ExtendedFlowStatus.test) exercises the first byte required by the extended N_TA branch of AUTOSAR CP R24-11 CanTp §7.3.6, SWS_CanTp_00283. A receiver with room for 11 bytes responds to a 12-byte announcement with overflow. An 11-byte announcement then elicits WAIT and clear to send (CTS). At both the lower send boundary and the raw CAN peer the first data byte must be the configured return destination. Running with 0x33 and 0x77 distinguishes use of the configuration from a constant. The peer also checks base-format identifier 0x7e8.

This closes the earlier first-byte gap for those three statuses. A consecutive frame for another destination precedes successful delivery of the intended payload exactly once in 40 ms. That recovery observation remains a regression. The verified row excludes mixed addressing, other address alternatives, general concurrency and an ISO 15765-2 verdict.

## J1939

The [trailer checker](../../../examples/automotive/trailer/check_peer30.py) changes the competing NAMEs from 1 versus 2 to 256 versus 2. The second comparison exposes an implementation that compares the first transmitted byte instead of the numeric NAME. The checks cover captured extended identifiers and payloads, the target's two address observations and directed delivery at the target with none at the second receiver.

The [Linux reference](../../../examples/automotive/trailer/linux-30.txt) contains a single diagnostic frame and two ten-byte broadcasts, each split into one broadcast announcement and two data frames. All seven identifiers and payloads matched a fresh CAN_J1939 run on Linux 7.0.0-44-generic. Both simulated receivers reported SPN 524287, FMI 31 and occurrence count 127 for the single diagnostic and the two expected reassembled payloads in order. Linux transports supplied diagnostic bytes. The comparison cannot decide how SAE defines their meaning or the required timing. The J1939/21, /73 and /81 assessments remain unresolved pending the applicable text.

With the release environment loaded, run the first command for the saved comparison. The second repeats it with a new virtual CAN interface in an isolated Linux namespace where CAN_J1939 and vcan are available.

```bash
python3 examples/automotive/trailer/check_peer30.py
unshare -Urn sh -c 'ip link add vcan0 type vcan && ip link set vcan0 up && python3 examples/automotive/trailer/check_peer30.py --linux'
```
