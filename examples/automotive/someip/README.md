# SOME/IP discovery and echo

The client gets no reply in either `WrongInstance` or `WrongMethod`. Only one
of those clients ever got as far as making a call.

Compare both runs with `Echo`. The client must first find the right
**instance** (a particular provider of a service). Then it can call a
**method** (an operation that provider implements) and wait for an answer.

For event subscriptions, telemetry and Ethernet scheduling, see the
[wheel-speed comparison](../communications.md#4-wheel-speed-on-a-shared-ethernet-link).

SOME/IP is an automotive protocol for exchanging service messages over IP.
In [this network](SomeIpNetwork.ned) two INET `StandardHost` nodes run the
RODAS [SomeIpApp](../../../src/rodas/applications/someip/SomeIpApp.ned)
over UDP and 100 Mbit/s Ethernet. One acts as the client and the other as
the provider. A remote procedure call (RPC) asks the provider to echo the
32-bit value `0x12345678`.

## Discovery, call and expiry

Both nodes use UDP port 30490 for service discovery. The offer tells the
client which IPv4 address and UDP port to use for the method. Its time to
live (TTL) limits how long the client can use that information. The client
makes one call each time the service becomes available.

```mermaid
sequenceDiagram
    participant C as Client
    participant D as Provider discovery port 30490
    participant M as Provider method port 30501
    C->>D: FindService 0x1234, instance 1
    alt WrongInstance
        Note over C,D: No offer. Retry after 100 ms.
    else Matching service
        D-->>C: OfferService, endpoint UDP 30501, TTL 1 s
        C->>M: Method 1, session 1, argument 0x12345678
        alt Echo
            M-->>C: Response with matching session and argument
            Note over C: Record round-trip time
        else NoReply or WrongMethod
            Note over C: Call times out after 50 ms
        end
        Note over C: Offer expires 1 s after receipt
        C->>D: FindService again
    end
```

## Run and interpret the results

After [building RODAS](../../../README.md#build-on-linux) and running
`source setenv` at the repository root, run these commands from this directory.

```sh
for config in Echo Multicast NoReply WrongInstance WrongMethod ExpireDuringCall Restart
do
    rodas --release -u Cmdenv -c "$config" -r 0
done
```

Read the vectors on `client.app[0]`. Each transition to 1 in
`serviceAvailable` starts an availability period. A refresh during that
period keeps the service available. A successful response records
`rpcRoundTripTime` in seconds. A timeout records the **session number** in
`rpcTimeout`. Count these samples to count failed calls.

These [configurations](omnetpp.ini) used run 0, seed set 0 and a 1.2 s time
limit, except for `Restart` (500 ms).

| Configuration | Finds / offers | Calls / replies | Timeouts | What explains the result |
|---|---:|---:|---:|---|
| `Echo` | 2 / 2 | 2 / 2 | 0 | The first offer expired after 1 s. Rediscovery led to a second call. Each echo took 11.94 µs. |
| `Multicast` | 2 / 5 | 1 / 1 | 0 | The first offer arrived at 145.937 ms. Four refreshes kept the same availability period open. The echo took 23.56 µs. |
| `NoReply` | 2 / 2 | 2 / 0 | 2 | The provider advertised the service but suppressed replies. Each call timed out after 50 ms. |
| `WrongInstance` | 12 / 0 | 0 / 0 | 0 | The provider has instance 2. The client kept looking for instance 1 every 100 ms and never started a call. |
| `WrongMethod` | 2 / 2 | 2 / 0 | 2 | Discovery succeeded. The provider implements method 2 and ignored calls to method 1. |
| `ExpireDuringCall` | 2 / 2 | 2 / 0 | 1 | Offer expiry ended session 1 at 1010.02836 ms, before the 2 s RPC deadline. Session 2 was still pending at the time limit. |
| `Restart` | 2 / 2 | 2 / 0 | 1 | Stopping the client at 30 ms cancelled session 1. After restart at 100 ms, session 2 timed out at 160.01674 ms. |

The multicast call took longer because INET had to resolve the provider's
Ethernet address with ARP while the request waited. In `Echo`, unicast
discovery had already resolved it. To see the order, add
`--cmdenv-express-mode=false` and look for `Starting ARP resolution` and
`Sending app packet`. The latter lines also give the message counts above.
For a graphical view, use `EchoVisualized` or `NoReplyVisualized` in Qtenv.

## Multicast timers

Set `discoveryAddress` to the same IPv4 group on both applications and
select `multicastInterface` (default `eth0`). Here the client waits 10–20 ms
and the provider waits 140–150 ms. The client therefore sends two Finds
before the provider starts offering. It stops sending Finds on learning
the unicast endpoint.

Both applications use `findInterval` as the base delay for `repetitionsMax`
additional multicast messages. The default gaps are 100 and 200 ms. Set
`repetitionsMax = 0` to skip this phase. After the repetitions, the provider
announces the service every `cyclicOfferDelay` (300 ms here). Choose a
delay below the TTL to refresh availability or zero to disable cyclic offers.
A multicast Find received after the initial wait triggers a unicast Offer
after `responseDelay`. Both `startDelay` and `responseDelay` support a new
random draw on each use.

## Wire format and limits

The model uses the [AUTOSAR SOME/IP header and message types](https://www.autosar.org/fileadmin/standards/R22-11/FO/AUTOSAR_PRS_SOMEIPProtocol.pdf#page=24)
and the [SOME/IP-SD single-service entry and IPv4 endpoint formats](https://www.autosar.org/fileadmin/standards/R21-11/FO/AUTOSAR_PRS_SOMEIPServiceDiscoveryProtocol.pdf#page=21).
One client looks for one instance at version 1.0. It accepts a reply only
when the peer address, advertised port, service, method, client, session and
echo argument match. A pending call can time out at the RPC deadline or at
offer expiry, whichever comes first.

Directed discovery uses fixed retries and immediate replies. The multicast
profile uses the basic unicast response policy. Both profiles omit
subscriptions, StopOffer, provider failover, reboot detection, RPC error
replies, TCP and segmentation. See the [wire and timer checks](../../../tests/protocol/someip/discovery.md).
