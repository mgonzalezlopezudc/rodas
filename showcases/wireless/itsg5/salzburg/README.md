# Both had green in Salzburg

In the recording the car turns first. Let both road users keep their approach
speeds and the rider gets there first.

Open [the interactive replay](doc/replay.html) locally in a browser. Choose
**Recorded encounter** to watch the turn. Compare **No warning**, **Rider VAM
· 100 ms** and **Roadside and rider**. Press **Replay** to follow the warning
in slow motion or **Rider clears** to compare the car's position.

Only the recording follows the measured speed histories. The simulations
ask what would happen if the rider maintained the initial speed. They use
the same two paths and initial speeds, with no automatic yielding. See
[the experiment guide](doc/index.rst) for the timing diagrams, Qtenv
captures and results.

## Watch the comparisons

- [Who crosses first?](doc/media/salzburg-encounter.mp4) pairs the recorded
  encounter with the same paths at constant speeds.
- [When does the next rider report arrive?](doc/media/salzburg-rider.mp4)
  compares direct ITS-G5 reports at 100 and 500 ms intervals. Inspect
  the eighth frame of the [rider capture](doc/media/salzburg-rider.pcapng)
  for the [ETSI VAM payload](../../../../doc/project/design/its-g5-vam.md).
- [From roadside warning to braking](doc/media/salzburg-warning.mp4)
  follows the warning through the radio, CAN gateway and FlexRay slot.
  The [roadside capture](doc/media/salzburg-roadside.pcapng) opens in
  Wireshark. Frame 2 contains the crossing warning.

## Run with RODAS

Build the [extended framework](../../../../README.md#extended-framework)
and RODAS in release mode. From the repository root, run

```bash
source setenv
cd showcases/wireless/itsg5/salzburg
rodas --release -u Qtenv -c D2D -r 0
```

Use `-u Cmdenv` for terminal runs. Pause at 0.96 s and compare the
message counters in `D2D` and `Cooperative`.

| Experiment | Configurations |
|---|---|
| Recording and baseline | `Recorded`, `Unwarned` |
| Rider broadcasts every 100, 200 or 500 ms | `D2D`, `D2D200`, `D2D500` |
| Clock offset, channel mismatch, competing CAMs | `D2DStale`, `D2DLoss`, `D2DBusy` |
| Both sources available or roadside warning lost | `Cooperative`, `Fallback` |
| Roadside warning with immediate or onboard response | `Direct`, `Onboard` |
| Gateway delay, radio loss, gateway outage | `Delayed`, `RadioLoss`, `Outage` |

Run `python3 check.py` to verify the comparisons or `python3 check.py --update`
to also replace the data in the offline replay.

## Data and attribution

The excerpt, converted tracks, SUMO paths and replay adapt scenario 3B,
event 3236809 from M. Steinmaßl, K. Rehrl and T. Vornberger,
[SIT-PET v1.1](https://doi.org/10.5281/zenodo.19231310),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The [data paper](https://doi.org/10.3390/data11040068) describes the
traffic signal records, laser measurements and interaction times.

The inputs are included. To recreate them from the public
[examples.zip](https://zenodo.org/records/19231310/files/examples.zip?download=1),
run `python3 import_event.py /path/to/examples.zip` with Python 3.11 or later.
The importer checks the archive checksum, the shared green interval and the
two sample timelines. It converts the positions to east and north in metres,
places the crossing at the origin and extends the paths for the simulations.
