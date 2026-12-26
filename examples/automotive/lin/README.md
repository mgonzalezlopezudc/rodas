# Scheduled LIN body electronics

The master starts five headers. The monitor sees four complete frames. In the
nominal run, the fifth header starts with only 1 ms left on the clock. The
header alone needs 1.771 ms.

On a Local Interconnect Network (LIN), the master decides when each device may
send. Its header asks for data by identifier. The device that answers is the
**publisher**. The header and response make up a frame. A **slot** reserves
time for both, even if nobody answers.

In [LinBodyNetwork](LinBodyNetwork.ned), RODAS `LinBus` models both the
master and the time occupied on the wire. Three `LinNode` modules model
electronic control units (ECUs). The door publishes two bytes, the mirror
publishes four, and the monitor listens to every valid frame. Compare the
master's header and fault counts with the monitor's reception count to
distinguish a missing response from a damaged one.

## Run and read the results

After [building RODAS](../../../README.md#build-on-linux), run
`source setenv` at the repository root. From this directory, run the
[checker](check.py) to keep logs, scalar counts and timestamped vectors.
The second command prints the times at which each node received data.

```sh
python3 check.py --output /tmp/lin-results
rodas --release -u Cmdenv -c Scheduled -r 0 --cmdenv-express-mode=false \
    '--cmdenv-log-prefix=%t|%M|'
```

All [configurations](omnetpp.ini) used run 0, seed set 0. Read
`linHeader` on the master and `linFrameReceived` on the monitor.

| Configuration | Time limit | Headers | Valid frames at monitor | Missing | Invalid | Collisions |
|---|---:|---:|---:|---:|---:|---:|
| Nominal | 41 ms | 5 | 4 | 0 | 0 | 0 |
| Missing | 41 ms | 5 | 2 | 2 | 0 | 0 |
| Corrupt | 41 ms | 5 | 2 | 0 | 2 | 0 |
| Scheduled | 100 ms | 12 | 9 | 0 | 0 | 1 |
| Inactive | 4.1 s | 0 | 0 | 0 | 0 | 0 |

In `Nominal`, slots start every 10 ms. The fifth starts at 40 ms, leaving
only 1 ms before the simulation ends. Even the header needs 1.771 ms.
The monitor therefore sees four frames. In `Missing`, the door stays
silent and the master records a missing response at the next slot boundary.
In `Corrupt`, the mirror flips one checksum bit in each response. Both
faults leave two valid frames from the unaffected publisher.

![The LIN master connects to a door, mirror and passive monitor in Qtenv.](topology.png)

## First two nominal slots

Each header carries a protected identifier (PID), the six-bit frame ID
with two parity bits. For example, the door's ID `0x12` becomes `0x92`.
The bus broadcasts headers and valid frames to all nodes. The diagram
shows only the responding node and the monitor.

```mermaid
sequenceDiagram
    participant B as LIN master and bus
    participant D as Door ECU
    participant M as Mirror ECU
    participant R as Passive monitor
    Note over B,R: First slot starts at 0 ms
    B->>D: Header ends at 1.771 ms, protected ID 0x92
    D->>B: Two data bytes and checksum 0x67
    B->>R: Valid door frame at 3.333 ms
    Note over B,R: Second slot starts at 10 ms
    B->>M: Header ends at 11.771 ms, protected ID 0xA3
    M->>B: Four data bytes and checksum 0x43
    B->>R: Valid mirror frame at 14.375 ms
    Note over B,R: Door slot repeats at 20 ms
```

## Collision recovery and schedule switching

[LinScheduledNetwork](LinScheduledNetwork.ned) adds two ways to avoid
sending unchanged data. An **event-triggered** header invites either door
to reply if it has an update. A **sporadic** slot lets the master send one
of its own pending updates, in priority order.

In `Scheduled`, both doors reply at the end of the first header, at
1.771 ms. The master detects a collision and polls each door separately.
The monitor receives the two updates at 9.433 and 14.433 ms. Recovery
delays the first sporadic slot from 6 to 18 ms. The master serves ID 1
first even though ID 2 was updated earlier.

```mermaid
sequenceDiagram
    participant B as Master
    participant D as Doors
    participant L as Lamp
    participant M as Monitor
    B->>D: 0 ms · Event header
    D--xB: Both doors reply
    B->>D: 6 and 11 ms · Individual polls
    B->>M: Both door updates delivered separately
    B->>M: 20.9125 ms · Master update 1 delivered
    B->>L: 24 ms · Poll lamp
    B->>D: 32 ms · No pending door updates
    B->>M: 40.9125 ms · Deferred master update 2 delivered
    B->>L: 44 ms · Poll lamp
    B->>D: 52 ms · Event header
    D->>B: Only the left door replies
    Note over B,M: 58 ms · No master update, slot stays empty
    B->>L: 64 ms · Poll lamp
    Note over B,L: 65 ms · Request to park during the lamp transfer
    B->>M: 66.9125 ms · Valid lamp frame
    B->>M: 72 ms · Go-to-sleep slot starts
    D->>B: 90 ms · Right door starts wake pulse
    B->>D: 92.25 ms · Next event header
```

One collision and the two quiet event polls at 32 and 92.25 ms account
for the difference between twelve headers and nine valid frames. At 58 ms
there is no pending master update. The sporadic slot passes without even a
header.

At 65 ms `ScenarioManager` requests a switch to the parking schedule.
The master finishes the lamp transfer before switching at 72 ms.
The sleep command completes at 78.558333 ms. A request to return to the
normal schedule at 85 ms waits until the wake pulse ends at 90.25 ms and
the 2 ms readiness delay expires. In `Inactive`, the bus instead goes to
sleep at 4 s because no sporadic slots have data to send. Inspect
`linSleeping` to see the change even when no frames arrive.

## Change the schedule

The [schedule file](body.xml) defines the bus timing. The
[scenario script](omnetpp.ini) supplies the updates and schedule changes.

Each `frame` specifies an ID (0–59) and length (1–8 data bytes). The
default enhanced checksum covers the protected identifier and data.
For a classic checksum, which covers only the data, set
`checksum="classic"` and enable `classicChecksum` on the publisher.

A named `schedule` repeats. The first table runs unless `activeSchedule`
selects another. Changing this parameter requests a switch at the next
slot boundary and overrides pending collision recovery. A sleeping bus
waits for wakeup before applying the switch.

| Table entry | Who sends the data? | What to configure |
|---|---|---|
| `slot` | One publisher on every poll. | Supply ordered `dataUpdates`, change `data` at runtime or send a fixed-length payload to `dataIn`. The node samples through header completion. Later updates wait for the next poll. |
| `event` | Any updated publisher with matching `eventId`. | Set `initiallyUpdated` to make the initial value available. The `resolve` table must poll every member separately. |
| `sporadic` | The master sends the first pending member in priority order. | At slot start, the newest due `masterUpdates` value replaces any older unsent value for the same ID. Other IDs stay pending. |
| `sleep` | The master sends the go-to-sleep command (ID 60, classic checksum). | A node can issue one pulse at `wakeTime`. The bus clears `linSleeping` at the trailing edge and waits `wakeDelay` before restarting. |

Give each entry its own duration. All members of an event group share the
same length and checksum model. Their first data byte carries the member's
own PID, even when polled individually. For example, the left door's
individual response begins with `92`. Its later event response uses the
same first byte so the monitor can identify the responding door.

The master owns each sporadic member across all tables. A different table
can poll that ID directly. Such a poll sends the latest bytes even after
the pending flag has cleared. Direct polls return zeros before the first
sample unless you provide an update at 0 s. Every ID in `masterUpdates`
must be a sporadic member with no second publisher.

## Timing and limits

The model follows [LIN 2.2A, Protocol Specification §§2.3–2.4](https://community.nxp.com/pwmxy87654/attachments/pwmxy87654/16-bit/18786/3/LIN_Specification_Package_2.2A.pdf#page=31) for parity, checksums, nominal bit counts, frame types and schedules, and [§2.6](https://community.nxp.com/pwmxy87654/attachments/pwmxy87654/16-bit/18786/3/LIN_Specification_Package_2.2A.pdf#page=45) for sleep and wake. The example chooses 19.2 kbit/s, the listed slots, delays and data. A sync byte, PID, data and checksum travel as bytes. The bus accounts for the break, delimiter and start/stop bits in transmission time.

For `n` data bytes, divide the 34 header bits and 10 × (n + 1) response
bits by the bit rate, then add `responseDelay` (100 µs in `Scheduled`).
For the two-byte door response with no delay, 64 bits at 19.2 kbit/s
take 3.333 ms. With zero master jitter, an XML slot must exceed both the
transfer time and 1.4 times the nominal duration without the delay. The
door therefore needs more than 4.667 ms to the precision shown.

The `frameIds` and `dataLengths` arrays use equal slots with the
nominal timing check. For invalid responses the master still models
the expected byte count.

Use direct connections and distinct publishers. The bus treats simultaneous replies as collisions at header completion and assumes reliable wake detection. It omits electrical arbitration, drift, byte gaps, wake retries, individual ECU power states and general diagnostic transport. The go-to-sleep command is the only modeled diagnostic request. Use `linFrame` for completed valid frames and `linHeader` for transmission attempts. The model accepts long response delays for stress tests when the transfer still fits its slot. It does not enforce the standard's maximum response duration.

## Timing checks

The [checker](check.py) also verifies that the model rejects four setup
errors. These include a 4 ms slot for two data bytes, an incomplete
collision recovery table, a direct poll in the same table as its sporadic
group and a frame assigned to both a master and an event publisher.
See the [unconditional](../../../tests/protocol/lin/unconditional.md) and
[schedule](../../../tests/protocol/lin/schedules.md) checks for packet
bytes and completion times.

Two additional 5.1 s runs illustrate how the inactivity timer works.
The uniform schedule with 5 s slots still delivered two frames because
only XML schedules use that timer. An XML schedule with a 6 s slot and
a 5 s response delay delivered one frame. The timer counts silence from
the end of the pending transfer. Both delays are deliberately exaggerated
to exercise the timer.
