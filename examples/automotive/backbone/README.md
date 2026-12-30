# Backbone scheduling, preemption and scripted clock failover

These experiments use INET's packet-level models to isolate three mechanisms.
They are controlled examples, not certification or predictions of a vehicle
network under arbitrary traffic. Run from the repository root after building
RODAS against the extended INET build.

```sh
source setenv
python3 examples/automotive/backbone/check.py
python3 examples/automotive/backbone/check.py --debug
```

The results below use extended INET base
`413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`, staged tree
`a89dc9f21ee31a6dc6c08a23764506a74545fb8c`. The checker reconstructs each
received packet's creation time from INET's lifetime vector and matches it to
a unique offered release. This relies on the creation-time tags retained by
these INET models. Source identity is the application flow and each release
within that flow has a distinct time.

## Four schedulers on the same congested port

[omnetpp.ini](omnetpp.ini) uses INET's `TsnLinearNetwork`. A client-to-switch
link runs at 1 Gbit/s. The output link to the server runs at 100 Mbit/s. The
camera offers a 1,000-byte application packet every 80 µs and the body flow
an 8-byte packet every 1 ms, both starting at 1 ms. The same 176 camera and 15 body releases occur
in every run. Production stops after the release at 15 ms. The simulation
continues until 30 ms to allow queued traffic to drain. Camera demand exceeds
the output capacity. A camera packet is 1,046 bytes at the switch queue
(UDP, IP, Ethernet header and FCS included), or 1,066 bytes on the channel
including 8 PHY bytes and a 12-byte interframe gap. At 80 µs intervals this
alone offers 106.6 Mbit/s at the output, excluding body traffic.

The client maps camera to PCP 0 / queue 0 and body to PCP 4 / queue 1. Queue 1
has higher selection priority. Strict priority keeps both gates open. The
credit-based shaper (CBS, IEEE 802.1Qav) assigns idle slopes of 80 and
2 Mbit/s. The asynchronous shaper (ATS, IEEE 802.1Qcr) meters the two flows at
80 and 2 Mbit/s with respective 1,028-byte and 36-byte committed bursts and
18 bytes of configured per-packet overhead, then uses eligibility-time queues
and gates. The time-aware shaper (TAS) opens the body gate for the first 50 µs
of each 1 ms cycle and the camera gate for the remaining 950 µs. Its
non-preemptive gate also checks whether a frame fits before closing. These
budgets were chosen for the experiment, not extracted from a vehicle network.
The model configuration follows the INET traffic-shaping showcases and
[IEEE 802.1Q-2022](https://standards.ieee.org/ieee/802.1q/10323/).

The first strict-priority service sequence can be checked without statistics.
The 1,046-byte camera packet enters and leaves queue 0 at 1.008514 ms. The
64-byte padded body MAC packet arrives at queue 1 at 1.009186 ms while that
camera frame is transmitting. With PHY and gap, the camera occupies
`(1046 + 8 + 12) × 8 / 100 Mbit/s = 85.28 µs`. The body is selected at
1.093794 ms. Its `(64 + 8 + 12) × 8 / 100 Mbit/s = 6.72 µs` then places
the next camera selection at 1.100514 ms. The checker verifies those queue
sizes and all four times against the recorded vectors.

| Scheduler | Flow | Received by 30 ms | Age min / max / mean (µs) | Received updates over 300 µs | Max successive age change (µs) |
| --- | --- | ---: | ---: | ---: | ---: |
| Priority | Camera | 176 | 92.884 / 1,117.684 / 608.720 | 141 | 12.000 |
| Priority | Body | 15 | 9.044 / 99.604 / 54.324 | 0 | 55.200 |
| CBS | Camera | 176 | 92.884 / 4,747.884 / 2,420.406 | 168 | 30.432 |
| CBS | Body | 15 | 6.436 / 99.604 / 44.810 | 0 | 66.000 |
| ATS | Camera | 176 | 92.884 / 4,712.884 / 2,402.884 | 168 | 26.400 |
| ATS | Body | 15 | 6.436 / 99.604 / 45.582 | 0 | 64.000 |
| TAS | Camera | 176 | 134.370 / 1,987.170 / 1,060.770 | 156 | 67.200 |
| TAS | Body | 15 | 6.436 / 14.996 / 7.007 | 0 | 8.560 |

Age is lifetime from application creation to application receipt. The 300 µs
threshold is an exploratory choice. The last column is the largest absolute
change in age between consecutive received updates in a flow. All 191 offered
updates are matched to receiver observations by the 30 ms stop. The finite deterministic trace does not support a general claim about
scheduler performance.

## Frame preemption

[preemption.ini](preemption.ini) uses INET's frame-preemption showcase
network and matching layered Ethernet interfaces. One 1,200-byte camera
packet is released at 1 ms. An 8-byte urgent packet follows at 1.010 ms,
while the camera is transmitting. The paired run with preemption disabled
uses strict priority, so it can prioritize queued frames but cannot interrupt
the frame in progress.

| Setting | Urgent age (µs) | Camera completion age (µs) |
| --- | ---: | ---: |
| No preemption | 97.090 | 100.370 |
| Preemption | 7.730 | 109.010 |

Both applications receive one complete packet. In the preemption run, the
recorded model update at 1.010 ms contains 125 bytes of the camera frame
before fragment FCS insertion, above the model's 60-byte minimum. The sender's PHY
capture contains a 137-byte first fragment, a 72-byte urgent frame, and a
1,129-byte final fragment. The unpreempted camera capture is 1,254 bytes.
The two camera fragments total 1,266 bytes, an additional 12 captured bytes.
These lengths include the captured PHY representation. Capture timestamps
record transmission updates as well as completions. The first fragment's
capture timestamp is therefore not independently interpreted as its physical
end time. The checker verifies the markers, lengths, update and both receiver
lifetimes. Consult [IEEE 802.1Q](https://standards.ieee.org/ieee/802.1q/10323/)
and [IEEE 802.3](https://standards.ieee.org/ieee/802.3/10422/) for normative
requirements. This observation checks the selected INET implementation.

## Scripted selection of a second time source

[FailoverNetwork.ned](FailoverNetwork.ned) extends the existing
[SyncOutage experiment](../timing-transport.md#what-happens-between-time-updates)
with a second, continuously operating grandmaster on a distinct link and
gPTP domain. INET `MultiDomainGptp` disciplines two `MultiClock` subclocks.
A script drops the primary outbound timing link and at 810 ms selects the
backup clock. It does not elect a master or automatically react to the loss
signal. The primary continues in holdover and the backup keeps receiving
125 ms Sync updates. `ObservedStepClockServo` reports timeout after three
missed intervals. This observer does not itself switch clocks.

| Run | Oscillator change at 300 ms | Primary fault | Active clock error immediately before / after 810 ms selection (µs) | Primary timeout (ms) | Max actuation age (µs) | Late / created |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ScriptedFailover | −100 ppm | 295 ms | −51.000 / 0.000 | 625.015 | 1,143.921 | 4 / 113 |
| LowerDrift | −50 ppm | 295 ms | −25.510 / 0.000 | 625.015 | 1,144.126 | 9 / 113 |
| LaterFault | −100 ppm | 545 ms | 0.000 / 0.000 | 875.015 | 1,136.921 | 0 / 113 |
| NoFailover | −100 ppm | 295 ms | −51.000 / −51.000 | 625.015 | 1,143.921 | 4 / 113 |

For the first two runs, the configured fault-to-selection interval is 515 ms.
The observer reports loss at 625.01493 ms and the pre-synchronized backup is
selected 184.98507 ms later. This is a scripted interval, not measured
failure-detection or election latency. In the late-fault run the script
switches before the primary timeout. The `NoFailover` control keeps the
primary clock selected. The lower drift produces more late samples in this
finite trace because the clock crosses the gate's tight deadline-sensitive region
more slowly. This is specific to the gate phase and the chosen 1,140 µs
threshold, not evidence that smaller drift is generally worse.

The checker matches all 113 sample IDs to actuator IDs, reconciles each age
and deadline signal, checks primary loss and backup update counts, and reads
the exposed clock at the scripted switch. The simulation includes the
original scheduled-zone workload. Inherited INI sections for unused diagnostics
and the replaced single-domain clock produce unused-entry warnings. The selected INET build's gPTP showcase states that best-master clock
selection is not supported. Its fixed domain and port roles and manually
changed `activeClockIndex` do not model IEEE 802.1AS election, and this result
does not establish its conformance.

## Selection driven by Announce packets

Run `python3 check_announce.py` here to exercise a separate two-port receiver.
With both directly connected masters sending Announce every 100 ms, loss of
the preferred link lets a 250 ms timer expire. The receiver selects the
backup at 460.00725 ms and returns to the primary at 810.00725 ms. The
[selection experiment](../../../tests/reports/conformance/clock-28.md)
explains the reversed-priority and wrong-domain controls, the limited packet
format and the distinction between recorded bytes and receiver processing.
