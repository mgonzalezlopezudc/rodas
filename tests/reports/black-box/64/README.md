# Review 64 · SOME/IP-TP Core

**RODAS reaches Core for AUTOSAR FO R22-11 UDP segmentation and
reassembly.** The production endpoints publish and receive protected
WheelSpeed notifications. The codec and assembler exercise all five
message types, and the UDP test peers exercise responses. This distinction
matters because a caller supplies the identity of a response, while
the wheel publisher allocates the session of each notification.

The [36 assessment rows](../../conformance/someip.csv) now include 15
verified conditions, 20 partial and one optional. Core records a verdict
for each mandatory normal path and boundary at its declared interface.
The wider Edge target remains open. See the [statement catalog](../../../../doc/project/evidence/standard/autosar/someip-r22-11/catalog.md)
and [depth criteria](../../../../doc/project/evidence/conformance/status.md#verification-depth).

## Three additional verified conditions

* **00721 and 00731.** The [identity fixture](../../../unit/SomeIpTpIdentity_1.test)
  compares all 75 serialized base headers and datagram sizes from 25
  three-piece originals. It varies service, member and supplied session
  individually. It changes the client for calls, responses and errors
  while retaining zero for notifications under 00925. Error codes 1 and
  2 distinguish copying the code from a fixed default. Both versions
  are fixed at one.
* **00747.** The [wheel receiver](wheel.md) accepts an entire protected
  notification in descending offset order between two ascending controls.
  All three handoffs match the full original bytes at the final arrival
  within capture precision. The last two spans contain zeros, so some
  misplaced data could go undetected. The nonuniform [response vectors](../../../unit/SomeIpTpReceiveLimits_1.test)
  check byte placement separately.

The identity fixture also supplies peer 1's old final span at offset 32
in session 65535. After the change to session 1, both arrival orders must
yield exactly 32 new bytes. Concurrently peer 2 finishes 48 bytes in
session 65535. Silence on the old tail cannot reveal its storage or
eviction. Either policy can be compatible with the new delivery.

## Normal paths and boundaries

Each row below gives the observed result for a group of statements.
The [claim register](../../../quality/claims.csv) and [transport rows](../../conformance/someip.csv)
identify the individual assertions. The [Review 63 executions](../63/executions.csv)
and [tracked inputs](../63/dependencies.csv) still match this checkout.
Both new files passed in [both modes](executions.csv).

| Statements | Result and boundary |
| --- | --- |
| 00055, 00367, 00720–00722, 00731 | Passed. The [five type pairs](../../../unit/SomeIpMessageTypes_1.test) and new identity variants preserve the supplied fields. The [wheel capture](../../../misc/someip/check_tp.py) checks consecutive sessions. [Rollover](../../../unit/SomeIpReassembly_1.test) checks 65535 to 1 and inactive zero. |
| 00723–00730, 00931 | Passed. The [size sweep](../../../unit/SomeIpTpReceiveLimits_1.test) checks offsets, network order, Length, finality and exact spans through 65,528 bytes. Continuing data can reach 1,392 bytes and final data 1,396. The [peer fixture](../../../unit/SomeIpTpIsolation_1.test) covers each reserved-bit value on reception. |
| 00732–00736 | Passed. [Policy on and off](../../../misc/someip/check_policy.py) uses the same oversized input. The server capture shows a separate ordered sequence for [each destination](../../../misc/someip/check_boundaries.py). The [UDP harness](../../../module/SomeIpTpUdp.test) invokes segmentation explicitly on both sides of 1,400 bytes. It does not choose the transport for a production RPC. |
| 00738, 00740–00742, 00750–00751 | Passed for the supported roles. Five independent mismatches leave a pending response incomplete. Four client tuples remain separate. The shorter replacement completes while the other peer retains its original. Separate assemblers handle distinct message IDs. Interleaving originals on a single key is outside the profile. |
| 00743–00747 | Passed. The component checks capacities 48 and 65,528 at and one byte either side. Wheel handoffs span capacities 3,011–3,013. The [error response fixture](../../../unit/SomeIpTpReturnCode_1.test) checks codes 1–3 in both orders. Valid senders keep a uniform code. Distinguishing selection rules using inconsistent input is a separate fault experiment. |
| 00749, 00752–00754 | The [forward](../../../unit/SomeIpTpIsolation_1.test) and [reverse](../../../unit/SomeIpTpReverse_1.test) controls passed for selected gaps, duplicates and overlaps. Configured cancellation is optional. [Misalignment](../../../unit/SomeIpTpSession_1.test) covers a subset of malformed inputs. Further Edge checks should truncate each TP header byte and vary the most recent writer across three overlapping spans. |

No variable-size production RPC originator, multi-ID socket dispatch,
arbitrary reordering or independent Profile 04 CRC validation is claimed.
The [baseline audit](../../conformance/someip-core.md) records the gaps
before Reviews 63 and 64.

## Reproduction

Select the [recorded extended INET tree](dependencies.csv) and build both
modes from `0e1b8f95` with these fixtures. From the checkout root run

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
for mode in release debug; do
    OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials' \
        MODE="$mode" tests/run-test tests/unit/SomeIpTpIdentity_1.test
    python3 tests/misc/someip/check_reordered.py --mode "$mode"
done
```
