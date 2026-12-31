# Review 97 · Encoded PC5 transmit pool provisioning

[The fixture](../../../misc/cellular/check_pool_rrc.py) supplies encoded
SIB12 segments and RRC reconfiguration messages to a shared Mode 2
selector. The active time map determines which of ten physical slots
can carry each request. The test checks the exact candidate pair, the
selected and attempted subchannel, and matching packet trees and physical
slots through the destination delivery report.

| Request in ms | Stimulus | Required outcome |
| ---: | --- | --- |
| 310 | Cell 1 changes tag from 2 to 3 before segment 1 | No network pool |
| 410 | Segment 0 arrives under tag 3 | Common slot 414 |
| 510 | Dedicated setup | Dedicated slot 516 |
| 610 | Release of the dedicated configuration | Common slot 614 |
| 710 | Loss of coverage | Preconfigured slot 712 |
| 810 | Cell 2 advertises the same PLMN, area 42 and tag 3 | Common slot 814 without new segments |
| 910 | Cell 2 supplies tag 4 segment 0, then cell 3 supplies tag 4 segment 1 | No network pool |
| 1010 | Cell 3 supplies its own tag 4 segment 0 | New common slot 1017 |

The intervening scans change the system information area, public land
mobile network (PLMN) and value tag independently. Each mismatch blocks
selection in the trace. Restoring the matching identity at 865 and 875 ms
restores the common map. These observations distinguish reuse from a
selector that simply stays blocked after the first mismatch. They do
not reveal the contents of storage or test three-hour expiry.

## Encodings and limits

[TS 38.331 V16.21.0](../../../../doc/project/evidence/standard/3gpp/ts-38331-v16.21.0/sources.csv)
§5.2.2.2.1 defines stored system information validity. Section
5.2.2.4.13 covers segment assembly, value tags and discarding incomplete
assemblies on cell reselection. Section 5.3.5.14 covers dedicated
configuration. The ASN.1 types appear in §§6.2.2, 6.3.1 and 6.3.5.

The vectors use unaligned Packed Encoding Rules (UPER). They were
encoded with pycrate's NR RRC definitions, limiting the resource pool
extension bitmap to the single Release 16 group. The SIB12-IEs values
below split after octet 11. Each part is carried in its own SIB12-r16
value with segment number and last-segment flag.

| Time bitmap | SIB12-IEs-r16 in hexadecimal |
| --- | --- |
| `0000100000` | `20000800000133057010a10848000004040e001000` |
| `0000000100` | `20000800000133057010a10848000004040e000200` |

Both RRCReconfiguration messages use transaction identifier 1 and
the v1610 extension. Setup supplies frequency ID 1, bandwidth part ID 1
and normal transmit pool ID 1 with bitmap `0000001000`. Release clears
the dedicated override. Reverting to the common transmit pool is the
[profile's policy](../../../../integrations/simu5g/sidelink/model.md#encoded-pool-configuration).

The test supplies ASN.1 values directly and uses scripted cell reports.
It omits radio reception, system information and control channel wrappers,
connection establishment, confirmation and independent receive monitoring.

## Reproduction

Use matching extended INET, RODAS and Simu5G builds. The [ledger](executions.csv)
includes the earlier coverage and transition checks and six release regressions.
The [manifest](dependencies.csv) records the selected inputs.

```bash
export TMPDIR="$PWD/out"
source setenv
unset OMNETPP_NED_PACKAGE_EXCLUSIONS
python3 tests/misc/cellular/check_pool_rrc.py --mode release
python3 tests/misc/cellular/check_pool_rrc.py --mode debug
```
