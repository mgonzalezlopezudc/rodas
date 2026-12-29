# Single-domain gPTP selection experiment

This experiment adds a bounded end-station selection adapter to INET gPTP. Two
masters in domain 0 send Sync and Follow_Up on separate links; injected
Announce information selects which link the existing INET slave receives. It
is separate from `ScriptedFailover`, which switches between clocks belonging
to two independent domains. Here the local node has one gPTP instance and one
clock throughout.

IEEE 802.1AS-2020 clauses 10.3.2–10.3.5 define the ordered system and
port priority-vector components. The experiment compares the injected numeric
fields in that order, with candidate order as the receiving-port tie-breaker.
It is a deliberately constrained experiment: the input vectors and lifetimes
are supplied by configuration, not decoded from Announce frames, and the
injected updates replace previous information directly. It does not implement
the complete BMCA state machines, Announce qualification, asCapable, management,
master-capability handling or network-wide convergence. The synthetic
lifetimes are experiment parameters, not standard timeout values.

The adapter activates only the selected INET slave port and reconnects its
physical signal subscriptions when selection changes. The test schedules
changes between Sync exchanges, disables peer-delay requests, initializes the propagation estimate to zero on each selection and does not
establish correctness for switching during an exchange. No peer-delay accuracy
or synchronization error bound is claimed. Both masters have the same default
clock characteristics, so the servo updates demonstrate which receive path was
used, not a measured improvement in synchronization accuracy. The counter
`observedFollowUpPort` is emitted before INET processes the Follow_Up; the
checker separately requires a servo update at each of those event times.

Run `python3 examples/automotive/backbone/check_selection.py` after loading the
RODAS/INET environment and building release. In the checked run, the selected
candidate is none at 0 s, port 1 at 0.01 s, port 2 after its priority improves
at 0.30 s, port 1 on an identical-vector tie at 0.50 s, port 2 when port 1
expires at 0.66 s, and none when port 2 expires at 0.90 s. Seven Follow_Up
observations use ports 1, 1, 2, 1, 1, 2, 2; each has a servo update at the same
simulation time. The checker also requires servo samples at 125.01493 ms and every 125 ms
thereafter through 875.01493 ms. Their offsets in ns are 50, 0, −7510,
−12500, −12500, −10 and 0, with a 1 ps comparison tolerance. The zone's
−100 ppm rate step at 300 ms accounts for 12.5 µs of drift over an entire
125 ms interval. These values describe this particular clock and servo.
A check on event times alone allowed an invalid negative delay estimate to
pass in release mode. The value checks distinguish that failure even with
assertions disabled. The inherited
configuration reports 24 unused entries for disabled diagnostic components and
the replaced server gPTP settings.

The release build used extended INET tree `39544ff9c850f9cfde76c44488a152466a370540`.
Its `Gptp.h` has no difference from INET revision
`d32fbda99f64004f9797f40da6626b1b390cf033`; this is an interface comparison,
not a claim that the entire dependency is identical to that revision.

## Debug and release comparison

Separate debug and release executions reached 1.15 s at event 202162. The
selected-port, observed Follow_Up port and sync-offset vectors matched exactly
across builds, including all recorded times. To reproduce the comparison after
building both modes, run the following from the repository root.

```bash
root="$PWD"
cd examples/automotive/backbone
for mode in release debug; do
    dest="$root/out/clock-27/$mode"
    mkdir -p "$dest"
    rodas "--$mode" -u Cmdenv -f selection.ini -c Selection -r 0 --result-dir="$dest"
    opp_scavetool export -F CSV-R -f 'type =~ vector AND module =~ "SelectionNetwork.zone.gptp**"' \
        -o "$dest/clock.csv" "$dest/Selection-#0.vec"
done
```

Compare the `vectime` and `vecvalue` fields of the three named vectors.
The matching offsets are measurements before correction under the configured
zero-delay approximation. An independent time reference would be needed to
quantify synchronization accuracy.
