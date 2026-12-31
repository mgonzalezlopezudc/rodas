# Review 77 · ETSI infrastructure Group C evidence

The four codec controls round-trip through RODAS, and the six variants each
raise `cRuntimeError` on decode. Pycrate 0.8.1 independently encoded and
decoded all ten vectors. Each variant adds one Group C payload to its
control. MAPEM and SPATEM have a separate road regulator value of 23 in
`IntersectionReferenceID.region` in the control and both variants.
`RegionalExtension.regionId` selects Group C with value 3.

| Message | Payload exercised | Example value |
| --- | --- | --- |
| MAPEM | `MapData-addGrpC` | One signal head for group 1 with XY offset (12, −15) and Z offset 300 |
| MAPEM | `LaneAttributes-addGrpC` | Lane 1 maximum height code 30 |
| SPATEM | `IntersectionState-addGrpC` | Granted prioritization for station 101 and signal group 1 |
| SPATEM | `MovementEvent-addGrpC` | `publicTransportPriority` state change reason for group 1 |
| SREM | `RequestorDescription-addGrpC` | `low` battery status for requestor 101 |
| SSEM | `SignalStatusPackage-addGrpC` | Schedule adjustment code 10 for one granted request |

The assertions characterize the model's receive boundary for these six
examples. They establish neither an ETSI obligation to discard Group C
messages nor coverage of every Group C field, malformed extension, error
cause or facilities service delivery. The codec exposes no Group C
values for transmit or receive.

## Sources

- ETSI TS 103 301 V2.3.1 §4.5.3 (PDF p. 13) selects unaligned PER. Annex A
  Tables A.1, A.2, A.4 and A.6–A.8 (PDF p. 38) give digests for the
  infrastructure PDU wrappers and ETSI DSRC modules. The archive index
  reported the entry as fresh, with no source errors.
  [Standard](https://www.etsi.org/deliver/etsi_ts/103300_103399/103301/02.03.01_60/ts_103301v020301p.pdf)
- `DSRC.asn` defines `RegionalExtension` at lines 53–56,
  `IntersectionReferenceID` at 662–665 and `RegionId`/`addGrpC` at
  3090–3094. The selected carrier definitions start at lines 88
  (`MapData`), 751 (`LaneAttributes`), 697 (`IntersectionState`),
  906 (`MovementEvent`), 1370 (`RequestorDescription`) and 1747
  (`SignalStatusPackage`). `DSRC-region` maps the corresponding
  `Reg-*` object sets to Group C at lines 41–60, 76–79 and 104–107.
  `DSRC-addgrp-C` defines the six payloads beginning at lines 80, 94,
  110, 124, 194 and 216.
  [Schema release](https://forge.etsi.org/rep/ITS/asn1/is_ts103301/-/tree/release2_v2.3.1)
- The archived ETSI ITS CDD V2.4.1 matches the infrastructure release CDD
  pinned to `15bcccb09717f7767929a983d36f9963659171df`.
  [CDD snapshot](https://forge.etsi.org/rep/ITS/asn1/cdd_ts102894_2/-/blob/15bcccb09717f7767929a983d36f9963659171df/ETSI-ITS-CDD.asn)

## Reproduction

Run from the RODAS root.

```bash
mkdir -p out/groupc-work
export TMPDIR="$PWD/out/groupc-work"
uv venv out/groupc-work/venv
uv pip install --python out/groupc-work/venv/bin/python 'pycrate==0.8.1'
for pdu in MAPEM SPATEM; do
    curl -fsSL "https://forge.etsi.org/rep/ITS/asn1/is_ts103301/-/raw/release2_v2.3.1/$pdu-PDU-Descriptions.asn" \
      -o "out/groupc-work/$pdu-PDU-Descriptions.asn"
done
out/groupc-work/venv/bin/python tests/protocol/itsg5/infrastructure/generate_group_c_vectors.py \
  ../rodas-standards/source/etsi out/groupc-work out/groupc-work/vectors.h
cmp tests/protocol/itsg5/InfrastructureGroupCVectors.h out/groupc-work/vectors.h
source setenv
MODE=release tests/run-test tests/unit/ItsGroupC_1.test
MODE=debug tests/run-test tests/unit/ItsGroupC_1.test
```

The generator checks the eight file digests before stripping documentation
comments. Pycrate's syntax adaptations apply only to the CDD. They remove
component constraints from `BasicLaneInformation`, `EventZone`,
`InterferenceManagementZoneDefinition`, `MapemElementReference`,
`MapPosition`, `ObjectClass`, `PathPredicted2`, `PathPointPredicted`,
`RadialShape`, `RadialShapeDetails`, `RoadConfigurationSection` and
`VruClusterInformation`. The generator also spells out the
`SequenceOfCartesianPosition3d` size constraint and the
`passengerCar..tram` interval as individual values. These concern CDD
types outside the selected vectors. The four PDU wrappers, Group C type
mappings and Group C payload definitions keep their constraints.

The [generator](../../../protocol/itsg5/infrastructure/generate_group_c_vectors.py)
reproduced the [header](../../../protocol/itsg5/InfrastructureGroupCVectors.h)
byte for byte. The [fixture](../../../unit/ItsGroupC_1.test) passed in
[release and debug](executions.csv) with the [recorded extended INET inputs](dependencies.csv).
Any `cRuntimeError` satisfies the rejection check, so the precise failure
cause remains open.
