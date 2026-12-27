# Brake freshness at startup and restart

The authenticated brake sender and receiver start with a configurable
`initialFreshness` in the range 0 to 4,294,967,295. Both default to zero,
which preserves the original experiment. The initial counter values are
trusted inputs to the simulation. This model does not implement cold-restart synchronization,
persistence, anti-rollback storage or key provisioning.

Run from the repository root with the RODAS environment and OpenSSL 3 set up,
and the `pycryptodomex` package available to Python.

```sh
python3 examples/automotive/freshness/check.py
python3 examples/automotive/freshness/check.py --mode debug
```

The checker writes logs, captures and vectors in `out/freshness-*`. It runs
the authenticated direct-CAN network from the adjacent authentication
example. The public synthetic key and the 24-bit tag are experimental; see
[its contract](../authentication/README.md#reconstruct-the-source-capture).
The independent Python CMAC reference checks the transmitted bytes in the
boundary cases.

| Case | Expected observation |
| --- | --- |
| Freshness | Synchronized at 254; transmitted low bytes 255, 0, 1 authenticate and all nine snapshots reach the actuator. |
| WindowEight | Sender starts seven counts ahead; the first increment of eight and following frames authenticate. |
| WindowNine | Sender starts eight counts ahead; the first increment of nine and later frames are stale and none reaches the actuator. |
| BadTagRecovery | The first tag fails. The valid command at count 2 succeeds. Both 0 and 1 are within its acceptance window, so the test cannot infer the counter after rejection. |
| ReplayAfterRestart | Receiver crashes after accepting snapshot 5; a copy of it after restart is stale. Snapshot 7 is accepted; the brake is released on crash. |
| Interrupted | A verification job finishes after the receiver restarts; it produces no authentication decision or actuation. |
| SenderInterrupted | A generation job finishes after the sender restarts; it produces no CAN frame. |
| Exhaustion | The sender transmits at most through the maximum counter, then the next protection attempt raises an exhaustion error. |

Warm restart retains the counter in the module object. The receiver also
releases its active brake request on crash and keeps its command ordering
state. A queued job belongs to the lifecycle session in which it was
submitted; it is discarded if it returns in a later session. The replay
case checks retained freshness with an actual previously accepted frame;
it is distinct from the job interruption cases. The experiment does not
model recovery after a counter gap beyond the selected window or actual
power loss. The [vehicle comparison](../vehicle/) adds controller wake-up.
Execution times are configured simulation inputs.
