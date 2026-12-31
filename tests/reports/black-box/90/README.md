# Review 90 · CAN arbitration with unequal propagation

The [native fixture](../../../protocol/can/Iso11898ArbitrationPropagation.test)
pairs two simultaneous Classical CAN transmit requests on each of two
independent buses. Both contenders run at 500 kbit/s. A third node
receives without submitting its own request and can acknowledge.
The first bus puts the losing contender at 10 m and the third node at
50 m from the winner. The second bus exchanges those two positions.
The propagation speed is 200 million metres per second, giving 50 ns
and 250 ns one-way delays.

## Decision and reception

ISO 11898-1:2024 §§6.6.17.4–5 require a contender to withdraw and receive
when it drives recessive and monitors dominant, and assign higher
priority to the lower identifier. Section 6.6.14 requires receivers
to acknowledge consistent frames. Section 7.3.2 places the sampling
point at the end of Phase_Seg1 and gives the propagation budget for
proper arbitration. With zero modeled transceiver delay, the maximum
500 ns round trip in the fixture fits within the 625 ns propagation
segment of both contenders.
[ISO 11898-1:2024 third-edition source record](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv)

The bids carry identifiers `0x554` and `0x555`, which first differ at
wire index 11 when SOF is index zero. The observer checks that the
lower identifier's port starts the frame. The two PHY signals at bid
resolution report dominant driven and monitored by the winner and
recessive driven with dominant monitored by the loser. The losing
MAC reports one loss 22 µs after SOF in both contests, coincident with
the start of the modeled deciding bit.

The winning frame carries one byte `0xa5`. Its CRC-15 is `0x67f2` and
the two dynamic stuff bits bring the length through CRC to 44 bits.
The fixture checks every sampled bit through the CRC delimiter on
each receiver. At sixteen quanta per bit the losing contender's
local sample point is 12 quanta (1.5 µs) into each bit and the third
node's is 13 quanta (1.625 µs). Their reported offsets from the
waveform's local SOF at bit 11 are 23.5 µs and 23.625 µs, respectively.
The sample checks apply to both distance assignments.

The ACK slot opens 90 µs after SOF. The winner's sample 1.5 µs into
that slot reports dominant with contributions from both ports. At
the end of the penultimate EOF bit, the losing MAC and third MAC
receive the winning tree at SOF plus 106 µs plus their respective
one-way propagation delays. This reverses delivery order when
their positions are exchanged. The original losing tree bids again
at 114 µs after SOF. The 3 ms observation window includes matching
deliveries to the other two nodes and confirmations for both bid trees.
The guards leave the retry outcomes untimed relative to the second bid.
Both layouts assign the lower identifier to port 1.

## Model boundary

The central resolver combines stuffed bid prefixes in bit order
at the arbitration event. It passes the resulting levels to the
contender PHYs. The timing of loss notification is determined by the
winner's nominal rate and the deciding bit index.

The bus then samples the selected frame separately on the receiver
timing grids. The observed offsets are relative to the waveform
SOF used for calculation. The samples are emitted together at bid
resolution, and propagation appears in the scheduled ACK and
delivery timing. The receiver checks exercise validation of the
winning waveform and the propagated exchange. The remaining gap is
whether a contender observes a competing dominant edge at its own
sample point and withdraws in response. A model that exposes each
contender's time-shifted contribution before winner selection would
allow a test of that dependency.

## Verification

The fixture SHA-256 is
`e4c10123b56a8046d8b0748194447d30d904b38e1bbe8a3f1c3fff80c50fcce6`.
Release and debug each passed one verified run using the extended INET
build at `413f502e0db5`. The RODAS library SHA-256 values are
`360c5d97f3da6a40fa995b88a29be5bef959ae716c15d38d83af9a8a0a69e7ff`
in release and
`699f878c9906a23177dbe72ebe307241845d258fdeaddbb72dba2e9bd84a7195`
in debug. The third-edition ISO PDF SHA-256 is
`0f6446925b6397f968c23c5c38f4a188c4c5e845fac8cb2979f145240ff84ecc`.

A negative control changed the expected sample phase of the third
receiver from 1.625 µs to 1.625001 µs in the generated release probe.
The first link still reported 90 sample offsets, but only 45 matched
the expected grid. The filtered offset guard rejected the run.

```bash
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
MODE=release tests/run-test tests/protocol/can/Iso11898ArbitrationPropagation.test
MODE=debug tests/run-test tests/protocol/can/Iso11898ArbitrationPropagation.test
```

The [execution ledger](executions.csv) records both commands and the [input manifest](dependencies.csv) identifies the tested sources.
