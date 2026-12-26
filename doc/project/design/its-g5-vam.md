# VRU Awareness Messages over ITS-G5

In [Salzburg](../../../showcases/wireless/itsg5/salzburg) a rider reports a
position, heading and speed. The turning car decides whether to brake. The
rider's Vulnerable Road User Awareness Message (VAM) describes the sender, so
another receiver can use the same report to make its own decision.

## Wire format

[ETSI TS 103 300-3 V2.4.1](https://www.etsi.org/deliver/etsi_ts/103300_103399/10330003/02.04.01_60/ts_10330003v020401p.pdf)
defines the message in clauses 7.2–7.4 and Annex A. Clause 7.4.2 (page 40)
specifies the unaligned Packed Encoding Rules (UPER). In the
[codec](../../../src/rodas/applications/its/VamCodec.h),
`inet::its::vam::encode` and `decode` operate on a whole VAM, including
the ITS header. The caller supplies the transport and network headers.

| Part | Contents |
|---|---|
| Header and time | Protocol version 3, message ID 16, station ID and the low 16 bits of the fix time in ITS milliseconds |
| Basic | Station type, geographic reference position, confidence ellipse and altitude |
| High frequency | Heading, speed, longitudinal acceleration and eleven optional fields for motion, lane, environment and device information |
| Low frequency | Profile and subprofile, optional size and exterior lights |
| Cluster information | Cluster ID, bounding shape, cardinality and optional profiles |
| Cluster operation | Join, leave, breakup and ID change information |
| Motion prediction | History, predicted path, safe distance, trajectory interception and acceleration, heading and stability changes |

The last four containers are optional in the ASN.1 layout. Their presence
in a particular transmission depends on the service rules. The
[generated types](../../../src/rodas/applications/its/VamTypes.h) retain
the ASN.1 field names and scaled integer units. Use `std::optional` for
presence, select one alternative in each CHOICE and put the first ASN.1
bit at index zero in a bit string. A missing measurement can have an
explicit unavailable code even in a mandatory field.

For example, the eighth [rider frame](../../../showcases/wireless/itsg5/salzburg/doc/media/salzburg-rider.pcapng)
carries a 34-byte VAM. This constructs its payload from the captured values.

```cpp
#include "rodas/applications/its/VamCodec.h"

inet::its::vam::VAM message;
message.header.stationId = 20;
message.vam.generationDeltaTime = 10169;
auto& p = message.vam.vamParameters;
p.basicContainer.stationType = 2;
auto& fix = p.basicContainer.referencePosition;
fix.latitude = 478096735;    // 47.8096735 degrees north
fix.longitude = 130638722;   // 13.0638722 degrees east
fix.altitude.altitudeValue = 0;
p.vruHighFrequencyContainer.heading.value = 1043;    // 104.3 degrees clockwise from north
p.vruHighFrequencyContainer.speed.speedValue = 698;  // 6.98 m/s
auto bytes = inet::its::vam::encode(message);
auto received = inet::its::vam::decode(bytes);
```

The [UPER traversal](../../../src/rodas/applications/its/VamCodec.cc)
writes each sequence's presence bits before its fields. It handles
constrained integers, enumerations, CHOICE indexes, DEFAULT values,
variable-length lists, bit strings and extensible lengths. The decoder
checks bounds and final zero padding. Unknown future extension additions
are rejected. Extended `PathDeltaTime` values must fit a signed 64-bit
integer. The codec checks structural constraints and selected VAM rules
such as station type, cluster ID and permitted shapes. It cannot infer
whether a cluster exists or an operation is appropriate from a PDU alone.

## Running a service

Connect [VamService](../../../src/rodas/applications/its/VamService.ned)
to a BTP gate pair and add port 2018 to the corresponding position in
`btp.localPorts` (ETSI TS 103 248 V2.5.1). Set the station's
`stationType` and disable vehicle CAM generation on a rider. See
[VamVehicle](../../../showcases/wireless/itsg5/salzburg/Salzburg.ned)
and the [pedestrian example](../../../examples/automotive/awareness).
The private `PerceptionService` VAM mode on port 60001 remains available
for older experiments and uses incompatible bytes.

The service submits unsigned individual reports over BTP-B and
GeoNetworking Single-Hop Broadcast with a one-second lifetime. The fixed
100–5000 ms generation interval is an experimental control. The first
report includes the low-frequency container, then the service includes
it again once `lowFrequencyInterval` has elapsed since its last inclusion.
The default is two seconds (clause 6.2 and Table 15). The service uses the sender's position
provider for the timestamp. It sets confidence fields and longitudinal
acceleration to unavailable when the model supplies no measurement.

The receiver interprets the 16-bit timestamp as the most recent matching
millisecond and drops apparent ages of a second or more. This assumes
synchronized clocks and the configured single-hop lifetime. Offsets of
a whole 65.536-second cycle cannot be detected from this field alone.
The `reportReceived` signal carries the packet and synchronous
[`VamReport` details](../../../src/rodas/applications/its/VamReport.h).
Copy the needed fields during the callback. The Salzburg detector
additionally requires a newer fix at most 250 ms old.

The periodic sender does not implement the adaptive triggers, redundancy
mitigation or cluster management procedures of the full VRU Awareness
Service. RODAS models unsigned GeoNetworking. Clause 6.5.1 requires
signing for VAMs on this stack in deployment. The simulations exercise
the facilities encoding and packet delivery without certificate handling.

## Reproducing the codec and fixtures

The build uses the checked-in header and needs no ASN.1 tools. To regenerate
it, use the [ETSI Forge tag](https://forge.etsi.org/rep/ITS/asn1/vam-ts103300_3/-/tree/v2.4.1)
at `940cf2cb4bf0dccc4a84b737310ded8b34119ad6` and its CDD submodule at
`607993448648f50b75312c8fca777f0de67b7ad7`. The generator verifies
both files by SHA-256. It removes documentation comments and the import
qualifier `WITH SUCCESSORS` for the parser and uses the pinned definitions.

```bash
work=$(mktemp -d)
git clone --branch v2.4.1 --recurse-submodules \
  https://forge.etsi.org/rep/ITS/asn1/vam-ts103300_3.git "$work/vam"
python3 -m venv "$work/env"
"$work/env/bin/python" -m pip install asn1tools==0.169.0
"$work/env/bin/python" _scripts/generate-vam.py "$work/vam" > "$work/VamTypes.h"
diff -u src/rodas/applications/its/VamTypes.h "$work/VamTypes.h"
"$work/env/bin/python" tests/protocol/itsg5/vam_vectors.py "$work/vam"
source setenv
MODE=release tests/run-test tests/unit/VamCodec_1.test
```

The [fixture generator](../../../tests/protocol/itsg5/vam_vectors.py)
uses asn1tools' own UPER encoder. The [unit test](../../../tests/unit/VamCodec_1.test)
compares a constructed cyclist PDU and a synthetic input containing every
optional container. Several cluster operations occur together in the
second input solely to exercise the field layout. The test also rejects
truncation, invalid padding and selected invalid field combinations.
