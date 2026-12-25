# Send automotive signals

How does a controller send a speed of 123.4 km/h in a packet of bytes?
In a vehicle, a **signal** is a named value such as speed or temperature.
A CAN database (DBC) file tells each electronic control unit (ECU) where
the value sits in a Controller Area Network (CAN) frame and how to scale it.
Here, a raw integer of 1234 means 123.4 km/h. The first two bytes are
`d2 04` because the least significant byte goes first.

Start with the fixed sample below. Then follow the [time-varying signal
example](dynamic.md) to compare the same measurements across CAN, LIN,
FlexRay and Ethernet.

## Send a fixed DBC sample over Classical CAN

The powertrain ECU sends one sample to the controllers for body functions
and diagnostics.
The check encodes signal values with the [DBC file](vehicle.dbc),
passes the bytes to `CanDataApp` and decodes the SocketCAN capture at the
body ECU. It also checks that the receiving `CanApp` accepted one packet.

```mermaid
flowchart LR
    V["Speed, temperature<br/>and status"] --> E["Python DBC encoder"]
    E -->|"payloadBytes"| P["Powertrain ECU<br/>CanDataApp"]
    P -->|"CAN ID 0x100"| B["500 kbit/s bus"]
    B --> D["Diagnostic ECU"]
    B --> R["Body ECU"]
    R --> A["CanApp<br/>reception count"]
    R --> C["SocketCAN capture"]
    C --> F["Python DBC decoder"]
    F -->|"compare values"| V
```

After [building RODAS](../../../README.md#build-on-linux), run the
two-sample check and the encoder and decoder tests at the repository root.
The setup script adds the RODAS Python modules to the search path.

```sh
source setenv
python3 examples/automotive/signals/check.py
python3 -m unittest rodas.automotive.test_dbc -v
```

Each check runs the three-ECU [CAN example](../../can/CanBusExample.ned)
for 5 ms, run 0, seed set 0. Transmission starts at 1 ms. The two samples
exercise signed conversion and boundary values. The last four padding
bytes in each fixed-size SocketCAN data area are outside the payload.

| Speed (km/h) | Temperature (°C) | Status | Captured payload (hex) |
|---:|---:|---:|---|
| 123.4 | −42 | 9 | `d2 04 fe 09` |
| 0 | 87 | 15 | `00 00 7f 0f` |

The body ECU accepted one frame in each run. Its decoded values matched
all three inputs. For example, the signed byte `fe` represents −2. Adding
the DBC offset of −40 gives −42 °C.

To keep a capture of the first sample, run
`rodas --release -u Cmdenv -c Vehicle -r 0` from this directory. The receiver
writes `results/received.pcap`. The two-sample check uses temporary files
and supplies the bytes that the base configuration `General` leaves unset.

## Encode your own sample

[The DBC parser](../../../python/rodas/automotive/dbc.py) reads ordinary integer `BO_` and `SG_`
definitions and converts physical values to and from payload bytes. Run the following
code at the repository root after sourcing `setenv`.

```python
from pathlib import Path
from rodas.automotive.dbc import parse

messages = parse(Path('examples/automotive/signals/vehicle.dbc').read_text())
vehicle = messages[256]
payload = vehicle.encode({'Speed': 123.4, 'Temperature': -42, 'Status': 9})
assert payload == bytes.fromhex('d204fe09')
assert vehicle.decode(payload)['Speed'] == 123.4
print(vehicle.can_parameters(vehicle.decode(payload)))
```

The codec supports signed and unsigned integers, little-endian (Intel) and
big-endian (Motorola) field layouts, and linear scaling. Values must be exactly representable and within
the integer signal's range. It rejects overlapping signals, multiplexing and
floating-point signal declarations. Other DBC records, including declared
physical limits and units, are not enforced. Message identifiers are kept as
the integers written in the file, including any DBC extended-frame flag.
For `can_parameters()`, bit 31 selects the 29-bit frame format and is
removed from the CAN identifier. The fixed sender `CanDataApp` accepts up to
eight bytes and reuses the same sample on each transmission. Select
`CanSignalApp` for runtime packing and decoding. See [CAN application profiles](protocol-profiles.md)
for the J1939 identifier and UDS request examples.
