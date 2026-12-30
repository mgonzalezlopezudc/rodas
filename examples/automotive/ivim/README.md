# Temporary speed advice over ITS-G5

Two cars start at opposite ends of a straight road. A roadside station sends a
private speed advice at 0.5 s, updates it at 1.5 s, cancels it at 3 s, and
replays the last update at 3.5 s. The eastbound car requests 6 m/s, then
4 m/s, and withdraws its request on cancellation. The westbound car receives
the same packets but continues at 10 m/s. In `LostCancellation` the station
omits the cancellation. The eastbound request expires at 5 s instead. SUMO
applies speed changes at subsequent traffic steps, respecting its vehicle
acceleration and deceleration limits.

The default experiment uses an unsigned private message on BTP-B port 60003. The fixed-width payload carries a version,
provider and message identifiers, information timestamp, absolute expiry,
status, an east-coordinate interval and a speed. The direction is eastbound.
It is not a general geographic-zone encoding. The source sends one cancellation
rather than modelling packet loss of multiple copies. In `ShortCancellation`
the cancellation says it expires at 4 s. A replay at 4.5 s must still be
rejected because the previously accepted update remains valid until 5 s. A receiver keeps the
cancelled state until the prior validity window ends, so an equal-timestamp
replay cannot reactivate it. The model accepts only its configured provider
and message ID, but those values are unauthenticated and can be forged. It
does not model ETSI authorization or signatures. The independent speed request
uses `SumoMobility`'s per-owner arbitration, so its release does not itself
release a different owner's request. `ConcurrentBrake` engages the existing
`EmergencyBrakeApp` from 2 to 4 s. The car stays stopped after cancellation
and resumes only after braking ends.

For the effect on entry speed, compare [advance advice with a physical sign](../sign/).
That experiment holds the recognition point fixed in all three cases.

The road is 200 m long, traffic advances in 100 ms steps, both vehicles start
at 10 m/s and the advice covers x = 0–150 m. The signal uses 5 mW transmit
power, free-space loss and -85 dBm receiver sensitivity. The initial 1.26 mW
setting put the first message below receiver sensitivity at the initial
geometry. It was not an application rejection. These are scenario choices,
not calibrated radio or roadwork data.

With the repository environment and SUMO installed, run the experiment and
its controls from the repository root.

```sh
export INET_ROOT="$HOME/workspace/inet-rodas"
source setenv
python3 examples/automotive/perception/check.py
```

The checker uses fresh temporary result directories and also runs the Salzburg
CPM controls described in the [perception note](../perception/README.md).
The observed seed-0 release run accepted the first advice at 0.500192 s, the
update at 1.500192 s and cancellation at 3.000192 s. The lost-cancellation
case withdrew at 5 s. These results are one deterministic configuration, not
a delivery-probability estimate.

A general IVIM implementation still needs broader geographic semantics,
recognition-point controls, a complete service lifecycle and security processing.
See [ETSI TS 103 301 V2.3.1 §7](https://www.etsi.org/deliver/etsi_ts/103300_103399/103301/02.03.01_60/ts_103301v020301p.pdf).

## Standard IVIM subset

The `StandardIvim` configuration exchanges a restricted, unsigned IVIM on
BTP-B port 2006. It maps the simulated road to a synthetic equatorial WGS84
segment and rounds speed limits to whole km/h. See the [profile and independent
encoding evidence](../../../tests/reports/conformance/ivim.md) for its exact
scope and limitations. The existing controls retain the private profile.


The transmitted limits are 22 and 14 km/h. Converting back to metres per
second at the receiver gives 6.11 and 3.89 m/s. The eastbound car clears its
limit on cancellation, while the westbound car accepts the messages without
requesting a limit. Run `python3 tests/misc/automotive/check_profiles.py`
with the [review dependencies](../../../tests/reports/black-box/25/README.md)
to compare both configurations.

`StandardIvimNonEquatorial` places the synthetic reference at 40.4° N,
3.7° W, extends the zone to x = 200 m, adds a 10 km/h sign and applies advice in the
opposite direction.
The receiver uses the lower of the two limits and clears it on cancellation.
The mapping is a local eastward approximation, not a general geographic
coordinate conversion. See the [extended profile](../../../tests/reports/conformance/ivim-next.md)
for the supported fields and the limits of the encoding evidence.

## Independent station and geographic applicability

Run `python3 examples/automotive/ivim/check_peer.py` from the repository root with SUMO, the release build, Pycrate 0.8.1 and PyCryptodomex 3.24.2 available. The checker constructs the new, update, cancellation and repeated update records with Pycrate and signs each using the public simulation credential. In `PeerIvim` the roadside application replays one hexadecimal BTP payload per line from `ivimPeerFile` on its existing transmission schedule. The encoder and signer run independently of RODAS, while the simulated station still supplies the communication stack.

A positive `ivimHalfWidth` selects a finite corridor. The receiver projects the two segment points into local metres, checks distance from the line and both endpoints, and compares vehicle heading with the segment direction. Zero retains the original x-axis check. The experiment uses a 5 m half-width and a slightly sloping segment. Both vehicles accept the lifecycle, but only the westbound vehicle requests 5 m/s, then 2.5 m/s, then releases the limit. Moving the segment roughly 20 m north leaves acceptance unchanged and removes both vehicles' speed requests.

Changing one signature bit or signing station 101 with station 100's credential produces four trust rejections per receiver and no accepted advice or limit requests. The RIV1 envelope, fixed reference and local projection restrict this result to the simulated scenario. See [review 27](../../../tests/reports/black-box/27/README.md) for the other independent message comparisons.

Run `python3 check_credentials.py` here to compare station 100 keeping its
initial key with replacing it after one message. The matching-root receiver
accepts the update and cancellation only after replacement. The
[credential experiment](../../../tests/reports/conformance/facilities-28.md#replacing-the-ivim-station-credential)
explains why the last rejection leaves replay and expiry indistinguishable.
