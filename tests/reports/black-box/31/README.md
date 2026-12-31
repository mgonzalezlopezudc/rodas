# SOME/IP-TP at the two-segment boundary

The sender produced the expected bytes for three responses around the default
two-segment limit. Four unit fixtures and the event capture checker passed
in extended debug and release on 31 December 2026. These ten
[executions](executions.csv) give all 36 [transport assessments](../../conformance/someip.csv)
a recorded run. The profile still has 35 partial assessments and one optional
behavior. Its [Edge target](../../../../doc/project/evidence/conformance/depth.md#someip-tp)
remains open.

## What changes at 2,784 bytes?

With 1,392 data bytes per full segment, the second segment can be full
whether or not a third one follows. Only the longer response needs the
More Segments flag on the second piece. The [new fixture](../../../unit/SomeIpTpBoundary_1.test)
compares all seven encoded pieces, including identifiers, lengths, TP
headers and data slices taken from a retained copy of the input.

| Response data bytes | Data bytes in order | Second TP header in hex | Third TP header in hex |
| ---: | --- | --- | --- |
| 2,783 | 1,392 + 1,391 | 00000570 | — |
| 2,784 | 1,392 + 1,392 | 00000570 | — |
| 2,785 | 1,392 + 1,392 + 1 | 00000571 | 00000ae0 |

The expectations follow [AUTOSAR FO R22-11](../../../../doc/project/evidence/standard/autosar/someip-r22-11/requirements.csv)
§4.2.1.4, PRS_SOMEIP_00721 through 00731 and 00931. The sender clears
the reserved bits in 00726. The receiver has a separate obligation.
The [independent review](../../../quality/reviews.csv) covers the new
fixture and its [claim](../../../quality/claims.csv), limited to one response
identity and one data pattern. The other four files retain their earlier reviews.

In a separate standalone C++ replay, the unchanged fixture activity ran
against the codec with assertions disabled. A small wrapper supplied output
and exception formatting. The original passed. Three isolated codec changes
failed at the expected comparisons.

| Codec change | First failure |
| --- | --- |
| Copy payload byte 0 into the first data byte of piece two | Second piece at 2,783 bytes |
| Set More Segments on the last piece of the exact multiple | Second piece at 2,784 bytes |
| Omit the piece at offset 2,784 | Piece count at 2,785 bytes |

## What reached the network?

The [capture checker](../../../misc/someip/check_tp.py) exercised a different
path, the wheel-speed publisher and subscriber through 50 ms. Both builds
reproduced [Review 24](../24/README.md). Three plain notifications produced
three accepted samples at a 3,011-byte limit. Nine telemetry segments produced
three accepted samples at 3,012 bytes and zero at 3,011. The checker compares
packet headers and lengths and reads the accepted count from the client.

These runs add evidence to nine rows, including the first matrix execution
links for 00732 and 00736. Transport configuration and message size still
change together. A future configuration check should hold the oversized
message constant and switch segmentation off. The capture alone cannot
identify a payload substitution or locate a receiver discard.

## Reproduce the focused runs

Start at the RODAS root with OMNeT++ 6.5.0 and the extended INET tree
identified in [dependencies.csv](dependencies.csv). The pass began at
`a74a4602` with the new fixture. The [manifest](inputs.sha256) identifies
the reviewed inputs. It excludes compilers and external binaries.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
sha256sum --quiet -c tests/reports/black-box/31/inputs.sha256
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
for mode in release debug; do
    make -j4 MODE="$mode"
    MODE="$mode" tests/run-test tests/unit/SomeIp{TpBoundary,MessageTypes,Reassembly,Transport}_1.test
    python3 tests/misc/someip/check_tp.py --mode "$mode"
done
python3 _scripts/conformance-matrix.py --inet-tree "$(git -C "$INET_ROOT" write-tree)"
```

The previous full native results remain in [Review 30](../30/README.md).
