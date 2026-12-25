# Choosing an INET build for RODAS

RODAS builds a separate library for each framework. Use the same built INET tree for compilation and simulation. The launcher loads INET via its own runner and adds the RODAS library, images and NED folders. The [build instructions](README.md#build-on-linux) assume Linux, OMNeT++ 6.5.0 and INET 4.8.0. The SUMO build requires both C++ client libraries even for a run that uses no live traffic.

## Extended framework

The [extended build](README.md#extended-framework) uses INET base `413f502e0d` with 55 modified and eight new framework files selected from `9f3774cc43`. This predates INET 4.8.0. The [preparation script](_scripts/prepare-inet) leaves the automotive modules, visualizers and protocol tests in RODAS. The original framework changes conflict with the newer 4.8 MAC and radio implementation.

After importing those files, the script applies the [wireless patch](_scripts/inet-wireless.patch). The expected staged tree is `a89dc9f21ee31a6dc6c08a23764506a74545fb8c`. Stock INET is unaffected.

* OFDM receive-start delays are 20, 40 and 80 µs at 20, 10 and 5 MHz respectively. This changes automatic ACK, Block ACK and CTS deadlines when the response uses that mode.
* NGV now includes complete padding octets in the physical layer service data unit (PSDU). The simulator tracks their count in packet metadata so the receiver can strip them. SIGNAL bytes alone recover the filled length but cannot distinguish those octets from payload. This packet-level convention does not implement aggregate framing.
* A packet-level NGV receiver reports a failed NGV-SIG CRC after a valid legacy rate and parity check via `ngvSignalCrcFormatViolation` at reception end. Generic mode mismatches alone do not trigger this indication.

* A passive wire junction removes records whose finish time has passed. An update at the exact finish time can still identify the forwarded transmission.
* Profile 1 selects the OCB station mode and the framework’s 10 MHz descriptors. The MAC filters received frames and applies OCB contention rules. HCF presents each proposed data exchange to DCC before transmission and honors deadlines.
* Profile 2 selects the `bd` mode and ITS-G5 rate selection. The radio handles NGV headers and legacy transmissions, including legacy RTS protection for a legacy data request.
* When any radio reports discontinuous mobility, the medium bypasses the neighbor cache for recipient selection. This avoids missing a receiver after a SUMO position step and can cost more on large networks.
* OSG support is enabled in the dependency. The RODAS build links its SUMO scene visualizers when this feature is present.

The two libraries share framework types. RODAS excludes its fallback NGV definitions, deadline tag and admission signal when INET provides them. Use a single framework checkout for the simulator, protocol test library and probes.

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
