# Trust in the signed CPM experiment

The receiver accepts a Collective Perception Message (CPM) for decoding only
when a trusted issuer has certified the signing key for the station named in
the message, the certificate is valid when verification completes, and the
signature covers the received bytes. This experimental RODAS format makes the
cost of carrying and checking those bytes observable. It does not implement
ETSI TS 103 097 or provide credentials for a deployed network.

## Running with the supplied credentials

The signed profile loads [libsodium](https://doc.libsodium.org/public-key_cryptography/public-key_signatures)
on demand on a POSIX host. On Ubuntu, install `libsodium-dev` to provide the
shared library. Unsigned runs do not load it. Missing library symbols and
unreadable or malformed fixture files stop startup so that a configuration
error cannot silently disable authentication.

Give the receiver [root.pub](credentials/root.pub), the pinned 32-byte issuer
public key. A transmitter also needs the credential for its station. All files
contain hexadecimal bytes. Each sender file holds a certificate followed by
the 64-byte libsodium Ed25519 secret key, which stays off the wire.

| Sender file | Certified station | Valid simulation time | Intended use |
| --- | ---: | --- | --- |
| [roadside.cred](credentials/roadside.cred) | 100 | 0 ≤ t < 60 s | Roadside sender |
| [observer.cred](credentials/observer.cred) | 101 | 0 ≤ t < 60 s | Moving observer |
| [expired.cred](credentials/expired.cred) | 100 | 0 ≤ t < 1 ms | Roadside packet checked after expiry |
| [wrong.cred](credentials/wrong.cred) | 999 | 0 ≤ t < 60 s | Valid signature on a CPM claiming station 100 |

**All keys are public test material.** Anyone can reproduce even the issuer's
private key. To regenerate the fixtures offline, run
`python3 credentials/generate.py` from this directory with Python's
`cryptography` package installed. The [generator](credentials/generate.py)
derives deterministic seeds from public labels. Simulations read the files
and sign each CPM segment using the precomputed key.

## What travels over the radio

Each segment carries its own certificate and signature, so the receiver can
verify it even if an earlier segment was lost. All integer fields are unsigned
and big-endian. Times are milliseconds from simulation start.

| Offset in bytes | Length in bytes | Contents |
| ---: | ---: | --- |
| 0 | 4 | ASCII `RCP1` profile identifier |
| 4 | 4 | Certified station ID |
| 8 | 8 | First valid millisecond |
| 16 | 8 | First invalid millisecond |
| 24 | 32 | Sender Ed25519 public key |
| 56 | 64 | Issuer Ed25519 signature over bytes 0 through 55 |
| 120 | N | Encoded CPM segment including its ITS PDU header |
| 120 + N | 64 | Sender Ed25519 signature over the certificate and encoded segment |

The 120-byte certificate and 64-byte signature add 184 bytes per segment.
With a 1,398-byte GeoNetworking service data unit and a four-byte BTP header,
at most 1,210 bytes remain for the encoded CPM. The signature excludes the
transport and network headers.

For example, the wrong-station fixture produces a genuine signature, but the
receiver finds 999 in the certificate and 100 in the CPM header and rejects
the packet. Changing a signed byte instead invalidates a signature. A valid
packet can still arrive too late for the application, since certificate
validity says nothing about the age of an individual observation. The
application must still check freshness and duplicates. This profile provides
no revocation, certificate discovery, confidentiality or independent replay
protection. A successful check cannot establish that the perception data are
accurate.
