# CAN FD and Ethernet at the vehicle edge

Three sources simultaneously send the same eight signal bytes to a receiver
every millisecond. Compare CAN FD arbitration with 10BASE-T1S physical-layer
collision avoidance (PLCA), and then reserve one extra unused Ethernet
opportunity. This is a deterministic exploratory workload, not a general
ranking of the technologies.

Each source releases ten updates at 1–10 ms, with a 300 µs relative deadline.
All payload bytes are `aa`. On CAN FD, base identifiers 0x100, 0x200 and 0x300
set arbitration priority. The nominal rate is 500 kbit/s, the data rate is
2 Mbit/s and bit-rate switching is enabled. On Ethernet, the coordinator is
ID 0 and the sources are IDs 1–3. One run configures four PLCA opportunities.
The other configures five, with no node assigned ID 4. Both set `max_bc=0`,
which permits no additional burst frames per opportunity. Other link
parameters use INET's defaults. The deadlines and traffic rates are experiment
choices, not standard requirements.

With extended INET selected and RODAS built, run from the project root.

```sh
source setenv
python3 examples/automotive/edge/check.py
python3 examples/automotive/edge/check.py --debug
```

The checker matches each receiver capture to its source, release window and
payload using the CAN ID or Ethernet source MAC address. CAN sender counts and queue-input vectors and Ethernet sender vectors are
checked against the ten scheduled releases. Ethernet minimum-frame padding turns the
8-byte signal into 46 payload bytes and a 64-byte MAC frame including its
14-byte header and 4-byte FCS. The checker verifies the signal, padding and
frame length at the receiver. This excludes the preamble, interframe spacing
and PLCA control overhead. CAN FD receiver captures include the 8-byte
SocketCAN capture header and 8-byte signal, but this capture representation is
not the number of bits on the wire. CAN stuffing and arbitration influence
observed timing. This experiment does not independently count their bits.

The checker also joins the coordinator's current-opportunity and completed
opportunity vectors by event number. It verifies ten one-packet opportunities
for each source ID and the presence of idle opportunities for every ID. In the
five-opportunity run it observed 480 completed idle ID-4 opportunities. These
counts exclude any opportunity unfinished at the end of the run.

With extended INET base `413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`, staged
tree `a89dc9f21ee31a6dc6c08a23764506a74545fb8c`, release and debug gave the same results.

| Network | Updates received | Age min / max / mean (µs) | Misses > 300 µs | Max successive age change (µs) |
| --- | ---: | ---: | ---: | ---: |
| CAN FD | 30/30 | 102 / 323 / 212.7 | 10 | 0 |
| PLCA, four opportunities | 30/30 | 58 / 201 / 130.2 | 0 | 143 |
| PLCA, five opportunities | 30/30 | 59 / 205 / 131.8 | 0 | 142 |

Age is receiver capture time minus scheduled release time. Jitter here means
the absolute difference in age between successive updates from the same
source. PCAP timestamps are truncated to microseconds, limiting their
precision. The checker rejects a timestamp exactly at the deadline because
it could hide a miss. The source releases are simultaneous and the same in
both experiments, but CAN arbitration priority and Ethernet opportunity order
are different. This small, fixed workload cannot establish saturation behavior
or variability across traffic patterns. The Ethernet source creates actual
bytes and the receiver sees the same first eight bytes, followed by padding.

[IEEE 802.3cg](https://standards.ieee.org/ieee/802.3cg/7308/) specifies the
selected Ethernet link. INET's `EthernetPlca.ned` lists model limitations.
This packet model does not qualify voltage or cabling. The [backbone comparison](../backbone/) covers scheduling, preemption
and scripted clock selection separately. Direct CAN bit accounting and
a broader range of loads remain open.

## Recovering synchronization

The participants use [ResyncPlca](../../../src/rodas/physicallayer/wired/ethernet/ResyncPlca.ned).
The coordinator uses INET's original control function. If a short carrier
pulse suggests a beacon, the participant starts a 4 µs validation timer.
A BEACON command cancels it. Otherwise the participant returns to RESYNC.
During a long silence the opportunity counter stops at 255 until new
synchronization. Participant IDs must be in the range 1–254.

[Review 76](../../../tests/reports/black-box/76/README.md) shows how the
timer interacts with the local opportunity. At 10 Mb/s a 32-bit opportunity
lasts 3.2 µs, so the first participant can start transmitting before the
timer expires. The model cannot abort an ongoing frame.

## Observing PLCA status

Run `rodas --release -u Cmdenv -c ObservedPlca -r 0` here to add a passive status observer to each host in the four-opportunity configuration. In the 10.5 ms release run, the three node vectors first became true at 7.5, 12.5 and 17.5 ns, and the controller followed at 2 µs. Each remained true for the rest of the run. These events identify entry into INET's SYNCING state. The [separate loss and recovery test](../../../tests/reports/conformance/wired-27.md#plca-status) drives control notifications directly so the hold interval and cancellation can be observed independently.

To break the beacon stream on the simulated link, run `python3 ../../../tests/misc/automotive/check_ethernet28.py` from this directory. The [outage configurations](loss.ini) enable `watchReceivedBeacons` on each non-coordinator. Restoring the link at 8 ms keeps status high. Restoring it at 18 ms lets the hold timer expire, so each receiver reports loss and then recovers on its next beacon. The [timing comparison](../../../tests/reports/conformance/wired-28.md#when-does-plca-status-fall) explains why a control-state observer alone can miss this gap.
