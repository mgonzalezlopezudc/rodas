# Clock recovery and J1939 transport review

**All eleven comparisons passed on both release builds.** The extended
debug runs gave the same observations. Only the run with both clock drift
and an interrupted timing link missed wheel deadlines. In the two 20-byte
transfers, the simulated CAN identifiers and data matched the independent
Linux captures. See the [experiment guide](../../../../examples/automotive/timing-transport.md)
for the full results and the [walkthrough](../../../../showcases/automotive/communications/doc/timing.rst)
for the frame and gate timelines.

## Review scope

One independent reviewer examined the [comparison script](../../../../examples/automotive/check_timing_transport.py),
the result reader in [check_communications.py](../../../../examples/automotive/check_communications.py),
the scenario inputs and the peer reference before comparing the seven
[claims](../../../quality/claims.csv). The reviewer accepted all seven at
regression scope. The [review record](../../../quality/reviews.csv)
identifies the exact source and claims. The script raises exceptions on
failure even with Python assertions disabled.

| Claims | Observation that distinguishes the cases | Limit |
| --- | --- | --- |
| `sync-receipt` | All expected update times, one alarm and restoration in each interrupted run, six clock errors per run and the step on recovery with drift | The observer sees completed updates. No packet-by-packet Sync loss diagnosis or master election |
| `sync-deadlines`, `sync-gate` | 113 ordered deliveries per run, late IDs 39–42 only under combined drift and interruption, opposite gate outcomes at entries 42 and 43 | The queue records lengths. Entries are paired by order. Only two gate decisions are examined in detail |
| `j1939-linux`, `j1939-block` | Ordered extended frame identifiers and bytes, reassembled payload and sender completion. Two grants for 20 bytes and one grant for each size boundary | Linux supplies reference frames only for ordinary 20-byte broadcast and directed delivery |
| `j1939-failure` | Wrong destination leaves only a request. Packet 2 arriving before packet 1 prevents broadcast reception even though the sender finishes | One injected frame and one silent peer. No retransmission or abort exchange |
| `j1939-brake` | Four releases and four filtered receptions per case, matched to a separate monitor and deadline events. Exact delays for the two reference transfers and the idle control | Identical frames paired by order. No bound for other bus loads or release phases |

## Execution and reproduction

The 26 December 2026 working snapshot starts at RODAS
`08684f94685b12b5f2a9eaecc40665ef2e1a874e` and includes the
[previous review's changes](../13/README.md). [Input hashes](inputs.sha256)
identify this experiment. [Reference hashes](references.sha256) locate
the IEEE texts and INET sources relative to the repository root.
Review 13 retains its original hashes. The workflow, claim register and
review register have gained lines containing `examples/automotive/check_timing_transport.py`.
Excluding those lines reproduces the three earlier hashes.

Use OMNeT++ 6.5.0 `ccd51e11a4ab` and either stock INET 4.8.0
`d32fbda99f64` or extended INET `413f502e0db5` with staged tree
`a89dc9f21ee3`. Select one INET build per checkout. All runs used
Cmdenv, configuration run 0, seed set 0 and picosecond resolution.

```bash
source setenv
export OMNETPP_NED_PACKAGE_EXCLUSIONS='inet.examples;inet.showcases;inet.tutorials'
make MODE=release -j4
python3 examples/automotive/check_timing_transport.py
make check MODE=release
```

The two release runs printed identical summaries after excluding paths.
The extended build passed `make check-python` (106 tests), the three
feature migration tests and all 12 smoke scenarios. The local manual
preview built successfully and included both downloadable CAN captures.
The GitHub Actions workflow was updated locally.

For the additional extended debug runs, build with `make MODE=debug -j4`.
Use separate result directories for each case. The following commands
reproduce the simulation inputs.

```bash
base="$PWD/out/clock-and-can-debug"
for config in SyncControl SyncOutage SyncStable; do
    mkdir -p "$base/$config"
    (cd examples/automotive/diagnostics &&
     rodas --debug -u Cmdenv -f timing.ini -c "$config" -r 0 --result-dir="$base/$config") >"$base/$config/run.log" 2>&1
done
for config in BrakeOnly Bam Directed TwoBlocks NoGrant Minimum Maximum OutOfOrder; do
    mkdir -p "$base/$config"
    (cd examples/automotive/j1939 &&
     rodas --debug -u Cmdenv -c "$config" -r 0 --result-dir="$base/$config") >"$base/$config/run.log" 2>&1
done
```

The release script always launches release simulations. For debug, a
local replay substituted saved logs, scalars, vectors and captures at the
subprocess boundary and ran the same parser and checks. The timing runs
covered 0–1.15 s and the transport runs 0–180 ms.

## Checks outside the black-box review

Seven separate changes to copies of each build's observations all failed
the corresponding check. Add 1 ps to the loss event, third late event
or 43rd queue departure. Change the directed request control byte from
`10` to `11` or the second grant's starting sequence from `03` to `02`
(hexadecimal). Remove the sender failure in `NoGrant` or the missed brake
deadline in `Bam`. These are replay checks of the comparison logic.
Two additional extended release runs of `Directed` with
`--*.source.app[0].payloadLength=8B` and `1786B` rejected the invalid
lengths at initialization.

The source review traced INET's `Gptp::processFollowUp` through the step
servo and `PeriodicGate::canPacketFlowThrough`. The clock observer uses
IEEE 802.1AS-2020 §10.7.3.1 and 11.5.2.3 for the timeout count and nominal
interval. The rate-change correction in Cor 1-2021 does not change this
fixed-rate case. A separate observer timer uses simulation time. The
7.36 µs fit threshold includes the configured interframe gap.

The [Linux socket exchange](../../../../examples/automotive/j1939/peer.py)
on kernel `7.0.0-44-generic` reproduced the [saved bytes](../../../../examples/automotive/j1939/linux-7.0.txt)
in a fresh virtual CAN namespace. TShark read eight frames from the
[broadcast capture](../../../../showcases/automotive/communications/doc/media/Bam.pcap)
and ten from the [directed capture](../../../../showcases/automotive/communications/doc/media/Directed.pcap),
including four brakes in each. The comparison excludes Linux wall-clock
timing. It does not establish live interoperability or J1939-21
conformance. The full SAE text was unavailable.
