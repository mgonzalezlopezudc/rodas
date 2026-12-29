# What the wired checks observe

## Classical CAN

An eight-byte message need not lose its original four-bit data length code (DLC) when it passes through the MAC. ISO 11898-1:2024 Table 5 gives the relevant mapping. The [service fixture](../../protocol/can/Iso11898DlcService.test) sends each DLC from 8 through 15 in both the Classical base and extended frame formats. In all 16 cases the two MAC headers and the upper indication retained the selected code, and all eight data bytes matched. This is the verified condition in the [vehicle matrix](vehicle.csv). It covers one aspect of §6.6.10.3.

[CanMac](../../../src/rodas/linklayer/can/mac/CanMac.cc) now preserves these explicit high codes, rejects codes above 15 or a high code with fewer than eight bytes and continues deriving the default from the payload. Remote requests follow their existing path. The fixture checks the positive data cases. It does not inspect the physical bit stream or test those error branches.

The transmission confirmation also identifies the submitted packet tree. The new receive tag retains the time of MAC reception even though the upper indication arrives 250 µs later. This distinguishes reception from queue service in the selected run. The service and timing assessment (§§6.4.5.5 and 6.5.7) remains partial because these simulated observations do not cover a precision clock provider, selectable sampling instants or transmit timestamps.

## ISO-TP

The [transport fixture](../../protocol/isotp/IsoTpPciAndTiming.test) crosses a length boundary on CAN FD with a 64-byte link limit. The First Frame starts with `1f ff` for 4,095 bytes. At 4,096 bytes the length needs the escaped representation `10 00 00 00 10 00`. Both transfers required 66 submissions and delivered the complete constant-byte payload. Equal data bytes cannot expose every reordering.

For minimum separation time (STmin), the measured interval starts at confirmation of the first Consecutive Frame and ends at submission of the second. Codes `00`, `f1` and `f9` gave zero, 100 µs and 900 µs. Reserved values `80` and `fa` both gave 127 ms. The latter is a simulation rule pending access to the full ISO edition.

A WAIT frame renews the sender's 10 ms deadline for flow control. Because the Clear To Send frame reaches the sender 6 µs faster in this setup, the fixture spaces the peer submissions by 10,006 µs and varies that spacing by one picosecond. It checks the resulting arrival times. One picosecond early permits delivery. At equality and one picosecond late the timeout fires exactly 10 ms after WAIT, with no further submission or delivery during the guard interval. The equality result depends on simulator event ordering.

## PLCA status

The [monitor](../../../src/rodas/physicallayer/wired/ethernet/PlcaStatus.cc) listens to INET's control states. SYNCING asserts status or cancels pending loss. RESYNC or RECOVER starts a single hold interval while status is true. Further loss notices leave that deadline unchanged. DISABLE clears status immediately. The 13.009 ms interval represents 130,090 bit times at 10 Mbit/s, using the [IEEE working proposal, §148.4.6](https://www.ieee802.org/3/da/public/0321/beruto_3da_01_031721_dplca_baseline.pdf#page=15) as design context. This source is a proposal and cannot establish conformity to the published edition.

The [scripted test](../../module/PlcaStatus.test) begins false and asserts at 100 µs. Synchronization at 13.208 ms cancels the 200 µs loss notice one microsecond before expiry. Recovery at 14 ms followed by resynchronization loss at 15 ms clears status at 27.009 ms. It returns at 27.010 ms and clears on disable at 28 ms. A disabled observer remains false. The [live edge example](../../../examples/automotive/edge/README.md) separately connects the monitor to real simulated control transitions. Neither experiment demonstrates dynamic PHY disable, collision detection or loss of a physical beacon.
