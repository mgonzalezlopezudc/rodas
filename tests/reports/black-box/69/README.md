# Review 69 · SOME/IP-TP fault and boundary checks

**The [Review 64 roles](../64/README.md) reach Edge for AUTOSAR FO
R22-11 UDP segmentation and reassembly.** The [register](../../conformance/someip.csv)
now records 28 verified, seven partial and one optional assessment.
Edge describes the coverage of mandatory behavior, including negative
cases. It does not imply that every malformed datagram is safe.

The [catalog](../../../../doc/project/evidence/standard/autosar/someip-r22-11/catalog.md)
and [feature map](../../../../doc/project/evidence/protocol/someip-tp/features.md)
define the scope. The codec and assembler exercise five type pairs.
A UDP harness exercises responses, and the production endpoints exchange
protected wheel notifications over unicast. Only the publisher allocates
sessions in this scope.

## What changed

| Statements | Observation and limit |
| --- | --- |
| 00055, 00367 | The [type sweep](../../../unit/SomeIpTypeDomain_1.test) supplies all 256 octets. Only ten encode, each unchanged. Only five base types yield two pieces with the assigned TP type. Exception selection is a local policy. |
| 00722, 00724, 00726 sender, 00727, 00729, 00730, 00734, 00931 | The [field fixture](../../../unit/SomeIpTpBitFields_1.test) compares every serialized error piece at each of the 87 aligned spans. A final byte after two full spans changes the preceding finality flag. The 65,528-byte case reaches offset 65,520. Three high offsets sharing the low 16 bits of a valid tail cannot complete a 32-byte response. |
| 00726 receiver, 00745 | All 512 reserved-bit triples per direction yield the same error. Separate permutations of three inconsistent codes expose arrival-dependent selection. These permutations violate the sender rule and supplement the [uniform-code controls](../../../unit/SomeIpTpReturnCode_1.test). |
| 00752 | The [fault fixture](../../../unit/SomeIpTpFaults_1.test) writes 32 bytes at offsets 0, 16, 16 and 32 and repeats in reverse. Every completed byte must reflect the last writer with cancellation disabled. Identical repetitions complete in either mode. |

The same tests reject six invalid span choices and recursive segmentation.
For optional cancellation (00753), conflicting writes suppress completion
and a fresh session succeeds. For 00754, zero through three TP header
bytes, a full zero header without data and the three high offsets produce
no immediate output. An unaffected peer and a fresh session each finish
with exact data. These observations cannot establish the point of
cancellation, discarded state or general memory safety.

## Remaining controls and limits

The [Core evidence](../64/README.md) still covers identity, session
replacement and wrap, partition boundaries and receipt at capacity.
[Policy disabled](../../../misc/someip/check_policy.py) suppresses the
oversized event. [Two destination captures](../../../misc/someip/check_boundaries.py)
check ordered datagrams without gaps or extra pieces per destination.
[Foreign headers](../../../module/SomeIpTpUdp.test) cannot supply a missing
piece. [Independent clients](../../../unit/SomeIpTpIdentity_1.test) retain
separate originals. The [forward](../../../unit/SomeIpTpIsolation_1.test)
and [reverse](../../../unit/SomeIpTpReverse_1.test) gap controls and
[misaligned lengths](../../../unit/SomeIpTpSession_1.test) exercise
cancellation and recovery at the component boundary.

The seven partial assessments concern session allocation beyond the wheel
publisher, multicast ordering, recommended buffer limits, ingress visibility
at low capacity, interleaving on one buffer, dispatch to separate buffers
and general handling of malformed traffic. A production variable-size RPC,
multi-ID socket dispatch and independent validation of the protection CRC
remain outside this profile.

## Reproduction

Build `806533e7` with the three new unit fixtures against the extended
INET tree in the [input manifest](dependencies.csv). The [execution ledger](executions.csv)
records 17 native fixtures and four scenario checks per mode. It includes
discovery and provider checks as regression controls. Use the listed
commands from the checkout root after sourcing `setenv`. For native tests
set `OMNETPP_NED_PACKAGE_EXCLUSIONS` to
`inet.examples;inet.showcases;inet.tutorials`. Unset it for scenario checks.
