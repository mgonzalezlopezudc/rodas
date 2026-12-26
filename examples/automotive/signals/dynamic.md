# Time-varying signals across CAN, LIN, FlexRay and Ethernet

One temperature reading, −42 °C, arrives as `fe` on CAN and `7e` on LIN. Both
are correct. To check the reading, decode each byte with the scale and offset
for its bus. To check a gateway that copies the payload, compare the bytes
themselves.

The [dynamic check](check_dynamic.py) follows three sets of measurements
through three separate simulations.

* On the Controller Area Network (CAN), a single eight-byte frame contains
  all four fields.
* On the Local Interconnect Network (LIN), the door and mirror controllers
  publish different parts of the sample when the bus master polls them.
* In the [gateway](../gateway/README.md), `CanGateway` copies the eight
  CAN bytes to Ethernet and to a FlexRay buffer. Ethernet sends each update
  once. FlexRay sends the current buffer contents in every scheduled slot.

Compare **decoded values** between CAN and LIN. Compare **bytes and repeat
counts** on the two gateway outputs.

## Reproduce the checks

After [building RODAS](../../../README.md#build-on-linux), run these
commands at the repository root.

```sh
source setenv
python3 -m unittest rodas.automotive.test_dbc rodas.automotive.test_runtime -v
python3 examples/automotive/signals/check_dynamic.py
```

All simulations use run 0 and seed set 0. The checker creates a temporary
directory for the LIN schedule, CAN capture and OMNeT++ results. It reads
the receiver logs at INFO level and fails on a missing, extra or changed
record. The simulation tests need the built library. The Python tests can
run independently.

## 1. Describe the data

The importer reads the CAN database [gateway.dbc](gateway.dbc) and the LIN
description file [body.ldf](body.ldf) into
[`Message` and `Signal` objects](../../../python/rodas/automotive/dbc.py).
Each signal defines the bit positions in increasing order of significance,
its signedness, scale and offset. A physical value equals the raw integer
times the scale plus the offset. The examples include extreme values
to expose sign, scaling and bit-order errors. The values are synthetic.

| Counter | Speed (km/h) | Temperature (°C) | Status | CAN 0x100 | LIN 0x12 | LIN 0x23 |
|---:|---:|---:|---:|---|---|---|
| 1 | 123.4 | −42 | 0xabc | `01 d2 04 fe ab c0 00 00` | `d2 04` | `7e bc fa 01` |
| 2 | 0 | 87 | 0xfff | `02 00 00 7f ff f0 00 00` | `00 00` | `ff ff ff 02` |
| 3 | 6553.5 | −168 | 1 | `03 ff ff 80 00 10 00 00` | `ff ff` | `00 01 f0 03` |

For the first sample, −42 °C becomes signed −2 (`fe`) on CAN with an offset
of −40. LIN uses an unsigned field with offset −168, so it sends 126
(`7e`). The 12-bit status crosses a byte boundary in Motorola order on CAN
and in little-endian order on LIN. CAN leaves unused bits zero. In the LIN
State frame, bits 20–23 are unassigned. The encoder sets them to recessive
ones as required by [LIN 2.2A §2.3.3](https://community.nxp.com/pwmxy87654/attachments/pwmxy87654/16-bit/18786/3/LIN_Specification_Package_2.2A.pdf#page=33).
This makes the third byte `fa` for the first sample and `f0` for the initial
State payload `80 00 f0 00`.

## 2. Generate parameters and sample during simulation

```mermaid
flowchart TB
    S["Three physical samples<br/>20 ms apart"]
    S --> D["DBC layout and timed values"]
    S --> L["LDF schedule and timed response bytes"]
    D --> C["CAN run<br/>pack at each release"]
    D --> G["Gateway run<br/>pack at each release"]
    L --> B["LIN run<br/>select response at header reception"]
    C --> R["Body ECU<br/>runtime decode and SocketCAN capture"]
    G --> F["FlexRay peer<br/>slot 3 on channel A"]
    G --> E["Ethernet socket<br/>eight data bytes"]
    B --> M["Monitor<br/>Motion + State"]
    R --> V["Compare bytes to fixed vectors<br/>and decoded fields to source"]
    F --> V
    E --> V
    M --> V
```

This shorter example shows how to generate two updates for a CAN sender
and the LIN door publisher. Run it at the repository root. Supply the
returned expressions to the corresponding modules in an INI file or on
the OMNeT++ command line. The checker uses all three samples in the table.

```python
from pathlib import Path
from rodas.automotive import dbc, ldf, runtime

root = Path("examples/automotive/signals")
drive = dbc.parse((root / "gateway.dbc").read_text())[256]
sample = dict(Counter=1, Speed=123.4, Temperature=-42, Status=0xabc)
sender = runtime.can_parameters(drive, [(1, sample), (21, dict(sample, Speed=0))])
receiver = runtime.can_parameters(drive)
cluster = ldf.parse((root / "body.ldf").read_text())
schedule_xml = cluster.schedule_xml()
door = cluster.publisher_parameters("Motion", [(0, {"Speed": 123.4}), (20, {"Speed": 0})])
```

### CAN

Set both application types to `rodas.applications.canapp.CanSignalApp`.
The sender samples the newest complete map at or before each release time.
The sample timestamps above are absolute simulation times in milliseconds.
Changing the mutable `signalValues` map overrides the timed data until the
map is cleared. Arbitration and retransmission use the packed bytes.
A receiver with `sendCount = 0` decodes matching data frames and emits one
double signal per field, such as `signalReceivedSpeed`.

### LIN

Write `schedule_xml` to a file, load it with `xmldoc()` in the
master's `schedule` parameter and set its bitrate to `cluster.bitrate` in
bits per second. The first schedule, `Display`, polls Motion every 20 ms
and State 8 ms later. The alternative `Poll` requests only Motion. The
importer precomputes each publisher's initial bytes and `dataUpdates`.
The publisher selects the latest response on receipt of its header.
Pairing the two frames reconstructs a sample here because the source holds
both values for 20 ms. If the underlying values changed between
polls, the reconstructed sample could mix readings from different times.

## 3. Verify the received data

| Run | Simulation time | Measurements at the receiver |
|---|---:|---|
| [CAN](omnetpp.ini) | 60 ms | Six captured frames from releases at 1, 11, 21, 31, 41 and 51 ms. All 24 field values matched. |
| [LIN](../lin/omnetpp.ini) | 60 ms | Three Motion and three State frames, reconstructed into three complete samples |
| [Gateway](../gateway/omnetpp.ini) | 120 ms | Six Ethernet payloads and twelve FlexRay slot payloads, with all four fields checked in each |

The gateway source starts at 60 ms and releases every 10 ms. Each sample
lasts 20 ms, so the Ethernet socket gets two copies. The FlexRay controller
repeats its latest value every 5 ms, giving peer 0 four copies per sample.
`SignalFlexRayReceiver` recorded the payloads in slot 3 of cycles 8–19.
The checker decoded the first eight bytes at each output, excluding link
padding.

The start time matters. Shifting the 60 ms traffic window to 50–110 ms gave
only eleven FlexRay observations. Peer 0 first reported slot 3 at 57.14605 ms,
so the first sample appeared three times. Starting at 60 ms keeps all twelve
observations after this peer has joined the cluster.

Three further CAN runs explore input handling. A live map setting of
−39.9 °C overrode the stored value. A scale of 0.1 and offset of −40 gave
the expected raw byte `01`. The sender rejected both a missing first sample
and a speed of 0.01 km/h, which would need a fraction of a 0.1 km/h step.

## Supported inputs

- The [DBC subset](README.md#encode-your-own-sample) supports integer
  signals. Runtime CAN fields are 1–32 bits in Classical CAN payloads of
  1–8 bytes. DBC unit labels and declared physical limits are descriptive.
  Python validates exact representability against the raw integer range.
  The C++ encoder allows double-precision rounding error when reconstructing
  a physical value and rejects ambiguous steps.
- The [LDF importer](../../../python/rodas/automotive/ldf.py) reads a bounded
  extract in the section order shown in `body.ldf`. It supports LIN 2.2
  node names and timing, unsigned scalar signals of 1–16 bits, initial
  values, unconditional frames 0–59 with 1–8 bytes, named schedules and
  optional full-range linear encodings. It checks slot duration against
  the time base, jitter and maximum frame time. See
  [LIN 2.2A §§2.2 and 2.4](https://community.nxp.com/pwmxy87654/attachments/pwmxy87654/16-bit/18786/3/LIN_Specification_Package_2.2A.pdf#page=26)
  and the [LDF grammar in §9.2](https://community.nxp.com/pwmxy87654/attachments/pwmxy87654/16-bit/18786/3/LIN_Specification_Package_2.2A.pdf#page=177).
- Unsupported LDF sections fail explicitly, including node attributes,
  diagnostics, byte arrays, sporadic and event-triggered frame definitions.
  The example binds one response per publisher to the existing LIN network.
  The importer does not construct network topology or model master jitter.
