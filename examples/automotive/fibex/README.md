# Import a FlexRay transmit schedule

Replace all four transmit buffers in the [passive bus
example](../../flexray/README.md). Can the listener tell? Compare the slot
numbers and reception times before and after the change.

A Field Bus Exchange Format (FIBEX) file uses references to describe when each
electronic control unit (ECU) may send. The [RODAS
importer](../../../python/rodas/automotive/fibex.py) follows those references
to rebuild the FlexRay transmit buffers.

In [passive.fibex.xml](passive.fibex.xml), the sender and responder own
key slots 1 and 2. These slots carry startup and synchronization frames
each cycle. The sender also uses slot 3 every cycle. The responder uses
slot 87 every eighth cycle. Each output port points to a **frame
triggering**, the FIBEX record that associates a frame with a channel and
its allowed transmission times.

```mermaid
flowchart LR
    P["ECU output port"] -->|trigger reference| T["Frame triggering"]
    C["Channel"] --> T
    T -->|frame reference| F["Frame length"]
    T --> S["Slot, base cycle and repetition"]
    F --> B["Transmit buffer and header CRC"]
    S --> B
    X["Cluster template<br/>geometry and key slots"] --> B
    B --> I["RODAS cluster XML"]
```

## Compare the two schedules

After [building RODAS](../../../README.md#build-on-linux), run the
following commands at the repository root. The first simulation reads the
original XML. The second uses a copy with all four transmit buffers rebuilt
from FIBEX.

```sh
source setenv
output="$(mktemp -d)"
python3 -m rodas.automotive.fibex \
    examples/automotive/fibex/passive.fibex.xml examples/flexray/passive.xml \
    "$output/imported.xml" --channel bus A --ecu sender 'node[0]' \
    --ecu responder 'node[1]' --ecu listener 'node[2]'
python3 -m unittest rodas.automotive.test_fibex -v
(
    cd examples/flexray
    rodas --release -u Cmdenv -c PassiveBus -r 0 --result-dir="$output/reference"
    rodas --release -u Cmdenv -c PassiveBus -r 0 --result-dir="$output/imported" \
        "--**.configuration.schedule=xmldoc(\"$output/imported.xml\")"
)
```

The command-line override in the second run takes precedence over the
`passive.xml` assignment. Cmdenv may report that original assignment as
unused. Compare `FlexRayCluster.node[2].host.receivedOnA` in the two
`PassiveBus-#0.vec` files under `$output`. The time of each sample tells
you when the listener received the frame. The value identifies its slot.

In run 0, seed set 0, both schedules delivered 36 frames in slot 3 and
five in slot 87 over 240 ms. The listener first saw slot 3 at 62.150900 ms
and slot 87 at 65.066125 ms. The full sequence of reception times and
slot IDs agreed. These counts include only frames received after the
listener joined the cluster.

## What the importer reads

Supply one `--channel ID A` or `--channel ID B` per channel and one
`--ecu ID NODE` per ECU, including receive-only ECUs. Each ID comes from
the XML `ID` attribute. The [importer](../../../python/rodas/automotive/fibex.py)
follows each complete-frame output port's triggering reference to its
channel, absolute timings and referenced frame length. See
[Öztürk, §3.3.3, figures 3-14 through 3-17](https://etd.lib.metu.edu.tr/upload/12615568/index.pdf#page=47)
for the XML relationships. For each timing, slot ID, base cycle and cycle
repetition select the transmit opportunities. A base of 3 and repetition
of 8 select cycles 3, 11, 19 and so on until the cycle counter wraps.

The RODAS template supplies the physical channels, cycle and slot lengths,
key slots and controller settings. All template transmit entries are replaced.
Use even byte lengths up to 254, matching the template payload length in
static slots. The importer computes the header CRC using the key-slot
flags set by [FlexRayController](../../../src/rodas/linklayer/flexray/FlexRayController.cc)
and the [FlexRay v3.0.1 protocol](../../../doc/project/evidence/protocol/flexray/standards.md)
§§4.2.8 and 4.5.2, PDF pages 114 and 119.

The importer reads a schedule excerpt and skips full FIBEX schema
validation. Use one FlexRay cluster, a single output port per triggering,
explicit base cycle and repetition, and continuous transmit mode.
The importer ignores receiver filtering, controller descriptions, signal
coding and PDU content. Keep host writes in the INI aligned with the
imported buffer keys. RODAS checks the cluster geometry at initialization.
