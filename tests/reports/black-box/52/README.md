# Review 52 · FlexRay TT-D cycle spread under opposed drift

The [mixed dual-channel configuration](../../../../examples/flexray/omnetpp.ini)
starts three controllers with a passive bus on A and a star on B. In
each run, oscillator 2 stays nominal. For each of the 40 common cycle
numbers 2–41, subtract the earliest reported start in simulation time
from the latest. This preserves startup transients. The 240 ms stop
precedes cycle-number reuse.

| Drift at nodes 0 and 1 in ppm | Largest spread in ns | Slot 1 delay from node 0 cycle start in ns |
| --- | ---: | ---: |
| 0, 0 | 25.000 | 4000.000 |
| −100, +100 | 256.086 | 4000.400 |
| +100, −100 | 231.953 | 3999.600 |
| −200, +200 | 266.478 | 4000.800 |

For all 160 [observations](drift.csv), node 0 starts its slot 1 transmission
on A and B at the same reported time. The offsets agree to the displayed
precision with 4,000 ns divided by one plus the fractional rate error
of oscillator 0. This is a local timing check. It cannot establish the
correctness of the estimated correction terms. Even the zero-drift run
shows a one-microtick spread.

All 70 protocol fixtures passed in [both builds](../45/executions.csv).
They separately exercise startup gating, loss and restoration. For
Dynamics, combine asymmetric loss with these rates and compare each
qualified pair and resulting correction with an independent calculation.
The observed maximum is descriptive and supplies no acceptance tolerance.

Run `python3 tests/reports/black-box/52/drift.py` from the activated
project root to reproduce the [vector reduction](drift.py).
