# Authentication synchronization, restart and key-switch controls

Five release-mode runs compare configured controls in the brake authentication experiment. The executable check is [`check_autosar27.py`](../../../examples/automotive/authentication/check_autosar27.py), run after loading the RODAS environment with `source setenv` with `python3 examples/automotive/authentication/check_autosar27.py`. It requires the `openssl` command and a release build. It checks every captured CAN FD payload against an independently invoked OpenSSL CMAC calculation and compares the receiver's authentication decisions and accepted serials. The OpenSSL command and simulation both use OpenSSL, so this is not an independent cryptographic implementation.

| Configuration | Configured control | Observed receiver results |
| --- | --- | --- |
| `LaggingReceiver` | Sender begins at 255; receiver begins at zero. | One stale result, then eight bad tags; no serial accepted. |
| `TrustedSync` | The receiver is configured with a trusted checkpoint of 255 before traffic. | All nine messages and serials 1–9 accepted. |
| `KeyChange` | Both endpoints switch to a second synthetic key at 135 ms. | All nine messages and serials 1–9 accepted. |
| `KeyMismatch` | Only the sender switches. | Five messages accepted, then four bad tags; serials 1–5 accepted. |
| `ReservedFreshnessRestart` | Reservation of four and sender crash/restart. | Captured freshness is 1–5, 9–12; all nine messages accepted. |

For the first four runs, the checker verifies full counter values 256–264, including the transmitted low byte and tag. In the restart run it verifies counters 1–5 and 9–12. Keys are public synthetic values; a switch is a configured trusted update applied on the next security operation, not a key-distribution protocol. Similarly, the receiver checkpoint is a configured event, not an authenticated freshness synchronization exchange. The reservation in this in-memory crash run survives only within that simulation. The separate file-backed process-restart cases below exercise a different option.

These runs do not implement a full distributed coordinated shutdown or PNC manager. The separate [additional AUTOSAR communication experiments](autosar-next.md) describe the existing coordinator-bit and fixed cluster-filter demonstrations, whose limits remain unchanged. No general AUTOSAR conformance is claimed from these examples.

## Additional modeled controls

`ClusterExpiry` receives two different requested bits. The observed local mask changes from 1 at 1.242 ms to 3 at 12.238 ms, then to 2 at 38.242 ms and 0 at 39.238 ms. Each bit has a 12 ms timeout refreshed by matching receptions. This observes the local mask, not a PNC routing or full cluster shutdown implementation.

The `CoordinatorWait` lock reaches ready sleep at 21.244 ms and remains there until its named peer's ready indication arrives at 35.244 ms, then enters prepare sleep and bus sleep ten milliseconds later. With the indication absent it remains ready through the 100 ms run. `CoordinatorCancel` instead requests the network at 40 ms, before the sleep deadline, and returns to repeat mode. This gate models one peer on one CAN channel; it is not a complete distributed or multi-channel Nm coordinator.

`FileReservation` also runs in distinct simulator processes using one file. After the first process sends freshness 1–9, its fence is 12. A second process starts at 13; a receiver starting at zero rejects its nine messages, whereas one configured with trusted freshness 12 accepts them. An invalid file and a file in a nonexistent directory both cause the run to fail. The file assumes one writer, uses a temporary file and rename, and is not synchronized to stable media; these checks do not establish atomicity after power loss, concurrent-writer safety, or an authenticated synchronization mechanism. All keys remain synthetic and public.

## When a peer requests two actions at once

The [combined control check](../../../examples/automotive/authentication/check_control_edges.py) records CAN identifier 0x600 with payload `10 19 00 00 00 00 00 00` at 35.240 ms in two runs. The control byte sets the coordinator-ready and repeat-request bits together. With node detection enabled the waiting lock returns to repeat mode, then reaches prepare sleep at 58.240 ms. With detection disabled it enters prepare sleep immediately at 35.240 ms. The monitored frame and the state sequence distinguish these outcomes for this peer pair.

The same checker supplies the reservation file with `-18446744073709551615`. An unsigned stream extraction could turn that text into 1. Parsing now requires an unsigned decimal token in the 32-bit range. The malformed input causes an error and the file retains its original bytes.
