# How a building footprint blocks a radio path

Leave both radios in place and put a warehouse between them. The next
broadcast never reaches the receiver. The RODAS [conversion
script](convert-buildings.py) turns a rectangle on a SUMO map into a solid
obstacle for INET. Once you have the geometry, you can run this comparison
without moving traffic.

In [SumoBuildings](SumoBuildings.ned), the antennas are 80 m apart at
the same height (2 m) and the same northing (y = 80 m). The warehouse
occupies x = 85–105 m and y = 65–95 m and rises 12 m above the ground.
The direct radio path therefore passes through it.

```text
Side view along the radio path

12 m                    ┌───────────────┐
                        │   Warehouse   │
 2 m    Sender ─────────┤               ├───────── Receiver
 0 m ───────────────────┴───────────────┴────────────────────
       x = 55 m         85 m          105 m         135 m
```

## Compare delivery with and without the warehouse

With [RODAS built and activated](../../../README.md#build-on-linux), run
from this directory. The supplied `buildings.xml` is ready to use.

```sh
for c in General Obstructed ViewBuilding; do
    rodas --release -u Cmdenv -c "$c" -r 0
done
opp_scavetool query -l -T s \
    -f 'module =~ "**.app[0]" AND (name =~ "packetSent:count" OR name =~ "packetReceived:count")' \
    results/*.sca
```

In each 300 ms run with seed set 0, `UdpBasicApp` sent one 100-byte
broadcast at 100 ms. Compare `packetSent:count` at the sender with
`packetReceived:count` at the receiving `UdpSink`.

| Run | Physical environment | Sent | Received |
| --- | --- | ---: | ---: |
| `General` | Clear path | 1 | 1 |
| `Obstructed` | Warehouse present | 1 | 0 |
| `ViewBuilding` | Same warehouse, drawing enabled | 1 | 0 |

`PhysicalEnvironment` loads the object. The radio medium uses
`IdealObstacleLoss`, which blocks a path that intersects the object.
The result demonstrates how geometry affects this model. It provides
no estimate of the attenuation through real concrete. Run
`rodas --release -u Qtenv -c ViewBuilding -r 0` to see the warehouse.

## Convert another footprint

Reproduce the included object with the following command.

```sh
python3 convert-buildings.py buildings.poly.xml buildings.xml \
    --id warehouse --height 12 --material concrete
```

Select axis-aligned rectangles with four distinct corners. Supply
`--id` once per building. Coordinates must use the SUMO network's
Cartesian axes in metres. If a polygon lacks a `geo` attribute, confirm
the units and add `--cartesian`. This flag declares the coordinate system.
It cannot convert latitude and longitude to metres.
