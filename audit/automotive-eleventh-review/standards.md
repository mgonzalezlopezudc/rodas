# Which expectations are model choices?

Seven claims need stronger reference evidence. The [reference notes from review ten](../automotive-tenth-review/standards.md) give the source links, calculations and editions. The [claim table](assessments.csv) links the questions to individual tests by ID.

| Claim | What the test expects | What remains uncertain |
| --- | --- | --- |
| mixed-012 | Extended ISO-TP addressing places the target in byte zero. | The available [2024 preview](https://standards.isodoc.my/iso/ISO%2015765-2-2024%20PDF.pdf#page=37) ends before the address mapping. |
| mixed-038 | The ISO-TP fixture compares the configured filler with 0xCC. | The preview also stops before the padding provisions. A single example cannot establish which other values are permitted. |
| radio-057 | The oriented GeoBroadcast area retains its 40 m and 20 m dimensions. | ETSI TS 103 836-4-1 V2.2.1 Tables 14 and 38 distinguish the axes. Table 36 maps both from the first request dimension. V2.1.1 contains the same mapping. |
| radio-090 | The single-hop broadcast peer uses octets 36–39 for media information. | Part 4-1 Table 13 places the field after 36 bytes. Part 4-2 V2.1.1 §6.3.3 refers to the beacon table and lists 40–43 in Table 3. |
| radio-NV01 | At exactly 3,600 s, RODAS sends an indefinite TimeMark. | In the DSRC module identified by ETSI TS 103 301 V2.3.1 Table A.6, the definition covers times beyond one hour. Equality would wrap onto the current tick. The local file matched the published SHA-256 digest. |
| radio-112 | The profile 2 responder sends a 2 µs ACK Duration/ID in run 10. | IEEE 802.11-2024 §9.2.5.6 gives 0 µs after subtraction. The 2 µs substitution in §31.2.1 points to §9.2.5.7, whose scope excludes those ACKs. |
| radio-121 | The test computes the NGV signaling CRC with its chosen coefficient order. | The polynomial calculation yields 0100 for the example following IEEE 802.11-2024 Figure 27-24. The example prints 0111. The [worked comparison](../automotive-seventh-review/standards.md#wi-fi-ack-duration-and-ngv-signaling) explains the difference. |

The [SUMO intersection fixture](../../tests/misc/sumo/SumoItsG5Intersection.test) now observes both the 3,600 s and 3,599.9 s boundaries on each vehicle. It checks the model policy directly. The same distinction applies to the ACK. The model outcome is tracked separately as `radio-NW01`.

## CAN model boundaries

The following implementation observations explain where a stronger test needs additional events. They are separate from the independent test-source review.

* In [CanMac](../../src/rodas/linklayer/can/mac/CanMac.cc), `onTxError` treats an arbitration stuff error as sufficient for the exception. Its inputs do not identify the transmitted and sampled polarities. The receiver's `onRxError` takes one flag and chooses an increment of one or eight. The [synthetic cases](../../tests/protocol/can/Iso11898SuspendAndExceptions.test) cannot establish two successive physical observations. See `can-NW01` and `can-NW02`.
* [CanBus](../../src/rodas/physicallayer/wired/can/CanBus.cc) schedules an abort for differing wire images. The individual comparisons determine detector status and flag drive. Forcing a transmitter to hear its own recessive bit can leave the bus with no local detector and a scheduled abort. The [paired intervention](../../tests/protocol/can/Iso11898ControllerDecisions.test) exposes that distinction in both builds. See `can-NW06`.
* The bus handles a detected CRC error in the wire-error branch. The [badCrc link](../../tests/protocol/can/Iso11898FaultInjection.test) flips the last Classical CAN CRC-15 bit. The separate lateAck link checks sender timing. Combining the missing ACK with the receiver error on the same link would require observing both flag starts and their shared delimiter. See `can-NW82`.

For the statistical limit in `can-101`, see [the error model and tested rates](../../tests/protocol/can/can-controller-monitoring.md#error-probability-and-delivery).
