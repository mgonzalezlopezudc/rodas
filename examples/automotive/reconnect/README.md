# NAME reassignment and interrupted broadcast transport

Run `python3 examples/automotive/reconnect/check.py` after activating `setenv`
and building release. A single CAN application on each transport endpoint
handles both address claims and J1939 transport frames. NAME 2 initially claims
`0x80`. NAME 1 challenges that address, so NAME 2 selects `0x81`. Both listeners
associate NAME 2 with the new source address. Two different two-DTC records
then reach both listeners. A third broadcast is interrupted after its first data
frame at 215 ms. The listeners discard it on their 30 ms inactivity timeouts.
At 300 ms NAME 2 reconnects and claims `0x82`. After an illustrative 100 ms
settling interval, both listeners accept two new complete records. The passive
monitor's SocketCAN capture checks claim bytes, BAM announcements, data bytes
and final padding for both addresses.

This is an opt-in bounded experiment, not full J1939-81 address management.
The reconnect address is configured rather than discovered, 100 ms is an
experimental timing choice, and there is no exhaustive address search, cannot-
claim behavior, NAME authentication, peer expiry, directed transfer or dynamic
receiver address. Logical disconnection stops the application while the wired
CAN controller remains active. To avoid releasing a stale queued frame, the
experiment rejects an interruption or conflict while a transport frame is
queued or in flight. It therefore demonstrates interruption between frames,
not power loss during a physical frame or arbitrary queue cancellation. The
final 500 ms capture also includes the beginning of a later transfer. The test
checks byte agreement and simulation timing, not an independent J1939-73 or
J1939-81 capture.
