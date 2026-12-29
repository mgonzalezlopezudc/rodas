# Driving together

Open [index.html](index.html) directly in a modern browser. All 15 runs
and their [summary](summary.csv) are bundled. Switch experiments with the
tabs or choose any row of the comparison. Changing runs within an experiment
preserves the clock position. Play at reduced speed, jump to a recorded event
or select a time on either plot.

The [experiment guide](../../../../integrations/simu5g/examples/braking/driving.md)
explains the controller, occlusion, edge migration and matched controls.
The supplied runs use OMNeT++ seed 0, SUMO seed 42, extended INET and
Simu5G in release mode. The motion, report counts, controller modes and
targets come from these runs. Buildings, trees, vehicle symbols and lane
widths are illustrations. Each event tick is an application observation.
No packet identifiers connect individual transmissions to individual
completions. Multiple events can occupy the same pixel.

## Rebuild the bundle

After the [Simu5G setup](../../../../integrations/simu5g/README.md), run
from the repository root.

```sh
python3 integrations/simu5g/examples/braking/driving.py --jobs 2
python3 showcases/wireless/cellular/driving/export.py out/driving-REPLACE
```

Replace the final argument with the directory printed by the first
command. To package another seed, record the full matrix with
`--seeds 1` and export with `--seed 1`. The exporter cross-checks each
run ID, raw event vectors and SUMO measurements against the summary. Use
`--output DIRECTORY` to write the two data files separately.

These layouts assume the supplied roads, vehicle roles, sensor parameters
and 100 ms steps. The clock aligns each SUMO sample to its publication
time in OMNeT++. For example, a speed decrease in the SUMO step starting
at 1.3 s appears at 1.4 s in the replay. The comparison table and CSV
retain SUMO step start times. Chart cursors share the replay clock.
