# Braking twice at a signalized junction

A first stop can create a second conflict. At this junction, a car that
never slowed would already be gone when the second walker arrived. After
stopping for the first walker, the car approached the crossing again at
just the wrong moment. A single brake command left the car overlapping
the second walker at **8.30 s**. Reassessing the crossing gave the car
time to brake again, with **3.07 m** of minimum sampled clearance.

Open the [interactive replay](../../../showcases/automotive/intersection/index.html)
locally. Choose **Repeat**, jump to the second risk decision at 6.62 s,
then switch to **FirstOnly** and advance to 8.30 s. The dashed comparison
uses the unbraked car's position. The
[Qtenv excerpts](../../../showcases/automotive/intersection/qtenv.mp4)
show the corresponding in-vehicle exchanges, including the two CAN buses.
The [full comparison](../../../tests/reports/black-box/17/comparison.csv)
covers 55 runs, of which 17 are available in the replay.

## What changes after the first stop?

The [SUMO junction](scene.md) has two cyclists, cross traffic and a
westbound observer. The approaching car has a green light. A parked
van conceals the walker on an independent path just before the stop
line. SUMO advances the pedestrian without evasive action and the car
without automatic yielding to this path. At every 20 ms step the scorer
finds the shortest distance between the walker centre and the car's
4.5 × 1.8 m rectangle, then subtracts the walker radius of 0.30 m.
A nonpositive result means sampled contact. The metric saturates at
−0.30 m inside the rectangle and cannot measure impact severity.

The [single-intervention experiment](../emergency/) issued one warning.
Here the car also projects the most recent usable tracks at every
traffic step. A roadside observation taken at 2.60 s is still within its
500 ms age limit when the predicted arrivals enter the two-second
horizon at 3.04 s. The car can therefore warn before the 3.10 s sample.
At each subsequent decision it distinguishes a new conflict from a
previously identified walker who has yet to clear the lane.

| Time | Recorded event in Repeat | Consequence |
| ---: | --- | --- |
| 3.040 s | The car predicts the first conflict | A numbered command enters the onboard processor |
| 3.2404 s | The actuator starts reducing its speed cap | The first lower SUMO speed appears at 3.28 s |
| 6.080 s | The first track clears the lane margin | Command 17 cancels braking and the car starts moving again |
| 6.620 s | The car travels at 1.352 m/s and predicts a second conflict | Command 18 requests a second intervention |
| 6.8204 s | The actuator starts the second ramp | At 8 s the car is stationary at x = 49.535 m |
| 9.680 s | The second walker clears the margin | Command 34 withdraws the request |

At 6.62 s, dividing the remaining 6.22 m by the current speed would
predict more than four seconds to the crossing. Accounting for the
configured 2.6 m/s² acceleration toward 10 m/s puts the car there
in about 1.73 s. The walker is due in 1.98 s, within the 300 ms
separation threshold. The acceleration bound describes this approach.
It does not predict general driver behaviour.

Once braking starts, a longer predicted car arrival time is a consequence
of braking. Withdrawing on that basis would undo the intervention. For
this northbound crossing, the car retains the identified hazard until
the projected walker passes 1.5 m beyond the lane centre or the track
expires. **Loss of evidence can therefore cause a withdrawal even when
the crossing remains occupied.** Watch the cancellation intervals in
**Queued** to see why this matters.

## Follow the command and its recovery

Every 200 ms of sustained risk the car issues a fresh authenticated
snapshot, valid for 700 ms. It follows the [zonal path](../vehicle/)
through CAN FD, a shared Ethernet uplink and a second CAN FD bus.
Renewal keeps the original actuator onset and ramp while evidence is
continuous. A cancellation stops either a pending or active request.
The `ValidityGap` control spaces renewals farther apart than the 150 ms
validity. Each new request must wait its own 290 ms, so none takes effect.

The 2 ms budget begins at command admission and ends at acceptance.
The 200 ms actuator delay follows acceptance. `SlowCpu` and `Restart`
both use 3 ms verification, so both miss that budget. In `Restart`,
a crash at 3.041 s interrupts the first job. After startup at 3.141 s,
the controller accepts serial 2 at 3.243313 s. Braking starts at
3.443313 s and clearance falls from 3.367 m to 2.817 m. `RenewLost`
drops serial 1 at the sender and also recovers on serial 2.
The 3.05 s lifetime in `FirstOnly` keeps the first release within one
traffic step of `Repeat`. Both the lifetime and renewal policy change.

## When a trustworthy observation arrives too late

The [signed profile](trust.md) adds a certificate and signature to
each Collective Perception Message (CPM). It uses public test keys
and an experimental envelope. The receiver checks the issuer, validity
window, station identity and signature before decoding observations.
The service times below are simulation inputs. They do not measure
cryptographic throughput on the host.

| Profile | Reports submitted | Checks completed | Queue drops | Remote observations accepted | Minimum clearance |
| --- | ---: | ---: | ---: | ---: | ---: |
| Signed, one sender | 30 | 30 | 0 | 30 | 3.367 m |
| SignedDual, two senders, 2 ms service | 60 | 60 | 0 | 60 | 3.367 m |
| Queued, two senders, 320 ms service | 60 | 45 | 15 | 30 | Contact |
| Invalid signature, expired certificate or wrong identity, each | 30 | 30 | 0 | 0 | Contact |

The two dual-sender runs have the same two-place queue, including the job
in service. The 60 checks in `SignedDual` occupied the simulated verifier
for 0.12 s. In `Queued`, 45 checks took 14.4 s, or 90% of the 16 s run.
These service times describe simulated workload, not host CPU usage.

In `Queued`, all 45 completed checks passed, but only 30
observations entered the tracks. The first warning at 3.061488 s was
withdrawn at 3.12 s when the previous evidence aged out. Further short
requests also ended before the actuator could respond. Only local sensing
at 4.70 s sustained a request long enough to brake, by which time contact
was unavoidable under these dynamics.

## Which radio comparison is meaningful?

Sixteen stationary background stations generated 240 Cooperative
Awareness Messages in each loaded run. In the two burst runs the same
stations also submitted 960 Decentralized Environmental Notification
Messages, starting near 2.8 s. The car bases braking on perception only.
These competing messages change access to the channel.

| ITS-G5 case | Peak local busy ratio | Remote observations accepted | Longest gap between acceptances | Contact |
| --- | ---: | ---: | ---: | --- |
| Urban | 0.38% | 30 | 0.50 s | No |
| Traffic | 3.58% | 30 | 0.50 s | No |
| Congested | 17.86% | 22 | 4.92 s | Yes |
| Unregulated | 80.26% | 24 | 3.73 s | Yes |

Disabling decentralized congestion control raised peak occupancy.
Two additional accepted observations did not restore continuity near
the crossing. Both burst runs withdrew the first request at 3.12 s.
The peak is the maximum of 160 observations at the car. It describes
this receiver and workload, not an entire road network.

For the separate [NR-V2X Mode 2 comparison](../sidelink/), the periodic
source offered the same 149 unsigned payloads at the same times on
ITS-G5 and the experimental resource grid. Median observation age at
acceptance was 1.23 ms and 3.00 ms respectively. Both runs left
3.367 m of clearance. When a competing observer used the same resource,
the grid recorded 149 collisions and the car accepted no remote tracks.
Selecting a separate subchannel restored 149 remote acceptances. The
pool bypasses GeoNetworking and the radio physical layer. This comparison
cannot rank deployed radios, and the 128-byte pool limit excludes the
signed profile.

## Position errors and the cost of requiring agreement

A 0.70 m northward reference error shifts a 1.4 m/s walker's apparent
arrival by 0.50 s. That exceeds the 0.30 s threshold. In `Bias` the
car waited until 4.70 s and overlapped the walker. `Margin` allowed an
extra 0.50 m of travel uncertainty, equivalent to 0.357 s at this speed,
and left 2.689 m of clearance. The allowance is a sensitivity parameter,
not a calibrated confidence interval. A separate 0.18 m/s drift run
missed the warning entirely. `Outage` suppressed the roadside fix from
2.7 s until 5 s and produced an early withdrawal.

Requiring two consistent sources also has a cost. With both remote
observers, `Agreement` warned at 3.04 s. With only the roadside reporter,
`SingleVote` had to wait until the car's own sensor could corroborate
the observation at 4.70 s.

### Paired sensor trials

For each seed we held the roadside detection log and encoded CPMs fixed
within each route. The sensor missed 30% of visible targets in expectation
and added Gaussian position errors with a standard deviation of 0.4 m
per axis. Only the arrival allowance changed between paired policies.

| Seed | Baseline clearance | With 0.50 m allowance | Change in signed margin |
| ---: | ---: | ---: | ---: |
| 0 | Contact | Contact | 0.000 m |
| 1 | Contact | 0.555 m | +0.855 m |
| 2 | Contact | 0.169 m | +0.469 m |
| 3 | 0.294 m | 1.050 m | +0.756 m |
| 4 | Contact | 0.574 m | +0.874 m |
| 5 | 1.853 m | 1.853 m | 0.000 m |

Each contact in this table reached the −0.30 m floor. The added
allowance reduced contact from four encounters to one in these six
pairs. Neither policy warned in any of the six clear-route pairs.
The clear walker arrives six seconds later, so this control says
little about false alarms in close near misses. These are exploratory
results on one geometry and cannot establish fleet-level rates.

## Reproduce the study

Use the [extended framework](../../../README.md#extended-framework)
with SUMO, the libsodium shared library and PyCryptodomeX 3.24.2.
From the repository root with the simulation environment active, run

```bash
make -j4 MODE=release
python3 examples/automotive/intersection/check.py --mode release --jobs 3
```

The first printed directory contains a folder per run, a CSV and
`data.js` for the offline viewer. Each run retains the SUMO samples,
OMNeT++ scalars and vectors, and four wired packet captures. In the
CSV, `reports` counts accepted remote objects. A single CPM can
contribute two objects. `trusted` counts positive verification
decisions before observation-age checks. Missing commands and
accepted commands over budget occupy separate columns. Empty times
denote absent events.

`median_age_ms` measures the age of accepted remote observations.
`max_gap_s` is the longest interval between consecutive acceptances,
excluding the intervals at the beginning and end of the run.
`max_delivery_ms` measures the longest admission-to-acceptance delay
among commands that arrived.

On the conflict route, an unbraked car travelling at 10 m/s from
x = 5 m at 0.02 s would reach the first walker's near edge at x = 54.7 m
at 4.99 s. Subtracting the first brake onset gives `lead_at_first_brake_s`.
For example, the car began braking 1.750 s before that reference time
in `Urban` and 0.090 s before it with onboard sensing alone. This
column is empty for clear routes and runs without braking.

See the [design](../../../plan/pending/resilient-urban-intersection.md)
and [verification evidence](../../../tests/reports/black-box/17/README.md)
for the reference versions, controls and limits.
