# LIN-triggered unlock

Run `python3 examples/automotive/wakeup/check.py` after activating `setenv`
and building release. The LIN bus first sends a sleep command. A door pulse
ends at 15.25 ms. After the configured 2 ms readiness delay, the scheduled
response carries request number 42. A listener submits that number to the
body controller, which sends the command over CAN. The lock returns the same
number and the body records receipt. The monitor is listen-only.

In `Door` the trigger records request 42 at 20.583333333 ms and the body
records confirmation at 24.075333333 ms. The 3.492 ms delay starts at
the trigger. The capture contains one service frame each on 0x500 and
0x501. In `NoDoor` the publisher is suppressed and neither ID appears.
The checks do not isolate the readiness delay from the wait for the next
slot. The physical CAN controller stays awake. The interface handles one
request. The [UDP comparison](../recovery/) adds a second logical cluster.
