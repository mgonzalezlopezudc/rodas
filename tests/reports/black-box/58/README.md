# Review 58 · Sampling phase on an ideal 10BASE-T1S line

The [offline receiver](../../../../python/rodas/automotive/t1s.py) now
accepts a signed offset from each half-bit centre. Positive offsets
sample later. The default remains zero. An offset must lie strictly
between −20 and +20 ns and on the sampling grid. The [new unit test](../../../../python/rodas/automotive/test_t1s_phase.py)
uses four isolated voltage samples to distinguish the requested instants
from the default. It also checks seven invalid offsets.

For an open stub, [the sweep](phase.py) encodes bytes 0 through 63.
It holds the arrival time at 60 ns and threshold at 0.1 V and moves the
sampling phase from −18 to +18 ns in 2 ns increments. The 1 and 2 ns
grids give identical [outcomes](phase.csv) for all 228 combinations.
In 68 combinations all 640 line bits match. The other 160 produce an
indeterminate level. These are deterministic inputs, so the ratio
cannot be interpreted as a field error rate.

| Stub delay one way | Offsets with complete recovery among those sampled |
| --- | --- |
| 10 or 12 ns | All 19 |
| 14 ns | −16 through +18 ns |
| 16 ns | +4 through +18 ns |
| 18 ns | +12 through +18 ns |
| 20 through 30 ns in 2 ns steps, or 40 ns | None |

The [ngspice comparison](../../../../examples/automotive/edge/check_waveform30.py)
also passed at the original 10 ns stub setting. The largest sampled
voltage differences were below 3.35 × 10⁻¹⁴ V for the matched load
and 2.13 × 10⁻¹⁰ V for the high-resistance approximation to an open
circuit. The two solvers share the drive. The circuit comparison does
not independently validate the phase sweep or model a measured cable.

Run `python3 tests/reports/black-box/58/phase.py` and the [ledger](../45/executions.csv)
commands with ngspice available. To inspect an early sample, run
`python3 python/rodas/automotive/t1s.py 10 out/r45/sample.csv --phase-ns=-2`.
Timing is still supplied externally. Final-edition limits, transceiver
measurements, clock recovery and coupling back to PLCA remain open.
The [three electrical projects](../../conformance/physical-roadmap.md)
retain their missing verdicts.
