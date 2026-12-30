# RODAS – Automotive Network Simulator

In your first RODAS run, the diagnostic controller loses access to the bus 20 times. It still sends every frame. The first one spends more time waiting for the bus than it does on the wire.

You can follow the same kind of delay through a whole car. When the vehicle ahead brakes, trace the warning across the wireless link, follow the command through the vehicle electronics and check when the following car slows down in SUMO.

*Rodas* is Galician for *wheels*. RODAS builds as a separate OMNeT++ library against the [INET Framework](https://github.com/inet-framework/inet). The [compatibility notes](COMPATIBILITY.md) describe the differences from the original automotive branch, including limits on ITS-G5.

## Explore the models

The [automotive extension plan](plan/pending/automotive-network-extensions.md)
links each comparison to its implementation, measurements and remaining work.
The [standards assessment](tests/reports/conformance/README.md) connects
specific requirements to the tests that observe them. Run
`python3 _scripts/conformance-matrix.py` and open
`out/conformance/matrix/index.html` to explore that evidence offline.

| Question | Start here |
| --- | --- |
| Which electronic control unit (ECU) wins when three share a Controller Area Network (CAN) bus? | [CAN arbitration](examples/can/) and [ISO-TP](showcases/can/isotp) |
| Can ten updates share one Ethernet frame and still meet their deadlines? | [IEEE 1722 CAN gateway](examples/automotive/acf/) |
| What changes when a bus becomes a star? | [FlexRay topologies](examples/flexray) |
| What happens when a scheduled response is missing? | [LIN](examples/automotive/lin) |
| How do scheduling and routing affect delivery? | [ECU scheduling](examples/automotive/ecu), [gateway](examples/automotive/gateway) and [SOME/IP](examples/automotive/someip) |
| Which vehicles receive a warning? | [ITS-G5](showcases/wireless/itsg5), [GeoNetworking](src/rodas/networklayer/geonetworking) and [BTP](src/rodas/transportlayer/btp) |
| How soon can a 5G warning reach the brake actuator? | [Simu5G, hybrid delivery and direct PC5](integrations/simu5g/) · [Interactive replay](showcases/wireless/cellular/) |
| How do radio load and edge placement affect connected vehicles? | [5G and C-V2X guide](integrations/simu5g/guide.md) · [Fleet comparison](showcases/wireless/cellular/comparison/) · [Driving replay](showcases/wireless/cellular/driving/) |
| How does traffic affect communication? | [Live SUMO](showcases/mobility/sumo/basic) and [connected braking](examples/automotive/connected) |
| Can braking turn a near miss into contact? | [Predict the crossing](examples/automotive/prediction/) and [compare the two trajectories](showcases/automotive/prediction/index.html) |
| Can a rider reach a turning car directly? | [Both had green](showcases/wireless/itsg5/salzburg) replays a Salzburg encounter and compares rider VAMs with roadside warnings through the car's braking network. |

## Build on Linux

For the first CAN run, use OMNeT++ 6.5.0 and stock INET 4.8.0. For the full vehicular radio model (ITS-G5), including both radio profiles and congestion control, use the [extended framework](#extended-framework).

Install Eclipse SUMO even for the CAN example. The RODAS build links both backends, so you need the executable, C++ headers and both libraries (`libtracicpp` and `libsumocpp`). Use the same compiler and build mode throughout.

If you already built both frameworks, run `source setenv` from the RODAS root in Bash and then `make -j4 MODE=release`. You can reuse the same framework builds across RODAS and ARDORA checkouts.

RODAS uses the selected `OMNETPP_ROOT` and `INET_ROOT` or the environments you already loaded. With neither selected, it looks for `~/omnetpp-6.5.0` and the first INET library under `~/workspace/inet-4.8.0-osg`, `~/workspace/inet-4.8.0` or `../inet`, in that order.

To choose another installation, export its root before sourcing `setenv`. For example, use `export INET_ROOT="$HOME/workspace/inet-rodas"` for a prepared extended build. The script checks versions and available Git revisions. The extended build also needs the staged tree left by the preparation script.

For a first build with OMNeT++ installed, start in the directory that will contain the two repositories.

```bash
source ~/omnetpp-6.5.0/setenv -q
git clone --branch v4.8.0 --depth 1 https://github.com/inet-framework/inet.git inet
source inet/setenv -q
make -C inet makefiles
make -C inet -j4 MODE=release

git clone https://github.com/mgonzalezlopezudc/rodas.git
cd rodas
source setenv
make -j4 MODE=release
```

In a new shell, select the same roots and source the RODAS environment. The OMNeT++ IDE project references a workspace project named `inet`.

### Extended framework

Use this build to reproduce the ITS-G5 showcase comparisons. It adds native operation without Wi-Fi association (OCB), next-generation vehicular (NGV) frames, and changes to channel access, wire junctions and SUMO visualization. It requires OpenSceneGraph development libraries and OMNeT++ built with OSG. From the RODAS root, choose a new directory for the dependency.

```bash
source ~/omnetpp-6.5.0/setenv -q
_scripts/prepare-inet ../inet-rodas
source ../inet-rodas/setenv -q
make -C "$INET_ROOT" -j4 MODE=release
make -C "$INET_ROOT/tests/protocol/lib" -j4 MODE=release
source setenv
make -j4 MODE=release
```

If you prepared INET with an earlier script, choose a fresh destination and rebuild both INET and RODAS. The generated PHY header has changed. The current [wireless corrections](_scripts/inet-wireless.patch) cover OFDM response timing, NGV padding, high-first NGV-SIG CRC order and CRC error reporting.

The script takes an optional second argument pointing to a local repository containing the original automotive branch. It leaves the framework changes staged on a detached base and enables `VisualizationOsg`. Run it once per new checkout. To switch frameworks, source the selected INET environment and rebuild RODAS for each mode you use. The launcher selects `libRODAS` for stock INET and `libRODAS_ext` for the extended framework. Check the path with `rodas --release --print-library`. See [compatibility](COMPATIBILITY.md) for the revisions and behavior.

### Faster local builds

If you build several worktrees against the same OMNeT++ and INET installations,
use `make -j4 MODE=release RODAS_BUILD=portable` in each one. When the
compiler runs through ccache, the first build populates the cache and other
worktrees sharing it can reuse unchanged objects. Append `simu5g` to that
command to include the adapters. The compiler records debug paths relative
to the project root, so start your debugger there.

For a fresh Clang build without a warm cache, use
`make -j4 MODE=release RODAS_BUILD=pch`. Clang parses the common OMNeT++
headers once and shares the precompiled header across the core library.
This option bypasses ccache for the core, so it won't populate the cache
for another worktree.

Keep the same option on subsequent builds. Switching options or omitting
`RODAS_BUILD` to return to the default changes the compiler flags and
rebuilds the affected objects.

## Run the first example

From the RODAS root, run three CAN nodes with simultaneous transmission requests.

```bash
(cd examples/can && rodas --release -u Cmdenv -c ClassicalCanArbitration -r 0)
```

At 1 ms all three controllers have data ready. They compare the leading bits of their frame identifiers on the shared bus. The powertrain frame wins first. The body and diagnostic controllers wait and try again. This sequence repeats every 10 ms.

From the repository root, inspect the counters in the scalar results file.

```bash
opp_scavetool query -l -T s \
    -f 'name =~ "canArbitrationLost:count" OR name =~ "packetReceived:count"' \
    examples/can/results/ClassicalCanArbitration-*.sca
```

| Controller | Arbitration losses at `can[0].mac` | Frames received by `app[0]` |
| --- | ---: | ---: |
| `powertrainEcu` | 0 | 20 |
| `bodyEcu` | 10 | 20 |
| `diagEcu` | 20 | 20 |

Read the diagnostic row across. The controller waits twice in every round and still sends ten frames, just like its peers. Each application receives ten frames from each of the other two controllers. To watch a round, replace `-u Cmdenv` with `-u Qtenv` in the simulation command.

The [other four configurations](examples/can/) use the same network to carry larger frames, inject errors and split a diagnostic message into several frames.

Run `make check` for the Python tests and a selection of complete simulations. See [testing](tests/README.md) for individual fixtures.

## Keeping local outputs manageable

Keep the latest successful debug and release runs for each scenario set, along
with any baselines, inputs or captures needed by a review. Once a replacement
passes, compact superseded runs, temporary source copies and old documentation
previews. Leave active builds, dependency environments and paths used by
published reports in place. Check for running writers and links from other
directories before selecting a folder.

From the repository root, select idle directories under `out/` or
`doc/_build/`. For example, if you have a finished run in `out/older-run`,
preview its size before applying the change.

```bash
_scripts/cleanup-outputs --dry-run out/older-run
_scripts/cleanup-outputs --apply out/older-run
```

The [cleanup command](_scripts/cleanup-outputs) defaults to a dry run. With
`--apply`, it uses GNU tar and zstd to create a sibling archive and compares
its contents with the originals before removing each directory. It refuses
tracked files, nested Git repositories and existing archive names. Allow
space for one compressed directory at a time. To restore the example when
the original path is vacant, run `tar -xf out/older-run.tar.zst` from the
repository root. These local archives remain ignored by Git. Keep evidence
needed by other readers in [test reports](tests/reports/README.md).

## Documentation and history

Read the [RODAS documentation](https://mgonzalezlopezudc.github.io/rodas/) or [build it locally](doc/README.md).

Use [Reading a simulation result](doc/src/users-guide/ch-reading-results.rst) to trace the diagnostic frame through its queue and controller. The [automotive overview](doc/src/users-guide/ch-automotive-overview.rst) helps you choose a network. The [developer guide](doc/src/developers-guide) and [design notes](doc/project/design) trace the corresponding modules in the source.

Older release notes and plans describe the integrated INET branch. Check [current compatibility](COMPATIBILITY.md) before moving a configuration.

RODAS was extracted from [Miguel González-López’s automotive branch](https://github.com/mgonzalezlopezudc/inet/tree/9f3774cc43736e4bdff329a621dab4c388291e67). The history retains changes to automotive files and their authorship. The model sources carry [LGPL-3.0-or-later](https://www.gnu.org/licenses/lgpl-3.0.html) notices. See the [INET credits](https://github.com/inet-framework/inet/blob/v4.8.0/CREDITS.md) for the underlying framework.
