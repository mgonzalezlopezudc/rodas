# What survives an interrupted ISO-TP transfer?

A receiver that has granted a segmented transfer needs to decide whether an arriving frame belongs to it, begins another valid transfer, or carries insufficient data to act on. The [eight-case fixture](../../protocol/isotp/IsoTpLinkLengths.test) makes a change of context visible by giving the original and replacement data different byte patterns.

## Receiver policy

[IsoTp](../../../src/rodas/transportlayer/isotp/IsoTp.cc) checks the First Frame header, declared length and available data before replacing a receive context. The accepted frame sets the link length and format. Each intermediate Consecutive Frame must fill that length. For the last slice the receiver calculates the smallest legal length for the remaining data, applying the configured padding policy. CAN FD transmit lengths are restricted to 8, 12, 16, 20, 24, 32, 48 or 64 bytes.

Runs 0–5 use Classical CAN at eight bytes and CAN FD at twelve. Each runs with no prefix, a directional destination byte, or a fixed address extension shared in both directions. Set `addressExtension` to a byte for mixed addressing on a configured identifier pair. Leave it at −1 for normal or extended addressing. The test observes the returned grant and final delivery, including a wrong-prefix interruption on prefixed links.

The combined sequence inserts a truncated escape, a noncanonical long length, a length small enough for a Single Frame, a short intermediate slice and an unpadded last slice. The receiver issues one clear-to-send grant and delivers the original message once using the valid replacements. The sequence cannot isolate the effect of every interruption or demonstrate the exact timeout deadline.

Runs 6 and 7 select `canTpRxPadding = true` together with `paddingEnabled = true` on eight-byte Classical and FD links. A short last frame aborts reception, so its replacement cannot complete that transfer. A short Single Frame also signals a padding error, followed by delivery of a valid padded message. The two indications use the local transport error interface. [AUTOSAR CP R24-11 CanTp](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_CANTransportLayer.pdf) §§7.3.6 and 7.3.8 supply the addressing and padding references, including SWS_CanTp_00345, 00346 and 00350. PduR callbacks, DET reporting and arbitrary address routing remain outside this subset. The [ISO source limitation](isotp.md) still applies.

## Linux receiver comparison

The [recorder](../black-box/26/socketcan.py) sends raw frames on a private virtual CAN interface and observes Linux ISO-TP sockets with padding length and content checks enabled. The [42 observations](../black-box/26/socketcan.csv) cover seven sequences at each of the six link and prefix combinations on Linux 7.0.0-44-generic. Mixed addressing here means identical fixed socket prefixes. It exercises no routing service.

| Input | Linux result across the six combinations |
| --- | --- |
| Clean transfer or short intermediate slice followed by replacement | Original message in all six cases for each input |
| Truncated escape | No delivery within 100 ms in all six |
| Noncanonical escape | Both unprefixed cases delivered different data starting with 0x99. The other four timed out at the observer. |
| Small declared length | Two bad-message errors and four observation timeouts |
| Unpadded last slice followed by replacement | Six bad-message errors |
| Combined sequence | Two grants without a prefix and three with a prefix. Two bad-message errors and four observation timeouts. |

The combined result differs from the single grant and successful reassembly in the default RODAS profile. A socket observation timeout only bounds the wait. It cannot establish the kernel's internal state. The [Linux implementation](https://github.com/torvalds/linux/blob/v7.0/net/can/isotp.c) supplies an independent comparison, while the exact ISO treatment of a new First Frame still requires the full adopted edition.

To repeat on Linux with ISO-TP, vcan and unprivileged user namespaces available, run from the project root.

```bash
unshare -Urn sh -ec 'ip link add vcan0 type vcan
ip link set vcan0 up
python3 tests/reports/black-box/26/socketcan.py' >out/socketcan.csv
```
