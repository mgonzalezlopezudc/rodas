# Cellular warning delivery and vehicle actuation

The nearby server and the local MEC application both delivered the warning in 14 ms in the [seed-zero comparison](comparison.csv). The remote server took 54 ms. With the extra 20 ms of propagation in each direction, this warning missed the experiment's 50 ms deadline. The deadline is a sensitivity setting, and the measurements describe a single road and radio configuration.

## What was independently reviewed

On 29 December 2026 a fresh reviewer read [the checker](../../../misc/cellular/check.py), the [two-cell configuration](../../../../integrations/simu5g/examples/cells.ini), the radio and braking INI files, address rules and SUMO inputs. The reviewer derived failure conditions before comparing them with `cellular-1` through `cellular-4` in the [claim register](../../../quality/claims.csv). The review excluded implementation code, run outputs and prior verdicts. The [review register](../../../quality/reviews.csv) records the final fingerprint, and [input hashes](inputs.sha256) identify the working snapshot based on `2784c920`.

| Observation | What could still pass |
| --- | --- |
| The stationary UE records cell 1 and the moving UE records 1 then 2. Uplink and downlink receptions bracket the midpoint or serving-cell change. | An outage between the two recorded receptions. |
| The server or MEC application receives a datagram, holds it for 1 ms and forwards it. A single acceptance leads to one command and actuation. | A different internal route with identical timing and application records. |
| The submitted and accepted payload logs agree within NrEdge and Hybrid. Hybrid accepts the warning before the cellular copy arrives. | A different payload in the later cellular copy. The log contains no explicit bearer identifier for the accepted payload. |
| The two override runs each record one relay ingress, no relay forwarding and no brake response. Control also has no response. | A different reason for suppressing the message at the relay. |
| In NrHandover the serving cell changes between brake onset and relay ingress. In NrCongested the rear car receives CBR packets before onset and after cellular arrival. | The serving-cell vector alone cannot identify transfer initiation or buffering. The CBR observations do not establish queue saturation. |

## Execution and controls

**All 12 runs passed on each of the two INET builds.** The stock 4.8.0 build and extended 4.7.0 build produced the same acceptance and actuation times in the seven positive warning cases. The stock run used an isolated copy of the RODAS build inputs to avoid replacing the extended build during compilation.

The [integration guide](../../../../integrations/simu5g/README.md) gives the build and run commands. The regression runs repetition zero with the release launcher for two radio cases, eight braking cases and two overrides of the near-server scenario. The comparison CSV comes from a separate run of the eight braking cases with extended INET and a fixed SUMO seed of 42.

The local builds used OMNeT++ 6.5.0, SUMO 1.25.0 and Simu5G v1.9.0 at `524f22705028bb638ad1d5ccb3069b735354a4a8`. To reduce build time the Simu5G builds used precompiled headers, grouped translation units and reduced optimisation for part of the library, with release definitions throughout. The extended build used unchanged Simu5G sources. The stock build needed the [initialization-order patch](../../../../integrations/simu5g/inet-4.8.patch) to resolve a cycle with INET 4.8.0. This exercise does not validate all compiler configurations or the whole upstream suite.

On each build the two upstream standalone VoIP examples completed with positive receiver throughput. Simu5G's HandoverCandidateX2, RadioMediumPositionReads and RadioMediumReceptionRsrp unit tests passed. The moving UE recorded its second serving cell at 4.05001 s. In the shorter braking experiment, a 1 s beacon interval initially placed the cell change at 1.05001 s, after the 810 ms warning. The final 200 ms interval placed the recorded change at 850.01 ms, before the relay received the warning at approximately 909 ms.

Four separate in-memory changes to exported pilot vectors were rejected by the final checker functions. Removing the second cell failed the sequence check, moving MEC egress 0.5 ms later failed the processing interval check, duplicating the hybrid command failed the singleton check, and removing the nearby server's rear acceptance failed the corresponding singleton check. These changes exercised the observation logic without modifying a simulator.

Use the [PC5 study](../../../../integrations/simu5g/sidelink/) to distinguish these infrastructure-assisted measurements from autonomous sidelink resource selection. None of the four regression claims establishes NR-V2X PC5 conformance.
