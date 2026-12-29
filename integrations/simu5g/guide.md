# Choosing a 5G or direct vehicle link in RODAS

Consider a following car that needs a warning within 50 ms of the lead car's brake event. There are three decisions to make. Which path should carry the warning? What should the sender do when it cannot tell whether the path worked? How long can the car rely on information that arrived before an interruption?

RODAS uses **New Radio (NR)** in two distinct ways. On Uu, the cellular air interface, Simu5G schedules an uplink from the car to a base station and a downlink from a base station to the destination. Between them, the traffic crosses a user plane function and an application relay. The relay can run on a server or a multi-access edge computing (MEC) host. On PC5, the direct interface for cellular vehicle-to-everything (C-V2X) communication, a vehicle can select resources autonomously in Mode 2. RODAS supplies two experimental sidelink models for this purpose. ITS-G5 provides a separate direct path based on IEEE 802.11.

[Build the optional integration](README.md#build-the-optional-modules) once. Choose an experiment according to what must remain observable.

| Question | Experiment | Decisive observation |
| --- | --- | --- |
| Did the warning change the car's behavior? | [Encoded brake warning](README.md#follow-one-warning) | A new DENM reaches the facilities service, then a command reaches the actuator. |
| Did the base station change? | [Radio](examples/radio/) | Serving cell and consecutive frame numbers on each side of the change. |
| Did two transmitters compete for the same resources? | [Three-station PC5](sidelink/model.md) | Slot overlap, decoding and feedback. The [5G-LENA comparison](sidelink/reference/) checks candidate selection in two matched histories. |
| How does occupation change with traffic? | [Fleet](examples/fleet/) | Slot, subchannels, overlapping transmissions, decoding and first delivery for a fixed observer. |
| What state must an edge application preserve? | [Connected driving](examples/braking/driving.md) | Report ages, service drops, control decisions and measured SUMO trajectories. |

## A reverse link cannot confirm delivery

A cooperative awareness message (CAM) lets the lead car hear the follower. If the lead transmitter fails, CAMs from the follower may continue to arrive. The baseline adaptive policy interprets this recent contact as enough reason to suppress a cellular copy. In the [one-way replay](../../showcases/wireless/cellular/index.html), the follower consequently receives no warning.

The receipt policy in [recovery.ini](examples/braking/recovery.ini) instead gives the direct path a head start. With no CAM from the intended peer in 500 ms it immediately mirrors the warning. With recent contact it waits up to 24 ms. The follower sends a private UDP receipt over NR upon accepting the direct warning. The sender matches the peer address and the complete warning version, identified by four bytes of originating station ID, two bytes of action sequence number and eight bytes of reference time in network order. Including time distinguishes revisions of a single event. An unmatched or late receipt cannot cancel a different pending revision. This model assumes trusted peers and a known recipient. A receipt costs cellular capacity and confirms facilities acceptance, which precedes brake actuation.

Run the four cases from the braking directory after sourcing the project environment.

```sh
cd integrations/simu5g/examples/braking
for case in Confirmed ConfirmedOneWay ConfirmedBlocked ConfirmedLate; do
    rodas --release --simu5g -u Cmdenv -f recovery.ini -c "$case" -r 0 --sim-time-limit=2s
done
```

| Case | First acceptance after braking | Cellular warning |
| --- | ---: | --- |
| Confirmed | 0.248 ms on ITS-G5 | Receipt matched at 14 ms, canceling the pending copy |
| ConfirmedOneWay | 38 ms on NR | Sent at the 24 ms timeout |
| ConfirmedBlocked | 14 ms on NR | Sent immediately |
| ConfirmedLate | 0.248 ms on ITS-G5 | Sent after 1 ms and received at 15 ms without a second acceptance |

These seed-zero results explain the trade-off. In the one-way case a 14 ms cellular trip leaves 36 ms of the 50 ms target for detecting failure. The chosen wait consumed 24 ms. That margin can disappear during congestion or a handover. The direct and cellular copies share a DENM action table so late duplicates need no separate braking rule.

## Three different interruptions

In [the radio example](examples/radio/omnetpp.ini), run `Handover` and `CoverageGap` with the same linear motion and 20 ms packet period. Normal handover changes the serving cell from 1 to 2 with a short reception gap. Raising the beacon threshold to 65 dB deliberately creates a coverage hole. At 3.02501 s the recorded cell becomes 0, meaning detached. At 4.02501 s the terminal attaches to cell 2. The uplink receiver goes from frame 100 to 151, while the downlink goes from 101 to 152. This artificial threshold is a fault injection specific to this geometry and Simu5G's beacon metric.

A different failure can occur while both cells still work. Run `RelayRecovery`, `TransferRecovery` and `InterruptedTransfer` with the same command as the receipt cases. Ten versions carry generation times from 810 to 1710 ms. The relay discards arrivals in a half-open outage interval. A successful handover alone delays the first version by 105 ms. With relay service unavailable from 800 to 990 ms the handover still completes, but the first two versions disappear. The version generated at 1010 ms reaches the follower at 1024 ms. Restoring connectivity cannot recover those missed warnings. Comparing version timestamps separates recovery from a backlog of stale information.

Finally, the edge **application** can move even while radio service continues. In the [driving replay](../../showcases/wireless/cellular/driving/index.html), compare warm and cold migration. The old host stops serving and the new host activates after 150 ms. Carrying the leader's track across the move helps only while that track remains fresh. Cars withdraw guidance when the oldest contributing sample reaches 400 ms and return control to SUMO. The replay aligns the end of each SUMO step with publication of the measured state.

## From a packet to a population

Open the [resource grid](../../showcases/wireless/cellular/fleet/index.html) and select message 178. The vehicle occupies several adjacent frequency resources within one slot. Another transmission overlaps the first attempt. The receiver decodes the repeat at 686.5 ms. An overlap is evidence of potential interference, while the recorded signal-to-interference-plus-noise ratio and decoder result show what the receiver actually experienced. A successful first attempt can also be followed by a repeat because these broadcasts operate without feedback.

A dense population changes both interference and the history from which each radio chooses resources. The [fleet radio guide](sidelink/fleet.md) derives the resource width from message size and explains propagation, sensing, control decoding, retransmission and congestion limits. The [fleet comparison](../../showcases/wireless/cellular/comparison/index.html) counts each original offer once. Read its delivery fraction before comparing latency. A path can appear fast by losing the packets that would have arrived late.
