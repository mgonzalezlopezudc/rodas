# Which warning reaches the brake first?

Open [the replay](index.html) directly in a browser. It includes the measured
data, so playback works offline. On the straight road, compare the hybrid
and adaptive cases with a one-way radio failure. Jump to the lead brake, then
watch which message reaches the rear and whether the actuator responds.
The [experiment guide](../../../integrations/simu5g/) explains the different
brake times and the limits of each radio model.

At the junction a third party observes a crossing car. Follow the counts from
the observing vehicle to the multi-access edge computing (MEC) host and the
receiver, then compare the reported risk with the speed requests. The motion
between SUMO samples is interpolated. The scenery, coverage and paths through
the infrastructure are illustrative. A request to stop does not establish
that the vehicle stopped or would otherwise have collided.

## Replace the recordings

Build the [optional integration](../../../integrations/simu5g/#build-the-optional-modules)
and select its environment. From the repository root, run the following
commands. Use the directory printed by the comparison in place of
`out/cellular-RUN` and choose a new destination for the crossing recording.

```sh
python3 integrations/simu5g/examples/braking/compare.py --jobs 3
python3 showcases/wireless/cellular/export.py out/cellular-RUN
python3 showcases/wireless/cellular/record_crossing.py out/cellular-crossing
python3 showcases/wireless/cellular/export_crossing.py out/cellular-crossing
```

The [cooperation comparison](../../../integrations/simu5g/examples/braking/cooperation.md)
also produces a compatible `MecPerception` directory. Pass it directly to
`export_crossing.py` to reuse the same recording.

## Explore the fleet

[Radio resources](fleet/index.html) connects the moving cars to each transmission attempt.
[Path comparison](comparison/index.html) summarizes matched offers across road types,
loads and seeds. See the [experiment protocol](../../../integrations/simu5g/examples/fleet/)
for the commands that regenerate its data. The [connected driving replay](driving/index.html)
follows an edge decision back to the car and the resulting SUMO motion.
