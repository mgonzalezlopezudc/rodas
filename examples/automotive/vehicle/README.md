# Can an authenticated brake command meet a 2 ms budget?

With a sleeping receiver and a competing burst, the command took **5.871 ms**
from admission to authentication. Limiting the burst at the switch reduced
that to **1.045 ms**. Waiting another 1.25 ms to fill a batch pushed the
decision to **2.245 ms**, even with policing enabled.

![Stage durations for eight runs with a 2 ms decision budget](vehicle.png)

[Watch the command in Qtenv](SleepingPoliced.mp4). Five excerpts from the
same `SleepingPoliced` run show the first CAN transmission, the Ethernet
tunnel, retries and verification. The 20-second clip skips intervening
events and changes playback speed. Read the inset simulation clock for
timing.

The budget is a target for this comparison. The model still accepts a late
command if its authentication, ordering and validity checks pass. The
command remains valid for one second. A bad tag prevents
application even when verification finishes within budget.

## Follow one command

A lead car brakes at 110 ms. The rear car receives a Decentralized
Environmental Notification Message (DENM) over ITS-G5. Its onboard
application admits snapshot 1, which requests 4.5 m/s² deceleration.
All configurations use the same warning and a 100 Mbit/s Ethernet uplink.

```mermaid
flowchart LR
    Front[Lead car] -->|ITS-G5 warning| Rear[Rear car]
    Rear --> Gen[Generate tag]
    Gen -->|First CAN FD bus| Talker[ACF talker]
    Talker --> Zone[Zone switch]
    Camera[Camera] --> Zone
    Burst[Extra flow] --> Zone
    Zone -->|Shared uplink| Backbone[Backbone switch]
    Backbone --> Client[Traffic sink]
    Backbone --> Listener[ACF listener]
    Listener -->|Second CAN FD bus| Controller[Brake controller]
    Controller --> Verify[Verify tag]
    Verify --> Actuator[Brake actuator]
    Actuator -->|Speed request| SUMO[SUMO traffic]
```

The [ACF gateways](../acf/) use the AVTP Control Format defined in IEEE
1722 to carry a CAN FD frame over Ethernet. The first bus
carries identifier `0x100` and 12 data bytes. The first eight bytes encode
the snapshot, followed by one freshness byte and a three-byte authentication
tag. See the [byte layout and synthetic key](../authentication/README.md#reconstruct-the-source-capture).
The passive monitor on the second CAN bus cannot acknowledge a frame.

The camera sends 700 UDP packets of 1,200 bytes every 200 µs from 20 ms.
The additional stream sends 182 packets of the same size every 110 µs
from 99 ms. In the policed runs, the switch meters only the additional
stream at 32 Mbit/s with a 2,456-byte burst allowance. The traffic sink
reports 700 camera packets in every case. It receives 66 of the 182 extra
packets with policing enabled. The ingress filter reports 116 drops.

| Run | Receiver at start | Extra flow | Peak uplink queue | Decision after admission |
| --- | --- | --- | ---: | ---: |
| Awake | Ready | Absent | 1 | 0.396 ms |
| Loaded | Ready | Unrestricted | 85 | 5.297 ms |
| Policed | Ready | Metered | 2 | 0.471 ms |
| Sleeping | Asleep | Absent | 1 | 0.970 ms |
| SleepingLoaded | Asleep | Unrestricted | 85 | 5.871 ms |
| SleepingPoliced | Asleep | Metered | 2 | 1.045 ms |
| Batched | Asleep | Metered | 2 | 2.245 ms |
| BadTag | Asleep | Metered | 2 | 1.045 ms, rejected |

## Find the first missed deadline

Open the [timeline](timeline.csv). The budget starts at admission
(110.248334 ms) and ends at 112.248334 ms. The times below use the
simulation clock and are rounded to the nearest nanosecond.

| Event | SleepingLoaded | SleepingPoliced | Batched |
| --- | ---: | ---: | ---: |
| Tag generated | 110.298334 | 110.298334 | 110.298334 |
| First CAN frame reaches the talker | 110.421834 | 110.421834 | 110.421834 |
| Batch closes | 110.421834 | 110.421834 | 111.671834 |
| Listener submits to second bus | **115.341730** | 110.515510 | 111.715510 |
| Controller ready | 115.841730 | 111.015510 | 112.215510 |
| Fifth attempt begins | 115.915730 | 111.089510 | **112.289510** |
| Verification starts | 116.039230 | 111.213010 | 112.413010 |
| Listener sees CAN confirmation | 116.041230 | 111.215010 | 112.415010 |
| Actuator applies snapshot 1 | 116.119230 | 111.293010 | 112.493010 |

In `SleepingLoaded`, the budget is already gone when the listener submits
the frame. The Ethernet interval alone took 4.920 ms. In `Batched` the
controller is ready with 33 µs left, but the next CAN attempt starts
41 µs after the deadline. The controller cannot join a frame in progress.
The same 500 µs startup costs 574 µs of extra delivery time in all three
matched awake and asleep pairs. See [receiver readiness](../readiness/).

The receiver can start verification before the sender gets confirmation.
These observations occur at different points in CAN frame completion.
The 50 µs generation and 80 µs verification costs are simulation inputs.
An independent Python reference checks the transmitted data. In `BadTag`,
the final bit of the tag is inverted. The controller still wakes and the
frame reaches verification. No brake is applied.

Each valid run first reports a lower speed at 300 ms. The 100 ms traffic
step hides the difference between the millisecond-scale network delays.
The five samples in `BadTag` remain at 15 m/s. This experiment measures
one isolated request. It cannot establish a worst-case bound or the
response between traffic samples.

## Reproduce the comparison

Use the [extended build](../../../README.md#extended-framework), SUMO
1.25.0 and the [authentication dependencies](../authentication/).
With the environment active, run these commands from the repository root.

```sh
python3 examples/automotive/vehicle/check.py
python3 examples/automotive/vehicle/check.py --mode debug
```

Each invocation creates a separate directory under `out/`. The checker
runs configuration index 0 with simulation seed 0, SUMO seed 42, a
femtosecond simulation clock and a 500 ms cutoff. It records timestamps
in the CSV at picosecond precision. `departure_ms` is the batch closing
time. `ready_ms` is zero for an initially ready receiver.
To regenerate the figure with Matplotlib and the OMNeT++ Python bindings,
replace `RESULTS` with the printed directory.

```sh
python3 examples/automotive/vehicle/plot.py RESULTS --output vehicle.png
```

For `SleepingPoliced`, compare the [source frame](captures/can.pcap),
[talker Ethernet traffic](captures/sent.pcap),
[listener Ethernet traffic](captures/received.pcap) and
[destination frame](captures/target.pcap). Filter Ethernet for
`eth.type == 0x22f0` to exclude address resolution. The expected
CAN data is `01 00 00 00 6e 03 e8 2d 01 6b 13 71`. The comparison
reconstructs the tunnel payload from the captured CAN layout and event
times. It excludes the Ethernet frame check sequence. Packet captures
cannot resolve all sub-microsecond timing differences. Use the vectors
for timing and the captures for bytes.
