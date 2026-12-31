# Review 32 · SOME/IP-TP sender policy and wire bytes

The same configured unicast event produced nine UDP datagrams with segmentation
enabled and none with segmentation disabled. The provider created samples 1–3
at 25, 35 and 45 ms and reported one subscriber each time in both runs.
The receiver capacity stayed at 3,012 bytes. These controls remove the payload
size difference between the Events and Telemetry scenarios in [Review 31](../31/README.md).

The new [provider option](../../../../src/rodas/applications/someip/WheelSpeed.ned)
defaults to enabled. In TP mode a disabled provider discards each oversized
protected event before segmentation and emits its size on `tpRejectedBytes`.
That outcome is a RODAS policy. [AUTOSAR FO R22-11](../../../../doc/project/evidence/standard/autosar/someip-r22-11/requirements.csv)
PRS_SOMEIP_00732 restricts which messages may be segmented.

| Through 50 ms | Enabled | Disabled |
| --- | --- | --- |
| Event datagrams at the server | 9 | 0 |
| Rejected sizes in bytes | None | 3,012 three times |
| Accepted sample IDs | 1, 2, 3 | None |

The [checker](../../../misc/someip/check_policy.py) compares the complete UDP
payloads in capture order. Each session carries 1,392, 1,392 and 228 data bytes
at offsets 0, 1,392 and 2,784. The first two segments have the More Segments
flag set. The expected bytes use fixed Profile 04 vectors. The capture would
detect a changed data byte even if the client continued to report the right ID.
It cannot establish the receiver's full reconstructed bytes or CRC behavior
outside these vectors.

The [register](../../conformance/someip.csv) marks 00732 verified for this
provider and event. Ordering, size and duplication evidence for 00733, 00734
and 00736 remains limited to one subscriber. Exercise multiple destinations
and sizes before extending those conclusions.

## Evidence

Both the new checker and [the earlier checker](../../../misc/someip/check_tp.py)
passed in release and debug. The latter also covers the default setting and
the receiver's one-byte shortfall. See [commands and outcomes](executions.csv),
[dependencies](dependencies.csv), [input hashes](inputs.sha256) and the
[review series and reproduction instructions](../34/README.md).
