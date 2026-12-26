# Brake commands for overlapping warnings

The front car cancels its brake warning at 1.310 s. The rear car keeps braking
until **2.210 s**. In `MultiEvent` the middle car also issued a warning, and
that one is still active.

Both senders used sequence zero. The rear car has to keep the warnings
separate and brake while either remains active. Its speed falls from 15 to
8.745 m/s in one continuous reduction.

## Follow one run

Each Decentralized Environmental Notification Message (DENM) carries an
action ID made of the originating station and its sequence number. For example, `10/0` and `11/0` identify different warnings even though
both have sequence number zero. The
[Controller Area Network (CAN) sender](../../../src/rodas/applications/automotive/vehicle/BrakeCanApp.cc)
tracks each accepted brake action separately. On activation, update or
cancellation it sends the combined state as one numbered command.
Each number (serial) identifies a new snapshot of all active warnings.
The gateway writes the latest snapshot to the buffer for FlexRay slot 3,
a recurring opportunity to transmit on channel A. Times below are simulation milliseconds
rounded to three decimals.

```mermaid
sequenceDiagram
    participant V as Rear DENM service
    participant C as Brake CAN sender
    participant G as Gateway
    participant A as FlexRay actuator
    V->>C: 810.248 activate 10/0
    C->>G: 810.484 serial 1, expires 1810
    G->>A: 812.146 apply 4.5 m/s²
    V->>C: 1210.248 activate 11/0
    C->>G: 1210.482 serial 2, expires 2210
    G->>A: 1212.146 extend deadline
    V->>C: 1310.232 cancel 10/0
    C->>G: 1310.464 serial 3, expires 2210
    G->>A: 1312.146 continue for 11/0
    Note over A: 2210 release the speed limit
```

The [actuator](../../../src/rodas/applications/automotive/vehicle/BrakeActuator.cc)
requests a decreasing speed limit every 10 ms, starting from the sampled
speed at first application. Repeated slots leave the ramp and deadline
unchanged. SUMO applies vehicle dynamics and updates the observed speed
every 100 ms. The lowest sample in this run occurs at 2.300 s, after the
release request. These are simulation settings and results for one road
and seed pair.

## Decode the command

The [eight-byte format](../../../src/rodas/applications/automotive/vehicle/BrakeCommand.h)
is specific to this experiment. The default CAN identifier is `0x100`.
Multi-byte fields use big-endian order.

| Byte offsets | Meaning | Serial 3 in the figure |
|---|---|---|
| 0 | Serial modulo 256 | `03` |
| 1–4 | Snapshot creation time in whole simulation milliseconds | `00 00 05 1e` = 1310 |
| 5–6 | Milliseconds remaining until the last active deadline | `03 84` = 900 |
| 7 | High bit indicates withdrawal of a brake request. Low seven bits give the requested deceleration in tenths of m/s². | `ad` = cancellation with 4.5 m/s² still requested |

All actions at one sender request the same configured magnitude, from 0.1
to 12.7 m/s². This lets one snapshot cover any number of overlapping
warnings, even if a later write replaces an earlier one before transmission.
Every deadline derives from the original DENM detection time and validity.
An accepted DENM update can change a brake warning to a different cause.
This withdraws the request just like an explicit cancellation. Withdrawing
the last action sets the remaining time and magnitude to zero.
A lost cancellation leaves the previous deadline in force.

Use the sender's `BrakeCommand` log to join an action ID to its creation
time and serial. The actuator orders snapshots by creation time, then by
serial within each millisecond. Use one sender per stream, fewer than 128
commands per millisecond, creation times within 32 unsigned bits and
remaining lifetimes up to 65.535 s. The receiver retains the most recent
identity after release, so a delayed older command cannot reapply braking.

## Reproduce the checks

After the [connected example setup](README.md#reproduce-the-figure-and-checks),
run from this directory with the extended release build and embedded SUMO.

```sh
export RODAS_MODE=release
python3 check_multi.py --results results/multi
python3 check_multi.py --results results/multi --reuse
```

The [nine configurations](multievent.ini) use run 0, OMNeT++ seed set 0
and SUMO seed 42. The [check](check_multi.py) compares serials, action
counts, actuator transitions and speed vectors. It also checks the
`MultiEvent.log` action IDs and exact CAN bytes. The
[unit test](../../../tests/unit/BrakeCommand_1.test) covers malformed
snapshots, delayed commands and serial wrap.

| Configuration | Observed actuator behavior | Minimum speed (m/s) |
|---|---|---:|
| MultiBrake | One application despite repeated slots, release at 1.810 s | 10.545 |
| MultiEvent | Cancelling the first action keeps the later deadline | 8.745 |
| MultiCancelLatest | Cancelling the second restores the first deadline | 10.545 |
| MultiSequential | Two applications and two releases at 2 m/s² | 14.620 |
| MultiOverwrite | Only serial 2 arrives, release at 1.811 s | 10.545 |
| MultiLostCancel | Gateway drops the cancellation, release at 1.810 s | 10.545 |
| MultiExpired | Gateway takes 1.050 s, no braking | 15.000 |
| MultiStop and MultiCrash | Both withdraw the request at 1.050 s | 14.145 |

Compare `MultiOverwrite` and `MultiLostCancel` in the gateway logs.
In `MultiOverwrite` the middle station's radio rate limiter is disabled
so both commands arrive before one FlexRay slot. The gateway accepts
serials 1 and 2 at 810.484 and 811.484 ms. Only serial 2 reaches the
actuator, and it describes both actions. In `MultiLostCancel` the gateway
drops the cancellation, so the actuator must rely on the original expiry.

## What survives a restart

The DENM service runs independently of the CAN sender. While stopped, the
sender tracks incoming changes without transmitting. Restarting it sends
nothing by itself. Its next brake event produces a complete current snapshot.
The actuator keeps the previous deadline until a replacement arrives. A
stopped or crashed CAN or Ethernet actuator discards incoming commands.

Run `RODAS_MODE=release python3 ../platform/check_sink.py` here to check
the [four lifecycle cases](../platform/sink.ini).

- In `SenderRestart`, the sender is down from 950 to 1100 ms. The bus
  still delivers a background frame at 990.220 ms. The rear DENM service
  accepts a cancellation at 1010.232 ms. After restart the next command
  contains one action expiring at 2210 ms.
- In `SenderActivation`, a warning arrives while the sender is stopped.
  The next command contains both actions and expires at 2810 ms.
- `SinkStop` and `SinkCrash` interrupt the actuator at 811 ms, before
  delivery at 811.484 ms on CAN and 811.507 ms on Ethernet respectively.
