# Review 99 · CAN arbitration across frame formats

On a 50 m link, the last identifier bit decided three contests between
Classical extended data frames. The recessive bidder lost 63.500 µs
after start of frame (SOF) with fixed sampling. Allowing one or two
quanta of resynchronization moved its loss to 63.625 or 63.750 µs.
The dominant bidder sampled at 63.500 µs in all three contests.

The [fixture](../../../protocol/can/Iso11898LocalArbitrationFormats.test)
starts six simultaneous pairs on separate links at 1 ms. Each pair
uses a 500 kbit/s bus, 16 quanta per bit and a sample after 12 quanta.
The guards check every reported drive, monitored level and sample time
from SOF through the decision. Each MAC makes one attempt and reports
one verdict through 1.080 ms. The winning MAC reports its verdict once
both controllers have sampled the deciding bit.

## Extended identifiers and resynchronization

The identifiers 0x15555556 and 0x15555557 share the 11-bit prefix
0x555. The recessive substitute remote request (SRR) and identifier
extension (IDE) bits precede 18 more identifier bits. No stuffing is
needed. Counting SOF as zero places the last identifier bit at index 31,
so the fixed sample falls at 31 × 2 µs + 1.5 µs.

Both transmitters sampled recessive at index 30. At index 31 the lower
identifier drives dominant. Its edge reaches the other transmitter
250 ns later, two 125 ns quanta into the bit. With
`enableLocalResynchronization`, the recessive bidder lengthens its first
phase segment by the smaller of the measured whole quanta and its
synchronization jump width (SJW). The transmitter driving dominant
keeps its sample time. These cases exercise positive phase error under
[ISO 11898-1:2024](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv)
§§7.3.2 and 7.3.5.1–4 (pp. 53–55, 59–60).

## Mixed formats

The same identifier prefix permits comparisons at three format
boundaries under §§6.6.10–12 and 6.6.17.4–5 (p. 44 for priority).
The following times are relative to SOF.

| Winner | Loser | Deciding bit | Loss |
| --- | --- | --- | --- |
| Classical base remote | Classical extended data | IDE, index 13 | 27.750 µs |
| Classical extended data | FD extended data | FD format indicator (FDF), index 33 | 67.500 µs |
| FD base data | XL data | XL format indicator (XLF), index 15 | 31.500 µs |

The remote request ties with SRR before the falling edge at IDE.
The extended data frames both drive dominant before FDF, so the FD
bidder sees no falling edge to correct. Classical arbitration ends at
the remote transmission request bit for an extended frame, but its
following dominant reserved bit supplies the level compared by the FD
bidder. The FD versus XL contest uses fixed sampling.

Local arbitration remains opt-in. The additional resynchronization
option requires Classical or FD contenders with bit timing checks
enabled and SJW shorter than the second phase segment. The experiment
uses equal nominal clocks and coincident starts. It does not cover clock
drift, negative phase errors, XL hard synchronization, or subsequent
frame delivery and retry.

## Reproduction

One run passed in each mode with extended INET based on
`413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`. The fixture SHA-256 was
`cbb1d72a86a903813abf6bfa9f8e179ab5fa6346ae0fcf52d0a11f9aca0e3e7f`.

```bash
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
MODE=release tests/run-test tests/protocol/can/Iso11898LocalArbitrationFormats.test
MODE=debug tests/run-test tests/protocol/can/Iso11898LocalArbitrationFormats.test
```

The [execution ledger](executions.csv) records the commands and the
[input manifest](dependencies.csv) identifies the tested sources.
