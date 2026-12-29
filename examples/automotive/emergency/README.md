# Braking at a blind crossing

The car's own sensor recognized the conflict with **0.28 s** left before
unbraked contact. With roadside observations, the car recognized it with
**1.88 s** left and stopped with **5.64 m** of clearance. Both commands
took about 0.39 ms to reach the brake controller. In this encounter the
decisive difference was when the car learned about the walker.

Open the [interactive replay](../../../showcases/automotive/emergency/index.html)
locally in a browser. Start with `Cooperative` against `Reference`, then
select `Local` and jump to **Risk detected**. The van still occupies the
same bay, but by the time the car can see the walker again it has
travelled almost 16 m farther. The replay uses 19 recorded runs from the
[47-run comparison](../../../tests/reports/black-box/16/comparison.csv).
The [engineering plan](../../../plan/pending/cooperative-emergency-braking.md)
gives the model references and the questions behind each comparison.

## What counts as contact?

The [scene](scene.md) puts an eastbound car travelling at 10 m/s and a
northbound walker travelling at 1.4 m/s on intersecting paths. SUMO
advances both without automatic yielding. At each step we measure the
distance from the walker's centre to the nearest point of the 4.5 × 1.8 m
car rectangle and subtract 0.30 m for the walker's radius. A zero or
negative result means contact. Once the centre enters the rectangle the
value stays at −0.30 m until it leaves. This metric cannot measure impact
severity or exclude contact between samples.

At a step of 10 ms the unbraked front first reaches x = 54.70 m at
4.98 s, while the walker is alongside the car. Subtracting the risk
time from that reference time gives the available lead. The calculation
uses the unbraked approach even after the intervention changes the car's
trajectory. Delaying the walker's arrival produces the `Near` and `Clear`
controls. Neither triggered a warning, with margins of 0.251 m and 6.490 m.

## Follow one observation

The sensor samples every 100 ms. Its sight line uses a 3 m radius around
the van's centre, so the first few samples see the walker before the
van obscures the view from 0.5 s through 4.6 s on the unbraked approach.
Those early observations expire before the conflict enters the 2 s
prediction horizon. The visible van in the illustration has the actual
rectangular dimensions, so its outline alone cannot predict sensor state.

1. At 3.100 s the roadside unit observes the walker at (55, 55.74) m.
   After 1 ms it submits a Collective Perception Message (CPM) over
   ITS-G5. The car accepts the track at 3.101240 s.
2. The car projects the track toward (55, 58.4) m. Positive arrival times
   must lie within 2 s and differ by at most 300 ms, with a projected
   lateral miss of at most 2 m. The car makes the decision. In `Moving`,
   the next report joins the roadside and moving observer tracks after
   the first decision. With only the moving reporter and local sensor,
   `MovingOnly` warns at 3.103240 s.
3. The first risk latches one command with 5 s validity. The source spends
   50 µs generating the authenticated snapshot and sends it on CAN FD.
   The gateway carries it over a shared 100 Mbit/s Ethernet link in an
   IEEE 1722 AVTP Control Format record. The listener submits it to the
   second CAN bus. Verification takes 80 µs, ending at 3.101634 s.
   Authentication covers the onboard command. The radio reports are
   unsigned and the experiment key is public.
4. After 200 ms the actuator starts reducing the speed cap by 0.045 m/s
   every 10 ms. SUMO first records a lower speed at 3.32 s and zero at
   5.54 s. The front stops at x = 49.0612 m. The estimated 11.14 m of
   braking travel uses the unbraked position interpolated at actuator
   onset. Travel during the 200 ms delay is additional.

The `Direct` control bypasses the processors, transport and authentication
while retaining the delay and ramp. It yields the same sampled trajectory.
A 1.1 s actuator delay (`Late`) or a 2 m/s² request (`Weak`) leaves
overlap even with timely delivery. With a 150 ms lifetime (`ExpirePending`)
the accepted command expires before the actuator can start.

## Where the 2 ms budget goes

The budget runs from admission of the command to acceptance by the sink.
It excludes sensing, radio delivery and the mechanical delay. A late
command can still take effect before expiry. Compare the second CAN
event in `Loaded` and `Preempted` to see the effect of queue service.

| Run | Admission to acceptance | Peak queued packets | What changed |
| --- | ---: | ---: | --- |
| Cooperative | 0.394 ms | 0 | One camera sends 1,200 bytes every 200 µs |
| Loaded | 5.304 ms | 85 | A second camera adds a 20 ms burst at 110 µs intervals |
| Policed | 0.478 ms | 2 | The meter discards 116 of 182 burst packets |
| Scheduled | 0.443 ms | 85 | Priority lets the command pass waiting traffic |
| Preempted | 0.396 ms | 85 | The link can interrupt the frame already in service |
| SleepingPoliced | 1.048 ms | 2 | The receiving CAN controller needs 500 µs to wake |
| Batched | 2.248 ms | 2 | The gateway also waits 1.25 ms |
| Reserved | 1.648 ms | 2 | Reserving 900 µs of 1.5 ms limits the wait to 600 µs |

The priority and preemption controls classify by simulation packet name.
The peak sums the zone uplink queues after changes at the same recorded
time. All eight runs first slowed at 3.32 s because the commands fell
within the same SUMO update interval. A missed budget and a missed
crossing intervention are separate outcomes. With `BadTag` the receiver
rejected a corrupted command. In `Interrupted` the verifier crashed during
its job. Neither case produced a second attempt at the application level.

## Sensitivity and limits

Changing the SUMO step from 10 to 5 ms reduced the measured clearance by
0.025 m. At 100 ms it increased by 0.446 m and the first lower speed
appeared at 3.50 s. Both insertion and response timing change with the
step. The 100 ms result illustrates how a coarser clock can make the
same control policy look more effective.

Twelve stationary background stations raised the mean channel busy ratio
at the car from 0.0472% to 0.2968%. All 16 roadside walker reports still
arrived. This is a light-load comparison. Sampling every 800 ms reduced
submissions to ten and clearance to 3.64 m. Increasing processing time
alone to 90 ms left 4.74 m. The separate `Segments` experiment uses
fixed delivery of two encoded segments. Losing the second, or scheduling
it beyond the 500 ms age limit, left the car dependent on local detection.

| Roadside sensor | Seed 0 | Seed 1 | Seed 2 | Seed 3 |
| --- | ---: | ---: | ---: | ---: |
| Matched baseline | 5.64 m | 5.64 m | 5.64 m | 5.64 m |
| 30% misses | 3.64 m | 5.64 m | 3.64 m | 3.64 m |
| 0.4 m standard deviation per axis | 5.64 m | 0.74 m | 0.74 m | 0.74 m |
| Both | 3.64 m | Overlap | 3.64 m | 3.64 m |

Each column pairs the same random streams. A miss can end a track, so
reacquisition may generate more reports even as fewer measurements
succeed. These four seeds illustrate sensitivity on a single approach.
The sensor errors, delays and traffic are experimental choices. They
provide no estimate of real-world collision rates.

## Reproduce the comparison

Use the [extended INET build](../README.md) with SUMO and
`pycryptodomex==3.24.2` available to Python. From the repository root
with the environment active, run

```bash
make -j4 MODE=release
python3 examples/automotive/emergency/check.py --mode release --jobs 4
```

The first printed directory contains each run's log, scalars, vectors
and captures, plus `comparison.csv` and `data.js` after all checks pass.
Compare the latter with the [replay data](../../../showcases/automotive/emergency/data.js).
The CSV counts roadside submissions and matched roadside walker
acceptances only. A blank timing field means the event or interval was
unavailable. The [verification report](../../../tests/reports/black-box/16/README.md)
records the build inputs, independent review and negative controls.
