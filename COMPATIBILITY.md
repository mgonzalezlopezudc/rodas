# Choosing an INET build for RODAS

A car can receive an ITS-G5 warning with either build of INET. To
measure whether a sender stays within its airtime budget, you need the
extended build. Stock INET 4.8.0 works for the first CAN example.

Follow the [build instructions](README.md#build-on-linux) for Linux,
OMNeT++ 6.5.0 and INET 4.8.0. Install both SUMO C++ client libraries
even for a run without live traffic. Compile and run RODAS with the same
INET checkout. Each build has its own RODAS library. The launcher loads
it through INET's runner and adds the RODAS images and NED folders.

## Which build do I need?

| What you want to measure | Framework to use |
| --- | --- |
| In-vehicle message timing, the first CAN example or SUMO traffic | Start with stock INET 4.8.0. For a live traffic simulation, check the mobility caveat below. |
| [CAN over Ethernet](examples/automotive/acf/) | Stock INET 4.8.0 and extended INET give identical captures for the 25 example configurations. Open1722 is optional for offline byte comparisons. |
| [5G Uu, MEC and hybrid warning delivery](integrations/simu5g/) | Use Simu5G 1.9.0 unchanged with extended INET or apply the [initialization patch](integrations/simu5g/inet-4.8.patch) to Simu5G for stock INET 4.8.0. Use the same INET checkout for both libraries. |
| Basic ITS-G5 position reports or warnings on profile 1 | Either build can run profile 1. Use the extended build to compare radio timing with the reference figures. |
| Operation outside a Wi-Fi basic service set (OCB), airtime limits or mixed radio profiles | Use the extended build. Profile 2 adds the next-generation vehicular (NGV) radio format. |
| [Policing](examples/automotive/policing/), [edge](examples/automotive/edge/), [backbone](examples/automotive/backbone/), [management](examples/automotive/management/) and [trailer](examples/automotive/trailer/) | Wired release comparisons ran with both builds. Backbone clock selection is scripted. |
| [CAN readiness](examples/automotive/readiness/) and [door unlock](examples/automotive/unlock/) | Wired examples with ideal wake filtering. The energy script only uses the Python standard library. |
| [Brake authentication](examples/automotive/authentication/), [freshness](examples/automotive/freshness/) and [integrated vehicle](examples/automotive/vehicle/) | Use extended INET and SUMO for the driving fixture. The opt-in MAC requires OpenSSL 3 headers at build time and Linux `libcrypto.so.3` at runtime. Reference checks use PyCryptodome's `Cryptodome` package. |
| [Pedestrians](examples/automotive/perception/), [signs](examples/automotive/sign/), [scenario import](examples/automotive/import/) and [sidelink](examples/automotive/sidelink/) | Verified with extended INET and SUMO 1.25.0. The optional independent CPM check uses Pycrate and the matching ETSI schemas. The resource pool is a direct experimental bearer. |
| 3D scenes | Choose an OpenSceneGraph (OSG) build of OMNeT++ and INET. The extended setup enables the INET feature. |

## Extended framework

The [extended build](README.md#extended-framework) uses INET base `413f502e0d` with 55 modified and eight new framework files selected from `9f3774cc43`. This predates INET 4.8.0. The [preparation script](_scripts/prepare-inet) leaves the automotive modules, visualizers and protocol tests in RODAS. The original framework changes conflict with the newer 4.8 MAC and radio implementation.

After importing those files, the script applies the [wireless patch](_scripts/inet-wireless.patch). The expected staged tree is `39544ff9c850f9cfde76c44488a152466a370540`. Stock INET is unaffected.

### Changes to the radio

* OFDM receive-start delays are 20, 40 and 80 µs at 20, 10 and 5 MHz respectively. This changes automatic ACK, Block ACK and CTS deadlines when the response uses that mode.
* NGV now includes complete padding octets in the physical layer service data unit (PSDU). The simulator tracks their count in packet metadata so the receiver can strip them. SIGNAL bytes alone recover the filled length but cannot distinguish those octets from payload. This packet-level convention does not implement aggregate framing.
* NGV-SIG sends the high four bits of the complemented CRC register in descending order. This changes the packed value for 15,360 of the 16,384 possible inputs. See the [bit-order comparison](tests/reports/conformance/clarifications.md#ngv-sig-crc-order--radio-121) for the open IEEE question. Rebuild dependent libraries, including the optional Simu5G integration, against the new extended tree.
* A packet-level NGV receiver reports a failed NGV-SIG CRC after a valid legacy rate and parity check via `ngvSignalCrcFormatViolation` at reception end. Generic mode mismatches alone do not trigger this indication.
* Profile 1 selects the OCB station mode and the framework’s 10 MHz descriptors. The MAC filters received frames and applies OCB contention rules. The MAC’s hybrid coordination function (HCF) presents each proposed data exchange to decentralized congestion control (DCC) before transmission and honors deadlines.
* Profile 2 selects the `bd` mode and ITS-G5 rate selection. The radio handles NGV headers and legacy transmissions, including a legacy request-to-send (RTS) frame when the protected data uses the legacy format.

### Changes to wired links, mobility and rendering

* A passive wire junction removes forwarding records after a transmission finishes. An update at the exact finish time can still identify the transmission.
* When any radio reports discontinuous mobility, the medium bypasses the neighbor cache for recipient selection. This avoids missing a receiver after a SUMO position step and can cost more on large networks.
* OSG support is enabled in the dependency. The RODAS build links its SUMO scene visualizers when this feature is present.

### Selecting libraries

RODAS and INET share framework types. RODAS excludes its fallback NGV definitions, deadline tag and admission signal when INET provides them. Use a single framework checkout for the simulator, protocol test library and probes.

## Stock INET 4.8.0

| Area | Behavior in this port |
| --- | --- |
| In-vehicle networks | CAN, ISO-TP, LIN, FlexRay, SOME/IP, ECU and gateway models build against INET. The FlexRay fault link prunes expired transmission records locally and keeps updates at the exact finish time. Generic INET wire junctions retain stock behavior. |
| ITS-G5 profile 1 | Use `ItsG5Interface` on a fixed 5.9 GHz channel. The management module selects INET's independent data path with a wildcard BSSID and no association. The original branch's separate OCB mode, receive filtering and TXOP changes are absent. Do not infer equivalent behavior for foreign BSS traffic or channel contention. |
| Channel width | The RODAS scalar transmitter model emits a 10 MHz signal. Stock 802.11p mode descriptors still report 20 MHz. A generic INET interface needs the same analog model to reproduce the signal width. The profile 1 fixture and shared Wi-Fi test configuration select it for generic interfaces. |
| Congestion control | `ItsG5Hcf` gates contention on channel measurements and checks the off-time again on a grant. Stock HCF does not expose the projected exchange at this point. The adapter cannot enforce the 4 ms data cap or reserve the 30 ms sliding-window budget for an upcoming exchange. Avoid using these runs to validate airtime limits or retry timing. |
| ITS-G5 profile 2 | Stock INET lacks the NGV radio, PHY serialization and error model integration. Profile 2 and mixed configurations stop at initialization. The extracted NGV mode, header and MAC code remain available for further development. |
| SUMO | Both TraCI and embedded simulations are supported. Stock radio media do not consult the mobility continuity flag. Disable the neighbor cache for abrupt position changes, as in [connected braking](examples/automotive/connected/omnetpp.ini). Icon rotation is local to SUMO vehicle and pedestrian mobility. |
| Visualization | RODAS supplies automotive canvas visualizers and two extended integrated canvas types. Stock visualizers do not acquire automotive submodules. OSG code is excluded from compilation when INET has OSG disabled. |
| Tests and documents | RODAS extends the stock protocol tester locally for named packet signals. The integrated branch's shared serializer fixtures and feature registry remain outside this repository. The [migration test](tests/misc/featurestate/test_itsg5_upgrade.py) uses a reduced copy of the historical registry in a temporary project. Historical plans, release fragments, feature migration tools and evidence refer to the integrated project. |

## Moving a configuration

Change automotive NED names to `rodas.*`, for example `rodas.networklayer.geonetworking.GeoNetworking`. Keep framework names such as `inet.mobility.static.StationaryMobility`. C++ registrations retain their existing namespaces. Include RODAS headers under `rodas/` and import Python helpers from `rodas.automotive`. Run the simulation with `rodas` after [activating RODAS](README.md#build-on-linux).

## Extraction and verification

The source was [the original automotive branch at 9f3774cc43](https://github.com/mgonzalezlopezudc/inet/tree/9f3774cc43736e4bdff329a621dab4c388291e67). The [filtered snapshot](https://github.com/mgonzalezlopezudc/rodas/tree/01f11689eb048c17d41232fa2918468c00bd8a99) contains 352 commits. All 1,515 selected files matched the original blobs before the package migration. The extraction kept automotive additions and excluded shared INET files. The [original changes](https://github.com/mgonzalezlopezudc/inet/compare/413f502e0db5d3bb6f1e8c37e8776fc2a9fea551...9f3774cc43736e4bdff329a621dab4c388291e67) include 59 edits to existing framework source files.

The Linux release checks used OMNeT++ 6.5.0, SUMO 1.25.0 and an existing INET checkout at `c2d59cfea2`. Its Git `src` tree matched [INET v4.8.0](https://github.com/inet-framework/inet/tree/v4.8.0) exactly. See [test results and limits](tests/README.md).

## Automotive Ethernet

Use [the zonal comparisons](examples/automotive/communications.md#4-wheel-speed-on-a-shared-ethernet-link)
to study latency, clock alignment and loss of one link. Stock INET 4.8.0
and the extended build support these experiments. RODAS supplies the
workload and configuration. INET supplies `TsnDevice`, `TsnSwitch`,
gPTP, queues, gates and stream processing.

IEEE 802.1DG-2025 Clause 5 distinguishes bridge and end station
requirements. The table maps selected capabilities to
[the configuration](examples/automotive/diagnostics/zonal.ini) using
Clause 8 for configuration guidance. Gaps remain in the Annex A
conformance checklist. All variants are experimental.

| Clause and role | Configuration and observation | Limits |
| --- | --- | --- |
| 5.3, all ports | `Eth100M` and `bitrate = 100Mbps` set serialization time | No automotive PHY qualification |
| 5.4 and 5.6 (SR-A), zone and backbone bridges | Classify the wheel stream by UDP port 30502. In `Scheduled` the provider encodes PCP 4. Inspect the 576-bit wheel dequeue from queue 1 at `zone.eth[0]` | No complete VLAN admission, priority regeneration, filtering or capacity assessment |
| 5.5.1 and 5.7 (SR-B), receiving end stations and bridge ingress | The client accepts wheel events. The redundant backbone filters VLANs 1 and 2. [Stream policing](examples/automotive/policing/) checks the 1,228-byte ingress limit and timing of drops | Non-latching size check and a simplified two-colour meter. Acceptable frame types, management counters and full excess-rate and colour semantics remain unverified |
| 5.4, 5.5.2 and 5.8 (SR-C), bridge and end station egress | Two traffic classes at the scheduled bridge. Observe separate camera and wheel departures | No demonstration of eight end station classes, all strict priority capabilities, credit-based shaping or asynchronous traffic shaping |
| 5.9 (SR-D), optional scheduled traffic | `hasEgressTrafficShaping` and `transmissionGate` on the zone bridge exercise the 802.1Q-2022 §8.6.8.4 mechanism. Compare `GuardFit`, `GuardLate` and `NoGuard` | No scheduled end station result under 802.1DC-2024 §7.2.4 or ingress stream gate qualification |
| 5.9 and D.5, optional synchronization | `Synchronized` selects the provider as gPTP master and feeds the local bridge clock to the gates. Compare with `Scheduled` and `OffsetClock`. [SyncOutage](examples/automotive/timing-transport.md) interrupts a separate time source | 802.1AS-2020 interval and receipt defaults with a local observer. Fixed roles, no master selection or accuracy guarantee |
| 5.6 and 802.1CB-2017 Clause 6, stream identification | `streamIdentifier.identifier.mapping` selects the wheel flow at the originating station or zone bridge | No general claim for 802.1CBdb-2021 identification functions |

Frame replication and elimination for reliability is a separate
experiment outside this automotive profile (802.1DG C.9 and Annex F).
`Replication` uses sequence numbering, two parallel links and a
32-entry `StreamMerger` history. The copies share both bridges.
The 80 ms cut exercises one failed link with a surviving path.
It does not cover bridge failures, arbitrary differential delay or
sequence wrap.
