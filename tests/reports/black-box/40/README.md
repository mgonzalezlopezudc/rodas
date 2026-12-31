# Review 40 · PC5 selection and sidelink control information

The six sidelink checkers passed in both simulator builds. A separate
5G-LENA query matched all 58 stored capacity entries. Both native probes
also returned identical bytes for [eight simulator headers](headers.csv).
The byte comparison covers the simulator representation. The distinct
Release 16 control fields are assessed against [TS 38.212 V16.14.0](../../../../doc/project/evidence/standard/3gpp/ts-38212-v16.14.0/requirements.csv)
and resource selection against [TS 38.214 V16.11.0](../../../../doc/project/evidence/standard/3gpp/ts-38214-v16.11.0/requirements.csv).

| Question | Observed distinction |
| --- | --- |
| Does the resource pool affect selection? | The [irregular pool](../../../misc/cellular/check_sidelink.py) produced candidate counts 11, 12, 25 and 53 across the four configured numerology and priority pairs. In the late cases a two-slot offset triggered replacement at priority 1, including the retained case. At retained priority 4 it did not. |
| Does feedback timing affect capacity? | In the [fixed pool](../../conformance/pc5-27.md) MCS 0 gave no admissible transmission. MCS 5 selected slot 813 with 92 bytes and MCS 6 selected 812 with 72 bytes. The independent query covers 29 indices with and 29 without feedback. |
| Which bits reach a peer? | The [packing checks](../../conformance/pc5-29.md) exercise one and two subchannels, pool endpoints and malformed inputs. The [resource checks](../../conformance/pc5-30.md) separate first-resource placement from the encoded second resource and test message acceptance, rejection and timeout. |

The retained [interoperability analysis](../../conformance/pc5-next.md)
documents feedback differences outside this comparison. Matching capacities
and simulator headers cannot resolve those differences. Next replay a common
independent sensing history across a frame boundary and compare the complete
candidate set, selected grant and decoded fields at each receiver. Propagation,
physical decoding and a complete PC5 service protocol remain outside this pass.

## Reproduction

The external builds used ns-3 tree checkout `418210e8914e9f6bcb5cddbcc94a2cecb7853b68`
and NR checkout `d69b728da75e9be36a2f25f9e141106fef78ecf6`. Use the
[capacity build](../../conformance/pc5-27.md) with output
`out/reviews32/native-tbs` for the reference command. Build the two
[header probes](../../conformance/pc5-29.md) and compare their output lines
in order. The UPER reference generator also ran separately. The [earlier
header probe](../../conformance/pc5-28.md) produced
`03050000640002000102ffff` and `0801fffe00`.

[Commands and outcomes](executions.csv) · [Dependencies](dependencies.csv) ·
[Input hashes](inputs.sha256) · [Shared environment](../34/README.md)
