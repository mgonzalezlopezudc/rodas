# CAN gateway example

Ten input frames produced **ten verified Ethernet payloads** and **37
observations of FlexRay slot 3** at the first peer. Why do the counts
differ? Ethernet carries a separate packet for each update. FlexRay
reserves a place in a repeating schedule and sends the most recent value
even when it has not changed.

In [this network](AutomotiveGateway.ned), a Controller Area Network (CAN)
source sends an eight-byte Classical CAN frame with identifier `0x100`
every 10 ms. The RODAS [CanGateway](../../../src/rodas/applications/automotive/gateway/CanGateway.ned)
copies the eight bytes to both outputs. A **peer** is another controller
on the same FlexRay network.

```mermaid
flowchart LR
    source["CAN source<br/>ID 0x100 every 10 ms"] -->|8 bytes| bus[CAN bus]
    bus --> gateway{"Gateway<br/>filter and outage"}
    gateway -->|reject| drop[Discard]
    gateway -->|write| buffer["FlexRay buffer<br/>channel A, slot 3"]
    buffer -->|5 ms cycle| peers[Two FlexRay peers]
    gateway -->|encapsulate| queue["Ethernet queue<br/>optional time-aware gate"]
    queue -->|100 Mbit/s| sink["Ethernet receiver<br/>verify eight data bytes"]
```

## Follow an update

1. **CAN input.** The default route begins accepting frames when the
   gateway host issues the FlexRay `RUN` command. It accepts only eight-byte
   data frames with the configured 11-bit identifier. Other identifiers,
   formats, lengths and remote requests are rejected.
2. **FlexRay output.** `FlexRayController` keeps the latest value in the
   transmit buffer for slot 3 on channel A. Multiple writes before that
   slot can replace one another. Each static frame pads the eight bytes to
   the 16-byte slot payload. The [cluster example](../../flexray/README.md)
   explains when the peers become ready to receive.
3. **Ethernet output.** The gateway marks the frame with experimental
   EtherType `0x88B5`. The receiver's `EthernetSocketIo` selects this
   protocol and passes the payload to `GatewayPayloadVerifier`. It checks
   the eight useful bytes and the 38 zero bytes needed to reach the
   minimum Ethernet payload of 46 bytes.

## Run and compare the paths

After [building RODAS](../../../README.md#build-on-linux), run
`source setenv` at the repository root. From this directory, simulate
and check each [configuration](omnetpp.ini).

```sh
for config in General Outage TimeAware
do
    rodas --release -u Cmdenv -f omnetpp.ini -c "$config" -r 0
    python3 check_results.py "$config"
done
```

The following results cover 240 ms in release run 0, seed set 0.
`gatewayForwarded` counts input frames that finished processing, once per
input even when both outputs were selected. `payloadVerified` counts
Ethernet deliveries. On each FlexRay peer, count the samples with value 3
in `receivedOnA`.

| Configuration | Forwarded / sent by source | Verified Ethernet payloads | Slot 3 at peers 0 / 1 | First slot 3 at peer 0 |
|---|---:|---:|---:|---:|
| `General` | 10 / 10 | 10 | 37 / 36 | 57.146050 ms |
| `Outage` | 7 / 10 | 7 | 27 / 27 | 107.146050 ms |
| `TimeAware` | 10 / 10 | 10 | 37 / 36 | 57.146050 ms |

Peer 1 joins one 5 ms cycle later than peer 0. In `General`, the first
update is already waiting when peer 0 starts receiving. Slot 3 keeps
repeating after the final CAN release at 140 ms. To identify which value
was delivered each time, follow the [changing signal example](../signals/dynamic.md).

`Outage` shifts the first release to 74.782 ms. The 218 µs CAN delay
places arrivals exactly on the boundaries of a gateway input outage.
The gateway drops the arrivals at 75, 85 and 95 ms and accepts the one at
105 ms. Both peers have joined by then. The buses and their controllers
keep running throughout. Look for three `gatewayOutageDropped` events and
zero `gatewayRejected` events. The latter counts frames that fail the
normal route checks.

## Time-aware Ethernet egress

The `TimeAware` configuration replaces the Ethernet queue with INET's
`Ieee8021qTimeAwareShaper`. A gate controls when frames can leave a
single traffic class. The gate closes for the first 500 µs of each
millisecond and opens for the second half, using simulation time.

In `General` and `TimeAware`, the source released its first frame at 50 ms.
The frame reached the gateway at 50.218 ms in both runs. The
`gatewayIngressDelay` vector measures this interval from the source's
creation timestamp. The open link delivered the frame at 50.22476 ms in `General`. The time-aware gate opened at 50.5 ms, and the
receiver observed the frame at 50.50676 ms. The same 282 µs queueing delay
occurred for all ten frames because the CAN period is an integer multiple of
the gate cycle. The check compares both queue residence time and socket
delivery time. This example isolates scheduled transmission with a single
sender. It does not evaluate competing classes or clock synchronization.

![Measured Ethernet latency and gateway recovery](timing.png)

In panel A the narrow orange segment includes 5.76 µs of transmission time
and 1 µs of propagation. Panel B shows the outage in shading. The shifted
source schedule puts a frame exactly on each outage boundary. After the first
admission at 105 ms, peer 0 observes slot 3 every 5 ms, including cycles with
no new CAN input. Each tick is a slot observation, so it cannot identify
which payload was received. To regenerate the figure after running all
three configurations, run `python3 plot_timing.py` with Matplotlib installed.

## Change the experiment

* [Configurable routing and processing](routing.md) selects destinations by
  CAN identifier, adds a second FlexRay channel and measures queue overflow.
* [Cycle sensitivity](cycles.md) compares startup and reception for
  2.5, 5 and 10 ms FlexRay cycles.
* To embed the network, use the `GatewayScenario` compound module. The
  source is `source.app[0]` and the gateway host is `gateway.host`. Cluster
  configuration paths are relative to the scenario's children.
