# Review 73 · Reserved fields in ACF CAN records

The [codec fixture](../../../unit/AcfCan_1.test) recovered the same stream
identifier, sequence number, presentation timestamp and two ordered CAN
records after each of 69 reserved bits was set individually and after all
69 were set together. The original release decoder rejected the first
mutation as an unsupported TSCF header. The revised decoder passed in
[release and debug](executions.csv) with the [recorded inputs](dependencies.csv).

[IEEE 1722-2025](../../../../doc/project/evidence/standard/ieee/1722-2025/sources.csv)
§3.3 requires zeros on transmission and requires receivers to ignore
reserved fields. The mixed Open1722 v0.9.8 vector uses a version 0
Time-Synchronous Control Format (TSCF) header and two type 1 ACF_CAN
records. The offsets below count bytes from zero in that 72-byte vector.

| Field | Offsets | Mask per byte | Bits |
| --- | --- | --- | ---: |
| TSCF flags, Figure 60 | 1 | `0x06` | 2 |
| TSCF timestamp uncertainty byte, Figure 60 | 3 | `0xfe` | 7 |
| TSCF reserved octets, Figure 60 | 16–19 and 22–23 | `0xff` | 48 |
| Bus identifiers, Figure 65 | 27 and 47 | `0xe0` | 6 |
| CAN identifiers, Figure 65 | 36 and 56 | `0xe0` | 6 |

The receiver keeps the defined flags and extracts five bus bits and
29 identifier bits. For example, changing the first bus byte from
`0x01` to `0x21` must still yield bus 1. An out-of-range Classical
base identifier within the 29-bit field still fails the profile check.
The encoder continues to match the two fixed peer encodings byte for byte.

The [claim register](../../../quality/claims.csv) limits `acf-reserved`
to this mixed vector at the codec API. The negative inputs, FD length
sweep and buffer deadlines remain profile regressions. The fixture
supplies the ordering of simultaneous expiry and arrival. It does not
exercise scheduler ordering or gateway delivery of mutated packets.

## Reproduction

Use OMNeT++ 6.5.0 and the extended INET tree in the input manifest. From
the checkout root with both library modes built, run the following in Bash.

```bash
source setenv || exit 1
MODE=release tests/run-test tests/unit/AcfCan_1.test
MODE=debug tests/run-test tests/unit/AcfCan_1.test
python3 examples/automotive/acf/check.py --mode release
```

All 25 gateway scenarios passed in release, including wrong-bus filtering,
Ethernet padding, sequence wrap and maximum-length FD payloads. These
scenarios exercise ordinary traffic. The reserved-bit mutations above
run only in the unit fixture. The optional live Open1722 peer was not used.
