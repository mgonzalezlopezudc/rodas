# SOME/IP-TP Core readiness

**[Review 64](../black-box/64/README.md) records Core for the declared roles.** The audit below preserves the earlier evidence boundary.

[Review 63](../black-box/63/README.md) follows this baseline audit. It resolves
the final span limit, exercises the nine response sizes over UDP, checks
five matching fields and compares complete protected notifications at two
clients. The [current register](someip.csv) records the resulting verdicts.
The observations and open checks below describe the earlier snapshot.

**Survey remains the achieved level at `2d6d7457`.** Core requires a recorded
verdict for every mandatory normal path and boundary in the declared profile.
The 36 transport assessments have run links, with six verified, 29 partial
and one optional. The open Core work is the UDP send boundary, receive
matching and delivery, and the difference between the roles exercised in
the transport library and the roles exposed by a UDP application. The
declared target is Edge. The register counts use existing executions. A separate component
observation below explores the final segment limit. [Depth criteria](../../../doc/project/evidence/conformance/status.md#verification-depth) · [Transport register](someip.csv)

The source is AUTOSAR FO R22-11, document 696, §4.2.1.4 (pp. 50–56) and
the message type rules in §4.1.2.7 and Table 4.4 (pp. 24–25). The local PDF
matched the registered SHA-256, the archive reported a fresh document and
extractor with no source errors, and the clause check resolved §4.2.1.4.
The catalog counts 35 identifiers across 36 role rows because 00726 applies
to both sender and receiver. §4.1.2.4 (pp. 22–23) defines the active session
range and wrap used by 00720. Numbers below omit the `PRS_SOMEIP_` prefix.
[Source record](../../../doc/project/evidence/standard/autosar/someip-r22-11/sources.csv) · [Statement register](../../../doc/project/evidence/standard/autosar/someip-r22-11/requirements.csv) · [Feature map](../../../doc/project/evidence/protocol/someip-tp/features.md)

## Role boundary

The codec and assembler exercise all five Table 4.4 plain/TP type pairs.
The production UDP integration is `WheelSpeed`. It transmits one protected
notification format and reassembles one configured event from a selected
provider and source port. A segmented request, fire-and-forget call,
response or error has no production SOME/IP-TP UDP entry point in this
checkout. Likewise, the library can isolate multiple peers and message IDs,
while the wheel subscriber owns one assembler and filters the source before
calling it. Record the library and wheel-notification verdicts at those
interfaces. If the UDP endpoint claim includes the other roles, they are
missing model paths and need an endpoint before they can earn a passing
verdict. Service discovery, TCP and E2E validation are separate assessments.
[Codec and assembler](../../../src/rodas/applications/someip/SomeIpTransport.cc#L144) · [UDP sender](../../../src/rodas/applications/someip/WheelSpeed.cc#L181) · [UDP receiver](../../../src/rodas/applications/someip/WheelSpeed.cc#L300) · [Message type fixture](../../unit/SomeIpMessageTypes_1.test#L14)

## Mandatory normal paths and boundaries

| Check and source | What ran | Open observation and failure condition |
| --- | --- | --- |
| **Sender type, identity and session** · 00055, 00367, 00720–00722, 00731 | Literal two-piece wire vectors compare all five TP types, with one supplied Session ID. The wheel capture compares three consecutive originals, and the earlier release capture follows 65,538 notifications through `0xffff` to `0x0001`. [Type fixture](../../unit/SomeIpMessageTypes_1.test#L14) · [Review 24](../black-box/24/README.md) · [Review 32](../black-box/32/README.md) | Keep the notification rollover verdict at the recorded publisher. At the codec, vary Service, Method, Client and Session IDs independently between two originals of each type and use valid nonzero error codes. Compare those fields in every serialized piece. For any claimed segmented RPC endpoint, overlap two calls to the same method from the same client. The two outstanding request IDs must differ, each response must preserve its own request ID, and every piece must carry the identity of its own original. [Sender code](../../../src/rodas/applications/someip/SomeIpTransport.cc#L144) |
| **Sender partition and actual transmission** · §4.2.1.4 opening paragraph, 00723–00730, 00732–00736, 00931 | The response vectors compare exact serialized bytes around two default spans. The partition fixture also checks data and TP words at one and two spans with limits 16, 1,376 and 1,392. The wheel capture accounts for all nine datagrams of three 3,012-byte events to one subscriber and proves the disabled policy for the same oversized input. [Review 31](../black-box/31/README.md) · [Review 60](../black-box/60/README.md) · [Policy checker](../../misc/someip/check_policy.py#L66) | At the UDP transmit boundary, vary original size around the declared direct-UDP limit and around one and two aligned spans. Inject nonuniform bytes with independent expected slices. For transmitted originals beyond the direct-UDP limit, require TP. With eligibility disabled, require zero TP datagrams. For eligible originals that are segmented, compare **all** datagrams per destination in capture order. Require length `12 + segment_data_length`, a four-byte network-order TP word at byte 16, zero reserved bits, consecutive spans starting at zero, equal maximum permitted aligned continuing sizes, and exactly one final flag at the end. Fail on any extra datagram, wrong byte, gap, overlap or reversal. Add two subscribed unicast peers and compare their sequences separately. WheelSpeed emits one fixed payload size and uses the default segmentation limit. An endpoint sweep requires a variable-size originator or a component harness with UDP capture. [Publisher](../../../src/rodas/applications/someip/WheelSpeed.cc#L181) |
| **Receive matching and independent contexts** · 00726 receiver, 00738, 00740, 00751 | The type fixture injects a foreign type among matching segments. Four decoded requests with one Message ID and Session ID differ independently in IP, port or Client ID and complete exactly. Eight reserved-bit triples exercise all values at each position. The two-ID fixture calls two already selected assemblers. [Type match](../../unit/SomeIpMessageTypes_1.test#L34) · [Review 33](../black-box/33/README.md) · [Two-ID fixture](../../unit/SomeIpReassembly_1.test#L24) | Feed independently encoded UDP bytes through the decoder and claimed receiver dispatch. Interleave two IDs and peers using the same session, with distinguishable bytes. Mutate Service ID, Method ID, Protocol Version, Interface Version and base type one field at a time on a would-be completing piece. Observe ingress, zero delivery on each mismatch, then one exact delivery on the matching piece. Repeat the same valid transfer with reserved bits varied independently, including mixed values across positions. Protocol Version 1 is prescribed by 00051. The codec also fixes Interface Version to 1, so acceptance of another configured interface major would require model support. [Decoder](../../../src/rodas/applications/someip/SomeIpTransport.cc#L17) |
| **Session change and wrap** · 00741–00742 | A pending span of `0xffff` could complete session `0x0001` incorrectly. The fixture checks silence on the first piece, exact completion on the second in both directions, and a further session `0x0002`. This is a bounded verified result for one tuple at one time. [Session fixture](../../unit/SomeIpTpSession_1.test#L23) · [Review 60 execution ledger](../black-box/60/executions.csv) | Extend the normal boundary at each claimed receive interface using a shorter new original after a longer old one. Hold the final span of the old session first, then deliver the new original. Require one exact new original including its shorter length and no early delivery or stale suffix. Run a second context concurrently if the receiver exposes multiple peers. The older assembly may be discarded or retained separately. |
| **Bounded delivery, both arrival directions, and restored header** · 00744–00747 | Constructed frames deliver exact payloads at the assembler. The tests cover the two orders, the five restored types and uniform error codes 1–3. With the wheel payload held at 3,012 bytes, the UDP scenario accepts at capacity 3,012 and stays silent at 3,011. The policy capture observes sample IDs at the receiver. [Capacity fixture](../../unit/SomeIpReassembly_1.test#L38) · [Review 24](../black-box/24/README.md) · [Review 49](../black-box/49/README.md) · [Return code fixture](../../unit/SomeIpTpReturnCode_1.test#L9) | Make the complete unsegmented bytes observable where the receiver hands off to the application, before application checks discard frames. Inject literal three-piece originals of 47, 48 and 49 bytes at capacity 48 in both monotone orders, with a role that accepts those sizes. Require no early output, exactly one byte-for-byte result for 47 and 48 including the base type, Return Code and recomputed Length, and none for 49. For the existing wheel application, retain the valid 3,012-byte protected vector and sweep capacity 3,011–3,013 while comparing full handoff bytes and counts. A receive-side index-only check can miss a byte substitution. [UDP handoff](../../../src/rodas/applications/someip/WheelSpeed.cc#L324) |
| **Largest supported original and final span** · 00724–00725, 00728–00730, 00744, 00931 | Published boundary vectors reach 2,785 bytes. One constructed failure control uses offset `0xfffffff0`. The sender and receiver cap an original at 65,528 bytes locally. [Partition fixture](../../unit/SomeIpTpPartition_1.test#L9) · [Isolation fixture](../../unit/SomeIpTpIsolation_1.test#L40) · [Codec limits](../../../src/rodas/applications/someip/SomeIpTransport.cc#L144) | Exercise 65,527/65,528/65,529 bytes at the component boundary. Check the last default offset (65,424) and exact reconstruction at and below the cap. Require no oversized output. Resolve the receiver obligation for final spans of 1,393–1,396 bytes. 00729 exempts the final span from alignment, and 00730 gives a 1,400-byte UDP-based SOME/IP payload limit and a 1,392-byte **aligned** maximum. A final span of 1,396 bytes plus the four-byte TP word fits the former. The current receiver rejects all TP payloads beyond 1,396 bytes including the word, so this is a possible valid-input rejection. Use a valid 1,392-byte prefix and independently serialized tails of 1,392, 1,393, 1,396 and 1,397 bytes with adequate total capacity, then record the edition interpretation and each observed verdict. [Receiver size guard](../../../src/rodas/applications/someip/SomeIpTransport.cc#L180) |

Both [Review 45](../black-box/45/executions.csv) and [Review 60](../black-box/60/executions.csv)
record the relevant fixtures in release and debug. The [Scapy comparison](someip-peer.md)
adds independent packet construction for one 3,001-byte response at its
recorded revision. Its automatic fragmentation helper produced different
offsets, so literal wire vectors provide the comparison for this audit.

## Final segment observation

At `2d6d7457`, a standalone Clang C++17 probe compiled the transport
source with both `-O0 -g` and `-O3 -DNDEBUG`. For each pair it passed
independently constructed bytes through `Frame::decode` and then to a new
default-capacity assembler at 0 and 1 ms. The response used service
0x1234, method 0x3210, client 7, session 11, type 0xa0, both versions 1
and return code 0. Each Length field was the data count plus 12.
The first span carried 1,392 bytes with TP word 1. The final span used
word 0x570. Each data byte was its original position modulo 256.

Both arrival orders and builds gave the same result. Neither first input
produced a delivery. Final spans of 1,391 and 1,392 bytes yielded originals
of 2,783 and 2,784 bytes on the second input. Every final span from 1,393
through 1,397 yielded no delivery. This establishes the component cutoff.
The probe observed lengths only. It leaves byte identity, UDP behavior and
the status of the 1,393–1,396 range under 00730 open.

## Edge checks and option boundaries

- **Gap and overwrite, 00749 and 00752.** The assembler checks a forward
  request gap and a descending response gap, then supplies late pieces
  and a fresh session. Existing partial overlaps and full duplicates
  cover both orders across tests. At the claimed wire receive path,
  repeat the gap with a captured arrival and an unaffected simultaneous
  context where available. For default overwrite, send 32-byte spans at
  offsets 0, 16 and 32, with the highest offset marked final. Run both
  orders with distinct bytes in each overlap and compare the entire
  64-byte result against the most recent writer at each position. This
  distinguishes last write from a fixed offset preference. [Forward fixture](../../unit/SomeIpTpIsolation_1.test#L40) · [Reverse fixture](../../unit/SomeIpTpReverse_1.test#L23)
- **Error-code selection and malformed wire, 00745 and 00754.** Valid
  sender data carries one Return Code across all pieces. To observe which
  segment supplies it, also rotate deliberately inconsistent codes through
  both arrival orders so the completing piece has the minimum, middle
  and maximum value in each direction. Require its code when the
  receiver completes that diagnostic input. Keep this probe as a
  regression because the sender violates 00731. For malformed wire,
  try zero through three TP-header bytes with a matching SOME/IP Length,
  then an otherwise valid tail with high offset bits set that would alias
  the expected offset if truncated. Observe no spurious handoff and a
  later valid delivery. Retain the 15/16/17-byte continuing controls.
  A particular discard strategy is model policy. [Review 60](../black-box/60/README.md#why-four-conditions-remain-partial)
- **Applicability.** 00743 recommends the configured buffering behavior.
  00744 independently requires delivery only of correctly reassembled data
  inside the configured capacity. 00750 excludes support for interleaving
  different originals in the same buffer, and 00751 describes the separate
  buffers for unrelated originals. Configurable conflict cancellation is
  permitted by 00753. Keep cancellation disabled for the default overwrite
  probes. The configured peer limit, 100 ms lifetime and closed-session
  retention are RODAS policy. UDP multicast is an option under 00942
  (§4.2.1.1). If selected, check that two group subscribers receive the
  same original while the provider sends one ordered set to the group.
  [Catalog](../../../doc/project/evidence/standard/autosar/someip-r22-11/catalog.md) · [Model configuration](../../../src/rodas/applications/someip/WheelSpeed.ned) · [Review 24](../black-box/24/README.md)

For a Core declaration, freeze the library and UDP endpoint roles and
version assumptions, then attach the independent expected vectors, full
observations and a verdict for each applicable mandatory condition to the
transport register. Preserve a failing verdict for a supported path that
rejects valid input. The [check designs](../../../doc/project/evidence/protocol/someip-tp/checks.md)
and [claim register](../../quality/claims.csv) provide the acceptance
criteria and the existing per-fixture evidence.
