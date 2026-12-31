# Review 44 · Electrical model sensitivity

For the same 640 data bits the ideal 10BASE-T1S receiver recovered every
bit in 23 of 28 load and delay combinations. In five combinations it
reported an indeterminate level. The [sweep](sweep.csv) gave identical
sample-centre voltages and receiver outcomes on the 2 ns and 1 ns grids.
Every delay and sampling instant lies on both grids, so agreement says
little about behavior between samples.

The [tabulation](sweep.py) encodes bytes 0x00 through 0x3f in order. A
unit-amplitude drive reaches a junction after 20 ns and a matched receiver
40 ns later. The third arm has a variable one-way delay and termination.
The receiver uses this known arrival time and requires absolute voltage
above 0.1 V at both half-bit centres. This is an exploratory threshold.

| Stub delay | Indeterminate terminations | First affected bit, numbered from zero |
| ---: | --- | --- |
| 10 ns | Short | 0 |
| 20 ns | Open | 2 |
| 30 ns | Open | 1 |
| 40 ns | Short and open | 2 and 181 respectively |

All five finite positive loads from 25 to 400 Ω yielded the original bits
at every delay. With a 30 ns shorted stub the minimum sampled magnitude
was about 0.10000176 V. Its small margin illustrates why this result cannot
be generalized to uncertain thresholds, jitter or real cable loss.

## Independent comparison and next measurements

The [capture replay](../../../../examples/automotive/edge/check_waveform30.py)
separately used the first 64-byte frame of FourOpportunities. The maximum
off-edge differences against ngspice were 3.35 × 10⁻¹⁴ V or less for the
matched stub and 2.13 × 10⁻¹⁰ V or less for the near-open stub at 10 ns.
Those two circuit comparisons use the [earlier ideal topology](../../conformance/physical-30.md).
They do not validate the full sweep or provide measured traces.

The [physical roadmap](../../conformance/physical-roadmap.md) therefore
retains all three missing electrical assessments. For 10BASE-T1S obtain
the final edition and synchronized launch and tap measurements with
known cable and termination data. Record instrument uncertainty and
repeat with phase offsets. For 100BASE-T1 and 1000BASE-T1 obtain separate
training and channel evidence. For FlexRay capture idle, wakeup and active
transitions at both ends of a passive bus before adding an active star.

Run the tabulation from the project root and compare the saved observations.

```bash
python3 tests/reports/black-box/44/sweep.py >out/sweep.csv
diff -u tests/reports/black-box/44/sweep.csv out/sweep.csv
```

[Replay command and outcome](executions.csv) · [Python unit runs](../34/executions.csv) ·
[Dependencies](dependencies.csv) · [Input hashes](inputs.sha256) · [Reproduction](../34/README.md)
