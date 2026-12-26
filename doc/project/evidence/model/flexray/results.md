# FlexRay example results

The two-channel network wakes both channels before it starts the cluster.
Start the stopwatch at the first controller's run command instead, and all
[three example networks](../../../../../examples/flexray/README.md) take about
**50.046 ms** to bring every electronic control unit (ECU) into normal active
operation. See the [schedule](notes.md).

The table uses run 0, seed set 0, a 240 ms time limit and 1 fs resolution.
The standalone RODAS release runs on OMNeT++ 6.5.0 with INET 4.8.0
reproduced the values shown. The original comparison on OMNeT++ 6.4.0aipre2
also ran each configuration in debug mode. Its 75 exported vector series
had identical sample times and values across the two build modes.

* **Coldstart** measures elapsed time from node 0's `RUN` command to the
  last ECU entering normal active operation.
* **Phase spread** measures how far apart the three ECUs place the start
  of the same cycle. Subtract the earliest start from the latest, then
  take the largest difference over cycles 24–39. All nodes were active by
  cycle 8, so the first measured cycle follows 16 cycles of settling.
* **Start and delivery** are absolute times. They mark the first transmission
  and the first host reception anywhere in the cluster. A peer can still
  be starting up when the first frame goes out. Subtracting these columns
  can therefore include a whole cycle of waiting.

| Configuration | Coldstart time (ms) | Maximum phase spread (µs) | First static start / delivery (ms) | First dynamic start / delivery (ms) |
| --- | ---: | ---: | --- | --- |
| PassiveBus | 50.045875 | 0.236968 | 52.119037 / 57.150385 | 65.034097 / 65.066125 |
| ActiveStar | 50.045850 | 0.236968 | 52.119037 / 57.150385 | 65.034097 / 65.066100 |
| MixedDualChannel | 50.045825 | 0.255996 | 63.119037 / 68.150385 | 76.025253 / 76.057075 |

All three spreads were below the 3 µs target. In `MixedDualChannel`, both sleeping peers received B wakeup at 10.161316 ms. A wakeup reached them at 20.384263 and 20.384388 ms. Slot 87 started on B at 76.034097 ms and on A at 76.061094 ms because A carried the earlier slot 86. The integrating ECU received its first static frame at 73.150850 ms and its first B dynamic frame at 76.066075 ms.

## Export the measurements

Run the [three configurations](../../../../../examples/flexray/README.md),
then change to the directory containing their `.vec` files (normally
`examples/flexray/results`). Group the `cycleStarted` timestamps by vector
value, which identifies the cycle. In these schedules, frame IDs 3–85
identify static data slots and IDs above 85 identify dynamic slots.

```sh
opp_scavetool export -F CSV-R \
  -f 'name =~ "cycleStarted:vector" OR name =~ "controllerState:vector" OR name =~ "runIssued:vector" OR name =~ "remoteWakeupChannel:vector" OR name =~ "wakeupCompletedChannel:vector" OR name =~ "frameTransmissionStarted:vector" OR name =~ "receivedOnA:vector" OR name =~ "receivedOnB:vector"' \
  -o selected.csv ./*.vec
```

## Extension studies

The following comparisons use seed set 0. The standalone release runs
reproduced the plots from the original OMNeT++ 6.5 debug study, which
had signal checking enabled.

**Synchronization.** The synchronization analyzer measured a maximum cycle-start spread of 0.025000 µs in the nominal reference and 1.025605 µs in both drift cases. ECU 0's final rate correction was 8 microticks with the permanent step and zero after restoring the oscillator. The wire trace around the two scripted times showed idle intervals on ECU 0's channel A PHY. [Scripted drift configurations](../../../../../showcases/flexray/synchronization/doc/index.rst#scripted-runtime-drift-steps)

**Faults.** In the six dependability runs, the reference, A-channel fault, corrupted redundant copy and star branch isolation configurations delivered every logical application message in the analysis window. The recoverable target isolation missed four of 27 and recovered normal active operation 10.008 ms after link restoration. The fatal isolation missed all 27 and the ECU stayed halted. [Dependability configurations and reporting window](../../../../../showcases/flexray/dependability/doc/index.rst)

**Workload.** The 12 workload runs used the calibrated window from 100.138 ms to 150.138 ms. Moving the release from before to after slot 3 assembly increased mean latency from 0.036 ms to 5.033 ms. With four cycles of channel A omission, A-only delivered 6 of 10 messages at 7,680 bit/s goodput. Redundant A/B delivered 10 of 10 at 12,800 bit/s and suppressed six duplicate copies. [Workload configurations and metrics](../../../../../showcases/flexray/workloads/doc/index.rst)
