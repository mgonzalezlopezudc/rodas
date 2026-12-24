# SOME/IP discovery and echo

The client can discover a provider by multicast or contact a configured unicast address. It learns the remote method port from the provider's IPv4 endpoint option. The two hosts use UDP over 100 Mbit/s Ethernet. Enable the `Someip` feature and run from this directory after a debug build.

```sh
rodas --debug -u Cmdenv -c Echo -r 0
rodas --debug -u Cmdenv -c Multicast -r 0
rodas --debug -u Cmdenv -c NoReply -r 0
rodas --debug -u Cmdenv -c WrongInstance -r 0
rodas --debug -u Cmdenv -c WrongMethod -r 0
rodas --debug -u Cmdenv -c ExpireDuringCall -r 0
rodas --debug -u Cmdenv -c Restart -r 0
```

Each run uses seed 0 and lasts 1.2 s except for the 500 ms restart case. Read the client's `rpcRoundTripTime`, `rpcTimeout` and `serviceAvailable` statistics.

| Configuration | Expected outcome |
|---|---|
| Echo | Two replies echo the unsigned 32-bit argument. The one-second offer expires once, triggering rediscovery. |
| Multicast | Two Finds precede the first matching Offer. Repeated and cyclic Offers keep the service available. One echo completes. |
| NoReply | Both discoveries succeed. Both method calls time out after 50 ms. |
| WrongInstance | Twelve FindService messages at 100 ms intervals. No offers or calls. |
| WrongMethod | Both discoveries succeed. The provider ignores the unsupported method, so both calls time out. |
| ExpireDuringCall | The one-second offer expires before the two-second RPC deadline. The client times out the pending request and discovers the service again. |
| Restart | Shutdown at 30 ms cancels the first timeout and withdraws the offer. Startup at 100 ms schedules a new discovery. Only RPC session 2 times out. |

## Figure 1. Discovery, call and expiry

The client's discovery and method sockets have different local ports. Discovery uses UDP port 30490 on both hosts. The call goes to port 30501 learned from the offer.

```mermaid
sequenceDiagram
    participant C as Client
    participant D as Server discovery socket
    participant M as Server method socket
    C->>D: FindService 0x1234, instance 1
    alt WrongInstance
        Note over C,D: Retry FindService after 100 ms
    else Matching service
        D-->>C: OfferService, endpoint UDP 30501, TTL 1 s
        C->>M: Request method 1, session 1, argument 0x12345678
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

## Multicast timers

Set `discoveryAddress` to the same IPv4 group on both applications and select `multicastInterface` (default `eth0`). The client sends a Find after `startDelay`. The provider waits for its own `startDelay` before announcing the service. In this example the client sends twice before the provider starts offering. The client then learns the provider's unicast endpoint and stops sending Finds.

Both applications use `findInterval` as the base delay for `repetitionsMax` additional multicast messages. With the defaults, the gaps are 100 and 200 ms. Zero repetitions skips this phase. Set `cyclicOfferDelay` below the service lifetime to keep refreshing availability. Zero disables cyclic announcements. A multicast Find received after the initial wait triggers a unicast Offer after `responseDelay`. Both `startDelay` and `responseDelay` accept a new random draw on each use.

## Wire format and limits

The model uses the [AUTOSAR SOME/IP header and message types](https://www.autosar.org/fileadmin/standards/R22-11/FO/AUTOSAR_PRS_SOMEIPProtocol.pdf#page=24) and the [SOME/IP-SD single-service entry and IPv4 endpoint formats](https://www.autosar.org/fileadmin/standards/R21-11/FO/AUTOSAR_PRS_SOMEIPServiceDiscoveryProtocol.pdf#page=21). One client searches for one exact instance at version 1.0, sends one request per availability period and matches the peer address, advertised port, service, method, client, session and echo argument. An outstanding transaction ends at the earlier of the RPC deadline and offer expiry.

Directed discovery uses fixed retries and immediate replies. The multicast profile uses the basic unicast response policy. Both profiles omit subscriptions, StopOffer, provider failover, reboot detection, RPC error replies, TCP and segmentation. See the [wire and timer checks](../../../tests/protocol/someip/discovery.md).
