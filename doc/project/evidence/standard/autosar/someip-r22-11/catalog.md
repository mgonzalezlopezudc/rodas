# SOME/IP transport statements in AUTOSAR FO R22-11

The [source record](sources.csv) identifies document 696. Read §4.2.1.4
together with the message types in Table 4.4. The [statement register](requirements.csv)
uses one row for each of the 33 numbered items in the section, with a
second role for 00726. Two earlier definitions complete the 36 transport
rows. The same edition also supplies broader SOME/IP assessments. The
[feature map](../../../protocol/someip-tp/features.md) uses the transport
rows only. Numbers below omit the PRS_SOMEIP_ prefix.

| Statements | Interpretation for the UDP profile |
| --- | --- |
| 00055, 00367, 00722 | Assign a base type before setting the transport bit. Preserve the remaining type bits. |
| 00720–00721 | Allocate a session to the original message and carry it through every piece. Reuse across pieces and reuse across originals are different questions. |
| 00723–00728, 00931 | A four-byte network-order word precedes segment data. Its high 28 bits carry the aligned displacement. The sender clears the three reserved bits and the receiver disregards them. The low bit distinguishes a continuing segment from the final one. Include the extra word when computing the length. |
| 00729–00731 | Nonfinal data is aligned to 16 bytes. The largest aligned data span is 1,392 bytes. Preserve the identifiers, versions and return code when forming pieces. |
| 00732–00736 | Configuration controls eligibility. Send consecutive, ascending, disjoint spans of equal nonfinal length. Evaluate the instruction to maximize length in light of actual constraints. |
| 00738, 00740 | Match the configured message, versions and base type. Keep clients distinct when their other identifiers coincide. |
| 00741–00742, 00750–00751 | A changed session starts a new original. Discarding the old one is permitted. The text excludes interleaving originals in one buffer and explains why independent IDs can progress separately. Neither statement requires preserving two sessions on one key. |
| 00743–00746 | Distinguish the recommendation on buffering from the delivery restriction. Require complete bounded data, restore the base type and take the return code from the piece used last. |
| 00747, 00749 | Both monotone directions are required. A detected gap cancels the current assembly. Arbitrary permutations have no equivalent acceptance requirement. |
| 00752–00754 | Later overlapping bytes replace earlier values by default. Cancellation on changed bytes is an option that can be disabled. Detect obvious malformed inputs and handle them safely. The example of a bad nonfinal length does not prescribe one recovery policy for every malformed input. |

For the UDP payload limit on p. 26, count the four-byte TP word inside
the 1,400-byte budget. A final span can carry 1,396 data bytes because
00729 requires alignment only when another segment follows. See the
[receiver boundary checks](../../../../../../tests/reports/black-box/63/README.md).

The archive check in [the matrix generator](../../../../../../_scripts/conformance-matrix.py)
verifies the section digest and set of identifiers. That check cannot
validate the interpretations above. Compare each role with its
[observation and limit](../../../../../../tests/reports/conformance/someip.csv).
