# Import a CAN system and a driving encounter

These two importers are independent. The CAN importer converts a restricted
AUTOSAR system extract into parameters for `CanDataApp`. The scenario
importer translates a restricted OpenSCENARIO XML encounter into SUMO routes
and scripted actions. Each rejects unsupported elements and attributes with
the source file, line and column. Neither is a general schema validator.

## CAN system extract

[vehicle.arxml](vehicle.arxml) describes one 500 kbit/s bus, one sender,
one receiver, identifier 0x100, four unsigned raw signals and one cyclic
4-byte PDU. The importer resolves fully qualified names, checks port
directions, signal bounds and overlap, and exposes the source location of
the triggering, ports, frame, PDU and each signal mapping. The caller supplies
signal values and maps AUTOSAR ECU names to simulation nodes. Timing values
are seconds. Bit rates are bit/s. Raw signals are dimensionless integers.

```sh
source setenv
python3 -m rodas.automotive.arxml examples/automotive/import/vehicle.arxml \
  --values '{"VehicleFrame":{"Byte0":210,"Byte1":4,"Byte2":254,"Byte3":9}}'
```

The JSON output includes ECU names, bit rate, locations and OMNeT++ parameter
expressions. It is assembled only after the whole input has passed the subset
checks. The example's checker maps `Powertrain` to `powertrainEcu` and `Body`
to `bodyEcu`. It compares the independently hand-configured
[omnetpp.ini](omnetpp.ini) with a run whose CAN parameters come from the
importer. Both release at 1, 2, 3 and 4 ms and the receiver captures four
0x100 frames with bytes `d2 04 fe 09`. The first arrives at 1.162 ms. Capture
times and bytes agree between runs.

The [second extract](remapped.arxml) makes a fallback to those defaults
visible. The sender moves to `bodyEcu`, and `diagEcu` records the reception.
The caller leaves the original powertrain controller attached with its
sender disabled. The checker reads the recorded bus and controller bit rates
and the sender's queue vector, then compares the receiver capture with
independent expectations.

| Input | Original | Remapped |
| --- | --- | --- |
| Sender → receiver | Powertrain → Body | Body → Diagnostics |
| Bit rate | 500 kbit/s | 250 kbit/s |
| Identifier | `0x100` | `0x321` |
| Data | `d2 04 fe 09` | `bc 3a 12` |
| Release times (µs) | 1000, 2000, 3000, 4000 | 500, 1800, 3100, 4400 |
| First receive time (µs) | 1162 | 772 |

For example, the new payload packs two unsigned 12-bit signals. `State`
occupies the low 12 bits with value `0xabc`. `Counter` contributes `0x123`
at bit 12. The combined value is `0x123abc`, sent least significant byte
first. All four records in this run arrived 272 µs after release. That
time depends on this frame and bit rate.

```sh
python3 -m rodas.automotive.arxml examples/automotive/import/remapped.arxml \
  --values '{"VehicleFrame":{"State":2748,"Counter":291}}'
```

The namespace and schema hint select AUTOSAR R24-11's `AUTOSAR_00053.xsd`,
as identified by the [AUTOSAR release overview](https://www.autosar.org/fileadmin/standards/R24-11/AP/AUTOSAR_AP_TR_ReleaseOverview.pdf)
and [serialization rules](https://www.autosar.org/fileadmin/standards/R24-11/FO/AUTOSAR_FO_TPS_ARXMLSerializationRules.pdf).
Independently, `autosar-data` 0.18.1 loaded both extracts in strict R24-11 mode
with no warnings or unresolved references. This is separate from importer
validation. The importer does not validate the full XSD. Validate other input
against its licensed schema and all system-level constraints before use.

The supported subset is one CAN cluster and physical channel, standard
Classical CAN frames, one aligned PDU per frame, little-endian unsigned
integer signals with unit scale and offset, one cyclic transmission mode,
one transmitting frame port and one or more receiving frame ports.
When a physical channel declares `COMM-CONNECTORS`, as in the second
extract, every referenced port must belong to a listed CAN connector.
Duplicate connector references and references to other object types are
rejected. The original extract omits this list and establishes only logical
port assignments. The caller still maps ECU names onto the fixed simulation
topology. The importer rejects signed or scaled signals, physical
units, multiplexing, update bits, CAN FD, PDU offsets, other timing modes,
SOME/IP, VLANs, E2E and SecOC. Extend those explicitly before importing a
system that uses them. A schema-valid file can still be outside this subset.

## Driving encounter

[encounter.xosc](encounter.xosc) declares two cars and a 3 s encounter. The
caller binds its actors to routes on the existing
[highway network](../../../showcases/wireless/itsg5/highway/highway.net.xml),
because the scenario deliberately has an empty `RoadNetwork`. Its world
positions are projected onto the first edge's lane centerlines. The converter
moves from the OpenSCENARIO vehicle reference point to SUMO's front-bumper
position using the bounding-box center and length.

```sh
source setenv
output="$(mktemp -d)"
python3 -m rodas.automotive.openscenario examples/automotive/import/encounter.xosc \
  --network showcases/wireless/itsg5/highway/highway.net.xml \
  --route ego eb_mid,eb_hazard,eb_east --route lead eb_mid,eb_hazard,eb_east \
  --output "$output"
python3 -m rodas.automotive.sumo_scenario "$output/actions.json" "$output/routes.xml"
```

The output contains SUMO route XML and a JSON action schedule with source
locations. `SUMO_HOME` must point to a SUMO installation containing the
Python TraCI tools. `/usr/share/sumo` is the default. The script owns both
longitudinal and lateral control throughout the run. It disables SUMO's
speed and lane-change safety checks to apply instantaneous scripted actions.
Do not combine it with a live driving controller or use it for safety claims.
The scripted trajectory owns the lead car from 1.5 to 2.5 s, then retains its
last speed. At 0.1 s steps, actions are evaluated after the current sample
and first affect the next sample. The distance trigger uses reference-point
Euclidean distance. Values within 1 nm of its strict threshold are treated as
equal to prevent floating-point roundoff from changing the trigger step.

The checker compares the imported run against separately hand-written
[SUMO routes](manual.routes.xml) and [actions](manual.actions.json). In SUMO
1.25.0 all 60 actor/time samples agree within 1 µm and 1 µm/s. The distance
condition fires at 0.7 s, the ego car first slows at 0.8 s, a timed speed
change fires at 1.0 s, the lead trajectory starts at 1.5 s, and the lane
change fires at 2.0 s and appears at 2.1 s. The expected trajectory endpoints
and first control responses are checked independently of the comparison. The
scenario was also validated against ASAM's OpenSCENARIO XML 1.2 schema using
lxml 6.0.2. The schema file used had SHA-256
`49683e82abbd3a250391982eba88b4c6ae312656945c1dda7f6f66260ef53f35`.
See the [ASAM 1.2 model documentation](https://www.asam.net/static_downloads/ASAM_OpenSCENARIO_V1.2.0_Model_Documentation/modelDocumentation/RenderedXsdOutput.html).

The translator deliberately supports only inline cars with a zero lateral bounding-box center and a vertical center at
half the height, on straight eastbound lane centers, one externally specified
connected SUMO route per actor, step
speed and adjacent relative lane changes, one-entity Euclidean distance
`lessThan` triggers, and two-vertex straight eastbound position trajectories
with relative unscaled time. Positions are metres, times seconds, speeds m/s,
and headings radians. Trigger and stop times must lie on the 0.1 s grid.
Timed actions must occur after the first step, trajectories must begin at
the actor's current position within 0.01 m, and all actions must trigger by
stop. Simultaneous actions for one actor and other controllers are rejected.
It does not import OpenDRIVE, external catalogs, other coordinate systems,
free-space distance, curved paths, general trajectory interpolation,
continuous lane-change dynamics or arbitrary trigger logic. A positive lane
offset means left on the bound eastbound SUMO edge. These limitations are
part of the translation contract, not claims about OpenSCENARIO generally.

## Repeat the comparisons

```sh
source setenv
python3 examples/automotive/import/check.py
python3 examples/automotive/import/check.py --debug
```

For invalid CAN inputs the checker verifies the file, line, column and
reason at the expected XML element. The mutations cover an unwired port,
incorrect references, duplicate connectors or senders, overlapping signals,
incompatible unit attributes, a negative offset and a zero period. Separate
scenario controls exercise an unsupported trigger, a missing actor and an
incompatible speed unit. These examples cover only the stated subsets.
