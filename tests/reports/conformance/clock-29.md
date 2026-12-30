# Qualifying Announce messages and measuring clock error

A higher-priority master can win only after its Announce message qualifies. The [two-master experiment](../../../examples/automotive/backbone/clock29.ini) varies the hop count and the list of clocks already traversed, then observes the selected port and the time kept by the receiving station. Port 0 in the recorded selection means that no source is selected. Ports 1 and 2 connect to the two masters.

## Qualification and selection

IEEE 802.1AS-2020 §10.3.11.2.1 excludes a message when the receiver identifies itself as the source or appears in the Path Trace, or when `stepsRemoved` reaches 255. The [checker](../../../examples/automotive/backbone/check_clock29.py) requires at least two captured Announce messages per port and reads the fields independently of the selection vector.

| Experiment | Observation |
| --- | --- |
| Preferred backup advertises 254 steps | Selection runs through 0, 1 and 2. |
| Change only that count to 255 | Selection stops at 1. |
| Require two matching announcements | Each selected port has observations at 10.00821 and 110.00821 ms. Selection reaches port 2 at the second observation. |
| Insert the receiver in the backup trace | Only port 1 is selected. The captured type 8, length 8 Path Trace value matches the clock identity in the receiver's peer-delay request. |

The two-message threshold is a configurable experiment setting. By default one accepted announcement suffices. The transmitter emits a single identity, and the receiver handles one Path Trace type-length-value field. These cases leave general parsing, topology changes and the full best master clock selection state machines open.

## Timing after selection

With peer-delay measurement enabled, the outage run selected port 1 at 10.00725 ms, port 2 at 460.00725 ms and port 1 again at 810.00725 ms. The delay series contains positive measurements during and after failover. Initial samples were 50 ns, with later samples between 45 and 45.324 ns after the configured oscillator step. The series does not identify a port per sample. Until the first measurement the servo starts with zero delay.

Across the five cases the largest absolute clock error sampled against simulation time from 250 to 350 ms was 5 µs. The checker uses a 6 µs regression threshold. That window ends before failover, so the result says nothing about worst-case error during a master change. Switching during an active Sync exchange, neighbor rate effects and asymmetric links require separate experiments.

Run `python3 examples/automotive/backbone/check_clock29.py` from the repository root with the release environment loaded.
