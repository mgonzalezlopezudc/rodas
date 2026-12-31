# Review 72 · PLCA invalid beacons and opportunity ID 255

**The extended INET participant transmitted after unvalidated carrier
activity and counted past opportunity ID 255 during a prolonged beacon
gap.** These are two separate control state machine defects against IEEE
802.3cg-2019. The diagnostic remains outside the active suite because the
reference assertions fail with the tested dependency. [Review 66](../66/README.md)
covers the shorter case of one completely erased beacon.

| Stimulus at a participant with local ID 1 | IEEE 802.3cg-2019 | Observation in release and debug |
| --- | --- | --- |
| A carrier-only pulse ends at 11 µs before the beacon detection timer expires. The first valid BEACON arrives at 1000.005 µs. | Figure 148–3 allows tentative synchronization at 11 µs. The invalid-beacon timer started on entry to SYNCING returns the participant to RESYNC between 14.6 and 15.4 µs. The first possible local opportunity, 6.4 µs after SYNCING, is too late for the participant to commit on the pulse. | The participant entered SYNCING and reset its observed ID to 0 at 11 µs. At 17.4 µs it advanced to ID 1 and started COMMIT and DATA at its PHY. |
| A valid BEACON is followed by enough silent time to reach ID 255. | Figure 148–4 routes NEXT_TX_OPPORTUNITY to RESYNC as soon as the counter reaches 255. A participant in RESYNC waits for carrier before it can synchronize again. | The participant reported IDs 254, 255, 256 and 257 at 824.805, 828.005, 831.205 and 834.405 µs. It received a new BEACON at 1000.005 µs, reported ID 0 at 1002.005 µs and started COMMIT and DATA at ID 1 at 1005.205 µs. |

Section 148.4.4.4 (printed p. 234) specifies a separate 4 µs invalid-beacon
timer with a ±0.4 µs tolerance and stops it whenever the receive command
indicates BEACON. Section 148.4.4.6, Figures 148–3 and 148–4 (pp. 236–237),
defines the timer start, RESYNC destination and active-participant
requirement for COMMIT. The counter range of 0 through 255 is defined in
§148.4.4.2 (p. 234). The threshold refers to the current opportunity ID.
Figure 148–3 separately uses a **configured** local node ID of 255 as
a disable condition. [Verified edition and source fingerprint](../../../../doc/project/evidence/standard/ieee/802.3cg-2019/sources.csv).

## Reproduction

The runs used RODAS `806533e7359c28cb56363e287e03124889fa7245`, extended INET
`413f502e0db5d3bb6f1e8c37e8776fc2a9fea551` and OMNeT++ 6.5.0. Both
configurations ran through 1100 µs in release and debug and gave identical
[event traces](events.txt). The SHA-256 digest of each trace is
`959df1222da719236c596e7b98048305f150d3cdfabfe4e78a85ad89d52aed20`.
The extended INET tree was `39544ff9c850f9cfde76c44488a152466a370540`.

Connect one `EthernetPlcaHost` with local ID 1 and node count 3 to a
scripted source with a 1 m `EthernetMultidropLink`. Configure one
`EthernetSourceApp` on `eth0` with an 8 B payload, a 1 s production
interval and a unicast destination such as `02-00-00-00-00-99`. Record
`packetSent` at the application, `receptionStarted` and
`transmissionStarted` at the participant PHY, and `rxCmd`,
`carrierSenseChanged`, `controlStateChanged` and `curID` at PLCA.

- For the carrier-only configuration, set the transmit opportunity timer
  to 64 bit times and offer one frame at 9 µs. From the scripted module,
  call `EthernetPlca::handleCarrierSenseStart()` at 10 µs and
  `handleCarrierSenseEnd()` at 11 µs. Leave the receive command at NONE
  by supplying carrier alone. Send the valid BEACON at 1000 µs. The
  1 µs pulse takes the EARLY_RECEIVE path within the configured
  22-bit-time beacon detection interval. This stimulus exercises the
  PHY-to-PLCA service boundary, with actual outgoing PHY signal starts.
  Analog detection and the contents of a corrupted wire waveform are
  outside the setup.
- For the long gap, use a 32-bit-time transmit opportunity timer. Send
  valid BEACON signals at 10 and 1000 µs and offer one frame at 980 µs.
  To send each beacon, create an `EthernetSignal` of kind `BEACON`, set
  its bit length to 20, its bitrate to 10 Mb/s and its duration to 2 µs.
  Send it through the link with `SendOptions` carrying the signal ID
  as its transmission ID and a 2 µs duration. Discard signals arriving
  back at the scripted source. The participant PHY sees each beacon
  start 5 ns after it was sent. The first opportunity begins at
  12.005 µs after the initial beacon ends, followed by 255 intervals
  of 3.2 µs to the threshold.

## Upstream changes

Add a distinct invalid-beacon timer to INET's `EthernetPlca`, start it
when a participant enters SYNCING without a BEACON command, and stop it
when the receive command confirms BEACON. Let expiry enter RESYNC from
the active control path and clear `plca_active`. Keep the transmit
opportunity timer and the active-state COMMIT and YIELD guards
consistent with that transition.

Extend the NEXT_TX_OPPORTUNITY transition to select RESYNC at ID 255
as well as at the coordinator's configured node count. A future
regression should require immediate RESYNC at 255, no ID above 255
during the silent interval, and normal transmission at the local
opportunity after a valid beacon. The invalid-beacon regression should
require RESYNC within the timer tolerance, no PHY transmission before
a valid beacon in this configuration, and a control where a timely
valid command cancels the tentative timer.
