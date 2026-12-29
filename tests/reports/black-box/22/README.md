# When can the following car rely on a warning?

The lead car can hear a peer whose receiver cannot hear the lead car. In
the [one-way experiment](../../../../integrations/simu5g/guide.md) the receipt
timeout of 24 ms leaves enough time to deliver a cellular copy in another
14 ms. If both directions work, the sender receives confirmation before
the timeout and suppresses that copy. Neither outcome guarantees the same
delay during a cell change.

## Independent review

The reviewer examined the [checker](../../../misc/cellular/check.py), its
configuration files and inputs, derived the stimuli and failure conditions
and then compared all 13 [registered claims](../../../quality/claims.csv).
The reviewer had no implementation code, run output or previous verdicts.
The review clarified that only the second cell sample must fall between
the first two offers in the transfer cases. The final [review record](../../../quality/reviews.csv)
covers the corrected wording and the reviewed checker. The Python checks
remain active in release. The [input hashes](inputs.sha256) identify the
snapshot used here.
The three-station Mode2Pool sources in the input list match commit
`c0bca707`. Later changes to the selection window are outside this review.

| New observation | What could still pass |
| --- | --- |
| The four receipt cases require exactly one rear acceptance within 50 ms, a command at acceptance and one later actuation. The direct cases send a receipt. The short timeout case receives a later NR copy. | A match signal alone cannot identify the contents of the returned receipt. These cases do not inject forged receipts. |
| The relay runs compare every accepted version with the expected ordered sequence. They also check the number and timing of drops. | The drop signal does not identify which version was discarded. |
| During the forced coverage gap, the terminal reports cells 1, 0 and 2. Both receivers skip 50 sequence numbers, resume within 30 ms of reattachment and record a further consecutive frame. | Receiver records alone cannot distinguish transmitter omissions from losses in transit. |

## Separate the causes of interruption

The radio fixture raises the beacon threshold to force a one-second
detachment. The braking experiment instead interrupts relay service while
the terminal completes a handover. In the transfer control the 810 ms
version arrives at 915 ms, well beyond the receipt experiment’s 50 ms
target. When the relay drops arrivals between 800 and 990 ms the 810 and
910 ms versions never reach the rear. The 1010 ms version arrives at
1024 ms. This proves that a later update can reach the receiver in this
run, without establishing recovery of every prior packet.

## Results on 29 December 2026

All 34 cases passed on stock INET 4.8.0 and the extended 4.7.0 base in
both debug and release, for 136 completed simulations. The [printed results](checker.txt)
were identical after sorting and removing the vector exporter messages.
The checker prints 28 lines because six negative controls return after
checking their expected observations. The extended debug repeat used
the locally restored Simu5G library described below.

## Reproduce

After [building the integration](../../../../integrations/simu5g/README.md),
run `python3 tests/misc/cellular/check.py --mode release` from the repository
root. Repeat with `--mode debug` after building the matching libraries.
Each configuration uses run number zero. The [earlier report](../21/)
retains the evidence for the preceding 26 scenarios.

The [hosted workflow](https://github.com/mgonzalezlopezudc/rodas/actions/runs/52607487420)
at `c0bca707` passed the earlier suite. Each stock and extended debug and
release job recorded a Simu5G cache miss and saved a new entry. To check
the contents locally, fresh pinned source trees received only the matching
`src/libsimu5g*.so`, generated `*_m.h` headers and `src/simu5g/common/features.h`.
Each of the four Stationary runs reached 6 s at event 65795. A second hosted
restore remains to be observed.
