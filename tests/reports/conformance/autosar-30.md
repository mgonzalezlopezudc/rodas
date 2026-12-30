# Readiness and freshness exchanged on CAN

## Independent readiness announcements

The [distributed example](../../../examples/automotive/management/distributed30.ini) places two coordinators on one CAN channel. Each advertises the coordinator-ready bit in its own NM frame after releasing its local request. It can enter Prepare Sleep only after its local timeout and the configured peer's readiness indication have both occurred. A renewed local request clears the outgoing bit; a peer observes the withdrawal on the bus. The example uses no `shutdownPartner` reference or direct cross-node call.

In the nominal run, the body node enters Prepare Sleep at 44.240 ms and the lock at 48 ms; they enter Bus Sleep at 54.240 and 58 ms respectively. The body retains Ready Sleep when the lock never releases. In the withdrawal run, the body requests communication again before the lock becomes ready, and the lock observes the cleared bit. The [checker](../../../examples/automotive/authentication/check_sync30.py) matches the observed readiness changes against captured identifier and control-byte transitions, as well as checking the state outcomes.

This is a fixed, two-node, single-channel experiment, not a complete AUTOSAR Nm coordinator. Readiness is not authenticated and has no lease: loss, partition, crash after an announcement, delayed withdrawal, dynamically changing membership and coordinated multi-channel shutdown are not covered. A ready indication received during Prepare Sleep or Bus Sleep is ignored as a wake request; a non-ready frame can still wake the node. The timers are local simulation times, not synchronized hardware clocks.

## Authenticated manager record over CAN FD

A [separate CAN FD network](../../../examples/automotive/authentication/Sync30.ned) sends a 20-byte manager record on identifier `0x101` before two protected brake-format frames on `0x100`. The first four record bytes carry a big-endian counter and the next 16 carry AES-CMAC over Data ID `0x3210` and that counter, using the public synthetic key `20` through `2f` in hexadecimal. The receiver verifies the complete tag and accepts only a counter newer than its current verified value; it writes the optional checkpoint before advancing in memory. The following brake frames use the existing truncated-tag brake association and its eight-count acceptance window.

The sender starts at 512, so the two brake freshness bytes are 1 and 2. Without a manager frame, the receiver starts at zero and both tags fail. A valid 512 record allows both frames and advances the stored value to 514. Substituting 513 while retaining the tag leaves the record and both frames rejected; repeating a valid record yields one acceptance and one stale decision, followed by two accepted brake frames. The checker independently computes both types of CMAC and inspects the captured payloads and receiver decisions.

This isolated experiment tests authentication and synchronization over a modeled bus, not real brake actuation or key provisioning. It assumes a single writer to the checkpoint file and does not model power-loss durability, a challenge-response protocol, cryptographic key secrecy or an authenticated identity for the CAN sender. The public experiment keys and record format are not production security. It also does not establish a general AUTOSAR SecOC conformance claim.

Run `python3 examples/automotive/authentication/check_sync30.py` in the release environment with PyCryptodomex available. Existing [configured-checkpoint and paired-channel controls](autosar-29.md) exercise a different setup and remain separate.
