# SOME/IP-TP features and observables

The [catalog](../../standard/autosar/someip-r22-11/catalog.md) defines the
source boundary. Freeze the original byte string, peer identities and
segmentation policy before producing any datagrams. A check at the wire
can establish transmitted order. A check at a reassembly interface can
isolate the choice between accepting, overwriting and discarding data.
Neither observation alone establishes the other.

| Feature | Statement numbers | Check | Review 46 rows |
| --- | --- | --- | --- |
| Type and identity | 00055, 00367, 00720–00722, 00731 | A | F099–F103, F114 |
| Wire layout, position and finality | 00723–00728, 00931 | B | F104–F111 |
| Segment policy and partition | 00729–00730, 00732–00736 | C | F112–F113, F115–F119 |
| Peer and original selection | 00738, 00740–00742, 00750–00751 | D | F120–F123, F130–F131 |
| Capacity and delivery | 00743–00746 | E | F124–F127 |
| Order and gap detection | 00747, 00749 | F | F128–F129 |
| Overlap, repetition and malformed input | 00752–00754 | G | F132–F134 |

Use the [independent check descriptions](checks.md) to design a probe.
For the implementation and test identifiers see the [snapshot](../../../../../tests/reports/black-box/46/features.csv).
The [live register](../../../../../tests/reports/conformance/someip.csv)
retains separate verdicts for sender and receiver reserved-bit handling.
