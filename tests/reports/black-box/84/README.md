# Review 84 · CAN FD ESI across passive transitions

The [native fixture](../../../protocol/can/Iso11898PassiveTransitionsAndEsi.test)
checks error confinement and the Error State Indicator (ESI) on two
independent links. Both use a 500 kbit/s nominal rate and a 2 Mbit/s data rate.
The [ISO 11898-1:2024 source record](../../../../doc/project/evidence/standard/iso/11898-1-2024/sources.csv)
identifies the third edition used here. The local PDF SHA-256 is
`0f6446925b6397f968c23c5c38f4a188c4c5e845fac8cb2979f145240ff84ecc`.

## Transmitter and receiver paths into error-passive

On the TEC link, sixteen scheduled failures of one FBFF packet tree
increase the transmit error counter by eight each. The sixteenth failure
raises the counter from 120 to 128 and the MAC reports error-passive. The same tree succeeds on attempt
seventeen, when TEC falls to 127 and the MAC reports error-active at
confirmation. A second request submits a different tree after that recovery.
There are exactly two successful confirmations, no transmit drops and no
receive error counter events at the device under test.

On the REC link, the test initializes the receive error counter to 127.
The first two transmissions by the near peer induce a local bit error
indication at the device under test. On the first indication the MAC
reports REC 128 and error-passive but still requests an active flag. The
bus reports a 12 µs dominant interval, the near peer drops that tree,
and neither receiver delivers it. The next fault increases REC to 129
and the MAC requests a passive flag. The near peer confirms that tree
and the far peer delivers it while the device under test withholds delivery. The device submits an FEFF frame while passive. Its confirmation matches the submitted packet tree. The fixture leaves confirmation timing relative to recovery unconstrained. A subsequent clean
Classical reception reduces REC to 127 and returns the MAC to error-active.
The next FEFF transmission occurs after that recovery.

Sections 8.1.4.2–3 on printed pages 69–70 define the increments,
threshold and recovery conditions. REC 127 is the model's choice from
the permitted 119–127 range for recovery. Section 6.6.5.2 defines
the six dominant bits of an active flag. The fixture checks the flag
request and the aggregate modeled interval. The local receive fault
schedule provides an indication without requiring the receiver to
sample a physical bit disturbance.

## ESI from the submitted frame to the MAC indication

Section 6.6.11.3 and Figures 18–21 on printed pages 34–35 identify the
ESI field and its polarity. The FBFF uses ID `0x555`, with ESI at wire
index 17. The FEFF uses ID `0x15555555`, with ESI at index 36. Both
prefixes through BRS lack dynamic stuff bits. The observer checks each
prefix before extracting the ESI bit. With no explicit ESI request,
the first sixteen FBFF bids have dominant ESI and the seventeenth
has recessive ESI. The next FBFF bid is dominant again. The two FEFF
bids carry recessive and dominant ESI, respectively.

Each pair of MAC indications carries the corresponding packet tree,
format, identifier, DLC, BRS, ACK metadata and ESI. The 10 m and 50 m
receiver offsets from the transmitter give 50 ns and 250 ns one-way
propagation at 200 million metres per second. With receiver trailer
sampling enabled, the far indication follows the near indication by
200 ns in every successful FD exchange. The MAC indications and bit
observer establish the metadata and the encoded bid. Independent receiver
extraction of ESI from sampled bits remains open. The fixture guards
its exact event counts through 9 ms.

## Late secondary sampling

Section 7.3.4 on printed pages 56–58 includes the first CRC delimiter's
primary sample in the FD data phase. Figure 35 illustrates a
transmitter-local disturbance of the last CRC sequence bit. Figure 36
permits continued secondary sampling after the boundary for local errors.
A test of the boundary needs an input disturbance restricted to the local
feedback and independent controls for SSPs on either side of the delimiter
sample.

The model computes loop feedback from a configured pure delay and the
encoded frame. The available scheduled CRC fault changes the error
notification, and the shared wire processing happens after the PHY
computes its loop check. Neither provides a selective disturbance in
the PHY's local feedback at a chosen late CRC bit. A uniform offset that
reports a discrepancy earlier in the frame also prevents observation of a
later one. The analytical cutoff includes the delimiter sample, but the
comparison and reaction trace in [Review 79](../79/README.md) only covers
interior data-phase reactions. In particular, the PHY retains a trace record
when reaction is inside the encoded bit sequence, while a later error can
reach the bus as an offset without that comparison trace. The [subsequent feedback experiment](../89/README.md) records the result after the PHY changed.

## Verification

Fixture SHA-256 `4e132efe0f6dd51a11771424d6c61dc03d10a95d31c0b336c914295d9ff5a61f`.
The native runner verified one matching PASS in each of release and debug
using the extended INET build.

```bash
export TMPDIR="$PWD/out"
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
MODE=release tests/run-test tests/protocol/can/Iso11898PassiveTransitionsAndEsi.test
MODE=debug tests/run-test tests/protocol/can/Iso11898PassiveTransitionsAndEsi.test
```

The [execution ledger](executions.csv) records both commands and the [input manifest](dependencies.csv) identifies the tested sources.
