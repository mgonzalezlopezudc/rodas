# Review 62 · PLCA coordinator status

**The coordinator now reports active status when it begins transmitting a
beacon.** Previously the [status observer](../../../../src/rodas/physicallayer/wired/ethernet/PlcaStatus.cc)
waited until the beacon ended and synchronization began.
The new [fixture](../../../module/PlcaStatus.test) failed against the
previous observer in release and passed after the change in release and
debug. The passive receiver watchdog and medium access behavior are unchanged.

## Why two microseconds matter

In [IEEE 802.3cg-2019](../../../../doc/project/evidence/standard/ieee/802.3cg-2019/sources.csv),
Figure 148–3 on p. 236 sets the activity input at SEND_BEACON. The nominal
20 bit times in §148.4.4.4 take 2 µs at 10 Mb/s. Figure 148–7 on p. 244
uses that input both to activate status and to leave hysteresis, the interval
during which a temporary loss of activity preserves the previous OK status.

The scripted beacon starts at 29,100 µs and synchronization follows at
29,102 µs. The entire ordered signal trace must include activation at the
first instant. After recovery starts at 30,000 µs, a second beacon starts
at 43,008 µs. Waiting for synchronization at 43,010 µs could produce a
false loss at 43,009 µs. The trace rejects any such extra transition.

The nominal hold is 130,090 bit times. Section 148.4.6.4 on p. 243 allows
up to 10,000 additional bit times. RODAS uses the nominal value, so the
exact expiry check is specific to this configuration. The independent
[review](../../../quality/reviews.csv) also identified a blind spot.
Ignoring the last RECOVER entirely could preserve the same output. The
test supplies control events directly and does not exercise live PHY
enable, reset, register reads or a tie at the expiry instant. The
[management assessment](../../conformance/vehicle.csv) remains partial.

## Other Ethernet evidence

The release [edge comparison](../../../../examples/automotive/edge/check.py)
received 30 of 30 frames with four IDs and again with five. ID 4 had
480 idle and zero used opportunities in the five-ID run. Both
[link interruption cases](../../../misc/automotive/check_ethernet28.py)
passed. These observations leave the control and data state machines
in §§148.4.4.6 and 148.4.5.7 partially assessed. A separate control
should drop a single beacon at one participant and record its current ID
and transmit decisions alongside an unaffected peer through resynchronization.

The [offline encoder](../../../../python/rodas/automotive/t1s.py) uses
all sixteen data groups from Table 147–1 on p. 187. Its least-significant-bit
order and transitions agree with §147.4.2 on p. 203. It feeds payload
nibbles directly into that mapping, omitting the self-synchronizing
scrambler in §147.3.2.8 on p. 190. A complete waveform comparison needs
a known nonzero initial state, framing and an independent bit sequence
before the [ideal channel experiment](../../conformance/physical-30.md)
can be extended to a full packet. Electrical qualification remains open.

## Reproduction

The [18 passing invocations](executions.csv) include the fourteen native
fixtures from [Review 61](../61/README.md) repeated in debug. The
[dependency list](dependencies.csv) records the extended INET tree and
tracked inputs. Earlier executions belong to their original fixture hashes.
The new coordinator claim applies only to the two matching Review 62 runs.

From the checkout based on `2d6d7457` with these changes, select the
recorded extended INET installation and run the following in Bash.

```bash
set -e
mkdir -p out
export TMPDIR="$PWD/out"
source setenv
for mode in release debug; do
    make -j4 MODE="$mode"
    OMNETPP_NED_PACKAGE_EXCLUSIONS="inet.examples;inet.showcases;inet.tutorials" \
        MODE="$mode" tests/run-test tests/module/PlcaStatus.test
done
OMNETPP_NED_PACKAGE_EXCLUSIONS="inet.examples;inet.showcases;inet.tutorials" \
    MODE=debug tests/run-test --jobs 4 --keep-going \
    $(tail -n +2 tests/reports/black-box/61/executions.csv | cut -d, -f2)
python3 examples/automotive/edge/check.py
python3 tests/misc/automotive/check_ethernet28.py
python3 _scripts/conformance-matrix.py --archive ../rodas-standards \
    --inet-tree "$(git -C "$INET_ROOT" write-tree)"
```
