# Does an authenticated brake command arrive in time?

A warning generated at 110 ms reached the direct actuator at 110.502 ms
with authentication. Adding end-to-end protection moved first application
to 115.520 ms. Most of the difference comes from waiting for the second
good snapshot to reach the valid receiver state. The first snapshot
already passed authentication.

## Repeat the comparison

Use extended INET, SUMO and Linux with OpenSSL 3 development headers
present when compiling RODAS and `libcrypto.so.3` available at runtime.
Only the authentication option loads the library. Install
`pycryptodomex` (tested with 3.24.2) in the Python environment for the
independent reference. With the built environment active, run from the root.

```sh
python3 examples/automotive/authentication/check.py
python3 examples/automotive/authentication/check.py --mode debug
```

The checker writes captures, logs and vectors under the printed output
directory. Each of three routes runs the same nine snapshots with each
of four protection choices. Four more cases change snapshot four and
ten controls exercise processor load, restarts, expiry and cancellation.
The measurements below are from OMNeT++ 6.5.0 and SUMO 1.25.0.

| Protection | CAN FD data (B) | First bus total (µs) | First application on direct CAN FD (ms) | Via [ACF](../acf/) (ms) | Via FlexRay (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plain | 8 | 1,037.0 | 110.486 | 110.599 | 112.226 |
| Profile 5 | 12 | 1,192.5 | 115.503 | 115.634 | 117.226 |
| Authentication | 12 | 1,187.0 | 110.502 | 110.632 | 112.226 |
| Both | 16 | 1,344.5 | 115.520 | 115.668 | 117.226 |

Bus totals sum nominal and data-rate time on the first CAN segment for
all nine frames, including interframe spacing. Stuffing depends on bytes.
The FlexRay cases use the same static slot 3. Repeating a slot can trigger
another verification without a new application command. Times are measured
from simulation start. Application here means the brake controller issued
its request. SUMO updates the vehicle on a later step.

## Reconstruct the source capture

[BrakeExperiment](BrakeExperiment.ned) selects the complete unit size.
CAN ID 0x100 carries 8, 12 or 16 bytes with bit-rate switching. The
gateway and receiving adapter must agree on this size. FlexRay slot
padding follows the unit and is excluded from verification. In separate
initialization checks the 16-byte combined unit was rejected with a
seven-word static slot and authentication was rejected on Classical CAN.
The normal eight-word slot holds the entire combined unit.

1. At admission, freeze the serial, generation time in milliseconds,
   duration in milliseconds and deceleration or cancel flag as an
   eight-byte [snapshot](../../../src/rodas/applications/automotive/vehicle/BrakeCommand.h).
2. If enabled, end-to-end Profile 5 produces a 12-byte unit. The
   little-endian CRC precedes an eight-bit counter starting at zero,
   the snapshot and one reserved zero. The reference appends the
   little-endian Data ID 0x1234 when computing the CRC.
3. For authentication, use the MAC input order of
   [AUTOSAR R24-11 SecOC §5.1.2 and §5.3.2](https://www.autosar.org/fileadmin/standards/R24-11/FO/AUTOSAR_FO_PRS_SecOcProtocol.pdf).
   Calculate AES-CMAC over the two bytes `32 10`, the complete eight-
   or twelve-byte unit and a big-endian four-byte freshness counter.
   Append its low byte followed by the first three MAC bytes. The
   synthetic public key is the byte sequence 00 through 0f in hex.
   The reference uses PyCryptodome and compares every source CAN
   payload in the twelve route controls with the OpenSSL result.
4. Both endpoints start at zero. The first transmission uses one.
   Reconstruct a forward increment of 1 through 8 modulo 256.
   A repeat or a larger gap is stale. Commit the new full counter
   only after MAC verification. The sender stops at exhaustion.
   Verify Profile 5 next, then check serial, generation and expiry.

The counter policy, key, Data IDs, fault schedule and execution times
belong to this experiment. There is no key provisioning, cold restart
synchronization, anti-rollback storage or hardware timing claim. Warm
restart keeps the in-memory counters. Nine increasing snapshots alone
cannot prove retention or cover a low-byte wrap.

## Interpret failures

Generation takes 50 µs and verification 80 µs on separate simulated
ECUs. The serial is allocated before queuing. A higher-priority 6 ms
background task moves the first authenticated application to 116.254 ms.
Zero CPU cost gives 110.372 ms. Jobs outstanding at endpoint restart
are discarded on return. `Interrupted` completes a verification job
after restart without applying its command.

In the combined cases a corrupted tag gives authentication code 2,
a repeated unit gives 1 and omission yields no check at all. A valid
tag over a deliberately damaged CRC passes authentication and yields
Profile 5 results 4 then 1. In all four cases serial four is absent
at the actuator and serial five gets through. See [check.py](check.py)
for the complete expected sequences.

For a single request expiring at 1.110 s, `BeforeExpiry` finishes
one femtosecond early, applies and immediately releases at expiry.
`AtExpiry` and `Expired` never apply. The offsets use the exact
direct-route transit time of this fixture. A bad cancellation leaves
the original release at 1.110 s. With two active causes, cancelling
one leaves the second in force until 2.210 s.

## Counter and key updates

Compare `LaggingReceiver` with `TrustedSync` to see why the counter byte
alone cannot identify the full freshness value after a wrap. `KeyChange`
and `KeyMismatch` apply the replacement key at both endpoints or only
at the sender. These are scheduled, trusted inputs. The
[profile comparison](../../../tests/reports/conformance/autosar.md)
describes the wire checks and the limits of the simulated update.

`ReservedFreshnessRestart` enables a simulated persistent sender fence with a reservation size of four. Before transmitting, the sender reserves a range; after its configured crash, it resumes beyond the reserved range so that a potentially transmitted freshness value is not reused. `python3 check_reservation.py` checks the captured values and receiver decisions. The fence survives an ECU crash only within the running simulation; it is not durable storage, and its public synthetic keys and configured trusted update are not a production key-management service. A larger gap caused by further crashes or losses may require trusted resynchronization.

`FileReservation` adds an opt-in single-writer reservation file. The sender
reads its previous upper fence at process startup and replaces it before using
a newly reserved range. An invalid file or failed write stops the simulation.
The file supports the separate-process experiment in
[`check_autosar27.py`](check_autosar27.py); it is not a storage service and
has no modeled power-loss durability, transactional recovery, concurrent
writers, or key persistence. The second process needs a configured trusted
receiver checkpoint when its resumed counter exceeds the receiver window.

Use `verifiedFreshnessFile` to retain the receiver's last verified full
counter across orderly restarts. Run `python3 check_autosar28.py` here to
see the receiver reject a repeated sequence and accept the next one.
The [checkpoint experiment](../../../tests/reports/conformance/autosar-28.md)
also checks a bad tag, malformed state and a failed write. This local file
requires a single writer and provides no authenticated peer synchronization.
