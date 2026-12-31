# Review 43 · J1939 transport, address claims and diagnostics

Both [fresh Linux comparisons](linux.csv) passed on kernel
`7.0.0-44-generic`. Each checker used its own isolated network namespace
and virtual CAN interface. The Linux traffic matched the stored references
and RODAS reproduced the expected identifiers and payloads. These are
separate exchanges using common vectors. Linux and RODAS did not send
frames to each other on a shared bus.

| Directed transport input | Frames | What the comparison distinguishes |
| --- | ---: | --- |
| 8 bytes | 2 | Invalid short Request To Send followed by rejection |
| 9 and 14 bytes | 5 each | First valid case and two full seven-byte data fields |
| 15 bytes | 6 | A third data frame becomes necessary |
| 112 bytes | 19 | Sixteen data frames plus three control frames |
| 1,785 bytes | 258 | All 255 data packet sequence numbers |

The [directed checker](../../../../examples/automotive/j1939/check_peer29.py)
also compares receive and indication times across a 50 µs modeled buffer.
The [20-byte runs](../34/executions.csv) delivered the broadcast at
152,116 µs and the directed transfer at 2,862 µs. The separate
[abort cases](../../../../examples/automotive/j1939/check_abort.py) include
refusal, missing grant, slow sender and failed broadcast.

The [trailer experiment](../../../../examples/automotive/trailer/check_peer30.py)
compares competing NAMEs 1 and 2, then 256 and 2. That change separates
numeric ordering from comparing only the first transmitted byte. The
diagnostic cases match seven frame identifiers and payloads, covering a
single frame and two ten-byte broadcasts. Both receivers must report
the expected data.

## Source and reproduction

Use [the transport commands](../../conformance/wired-29.md) and
[the diagnostic commands](../../conformance/wired-30.md) with `--linux`
for the two additional namespace runs. The [execution ledger](executions.csv)
records the default comparisons separately. The live repeats are reported
in [linux.csv](linux.csv) without doubling the matrix entries.

The [source inventory](../../../../doc/project/evidence/standard/missing-sources.csv)
still lacks the controlling SAE texts. Resolve the generic transport and
management editions, confirm the applicable diagnostic revision, then
choose the J1939-22 edition before qualifying FD transport. The Classical
tests give no FD transport evidence.

[Dependencies](dependencies.csv) · [Input hashes](inputs.sha256) ·
[Shared environment](../34/README.md)
