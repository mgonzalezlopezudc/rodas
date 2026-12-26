# SOME/IP service and method checks

[SomeIpDiscovery.test](SomeIpDiscovery.test) connects two production applications over UDP, IPv4 and Ethernet. It compares transmitted application bytes with explicit vectors derived from [AUTOSAR FO R22-11 SOME/IP §4.1.2](https://www.autosar.org/fileadmin/standards/R22-11/FO/AUTOSAR_PRS_SOMEIPProtocol.pdf#page=24) and [FO R21-11 SOME/IP-SD §4.1.2 and Table 4.7](https://www.autosar.org/fileadmin/standards/R21-11/FO/AUTOSAR_PRS_SOMEIPServiceDiscoveryProtocol.pdf#page=21).

Run the nine application cases and the scripted provider case from the checkout root with a release build and the `Someip` feature enabled.

```sh
MODE=release tests/run-test tests/protocol/someip/SomeIpDiscovery.test tests/protocol/someip/SomeIpProvider.test
```

## Matching a wildcard instance

[SomeIpProvider.test](SomeIpProvider.test) uses a scripted UDP peer to ask for service `0x1234`. Its provider offers instance 7. A Find for instance 8 must get no answer. A Find for any instance (`0xFFFF`) and a Find for instance 7 must each elicit a directed Offer identifying instance 7. The same wildcard for service `0x1235` must get no answer. This checks instance matching under [AUTOSAR SD R24-11 requirement 00825](https://www.autosar.org/fileadmin/standards/R24-11/FO/AUTOSAR_FO_PRS_SOMEIPServiceDiscoveryProtocol.pdf). Service ID and version wildcards remain outside this model.

The peer then calls the echo method twice, changing every byte of the Request ID. The test compares each full response at the provider and again at the peer. Returning a fixed ID would fail one of these comparisons. The calls are sequential.

## Directed discovery

Runs 0–4 use the server's unicast address. [SomeIpApp](../../../src/rodas/applications/someip/SomeIpApp.cc) sends the first Find after `startDelay` and retries at a fixed `findInterval` until a matching Offer arrives. These are simulation settings.

Run 0 observes FindService, OfferService, a 32-bit echo request and its matching response in order. The offer must carry the provider's actual IPv4 address and UDP port 30501. The client must use that endpoint and record a positive round-trip time. The offer expires exactly one second after receipt. The next FindService must use session 2 and occur within 100 ms of expiry. This observation window uses the configured retry interval. AUTOSAR FO R24-11 SOME/IP-SD §5.1.4.4 allows an initial wait when the client returns to searching.

Run 1 moves the provider to port 30511 and suppresses the RPC reply. The test compares the offered endpoint with the destination port of the request received at the server. A client fixed to port 30501 would fail this check. The test follows sessions 1 and 2 through transmission, provider receipt and timeout exactly 50 ms after each request. The second call requires a new Offer after expiry. Run 2 changes the provider's instance ID. It checks receipt of the initial FindService at the provider, silence at both interfaces and a second FindService at 110 ms.

The monitor rejects a directed Find while the service is available. It counts two Finds per run, with an additional Find after the client restart in run 3. It also counts every provider `packetSent` except the 56-byte SD Offer identified by its message ID, notification type and Offer entry. Both normal and error replies count. Run 0 requires one response before the second Find ends the run. Runs 1–4 require zero responses through termination. This catches a reply discarded by the client while allowing discovery Offers.

Run 3 shuts the client down at 30 ms with a pending RPC and restarts it at 100 ms. The old timeout must be cancelled, discovery starts again at 110 ms, and sessions 2 and 3 time out after their respective calls. A Boolean signal observer verifies that the old offer is withdrawn at shutdown and availability returns at the time of a fresh offer received at or after 110 ms. Run 4 keeps the provider silent and raises the RPC timeout to two seconds. A timeout must occur when the one-second offer expires, followed by rediscovery within that same observation window. See the [discovery and timeout sequence](../../../examples/automotive/someip/README.md#figure-1-discovery-call-and-expiry).

Runs 0 and 2 require the same Find bytes at the provider at 10.019510 ms, with a matching and mismatched instance respectively. This controls for arrival time in this unicast model. In runs 0, 1 and 4 the availability signal must rise on receipt of the initial offer and fall exactly one second later. A periodic Find alone cannot satisfy that check.

The wire checks use [AUTOSAR Foundation R24-11 SOME/IP-SD](https://www.autosar.org/fileadmin/standards/R24-11/FO/AUTOSAR_FO_PRS_SOMEIPServiceDiscoveryProtocol.pdf). Requirements PRS_SOMEIPSD_00351 and 00356 distinguish the Find and Offer entry types, instance and version fields. PRS_SOMEIPSD_00540 requires the unicast capability bit.

Run 3 checks provider receipt and timeout 50 ms after each request following restart and expiry. It counts timeout sessions through 1.199999 s. [SOME/IP R24-11](https://www.autosar.org/fileadmin/standards/R24-11/FO/AUTOSAR_FO_PRS_SOMEIPProtocol.pdf) PRS_SOMEIP_00533 requires request/response session handling. The 50 ms deadline and single timeout indication are INET configuration and behavior.

## Multicast discovery

Runs 5–8 join IPv4 group `239.255.0.1` on both Ethernet interfaces. The monitor checks each discovery message at the sending application and again after UDP delivery. It checks the complete bytes, source, destination, both SD ports and a delivery budget of 1 ms on this link. Each accepted service must complete one unicast echo. A refresh extends the lifetime without another availability transition or call.

| Run | Stimulus | Required observation |
|---|---|---|
| 5 | Server offers instance 2 while the client seeks instance 1 | Multicast Finds at 10, 110 and 310 ms. Multicast Offers at 20, 120 and 320 ms. Neither side sends again through 800 ms. |
| 6 | Server waits 150 ms before announcing the requested instance | The Finds at 10 and 110 ms draw no response during the initial wait. The first Offer cancels the 310 ms Find. Offers at 250 and 450 ms precede cyclic Offers every 160 ms. Availability persists beyond the first Offer's one-second TTL. |
| 7 | Both repetition counts are zero | One Find at 10 ms and one matching Offer at 150 ms. The client can still accept the Offer with no Find timer running. |
| 8 | The client is down from 30 to 100 ms and misses the 50 ms Offer | The client sends a multicast Find at 140 ms. The provider sends a unicast Offer exactly 5 ms after reception, then resumes multicast every 200 ms. The first two Offers use session 1 in separate histories. The next multicast uses session 2. |

[AUTOSAR FO R24-11 SOME/IP-SD](https://www.autosar.org/fileadmin/standards/R24-11/FO/AUTOSAR_FO_PRS_SOMEIPServiceDiscoveryProtocol.pdf#page=64) defines the phase timers in §5.1.4.1 (PRS_SOMEIPSD_00399–00415), the basic delayed unicast answer in §5.1.4.2 (00417–00422), and multicast addressing in 00500 and 00501. Requirement 00839 covers Finds received during initial wait. Requirements 00256 and 00631 distinguish the session histories. The fixture fixes the initial and response delays for reproducibility. It checks the configured times and packet sequence, without testing delay distributions, counter wrap, subscriptions, StopOffer or provider failover.
