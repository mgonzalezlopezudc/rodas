# Checks for segmented UDP messages

These are test designs. The [assessment](../../../../../tests/reports/conformance/someip.csv)
identifies which observations are available. Generate expected bytes directly
from the chosen application data. Retain every datagram from the beginning
of the first transmission until the next publication interval has elapsed.
Use a fresh peer for each independent receiver case and observe every
delivery through the final probe.

## A. Identify an original

Publish two originals of each supported type with the same service, method
and client. Compare all type octets with their assigned base values plus
0x20. Require constant identity, version and return code across the pieces
of one original. Fail on reuse of its session for the second original.
Include a nonzero error code so that always writing zero is observable.

## B. Read the word at byte 16

For each datagram, subtract eight from its total byte count and compare
the result with the length field. Interpret the next four bytes after the
base header in network order. For a second piece at byte 1,392 with data
still to follow, the word must be 0x00000571. A final piece at that offset
uses 0x00000570. Check every reserved sender bit. Replay identical originals
with each reserved-bit combination independently at the beginning, middle
and end. The delivered contents must be invariant.

## C. Partition the payload

Offer 1,391, 1,392, 1,393, 2,784 and 2,785 distinguishable bytes under
enabled and disabled policies. A disabled type must produce no TP packets.
For each segmented original, sort nothing. Walk the capture in time order
and require each position to equal the running sum of prior data lengths.
All continuing pieces must have the same positive multiple of 16 at most
1,392. Check the maximum attempted size against any tighter declared limit.
The last piece must close the original exactly. A duplicate after completion
also fails the sender check. Eligibility alone does not force fragmentation.

## D. Select the receive context

Interleave distinguishable payloads while changing just one of address,
port or client ID. Repeat with independent message IDs. Reject cross-delivery
and mixed contents even when sessions coincide. Mutate the service, method,
versions and base type independently and ensure a mismatched piece cannot
finish the original. Change only the session during assembly. A complete
new original must be recoverable without the old bytes. Do not require the
abandoned session to survive.

## E. Deliver at the configured capacity

For capacity 48, try complete originals of 47, 48 and 49 bytes. Require
exactly one delivery for each admissible input and none above capacity.
Observe the cleared TP bit and compare every application byte. For the
receiver return-code rule only, deliberately supply different codes on the
two pieces. Reverse their arrival to separate last arrival from largest
offset. This inconsistent input cannot establish valid sender behavior.

## F. Distinguish a gap from descending order

Split 48 distinct bytes into three spans. Supply offsets 0, 16, 32 and
then 32, 16, 0 in separate sessions. Require one exact original after
the third piece only. Skip offset 16 in each direction and then offer it
late. Repeat the span opposite the first one. Any completion from that
sequence exposes reuse of the old span. Require a fresh complete session
to succeed so permanent rejection cannot pass.

## G. Distinguish overlap policies

Overlap two 32-byte spans by 16 bytes. Vary only the first or the last
shared byte. Repeat in both orders. With cancellation disabled, the last
arrival determines the conflicting byte. With the option enabled, a changed
byte may cancel assembly, while equal bytes must still permit completion.
Repeat with a full duplicate. Separately inject a 15-byte continuing span
and an out-of-range position. Observe safe handling and recovery on valid
traffic without requiring a particular internal buffer representation.
