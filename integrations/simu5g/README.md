# From a 5G warning to the brake actuator

At 810 ms the lead car asks SUMO to brake. How much time passes before the rear car's FlexRay actuator applies its own command? The [braking experiment](examples/braking/) lets you follow the same warning over ITS-G5, through a 5G server or through both networks. If you want to examine radio behaviour in isolation, start with the [two-cell radio runs](examples/radio/).

The cellular path uses the 5G **Uu** interface between each vehicle and a base station. A vehicle sends the encoded warning to a relay, which sends a second IP datagram to the following vehicle. A direct NR sidelink would use PC5 and a different resource allocation procedure. The [PC5 study and candidate calculation](sidelink/) explain which parts of that procedure Simu5G and RODAS can currently represent.

## Build the optional modules

Use the [RODAS build instructions](../../README.md#build-on-linux) to prepare OMNeT++ 6.5.0, SUMO and INET. The [extended framework](../../README.md#extended-framework) uses an INET 4.7.0 base and includes the full ITS-G5 model. [Simu5G v1.9.0](https://github.com/Unipisa/Simu5G/releases/tag/v1.9.0) lists INET 4.7.0 as its dependency. Keep separate Simu5G checkouts for different INET builds because the generated makefile and library depend on that choice.

Run these commands from the RODAS root after selecting the desired INET environment. Clone and apply the version-specific patch once per fresh checkout.

```bash
source setenv
export SIMU5G_ROOT="$(realpath -m ../Simu5G)"
git clone --branch v1.9.0 --depth 1 https://github.com/Unipisa/Simu5G.git "$SIMU5G_ROOT"
if [[ $("$INET_ROOT/bin/inet_version") == 4.8.0 ]]; then
    git -C "$SIMU5G_ROOT" apply "$PWD/integrations/simu5g/inet-4.8.patch"
fi
make -C "$SIMU5G_ROOT" MODE=release -j4
make simu5g MODE=release -j4
(cd integrations/simu5g/examples/radio && rodas --release --simu5g -u Cmdenv -c Stationary -r 0)
(cd integrations/simu5g/examples/braking && rodas --release --simu5g -u Cmdenv -c NrEdge -r 0)
```

Stock INET 4.8.0 initializes the physical environment before single-node mobility. Simu5G 1.9.0 orders its channel and user setup after mobility, then adds a demonstration dependency that places the physical environment after that setup. The resulting cycle prevents the first event from running. The [stock compatibility patch](inet-4.8.patch) removes only that optional dependency in Simu5G. Keep Simu5G unmodified for the extended 4.7.0 build.

The optional target builds RODAS and its UDP adapters. The launcher loads Simu5G and these adapters only with `--simu5g`. It includes upstream simulation networks but excludes the two Veins car packages. RODAS already controls the traffic simulation. In a new shell, select the same `INET_ROOT`, source `setenv` and set `SIMU5G_ROOT` again if it differs from the sibling directory `../Simu5G`.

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
python3 tests/misc/cellular/check.py
```

The comparison writes a new directory under `out/` with a summary CSV, one log per run, OMNeT++ scalar and vector files, exported events, SUMO trajectories and collision records. The seed changes OMNeT++ randomness while the SUMO seed stays fixed at 42. A single run illustrates event order. Estimate delivery probability over repeated runs by counting runs with an accepted warning and dividing by the number of completed warning runs in that configuration. Report failed runs separately.

The two network delays include the core and data network up to the application, so they cannot isolate air-interface delay. Acceptance, command and actuation times are offsets from the lead brake. A blank latency means that the event was absent or the path was unused. The deadline applies to first acceptance and counts a lost warning as a miss. The control has no deadline outcome. The 50 ms default is an experiment setting. The minimum spacing is measured between the front bumpers of the middle and rear cars at the sampled SUMO steps on this straight road. The collision count covers the whole road and the first collider speed is SUMO's reported speed, not relative closing speed.

For a more detailed trace, add `--cmdenv-express-mode=false` to a braking run. Compare the hexadecimal `denmSubmitted` and `denmReceived` records. The regression checks equality within the nearby-server and hybrid cases. The arrival time of each cellular datagram is recorded before DENM filtering, so two radio paths can yield a single command even when one cellular packet reaches the rear UE.

All radio, road and timing parameters are scenario choices. The [shared cell settings](examples/cells.ini) follow the [upstream multicell example](https://github.com/Unipisa/Simu5G/tree/v1.9.0/simulations/nr/standalone_multicell). The two experiments disable shadowing and fading to make changes of serving cell easier to interpret.
