# End-station streams, traffic classes and fixed-role timing

[The fixture](../../../examples/automotive/tsn27/omnetpp.ini) and [checker](../../misc/automotive/check_tsn27.py) exercise selected functions of INET's TSN end stations on a client–switch–server path. They provide targeted model evidence for IEEE 802.1DG-2025 §§5.5.1–5.5.2 and IEEE 802.1AS-2020 Clauses 10–11; they do not establish complete profile or protocol conformance.

## Ingress and egress

The client sends one 100-byte UDP payload on each of 64 destination ports. The receiving end station decodes each port into a separate stream and applies an independent 128-byte SDU admission limit and two-colour meter. Each resulting 128-byte IP/UDP service data unit is admitted, and the corresponding sink receives its payload. In a second run stream 63 carries a 101-byte payload: its 129-byte SDU is dropped, while the other 63 are admitted and delivered. Equal lengths hide permutations between paths. During independent review, synthetic swaps of two identical filter observations or two equal queue traces passed the original assertions.

The [path check](../../misc/automotive/check_stream_identity.py) therefore sends 37 through 100 bytes on streams 0 through 63. It checks each indexed gate and sink and the ordered length sequence in each client queue. These lengths distinguish configured paths without inspecting header fields. In a separate burst, three 128-byte units pass the size gate at offsets of 0, 50 and 550 µs. After the first consumes the 128-byte allowance, 50 µs replenishes only 62.5 bytes at 10 Mbit/s. The downstream label filter rejects the middle packet and the sink receives the other two. Raising the rate to 25 Mbit/s lets all three through. These observations address IEEE 802.1DG §5.7(c), Annex A Table A-4 PCS-37 and IEEE 802.1Q-2022 §8.6.5.5 without establishing internal token state or all frame acceptance rules.

The sender encodes the streams into eight PCP values. All eight egress queues receive eight frames each; the INET recommended priority mapping places PCP 1 in class 0 and PCP 0 in class 1. Classes 6 and 7 use credit-based shapers with 10 Mbit/s idle slopes. Bursts on both classes create a queue and delayed departures. The ATS run instead gives class 0 an eligibility-time queue and gate and meters stream 0 before its transmission: nine packets released 50 µs apart depart at intervals of at least 654 µs and arrive at the receiver. This is a selected setup, not an exhaustive proof of strict-priority arbitration, credit accounting, ATS parameter ranges or coexistence in all configurations. The eight streams using PCP 1 in the base run use PCP 0 in the ATS run, while stream 0 uses PCP 1, so only the metered stream enters that eligibility-time queue.

## Timing and limitations

Two independently configured grandmasters feed two gPTP domains in the existing failover topology. With the timing links enabled and 100 ms peer-delay intervals, each zone domain records 50 ns for its first three peer-delay measurements and receives Sync updates at 125.01493 and 250.01493 ms. These measurements exercise the model's request/response path and configured master/slave roles. The two sources and the delay processes are simulated INET components, not independent implementations, and the checker does not verify each packet or prove synchronization accuracy over clock and link variation.

The selected INET `Gptp` implementation configures master and slave ports directly and does not implement Announce-based best-master selection. Consequently this experiment cannot test independent Announce traffic, priority changes, election, role timeout or recovery. A [separate single-domain experiment](clock-27.md) injects priority changes and expiry without exchanging Announce messages. This gap also prevents treating the timing row as fully covered.

With the extended INET and RODAS release libraries configured, run:

```sh
python3 tests/misc/automotive/check_tsn27.py --mode release
python3 tests/misc/automotive/check_stream_identity.py
```
