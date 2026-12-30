# From a 5G warning to the brake actuator

In the baseline experiment at 810 ms the lead car asks SUMO to brake. How much time passes before the rear car's FlexRay actuator applies its own command? The [braking experiment](examples/braking/) lets you follow the same warning over ITS-G5, through a 5G server or through both networks. If you want to examine radio behaviour in isolation, start with the [two-cell radio runs](examples/radio/).

The cellular path uses the 5G **Uu** interface between each vehicle and a base station. A vehicle sends the encoded warning to a relay, which sends a second IP datagram to the following vehicle. For direct transmission, the [experimental PC5 Mode 2 model](sidelink/model.md) lets vehicles select slots without a cellular grant. RODAS supplies this model separately from Simu5G's Uu stack.

Open the [interactive replay](../../showcases/wireless/cellular/index.html) in a browser to follow the recorded vehicles. Compare `AdaptiveOneWay` and `HybridOneWay` at 1.21 s. The lead car heard its follower 168 ms earlier, yet its own ITS-G5 transmitter cannot reach the follower. Suppressing the NR copy loses the warning. Keeping it delivers the warning in 14 ms. Switch to the junction to see how an observer's reports change a vehicle's requested speed.

The [5G and C-V2X guide](guide.md) follows the same problem from a delivery receipt through a change of cell and a move between edge hosts. Explore the [radio resource grid](../../showcases/wireless/cellular/fleet/index.html), [fleet comparison](../../showcases/wireless/cellular/comparison/index.html) and [driving replay](../../showcases/wireless/cellular/driving/index.html) with the recorded examples.

## Build the optional modules

Use the [RODAS build instructions](../../README.md#build-on-linux) to prepare OMNeT++ 6.5.0, SUMO and INET. The [extended framework](../../README.md#extended-framework) uses an INET 4.7.0 base and includes the full ITS-G5 model. [Simu5G v1.9.0](https://github.com/Unipisa/Simu5G/releases/tag/v1.9.0) lists INET 4.7.0 as its dependency. Keep separate Simu5G checkouts for different INET builds because the generated makefile and library depend on that choice.

Run these commands from the RODAS root after selecting the desired INET environment. The [preparation script](../../_scripts/simu5g.md) creates a fresh checkout and applies the initialization fix only for stock INET. Choose a new directory if the destination already exists.

```bash
source setenv
export SIMU5G_ROOT="$(realpath -m ../Simu5G)"
variant=stock
if [[ $("$INET_ROOT/bin/inet_version") == 4.7.0 ]]; then variant=extended; fi
_scripts/prepare-simu5g "$SIMU5G_ROOT" "$variant"
make -C "$SIMU5G_ROOT" MODE=release -j4
make simu5g MODE=release -j4
(cd integrations/simu5g/examples/radio && rodas --release --simu5g -u Cmdenv -c Stationary -r 0)
(cd integrations/simu5g/examples/braking && rodas --release --simu5g -u Cmdenv -c NrEdge -r 0)
```

If several RODAS worktrees share those frameworks, the [local build helper](../../_scripts/simu5g.md#optional-local-build-reuse) can reuse a matching Simu5G tree. You still build the RODAS adapter in each worktree.

Stock INET 4.8.0 initializes the physical environment before single-node mobility. Simu5G 1.9.0 orders its channel and user setup after mobility, then adds a demonstration dependency that places the physical environment after that setup. The resulting cycle prevents the first event from running. The [stock compatibility patch](inet-4.8.patch) removes only that optional dependency in Simu5G. The same fix appears in [upstream PR 362](https://github.com/Unipisa/Simu5G/pull/362). Keep Simu5G unmodified for the extended 4.7.0 build.

The optional target builds RODAS, the UDP applications and the direct bearer. The launcher loads Simu5G and these adapters only with `--simu5g`. It includes upstream simulation networks but excludes the two Veins car packages. RODAS already controls the traffic simulation. In a new shell, select the same `INET_ROOT`, source `setenv` and set `SIMU5G_ROOT` again if it differs from the sibling directory `../Simu5G`.

For local fleet development, [select a pilot from your edits](examples/fleet/README.md#select-radios-from-local-edits) with `integrations/simu5g/examples/fleet/run-changed --list`. Omit `--list` to run the selected radios with the extended release build.

## Follow one warning

[CellularBraking](examples/braking/CellularBraking.ned) extends Simu5G's standalone two-cell network. Each car has a single SUMO mobility binding. The lead and rear cellular terminals, called user equipment (UE), follow the corresponding vehicle through INET's `AttachedMobility`. The middle car supplies intervening traffic. The cellular and ITS-G5 radios have independent media, so the two technologies do not interfere with each other in this experiment.

1. The lead vehicle's `EmergencyBrakeApp` creates a Decentralized Environmental Notification Message (DENM). In an NR-only warning run the existing `DenmService.sidelinkModule` hook passes the encoded payload to `ue[0].app[0]`. The hook's name describes an existing RODAS gate. The adapter sends the bytes over UDP/IP through the cellular network.
2. The base station, or gNB, forwards the uplink via the core's user plane functions (UPFs). The relay decodes the DENM, checks its expiry and checks whether the rear car is within 250 m of the event. After 1 ms it repeats both checks before forwarding the original payload to `ue[1]`. It knows the recipient's position directly from the simulation. Position reporting delay, discovery and region-wide fan-out would require additional models.
3. At the receiver, both paths enter the same DENM action table. Its existing rules reject duplicates and stale entries while allowing updates and cancellations. In Hybrid, the sending adapter listens to `denmSubmitted` while the original packet follows BTP and GeoNetworking. This preserves the same action identifier and timestamps on both paths.
4. An accepted DENM triggers the [connected example's](../../examples/automotive/connected/) CAN source. A gateway passes the command to the FlexRay actuator, which requests a speed change. A later SUMO sample shows the physical response. Two warnings arriving at different times can produce the same observed speed-change time because the actuator and traffic simulator operate on their own schedules.

## Choose a comparison

| Configuration | Change from the common braking scenario |
| --- | --- |
| Control | The lead car brakes without issuing a warning. |
| ItsG5Only | The warning travels by ITS-G5 GeoBroadcast. |
| NrEdge | A UDP server close to the anchor UPF relays the DENM. |
| NrCloud | The same server link adds 20 ms of propagation in each direction. |
| NrMec | A predeployed application on a Simu5G MEC host uses a local UPF at the intermediate core node. |
| NrCongested | A second application offers 1,200 bytes every 200 µs toward the rear UE from 700 to 900 ms. |
| NrHandover | The lead car traverses a two-cell boundary while handover is enabled. |
| Hybrid | The sender uses both ITS-G5 and the nearby server. |
| HybridNrOutage | Lead UE transmit power falls to −80 dBm. The server sees no warning and ITS-G5 still works. |
| Adaptive | A cooperative awareness message (CAM) from the rear in the preceding 500 ms suppresses the extra NR submission. |
| AdaptiveBlocked | All ITS-G5 transmitters use 1 pW. Without recent peer evidence, the sender also uses NR. |
| AdaptiveOneWay and HybridOneWay | Only the lead ITS-G5 transmitter uses 1 pW. Compare suppression with unconditional duplication. |
| Pc5 | The direct bearer delivers a warning in a selected pool slot. [Collision, orthogonal and retry controls](sidelink/model.md) vary the resource and decode conditions. |

The adaptive cases and HybridOneWay brake at 1.21 s to allow the first periodic CAM to arrive. Silence measures time since local reception from station 12. It cannot certify the reverse direction or guarantee that a later message will arrive. The 500 ms decision threshold and the two power reductions are experiment choices.

The [matched update experiment](examples/braking/study.md) puts every policy on the same timeline and measures delivery, information age, channel use and the rear car's motion. The [cooperation experiments](examples/braking/cooperation.md) add a serialized MEC queue, an urban crossing and a two-follower platoon.

The nearby server models an edge deployment through short transport delay. The separate multi-access edge computing (MEC) case changes the forwarding path and uses the host's virtualisation infrastructure. Both use a fixed application delay. The experiment excludes dynamic application placement, resource contention on the edge CPU and service migration. The 48 Mbit/s competing load is an offered rate. Check the observed delay and delivery before concluding that it saturated the downlink.

## What changes in the first run?

In the [extended INET comparison](../../tests/reports/black-box/20/comparison.csv), the nearby server and the MEC application reached the same 14 ms acceptance time. The difference in transport time was smaller than the scheduling interval. When the cloud link added 40 ms to the round trip, acceptance moved to 54 ms.

| Warning path | Acceptance after lead brake | Actuation after lead brake |
| --- | ---: | ---: |
| ITS-G5 alone or hybrid | 0.248 ms | 2.146 ms |
| Nearby server or MEC host | 14 ms | 17.146 ms |
| Competing downlink traffic | 16 ms | 17.146 ms |
| Remote server | 54 ms | 57.146 ms |
| Cell change | 105 ms | 107.146 ms |

The two-millisecond delay under competing traffic did not change the recorded actuation time. Conversely, when the lead UE changed cells, the uplink alone took 99 ms. All seven warning cases produced one accepted DENM each, while the control produced none. No collisions occurred, including in the control. This run illustrates timing differences and cannot establish a reduction in collision probability. See the [independent review and run conditions](../../tests/reports/black-box/20/).

## Read the measurements

From the RODAS root, run the comparison or the optional regression.

```bash
python3 integrations/simu5g/examples/braking/compare.py --seeds 0 1 --deadline-ms 50 --jobs 4
python3 tests/misc/cellular/check.py --mode release
```

The comparison writes a new directory under `out/` with a summary CSV, one log per run, OMNeT++ scalar and vector files, exported events, SUMO trajectories and collision records. The seed changes OMNeT++ randomness while the SUMO seed stays fixed at 42. A single run illustrates event order. Estimate delivery probability over repeated runs by counting runs with an accepted warning and dividing by the number of completed warning runs in that configuration. Report failed runs separately.

The two network delays include the core and data network up to the application, so they cannot isolate air-interface delay. Acceptance, command and actuation times are offsets from the lead brake. A blank latency means that the event was absent or the path was unused. The deadline applies to first acceptance and counts a lost warning as a miss. The control has no deadline outcome. The 50 ms default is an experiment setting. The minimum spacing is measured between the front bumpers of the middle and rear cars at the sampled SUMO steps on this straight road. The collision count covers the whole road and the first collider speed is SUMO's reported speed, not relative closing speed.

For a more detailed trace, add `--cmdenv-express-mode=false` to a braking run. Compare the hexadecimal `denmSubmitted` and `denmReceived` records. In NrEdge, Hybrid and HybridOneWay the regression also compares both UE payload logs, including a late cellular copy after an earlier ITS-G5 acceptance. The receiver records the accepted path in `cellularAccepted` before the application acts on the warning. The arrival time of each cellular datagram is recorded before DENM filtering, so two radio paths can yield a single command even when one cellular packet reaches the rear UE.

All radio, road and timing parameters are scenario choices. The [shared cell settings](examples/cells.ini) follow the [upstream multicell example](https://github.com/Unipisa/Simu5G/tree/v1.9.0/simulations/nr/standalone_multicell). The two experiments disable shadowing and fading to make changes of serving cell easier to interpret.

To check a debug build, use `MODE=debug` for both make commands and
`--mode debug` for the checker. The [verification workflow](../../.github/workflows/verification.yml)
runs the cellular checks with each INET variant in both modes. Its Simu5G
cache key includes the framework build identity, pinned preparation script
and compatibility patch. The ordinary RODAS build still works without Simu5G.
