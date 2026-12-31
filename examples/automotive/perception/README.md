# A pedestrian behind a van

An eastbound car approaches a walking pedestrian at a signalized SUMO
junction. A delivery van is ahead of the car. A roadside sensor and a second,
moving vehicle can also observe the pedestrian and send their observations to
the car over ITS-G5. The car compares its own observation with the newest
received observations, projects each to the decision time and can fuse nearby
estimates. If its simple arrival-time rule detects a possible conflict, it
requests a two-second stop through `SumoMobility`.

The van blocks an observation when the line segment from sensor to pedestrian
intersects a 3 m radius circle centred halfway along the van's 6 m body. The
sensors otherwise have a 70 m range and perfect measurements. There is no
camera, radar or lidar calibration, field-of-view limit, noise or missed
measurement. The car and moving observer follow actual SUMO vehicles. The
pedestrian comes from the live SUMO person snapshot. Only the sensor code
reads the named pedestrian and van states. The predictor uses the car's own
mobility and the sensor observations, not the pedestrian's SUMO state.

To compare two walkers, delayed segments and noisy observations, use
the [multi-object experiment](multi.md). It keeps the original cases
below as controls and adds a separate receiver that follows each track.

## Private control

The sensor samples every 100 ms. The roadside and moving source send after
1 ms and 3 ms of processing, respectively. Their **private, unsigned** BTP-B
port 60004 packets contain the source ID, measurement time, scene position and
velocity. They are **not ETSI CPMs**. A receiver rejects future or over-500 ms
old observations and keeps the newest one per sender. With fusion enabled it
projects them to a common decision time and averages estimates within 3 m and
2 m/s of the freshest. These thresholds are sensitivity choices. This narrow
one-pedestrian experiment does not resolve ambiguous associations, ID reuse or
multiple distinct objects, and does not model signatures or authorization.
The private profile uses a fixed scene frame. The [CPM cases](#transmit-a-pedestrian-cpm)
exercise a moving reference and independent ASN.1 decoding.

The predictor projects the pedestrian along its reported velocity to the
configured scene point (54.8, 58.4) m and estimates car arrival from its
current eastward distance and speed. It requires the projected pedestrian path
to pass within 2 m of that point, both arrival estimates within 10 s, and their
difference within 5 s. These deliberately broad values demonstrate the signal
path. They are not validated collision criteria. In particular, the van and
traffic light also affect SUMO's car trajectory. A warning here is **not proof
that a collision would otherwise have occurred**.

In one seed-0 release run with SUMO 1.25.0, OMNeT++ 6.5 and the extended INET
build, the 100 ms step configurations produced the following results.

| Configuration | First car observation or reception | Warning and requested stop |
| --- | --- | --- |
| `Local` | Local sensor at 11.5 s | None |
| `Roadside` | Radio at 0.101192 s | 4.001192–6.001192 s |
| `Observer` | Radio at 0.103192 s | 4.003192–6.003192 s |
| `Both` | Radio at 0.101192 s | 4.001192–6.001192 s |
| `Hidden` | None | None |
| `LateWalker` | Radio after 8 s | None |
| `MidBlock` | Radio until sensor suppression at 0.5 s | None |

`Both` enables fusion. Its observation-use signal reaches two sources before
the warning. `Hidden` explicitly suppresses every sensor from startup.
`MidBlock` suppresses every sensor from 0.5 s. The last two source estimates
remain usable at 0.9 s and expire by the 1.0 s observation. `LateWalker`
delays pedestrian departure to 8 s and produced no warning in
this window. It is one timing control, not a general false-alarm rate. In
`Fine`, a 50 ms SUMO step produced a warning at 3.901192 s. The ordering against
`Local` is unchanged for these runs, but this comparison also changes SUMO's
motion sampling and random-number consumption. It does not isolate a
reconstruction error or establish statistical robustness. No radio-load sweep,
channel-occupancy analysis or minimum-clearance comparison has been completed.

The original [Salzburg cyclist scenario](../../../showcases/wireless/itsg5/salzburg/)
remains a separate fixed-sensor CPM control. Its crossing receiver now accepts
`conflictX` and `conflictY` in scene metres, defaulting to zero as before. The
CPM and VAM arrival calculations use that point. The car's lane crossing
position must describe the same physical location. Shifting only the scene
point is a negative control, not a translation of the whole crossing.

Run the crossing, Salzburg age controls and the separate
[private roadwork example](../ivim/README.md) with a prepared RODAS release
build and SUMO libraries.

```sh
python3 examples/automotive/perception/check.py
```

The checker uses fresh temporary result directories and validates run IDs and
termination. It checks the observed source sets, warning and brake signals,
the hidden, mid-run expiry and delayed-walker controls, and Salzburg's 250/251 ms freshness
boundary. These are regression checks for the selected configurations. They
do not establish ETSI conformance.

## Transmit a pedestrian CPM

[Five additional configurations](cpm.ini) replace the private datagram
with a Collective Perception Message (CPM) on BTP-B port 2009. They use
the same sensor geometry, one pedestrian per source and the same predictor.
The sources use separate station IDs and both assign object ID 1. This works
for a single pedestrian. A multi-person scene needs association, track expiry
and ID reuse rules beyond this experiment.

[ETSI TS 103 324 V2.1.1](https://www.etsi.org/deliver/etsi_ts/103300_103399/103324/02.01.01_60/ts_103324v020101p.pdf)
§§6–7 and Annex A provide the reference. The moving source sends the
originating vehicle container with body orientation measured clockwise
from north. The fixed source uses the originating RSU container. Both
describe circular 70 m coverage every second while the object is visible.
The van uses the experiment's occlusion rule. The ideal sensor reports
one ordinary pedestrian. The Type A inclusion policy sends an eligible
first observation and refreshes at 500 ms intervals in these runs.

In `Shifted`, at 100 ms the walker is at (50, 55.2) m and the observing
vehicle at (58.4, 100) m. At generation, 203 ms, the latest SUMO vehicle
position is (58.4, 99.374) m. The payload must therefore carry offsets
of −840 and −4,417 cm, together with a measurement delta of −103 ms.
Subtracting the original observer position would give −4,480 cm north.
The receiver uses the report's geographic reference and the original
measurement time. The fixture maps scene X east and Y north. The SUMO
edges named `southIn` and `northOut` actually run toward decreasing Y,
so the initial body orientation is 180 degrees.

Use Pycrate 0.8.1 and a directory containing `ETSI-ITS-CDD-v2.1.1.asn`
and all five `CPM-*-v2.1.1.asn` modules. Run from the repository root.

```sh
python3 examples/automotive/perception/check_cpm.py ../rodas-standards/source/etsi
python3 examples/automotive/perception/check_cpm.py ../rodas-standards/source/etsi --mode debug
```

| Configuration | Reports | First warning (s) |
| --- | ---: | ---: |
| Moving | 24 | 4.103240 |
| Shifted | 24 | 4.203240 |
| RoadsideCpm | 24 | 4.101240 |
| Combined | 48 | 4.101240 |
| Blocked | 0 | None |

Each of the 120 logged application payloads decoded and re-encoded
byte for byte with the [adapted schemas](../communications.md#independent-wire-examples).
The checker compares the report position with the corresponding SUMO
step, the pedestrian offset with the earlier sample and the car's receipt
and brake vectors with the expected timeline. The shifted run also
changes the sampling interval to 500 ms. Its first warning alone cannot
isolate the effect of processing delay. The private control sends more
frequently, so a difference in warning time also reflects refresh policy.
Constraints removed for the independent codec, packet capture beyond
the sender log, noisy detection and security processing remain unverified.
