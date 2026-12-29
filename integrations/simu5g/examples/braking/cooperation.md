# Cooperative experiments over NR

Run these experiments after building RODAS and Simu5G in the same mode, with
`SIMU5G_ROOT` set as in the [integration guide](../../README.md).

```sh
cd integrations/simu5g/examples/braking
rodas --release --simu5g -u Cmdenv -f cooperation.ini -c MecPerception -r 0
rodas --release --simu5g -u Cmdenv -f cooperation.ini -c MecPlatoon -r 0
```

In `MecPerception`, the front station observes the middle station at a SUMO
junction using an ideal circular 120 m sensor. Its UDP reports travel from
UE 0 through the NR network and a predeployed MEC application to UE 1. The
rear station predicts closest approach from the received position and velocity
and its own mobility. A predicted miss within 8 m in the next 5 s requests a
zero speed limit. The source samples a real third vehicle, but this sensor has
no occlusion, noise, false detections or missed detections within its range.
The junction's traffic signals and SUMO's own vehicle behavior also affect the
outcome, so a report or a speed request alone does not establish a prevented
collision. This experiment is not an ETSI CPM implementation.

`MecPlatoon` uses the straight-road configuration. UE 0 reports the front
vehicle to UE 2 on the middle vehicle, and UE 2 reports the middle vehicle to
UE 1 on the rear vehicle. Each follower uses the latest received predecessor
state and its own speed to calculate a speed limit from a 2.67 s target headway
and a 10 m standstill gap. These parameters and the proportional gain are
illustrative, not a calibrated or stability-validated platoon controller. The
underlying SUMO model and its safety rules remain active.

The MEC application serves reports one at a time, holds at most four reports
including the one in service, and checks their age
both on arrival and after the configured processing delay. Receivers discard
expired and reordered reports and release their speed limit when reports time
out. The `MecPerceptionNoReports` and `MecPlatoonNoReports` configurations
suppress reports. `MecPerceptionStale` and `MecPlatoonStale` delay processing
beyond the 500 ms validity period. `MecPerceptionOverload` and
`MecPlatoonOverload` slow service and reduce capacity so that incoming reports
can fill the queue. `queueWait` records time waiting before service, excluding processing time.
Compare the `reportSent`, `reportQueued`,
`reportRelayed`, `queueDropped`, `queueWait`, `reportReceived`, `reportDropped`, `risk`,
`speedCommand`, and `controlReleased` recordings with SUMO mobility results.
A speed command records a request. Inspect the
vehicle mobility trace to establish actuation.

## From a request to a measured speed

Run `python3 cooperation.py --jobs 2` in the braking example directory. The
script records SUMO positions and speeds alongside the application vectors
and writes a separate directory for each of the eight cases. In the
[seed-zero results](../../../../tests/reports/black-box/21/cooperation.csv),
the 8 s crossing and 3 s platoon runs both show a difference between nominal
service and missing or expired reports.

| Scenario | Reports received at rear | Rear speed requests | Minimum rear speed |
| --- | ---: | ---: | ---: |
| Crossing | 79 | 17 | 3.21 m/s |
| Crossing without reports or with expired reports | 0 | 0 | 8.00 m/s |
| Crossing with queue overload | 1 | 1 | 8.00 m/s |
| Platoon | 29 | 29 | 13.37 m/s |
| Platoon without reports, with expired reports or with overload | 0 | 0 | 15.00 m/s |

The crossing controller withdraws a request as soon as a fresh report clears
the risk or the last relevant report reaches 500 ms of age. The validity
clock starts at observation, so queueing consumes part of that budget. Under
overload, one stop request produced no reduction in the run's minimum speed
relative to the no-report control. Even the nominal crossing produced no
complete stop by the receiving car. None of the eight runs recorded a
collision, including the controls.

The sent count covers every sender. At the end of a run some packets can
still be in transit or in the queue. In the platoon, the MEC host forwards
to either follower, whereas the receiver columns cover only the rear car.
A forwarded report therefore need not appear in the rear count.
