# Replaying 10BASE-T1S data through an ideal junction

A capture tells us which bytes arrived. To examine reflections we need a drive waveform, a channel and a receiver. The [first offline model](../../../python/rodas/automotive/t1s.py) supplies those three elements for a fixed, lossless example. It reads data bytes after the packet simulation has finished, so electrical behavior cannot change medium access or packet delivery.

## From bytes to voltage

The experiment uses the data code groups and differential Manchester rules in the [IEEE 802.3cg task force draft D0.3, clause 147](https://www.ieee802.org/3/cg/public/Nov2017/8023cg_D0p3_T1S_revB.PDF). Each byte supplies two nibbles, low first. Each nibble selects a five-bit group, sent least significant bit first. A transition starts every 80 ns bit. A one adds a transition 40 ns later. The first 64-byte capture record in FourOpportunities therefore supplies 640 line bits spanning 51.2 µs. That duration excludes idle, framing and control symbols.

Three ideal 100 Ω lines meet at a junction. Their one-way delays are 20 ns from the source, 40 ns to the matched receiver and 10 ns to the stub termination. For a 1 V incident step the other two lines initially look like 50 Ω in parallel combination, so the junction rises to 2/3 V. With an open stub the wave returns 20 ns later. It contributes another 4/9 V at the junction, and subsequent reflections alternate in sign. A matched stub removes that echo. The receiver uses a supplied arrival time and compares the signs at the centres of both half-bits.

## Independent circuit comparison

The [replay checker](../../../examples/automotive/edge/check_waveform30.py) supplies the same drive to the recurrence and to ngspice 45.2 transmission lines. The circuit uses a matched source with twice the incident voltage, a 0.1 ns rise time and at most 0.5 ns between transient integration points. The line parameters REL and ABS are both 10 to suppress excessive breakpoint insertion after repeated reflections. An earlier near-open run stopped with a timestep error. These are numerical settings for this experiment.

For each node and load the comparison starts 5 ns after nominal arrival and repeats every 10 ns for 5,120 samples. It takes the first solver sample at or after each target, allowing at most 1.01 ns of displacement. The 10 µV tolerance is a numerical test threshold.

| Stub termination | Voltage comparisons | Largest absolute difference | Recovered bits |
| --- | ---: | ---: | ---: |
| 100 Ω | 15,360 | 3.35 × 10⁻¹⁴ V or less | 640/640 |
| Open, approximated by 1 TΩ in the circuit | 15,360 | 2.13 × 10⁻¹⁰ V or less | 640/640 |

The [unit tests](../../../python/rodas/automotive/test_t1s.py) also compare 1 ns and 2 ns sampling for all byte values and exercise a shorted stub, missing transition and truncated input. The circuit independently checks line propagation at off-edge samples. Both paths share the encoder. The draft, ideal parameters and known timing leave final-edition electrical limits, actual cable measurements, clock acquisition, collisions and PLCA feedback open in the [roadmap](physical-roadmap.md).

With the release environment loaded and ngspice on PATH, run the following from the repository root. The first command exports an illustrative one-byte trace for hexadecimal 10. The second runs the capture comparison.

```bash
PYTHONPATH=python python3 -m rodas.automotive.t1s 10 out/t1s.csv
python3 examples/automotive/edge/check_waveform30.py
```
