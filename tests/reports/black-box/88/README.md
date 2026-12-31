# Review 88 · PC5 pool continuity during acquisition

The [braking scenario check](../../../misc/cellular/check_pool_transition.py)
keeps the previous time pool in use during each scripted acquisition.
After a replacement arrives, the next request selects a resource from the
new bitmap. The simulation uses one Mode 2 pool shared by three stations,
one carrier, 1 ms slots, and no cellular UEs.

[TS 38.331 V16.21.0](../../../../doc/project/evidence/standard/3gpp/ts-38331-v16.21.0/sources.csv)
§5.8.9.1.1 on printed page 225 distinguishes parameters supplied by
preconfiguration, system information and dedicated signalling. During
a transition the old parameters remain applicable until acquisition of
the new ones. Here a scenario manager supplies the source changes
directly. The experiment tests the time-pool effect of that rule.
Cell detection, SIB12 assembly, RRC message processing and per-UE receive
monitoring remain outside the [model](../../../../integrations/simu5g/sidelink/model.md).

| Source event | Request in ms | Physical slot | Remaining reservations |
| --- | ---: | ---: | ---: |
| Preconfigured at startup | 310 | 312 | 9 |
| Acquiring at 360 ms | 410 | 412 | 8 |
| Common at 460 ms | 510 | 514 | 9 |
| Acquiring at 560 ms | 610 | 614 | 8 |
| Dedicated at 660 ms | 710 | 716 | 9 |
| Acquiring at 760 ms | 810 | 816 | 8 |
| Preconfigured at 860 ms | 910 | 912 | 9 |

The three ten-bit patterns admit slots ending in 2, 4 and 6 respectively.
Each selection window from request +2 through +9 contains exactly one
eligible slot on both subchannels. The fixture checks the complete pair
list and selection of subchannel 0, then correlates each packet tree with
an attempt and destination delivery report at the end of the expected
slot. These are simulator reports. No payload or radio capture is used.

The model keeps a ten-period reservation during acquisition and starts a
new selection when the map changes. Re-evaluation and remaining-count
checks cover that policy. Three separate controls require the matching
failure diagnostics for acquisition at initialization, an unknown source
and a replacement at 311 ms while the first transmission is pending.
These controls and the grant counts are simulator regressions.

A second run moves the source transmission from slot 908 to slot 907.
After delivery at 908 ms the simulator accepts a common bitmap at 908.5 ms.
The old slot would have ended at 909 ms. Before the fix its empty queue
entry still blocked the update. The regression checks the new source report
and completion through 916 ms. It sends no further request on this map.

## Reproduction

Use an extended INET build and a matching Simu5G installation. Build the
adapter with `make -j4 MODE=release simu5g` and repeat in debug. The
[ledger](executions.csv) lists the commands and the [input manifest](dependencies.csv)
records their dependencies. Both modes passed both positive scenarios and
all three rejection controls. The ledger also records release replays of
the existing PC5 checks after the shared pool changed.
