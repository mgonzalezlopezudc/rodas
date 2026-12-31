# Review 102 · PC5 receive monitoring and exceptional transmit selection

The [fixture](../../../misc/cellular/check_pool_monitoring.py) separates
the slots where a station can transmit from those where the destination
monitors sidelink control information (SCI) and data. A dedicated
transmission in slot 716 succeeds at resource selection but produces
no delivery. The receiver monitors residues 4 and 8 of each ten-slot
period, while that transmission occupies residue 6. With normal sensing
unavailable, the same connected selector switches to the exceptional
pool and the destination reports delivery in slot 818.

## Configuration and observations

Each of the last two SIB12 configurations spans two segments.
Together the segments encode a normal transmit pool with ID 1,
an exceptional transmit pool with ID 2 and a separate receive pool.
The UPER encoding uses the [Review 97 profile](../97/README.md#encodings-and-limits)
with the following ten-bit maps.

| Pool | Time map | Required physical slots |
| --- | --- | --- |
| Common receive before 1260 ms | `0000100010` | 314, 418, 518, 614, 818, 1018, 1114 |
| Common receive after 1260 ms | `0000001000` | 1316 |
| Common normal transmit | `0000100000` | 314, 614, 1114, 1414 |
| Dedicated normal transmit | `0000001000` | 716, 916, 1216, 1316 |
| Common exceptional transmit | `0000000010` | 418, 518, 818, 1018 |

For every request the checker compares both candidate subchannels,
selection, attempt and destination reception by time and packet tree.
At 1260 ms a new SIB12 changes only the receive map. Dedicated slot
1316 now delivers, while common slot 1414 after release does not. In
slots 716, 916, 1216 and 1414, monitoring, both stages of SCI and data
decoding must all report zero. Each of these requests ends with a
`noDelivery` drop. On all other opportunities the same indicators
must be one and the destination must report the matching tree and slot.

The first configuration has no exceptional pool. At 230 ms, missing
sensing results produce a blocked report between requests. The second
configuration supplies the exceptional map. The model then bypasses
normal sensing exclusions, grant reuse and the configured preference
for subchannel zero. The four exceptional attempts use both subchannels
and report zero remaining reservations. The observations distinguish
this trace from always choosing the preferred subchannel. They cannot
establish a probability distribution.

The dedicated message includes `sl-UE-SelectedConfig-r16` setup with
all optional fields absent, enabling exceptional selection while connected.
The trace covers establishment, dedicated setup, suspension, resume,
rejection, a second resume and setup, then release. After suspension
and release the dedicated map no longer controls selection. A separate
run requires an invalid-transition diagnostic and failure when a resume
is requested from idle.

## Scope and reproduction

[TS 38.331 V16.21.0](../../../../doc/project/evidence/standard/3gpp/ts-38331-v16.21.0/sources.csv)
§§5.8.7–5.8.8 describe receive monitoring and transmit configuration.
[TS 38.321 V16.13.0](../../../../doc/project/evidence/standard/3gpp/ts-38321-v16.13.0/sources.csv)
§5.22.1.1 distinguishes a random draw from the pool from selection
among sensed candidates. The experiment supplies sensing availability
and connection events directly. It uses one shared configuration,
one active receive map at a time and no infrastructure UEs. Handover target
pools, full connection procedures, sensing readiness derived from radio
observations and distinct per-UE configuration remain open.

Use matching extended INET, RODAS and Simu5G builds. The [ledger](executions.csv)
includes the earlier PC5 checks. The [manifest](dependencies.csv)
identifies the sources and test helpers.

```bash
export TMPDIR="$PWD/out"
source setenv
unset OMNETPP_NED_PACKAGE_EXCLUSIONS
python3 tests/misc/cellular/check_pool_monitoring.py --mode release
python3 tests/misc/cellular/check_pool_monitoring.py --mode debug
```
