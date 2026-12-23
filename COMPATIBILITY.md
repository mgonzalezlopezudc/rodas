# RODAS with stock INET

RODAS builds `libRODAS` separately. Use the same built INET tree for compilation and simulation. The launcher loads INET via its own runner and adds the RODAS library, images and NED folders. The [build instructions](README.md#build-on-linux) assume Linux, OMNeT++ 6.5.0 and INET 4.8.0. The SUMO build requires both C++ client libraries even for a run that uses no live traffic.

## Choosing a configuration

| Area | Behavior in this port |
| --- | --- |
| In-vehicle networks | CAN, ISO-TP, LIN, FlexRay, SOME/IP, ECU and gateway models build against INET. The FlexRay fault link prunes expired transmission records locally and keeps updates at the exact finish time. Generic INET wire junctions retain stock behavior. |
| ITS-G5 profile 1 | Use `ItsG5Interface` on a fixed 5.9 GHz channel. The management module selects INET's independent data path with a wildcard BSSID and no association. The original branch's separate OCB mode, receive filtering and TXOP changes are absent. Do not infer equivalent behavior for foreign BSS traffic or channel contention. |
| Channel width | The RODAS scalar transmitter model emits a 10 MHz signal. Stock 802.11p mode descriptors still report 20 MHz. A generic INET interface needs the same analog model to reproduce the signal width. The profile 1 fixture sets it for the generic LLC control. |
| Congestion control | `ItsG5Hcf` gates contention on channel measurements and checks the off-time again on a grant. Stock HCF does not expose the projected exchange at this point. The adapter cannot enforce the 4 ms data cap or reserve the 30 ms sliding-window budget for an upcoming exchange. Avoid using these runs to validate airtime limits or retry timing. |
| ITS-G5 profile 2 | Stock INET lacks the NGV radio, PHY serialization and error model integration. Profile 2 and mixed configurations stop at initialization. The extracted NGV mode, header and MAC code remain available for further development. |
| SUMO | Both TraCI and embedded simulations are supported. Stock radio media do not consult the mobility continuity flag. Disable the neighbor cache for abrupt position changes, as in [connected braking](examples/automotive/connected/omnetpp.ini). Icon rotation is local to SUMO vehicle and pedestrian mobility. |
| Visualization | RODAS supplies automotive canvas visualizers and two extended integrated canvas types. Stock visualizers do not acquire automotive submodules. OSG code is excluded from compilation when INET has OSG disabled. |
| Tests and documents | The original branch modified INET's protocol tester, serializer fixtures and other shared test infrastructure. Those modifications are outside this repository. Historical plans, release fragments, feature migration tools and evidence refer to the integrated project. Some original showcase figure links require external generated media that was absent from the source branch. |

## Moving a configuration

Change automotive NED names to `rodas.*`, for example `rodas.networklayer.geonetworking.GeoNetworking`. Keep framework names such as `inet.mobility.static.StationaryMobility`. C++ registrations retain their existing namespaces. Include RODAS headers under `rodas/` and import Python helpers from `rodas.automotive`. Run the simulation with `rodas` after sourcing the three environments.

## Extraction and verification

The source was [inet-automotive at 9f3774cc43](https://github.com/mgonzalezlopezudc/inet/tree/9f3774cc43736e4bdff329a621dab4c388291e67). The [filtered snapshot](https://github.com/mgonzalezlopezudc/rodas/tree/01f11689eb048c17d41232fa2918468c00bd8a99) contains 352 commits. All 1,515 selected files matched the original blobs before the package migration. The extraction kept automotive additions and excluded shared INET files. The [original changes](https://github.com/mgonzalezlopezudc/inet/compare/413f502e0db5d3bb6f1e8c37e8776fc2a9fea551...9f3774cc43736e4bdff329a621dab4c388291e67) include 59 edits to existing framework source files.

The Linux release checks used OMNeT++ 6.5.0, SUMO 1.25.0 and an existing INET checkout at `c2d59cfea2`. Its Git `src` tree matched [INET v4.8.0](https://github.com/inet-framework/inet/tree/v4.8.0) exactly. See [test results and limits](tests/README.md).
