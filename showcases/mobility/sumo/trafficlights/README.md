# Which paths through a junction share a traffic light?

Watch the two routes from the west. Their lights always change together, even
though the cars take different paths. Each path from an incoming lane to an
outgoing lane is a **movement**. This junction has three movements and only
two signal indices because the two western movements share an index.

```mermaid
flowchart LR
    S["From south"] --> A["Signal 0"] --> E["Exit east"]
    W["From west"] --> B["Signal 1"]
    B --> E
    B --> N["Exit north"]
```

With the [extended RODAS build](../../../../README.md#extended-framework)
active, run from this directory. Open the 2D canvas and pause at the
times in the table.

```sh
rodas --release -u Qtenv -c General -r 0
rodas --release -u Qtenv -c NoSignalOverlay -r 0
```

`SumoScenarioManager` samples the light called `crossing` every 100 ms.
`SumoTrafficLightCanvasVisualizer` uses each connection's `linkIndex` in
[roads.net.xml](roads.net.xml) to select a character from the sampled
state. Index 0 selects the first character and index 1 the second.

| Simulation time | SUMO state | From south to east | From west to north or east |
| --- | --- | --- | --- |
| 0.5 s | `Gr` | Green with priority | Red |
| 1.2 s | `yr` | Yellow | Red |
| 1.8 s | `rg` | Red | Green, yield to conflicting traffic |

These samples come from the 3.2 s `General` run with seed set 0.
Compare upper-case `G` and lower-case `g` to see which movements have
priority. In `NoSignalOverlay` the manager stops collecting the light
states and the visualizer hides them. SUMO still controls traffic with
the same program.

For a text trace, use this command and look for `SUMO signal crossing`.

```sh
rodas --release -u Cmdenv -c General -r 0 --cmdenv-express-mode=false \
    --cmdenv-event-banners=false '--cmdenv-log-prefix=%t|%M|' \
    '--*.sumoManager.cmdenv-log-level=detail'
```

## Rebuild the road network

The example includes the generated network. To recreate it with SUMO
1.25.0, use the following command. The `--tls.group-signals` option lets
the two movements from the west share index 1.

```sh
netconvert --node-files roads.nod.xml --edge-files roads.edg.xml \
    --connection-files roads.con.xml --tllogic-files roads.tll.xml \
    --tls.group-signals --offset.disable-normalization true \
    --write-metadata false --output-file roads.net.xml
```
