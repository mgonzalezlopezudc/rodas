# TSN receipt expiry and ingress gate boundaries

[The checker](../../misc/automotive/check_tsn_boundaries.py) varies the existing [dual-domain clock](../../../examples/automotive/backbone/failover.ini) and [camera admission](../../../examples/automotive/policing/omnetpp.ini) scenarios through command-line overrides.

## Receipt expiry and recovery

The primary timing link goes down at 420 ms, after the zone servo has recorded three updates spaced 125 ms apart. The last update arrives at 375.01493 ms. The RODAS observer measures the receipt deadline in simulation time, so two missed intervals place the deadline at 625.01493 ms and three place it at 750.01493 ms. The script re-enables the link at 770 ms. The next update arrives at 875.01493 ms and clears the loss. The checker requires the full primary and backup update timelines, exactly one primary loss at the expected deadline, exactly one restoration at that first subsequent update and no loss or restoration on the backup.

| Configured missed intervals | Last primary update before loss (ms) | Loss event (ms) | Restoration event (ms) |
| ---: | ---: | ---: | ---: |
| 2 | 375.01493 | 625.01493 | 875.01493 |
| 3 | 375.01493 | 750.01493 | 875.01493 |

This is a fixed-role receipt-monitoring regression relevant to the Sync interval and timeout behavior mapped in [the vehicle conformance matrix](vehicle.csv) under IEEE 802.1AS-2020 §§10.7.3.1 and 11.5.2.3. The script only controls link availability. Election, clock selection and accuracy require separate evidence.

## Ingress stream gate

The selected camera stream enters a gate that opens at 54 ms and closes at 54.5 ms. The test schedules two 1,200-byte UDP payloads 500 µs apart per run. At 100 Mbit/s the 1,246-byte MAC frame and eight PHY bytes take 100.320 µs to transmit. The 10 m link adds 50 ns of propagation, so each release precedes ingress by 100.370 µs. The checker verifies both release times and both service data unit arrival times and lengths. The 1,228-byte service data unit includes IPv4 and UDP headers.

| Placement | Arrival near opening (ms) | Arrival near closing (ms) |
| --- | --- | --- |
| 1 ps before | 53.999999999 rejected | 54.499999999 admitted |
| 1 ps after | 54.000000001 admitted | 54.500000001 rejected |

The test requires the rejected unit's length and back-pressure code at the expected time. It checks the admitted length and time after the meter, then requires one 1,200-byte payload at the receiver after admission. The window and frame lengths are specific to this scenario. The two cases check the configured opening and closing edges for the periodic stream gate described in IEEE 802.1Q-2022 §8.6.5.4. Gate-list capacity, equal-time event ordering and the full metering procedure require separate evidence.

All four release cases passed with the extended INET build. Run from the repository root with the RODAS environment active and the release libraries built.

```sh
python3 tests/misc/automotive/check_tsn_boundaries.py --mode release
```
