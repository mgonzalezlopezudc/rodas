# Vehicle obstruction at 5.9 GHz

At 0.85 s a passing car weakens the signal at 354 receiver positions. Give
that vehicle the shape and materials of the example truck and the count rises
to 1,298. SUMO follows the same trajectory in both runs. Only the geometry
INET sees changes.

Trace the paths from the fixed 10 mW source to all 3,731 receiver positions as
the vehicle passes.

![Twelve measured maps showing attenuation moving eastward across the grid for a car or truck, alone or with two other cars.](coverage.png)

## Reproduce the comparison

Use the [extended release build](../../../../README.md#extended-framework)
and run from this directory. The script uses the OMNeT++ Python environment,
NumPy and Matplotlib. The default interface to SUMO (TraCI) needs a local
`sumo` executable.

```sh
rodas --release -u Cmdenv -c General -r 0..3 --result-dir=results
python3 plot.py results
```

The script reads `SumoCoverage.probe`'s `receivedPower:vector` in watts
from `coverage-0.vec` through `coverage-3.vec`. It checks the conditions,
sample grid, common reference and recovery of a fixed path, then writes
`results/coverage.png` and `results/coverage.csv`.

The four 2.5 s runs use seed set 0 and SUMO seed 42. Each condition has one
deterministic run. There is no warm-up or sample exclusion. The grid points
are spatial measurements within each run. They do not provide independent
replications for confidence intervals.

To compare with SUMO running inside OMNeT++, repeat the measurement
in a separate directory.

```sh
rodas --release -u Cmdenv -c General -r 0..3 '--*.sumoManager.backend="embedded"' --result-dir=embedded
python3 plot.py embedded
diff results/coverage.csv embedded/coverage.csv
```

With OMNeT++ 6.5.0 and SUMO 1.25.0 the two backends produced identical
CSV summaries. Comparing the underlying `receivedPower` vectors also
gave identical times and powers for all 59,696 samples (four runs,
four snapshots per run and 3,731 positions per snapshot).

| Traffic | Central vehicle | Attenuated at 0.85 s | At 1.65 s | At 2.45 s |
|---|---|---:|---:|---:|
| Sparse | Car | 354 | 429 | 312 |
| Dense | Car | 758 | 969 | 739 |
| Sparse | Truck | 1,298 | 1,295 | 1,058 |
| Dense | Truck | 1,702 | 1,835 | 1,485 |

## Read a map

The road runs east along y = 0 m. The source at (−11, −12) m illuminates
a 91 × 41 grid spaced at 1 m, starting at (−56, 2) m. Source and receivers
are at 1.3 m. The central vehicle moves east at 8 m/s. Dense runs add one
car 16 m ahead and another 16 m behind. These are controlled traffic
patterns chosen for the example.

`SumoCoverageProbe` multiplies the source power by INET's free-space
distance factor and dielectric obstacle factor. The probe samples after
the preceding 100 ms SUMO step. The 0.05 s reference precedes the first
departure. Each cell shows 10 log₁₀(clear power / current power) in dB.
For example, the receiver at (−11, 10) m sees the central car's cabin at
0.85 s. The same link is clear at 2.45 s. The CSV counts every cell with
power below its own reference and separately counts those below an
illustrative −85 dBm threshold.

For the default car, a horizontal ray at this height crosses the glass
cabin. For the truck in [truck.xml](truck.xml), it can cross a solid
10 × 2.5 × 3 m aluminium body. The latter calculation can underflow to
zero power, shown in blue. The dimensions are model choices and the
metal volume is an intentionally strong obstruction. Diffraction, multipath,
interference, antenna patterns and packet reception are outside this
calculation. The plots characterize this simulated geometry only.

To try a different vehicle type, set `physicalEnvironment.vehicleGeometry`
to an XML document with a `vehicles` root and one `vehicle` per SUMO type ID.
Give the body and cabin lengths, widths, heights and longitudinal offsets
in metres. Offsets measure from the front bumper, positive forward.
The cabin rests on top of the body. Unlisted types retain the default car.
