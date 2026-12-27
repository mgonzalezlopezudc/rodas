# NAME reassignment and interrupted broadcast transport

The two listeners each receive four complete diagnostic records from NAME 2.
A third broadcast on the original connection stops after its first data
packet. The listeners discard that partial record. When NAME 2 reconnects
at a different address, both listeners accept the next two complete records.

Run `python3 examples/automotive/reconnect/check.py` from the repository root
after [building release](../../../README.md#build-on-linux) and activating
`setenv`. The checker runs `Interrupted` once for 500 ms. For a persistent
capture, run the same case from the repository root with a fresh result
directory.

```sh
mkdir -p out
results=$(mktemp -d "$PWD/out/reconnect-XXXXXX")
(cd examples/automotive/reconnect && rodas --release -u Cmdenv -c Interrupted -r 0 --result-dir="$results")
```

## Read the monitor capture

Open `reconnect.pcap` in the result directory. At 500 kbit/s, the passive
monitor records the following 20 Classical CAN frames. The times are
regression references for this specific workload, in milliseconds.

| Frames | Monitor times (ms) | What happened |
| --- | --- | --- |
| 1–3 | 0.310, 5.290, 5.584 | NAME 2 claims `0x80`. NAME 1 challenges that address, so NAME 2 claims `0x81`. |
| 4–6 | 120.278, 130.558, 140.840 | First record from `0x81`. |
| 7–9 | 161.120, 171.396, 181.678 | Second record from `0x81`. |
| 10–11 | 201.958, 212.238 | Announcement and first packet only. The sender disconnects at 215 ms. |
| 12 | 300.284 | NAME 2 claims `0x82` after the configured 300 ms reconnect. |
| 13–15 | 400.282, 410.562, 420.846 | First complete record on the new address. |
| 16–18 | 441.130, 451.406, 461.688 | Second complete record on the new address. |
| 19–20 | 481.972, 492.252 | The next broadcast has started when the run ends. |

Each record begins with a Broadcast Announce Message (BAM). The first data
packet contributes seven bytes after its sequence number. The second
contributes three, followed by four padding bytes of `ff`. Joining those
parts gives `00ff64000301c8000402` and `00ff65000503c9000604`, in that
order on each address. The checker compares these records and their
completion times with the logs and vectors from both listeners. Sender
completion follows each final data packet by 2 µs in this fixture.

## Interpret the interruption

The sender reports failure at 215 ms. Both listeners' 30 ms inactivity
timers expire at 242.238 ms, measured from the packet at 212.238 ms.
The checker rejects any captured frame timestamp from 215 ms inclusive
to 300 ms exclusive. The monitor observes completed frames. It cannot
establish electrical silence, exclude unsuccessful attempts or identify a
physical transmitter. The controller remains wired during the application's
logical disconnection.

The new address and the 100 ms settling interval are configured inputs.
The example supports broadcast transport. It leaves directed delivery,
old-address occupant checks, exhaustive address selection, peer expiry and
dynamic receiver addresses for further work. It rejects interruption or
conflict while a transport frame is queued or in flight. The last two
frames form a partial transfer at the cutoff and say nothing about its
eventual outcome. This capture checks the simulated sequence without an
independent J1939-73 or J1939-81 reference capture.
