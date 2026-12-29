# Network management and authenticated brake commands

This report describes the earlier profile. See the [review 26 follow-up](autosar-next.md) for subsequent changes and observations.

The optional profiles let a receiver decide whether to join a network or accept a brake command. In both experiments the receiver needs local information that the transmitted bytes alone cannot supply. A network node needs a cluster mask, while the brake receiver needs a full counter and the currently trusted key. [Review 25](../black-box/25/README.md) records the runs and reproduction commands.

## Which nodes wake up?

The CAN and UDP examples use the same eight-byte network management (NM) payload. Byte 0 identifies the sender. In the control bit vector at byte 1, bit 0 requests Repeat Message, bit 4 indicates active wake-up and bit 6 indicates partial networking information (PNI). Byte 2 carries a cluster bitmap and the last five bytes are zero. The [CanNm specification, §7.6](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_CANNetworkManagement.pdf) and [UdpNm specification, §7.9](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_UDPNetworkManagement.pdf) allow configurable layouts. This experiment fixes the positions, uses no user data and selects a zero cycle offset.

For example, the first three bytes change from `10 50 01` to `10 51 01` when node 16 requests another repeat phase. Its peer has already entered Ready Sleep. If the peer participates in cluster 1 it returns to Repeat Message and sends `11 40 01` without echoing the request bit. A peer configured for cluster 2 stays asleep. The same peer ignores `10 10 00`, which has no PNI. With filtering disabled on both nodes, unmarked packets wake the peer.

| R24-11 requirements in each module | Scope |
| --- | --- |
| 00120, 00121, 00111 | The local request occurs in Normal Operation at 24 ms on CAN and 42 ms on UDP. A participating peer re-enters Repeat Message within 1 ms. |
| 00107, 00119 | The model clears its repeat request on exit and also handles a received request in Normal Operation. The selected captures end transmission during the second repeat phase, so these branches need separate observations. |
| CanNm 00411, 00503 and UdpNm 00462, 00487 | With a nonzero mask the model assumes filtering is available and the option to stay awake for every NM message is off. A local intersection of the masks supplies the relevance decision normally obtained from Nm. |

The checker compares the payload sequence separately for each sender. Its positive cases require nine requests from the active node and eight peer transmissions. Sleep is a logical state. The channel refreshes timeouts at submission, so failures between submission and controller confirmation are outside the comparison. The UDP example uses a configured unicast peer. Distributed coordination, multicast membership, configurable user data, transceiver control and the complete AUTOSAR callback interface remain open.

## Why a valid tag can still fail verification

[SecOC R24-11 §7.10.3, SWS_SecOC_00192](https://www.autosar.org/fileadmin/standards/R24-11/CP/AUTOSAR_CP_SWS_SecureOnboardCommunication.pdf#page=66) specifies AES-128-CMAC, the low eight freshness bits and the high 24 authenticator bits for Profile 1. The brake example authenticates data identifier `3210`, the eight command bytes and a full 32-bit big-endian counter. The wire carries the command, one counter byte and three tag bytes. The counter width, identifier, increment window of eight and update schedule belong to this scenario.

The sender starts at 255. Its first command therefore carries zero, although the full value used for authentication is 256. A receiver starting at zero rejects that first byte as stale. For the next eight commands it reconstructs counters 1 through 8 and fails the tag comparison. A trusted checkpoint of 255 before reception makes all nine commands verifiable.

| Configuration | Trusted input | Reported serials |
| --- | --- | --- |
| LaggingReceiver | No update | None |
| TrustedSync | Receiver checkpoint at 100 ms | 1–9 |
| KeyChange | Both start at 255 and change key at 135 ms | 1–9 |
| KeyMismatch | Only the sender changes key | 1–5 |

The next protection or verification call applies the scheduled update once. Taking the maximum of the stored counter and the checkpoint prevents a late checkpoint from lowering the counter. The two public simulation keys are byte ranges 00–0F and 10–1F in hexadecimal. PyCryptodome independently calculates the expected payloads for all four schedules. This checks OpenSSL output and receiver decisions. It does not exercise key distribution, a network synchronization protocol, persistent storage across cold starts or actuator motion.

## Source fingerprints

The SHA-256 values identify the three AUTOSAR CP R24-11 PDFs linked above.

| Document | SHA-256 |
| --- | --- |
| CanNm | `15aca3c465e5a299603bbef9d8b1cacb5cfa2b25e1d1344b72367dbc4d59ce5b` |
| UdpNm | `f791b7afbdf4334e8b0786e5244f0f4e2e1b81e47147527cfe41baedaad1f0df` |
| SecOC | `2cfc51ca412b2445e6e50838672a52a93e31679e6762ff7039a212a5d22f277c` |
