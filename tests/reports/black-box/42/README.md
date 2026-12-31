# Review 42 · ITS-G5, GeoNetworking and facilities peers

A separate Vanetza process emitted BTP-A, a single-hop CAM and a geographically
broadcast DENM. All four peer files, including the CAM low-frequency variant,
matched the checked-in fixtures. The [release fixture](../../../protocol/itsg5/VanetzaInteroperability.test)
then produced three RODAS packets that the peer accepted. The packet sizes
were 47, 70 and 114 bytes. The [exchange inventory](exchange.csv) identifies
each direction and the local peer binary. The two directions have different
source identities, so equal packet sizes alone would be insufficient evidence.

The [facilities comparison](../../../misc/automotive/check_facilities_peer.py)
checked a 26-byte CAM, 54-byte DENM and 65-byte CPM and rejected two controls
for each. In [Moving, Shifted and RoadsideCpm](../../../../examples/automotive/perception/check_cpm.py)
there were 24 reports each. Combined produced 48 and Blocked produced none.
The first risk observation shifted from about 4,103.24 to 4,203.24 ms
between the first two runs. Those are model observations. The independent
CPM check uses the Moving run.

The [local trust-update scenarios](../../conformance/facilities-30.md)
exercise unauthorized, repeated, cumulative and replacement updates.
They leave an external trust infrastructure and wider peer interoperability
open. For the next exchange vary the forwarding topology and test a second
facilities implementation with the same encoded application inputs.

## Reproduction

Use the [Vanetza build and fixture instructions](../../../protocol/itsg5/vanetza-interoperability.md).
This run reused a local peer executable. Its hash identifies the binary,
but its complete build provenance was not independently reconstructed.
With the peer path in `PEER`, the ETSI archive available and the release
environment active, run the following from the project root.

```bash
set -e
d="$PWD/out/reviews32"
mkdir -p "$d/exchange" "$d/cpm"
v=tests/protocol/itsg5/vanetza
python3 "$v/reference_vectors.py" ../rodas-standards/source/etsi "$d/exchange" >"$d/exchange/reference.json"
"$PEER" emit "$d/exchange"
for f in peer-btp-a.bin peer-cam.bin peer-denm.bin peer-cam-vlf.uper; do
    cmp "$d/exchange/$f" "$v/fixtures/$f"
done
INET_VANETZA_EXCHANGE_DIR="$d/exchange" MODE=release tests/run-test tests/protocol/itsg5/VanetzaInteroperability.test
"$PEER" receive "$d/exchange"
(cd examples/automotive/perception && rodas --release -u Cmdenv -f cpm.ini -c Moving -r 0 --result-dir="$d/cpm" >"$d/cpm/run.log")
python3 tests/misc/automotive/check_facilities_peer.py "$d/exchange" "$d/cpm/run.log" ../rodas-standards/source/etsi
```

[Commands and outcomes](executions.csv) · [Dependencies](dependencies.csv) ·
[Input hashes](inputs.sha256) · [Shared environment](../34/README.md)
