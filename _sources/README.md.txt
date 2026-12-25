# RODAS – Automotive Network Simulator

A car ahead brakes. How long does it take for a following vehicle to receive the warning, deliver a command over its in-vehicle network and start braking? RODAS lets you trace that sequence across the wireless link, the vehicle electronics and a SUMO traffic simulation.

*Rodas* is Galician for *wheels*. RODAS builds as a separate OMNeT++ library against the [INET Framework](https://github.com/inet-framework/inet). The [compatibility notes](COMPATIBILITY.md) describe the differences from the original automotive branch, including limits on ITS-G5.

## Explore the models

| Question | Start here |
| --- | --- |
| Which ECU wins when three try to transmit at once? | [CAN arbitration](https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/can/omnetpp.ini) and [ISO-TP](https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/can/isotp) |
| What changes when a bus becomes a star? | [FlexRay topologies](https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/flexray) |
| What happens when a scheduled response is missing? | [LIN](https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/automotive/lin) |
| How do scheduling and routing affect delivery? | [ECU scheduling](https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/automotive/ecu), [gateway](https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/automotive/gateway) and [SOME/IP](https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/automotive/someip) |
| Which vehicles receive a warning? | [ITS-G5](https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/wireless/itsg5), [GeoNetworking](https://github.com/mgonzalezlopezudc/rodas/tree/main/src/rodas/networklayer/geonetworking) and [BTP](https://github.com/mgonzalezlopezudc/rodas/tree/main/src/rodas/transportlayer/btp) |
| How does traffic affect communication? | [Live SUMO](https://github.com/mgonzalezlopezudc/rodas/tree/main/showcases/mobility/sumo/basic) and [connected braking](https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/automotive/connected) |

## Build on Linux

Use OMNeT++ 6.5.0 with stock INET 4.8.0 or the [extended framework](#extended-framework) for full ITS-G5 tests. Install Eclipse SUMO with its executable, C++ headers and both libraries (`libtracicpp` and `libsumocpp`). The RODAS build links both backends. Use a single compiler and build mode throughout.

If you already built both frameworks, run `source setenv` from the RODAS root in Bash and then `make -j4 MODE=release`. You can reuse the same framework builds across RODAS and ARDORA checkouts.

RODAS uses the selected `OMNETPP_ROOT` and `INET_ROOT` or the already loaded environments. With neither selected, it looks for `~/omnetpp-6.5.0` and the first INET library under `~/workspace/inet-4.8.0-osg`, `~/workspace/inet-4.8.0` or `../inet`, in that order. To choose another installation, export its root before sourcing `setenv`. For example, use `export INET_ROOT="$HOME/workspace/inet-rodas"` for a prepared extended build. The script checks versions and available Git revisions. The extended build also needs the staged tree left by the preparation script.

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

Use this build for the native OCB, congestion control, NGV, passive junction and SUMO visualization tests. It requires OpenSceneGraph development libraries and OMNeT++ built with OSG. From the RODAS root, choose a new directory for the dependency.

```bash
source ~/omnetpp-6.5.0/setenv -q
_scripts/prepare-inet ../inet-rodas
source ../inet-rodas/setenv -q
make -C "$INET_ROOT" -j4 MODE=release
make -C "$INET_ROOT/tests/protocol/lib" -j4 MODE=release
source setenv
make -j4 MODE=release
```

The current extended build includes [wireless corrections](https://github.com/mgonzalezlopezudc/rodas/tree/main/_scripts/inet-wireless.patch) for OFDM response timing, NGV padding and CRC error reporting. If you have an earlier prepared tree, use a fresh destination in the commands above and rebuild both INET and RODAS. The generated PHY header has changed.

The script takes an optional second argument pointing to a local repository containing the original automotive branch. It leaves the framework changes staged on a detached base and enables `VisualizationOsg`. Run it once per new checkout. To switch frameworks, source the selected INET environment and rebuild RODAS for each mode you use. The launcher selects `libRODAS` for stock INET and `libRODAS_ext` for the extended framework. Check the path with `rodas --release --print-library`. See [compatibility](COMPATIBILITY.md) for the revisions and behavior.

## Run the first example

From the RODAS root, run three CAN nodes with simultaneous transmission requests.

```bash
(cd examples/can && rodas --release -u Cmdenv -c ClassicalCanArbitration -r 0)
```

Compare the identifiers and delivery times in the simulation results. Use `-u Qtenv` for an interactive run. Run `make check` for the Python tests and a selection of complete simulations. See [testing](https://github.com/mgonzalezlopezudc/rodas/tree/main/tests/README.md) for individual fixtures.

## Documentation and history

Read the [RODAS documentation](https://mgonzalezlopezudc.github.io/rodas/) or [build it locally](https://github.com/mgonzalezlopezudc/rodas/tree/main/doc/README.md).

Start with the [automotive overview](https://github.com/mgonzalezlopezudc/rodas/tree/main/doc/src/users-guide/ch-automotive-overview.rst), [user guide chapters](https://github.com/mgonzalezlopezudc/rodas/tree/main/doc/src/users-guide) and [developer chapters](https://github.com/mgonzalezlopezudc/rodas/tree/main/doc/src/developers-guide). The original design records, studies and plans describe the integrated branch. Check [current compatibility](COMPATIBILITY.md) before relying on those results.

RODAS was extracted from [Miguel González-López’s automotive branch](https://github.com/mgonzalezlopezudc/inet/tree/9f3774cc43736e4bdff329a621dab4c388291e67). The history retains changes to automotive files and their authorship. The model sources carry [LGPL-3.0-or-later](https://www.gnu.org/licenses/lgpl-3.0.html) notices. See the [INET credits](https://github.com/inet-framework/inet/blob/v4.8.0/CREDITS.md) for the underlying framework.
