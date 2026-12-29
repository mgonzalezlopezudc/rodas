# IVIM roadwork profile: encoding evidence

This page records the original profile and its two vectors. The codec and
scenario have since been extended; see the [current subset and further
evidence](ivim-next.md).

The optional `StandardIvim` roadwork configuration exchanges an ETSI IVIM
using BTP-B port 2006. The encoder and decoder implement a restricted UPER
profile of ETSI TS 103 301 V2.1.1 and ISO/TS 19321:2020; they do not accept
general IVIMs. The management container carries the service provider, IVI
identification, information timestamp, expiry and status. One geographic
location container identifies an eastbound segment and one general IVI
container identifies a Vienna Convention C14 maximum-speed sign in km/h.

The scenario's planar road is mapped to a synthetic WGS84 reference at
latitude 0, longitude 0. One metre east corresponds to approximately 89.8315
units of 0.1 microdegree. This equatorial approximation is solely a scenario
mapping, not a general coordinate transform. The first segment point is
relative to the reference, and the second is relative to the first; unavailable
deltas are rejected. The synthetic time origin is milliseconds since 2004 UTC.
Speeds are rounded to whole km/h. The decoder only accepts the exact supported
container arrangement, zero reference, sign, direction and unavailable confidence
values, and rejects extensions and other valid IVIM shapes. Provider values are
not authenticated. The example does not model ETSI security, authorization,
full geographic applicability or the complete IVI service lifecycle.

The ASN.1 references are the [ISO electronic insert, edition 2](https://standards.iso.org/iso/ts/19321/ed-2/en/ISO19321IVIv2.asn)
(SHA-256 `f80ed30b6927e7669b1777bee1860f229af6b4a5527af20505640204d895855e`)
and [ETSI IVIM module](https://forge.etsi.org/rep/ITS/asn1/is_ts103301/-/blob/release2/IVIM-PDU-Descriptions.asn).
The tested copy of the latter is Vanetza commit `6aabc601b2ddf453b49c1adf2b4835c5302e245f`,
file `asn1/TS103301v211-IVIM.asn`, SHA-256
`fcf850bc8863676e105840f490ca273c7862225fa03230518111e0b298e0a0c9`.
The [Queensland IVIM profile](https://www.tmr.qld.gov.au/_/media/busind/techstdpubs/cavi-pilot/icvp/psts006.pdf?extension=pdf&hash=CF6636C0CC7422E8545D6FA75ACD15C0&rev=bbc540e2780e4ba28e7e88d6af6990aa&sc_lang=en#page=46)
describes successive waypoint deltas and their unavailable value.

Two vectors were produced with the independent `pycrate` 0.8.1
`pycrate_asn1dir.ITS_IS.IVIM_PDU_Descriptions.IVIM` UPER encoder and matched
by a standalone C++ invocation of the RODAS encoder and decoder. They use
version 2, message ID 6, equatorial reference, unavailable position confidence
and altitude, geographic zone ID 1, same direction, regulatory message and
Vienna class C sign 14. Country is a 10-bit bit string; time is in milliseconds.

| Field | Update | Cancellation |
|---|---:|---:|
| Station | 100 | 999 |
| Country, provider | 724, 100 | 250, 321 |
| IVI identification | 1 | 17 |
| Timestamp, validTo | 1500, 5000 | 2222, 7777 |
| Status | 1 | 2 |
| Longitude deltas | 0, 13475 | 900, 10000 |
| Speed (km/h) | 14 | 36 |

Update:
`020600000064aad40190000000000005dc00000004e2088035a4e9006b49d200ffffffe11dbba1f0040000bfffeffffbffff1a51080600000100d1a0003800`

Cancellation:
`0206000003e7a8fa0504004000000008ae0000000798508035a4e9006b49d200ffffffe11dbba1f0040000bffff01c1bffff1387880600000100d1a0009000`

These comparisons demonstrate encoding agreement for these two values, not
conformance across the full ASN.1 schema or real-world interoperability.
