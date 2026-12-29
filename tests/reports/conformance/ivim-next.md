# Extended IVIM roadwork profile

The restricted codec now represents a geographic reference and two successive
latitude and longitude deltas, one segment, direction and up to four Vienna C14
speed signs. Coordinates use 0.1 microdegree. The second point is relative to
the first on the wire, and represented relative to the reference in the API.
Unavailable coordinates, out-of-range endpoints, zero-length segments and
unsupported container shapes are rejected. This remains a subset of IVIM.

`IvimRoadworkNext_1.test` compares a complete encoding against a Pycrate 0.8.1
`ITS_IS.IVIM_PDU_Descriptions` UPER vector, and checks its decoded fields. Its
reference is 40.4° N, 3.7° W, with successive deltas (500, -1200) and (200,
9500), opposite direction, and speed signs 14 and 10 km/h. The vector was
generated with the same ASN.1 implementation described in [the earlier
assessment](ivim.md), independently of the RODAS codec. It is an encoding
comparison, not an exchange with an independently operating station. A
round-trip also exercises both-directions and four signs; it is not independent
validation of those values.

The `StandardIvimNonEquatorial` example maps the simulated x axis eastward
from the configured reference, using an approximate longitude scale corrected
by cosine of latitude. The receiver accepts only that configured reference and
a horizontal, increasing segment. It applies the lowest speed when multiple
C14 signs are present and respects same, opposite, or both directions. These
are explicit scenario choices, not a general geographic applicability engine.
As before, update, cancellation, equal-time replay and expiration use the
scenario's bounded lifecycle. The country, provider and message ID filters are
local configuration checks; the unsigned packet does not authenticate its
sender or establish authorization. No certificate, signature or permission
validation is claimed.

A seed-0 release run of `StandardIvimNonEquatorial` reached the 6 s
simulation limit. Both receivers accepted the initial message, update and
cancellation; the eastbound receiver made no speed request. The westbound
receiver requested 2.78 m/s at 0.500248 s and released it at 3.000248 s.
The update did not change the active limit because both messages included the
10 km/h sign. This run observes application vectors, not independently decoded
simulation packets, authenticated authorization or physical-sign recognition.

## Optional simulation authorization

`SignedIvim` wraps each UPER payload in the same Ed25519 simulation envelope
used by the CPM experiment, with a separate `RIV1` certificate domain and
IVIM message identifier 6. The receiver verifies the issuer signature,
certificate validity, payload signature and station identity, then compares
the authenticated station with its configured one-station allowlist.
`SignedIvimDenied` changes that allowlist while leaving the signing station
unchanged. The bundled keys are public synthetic fixtures. This experiment
is not ETSI TS 103 097 security, a deployed credential infrastructure or a
general authorization policy. Unsigned mode remains the default.

The publisher can trace its actual UPER payload immediately before wrapping;
`examples/automotive/ivim/check_signed.py` independently decodes those bytes
with Pycrate and compares application results in both configurations. The
trace does not observe the transmitted radio frame.

In the release run, the allowlisted station's initial advice, update and
cancellation were accepted; the westbound limit changed to 2.78 m/s and was
then cleared. With station 100 absent from the local allowlist, neither receiver
accepted a message. Pycrate decoded all four traced payloads in each run and
matched the checked header, status, reference, direction and sign values. These
controls do not test forged signatures, certificate expiration or every
possible authorization decision.
