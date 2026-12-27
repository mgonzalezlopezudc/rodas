# What happens when the freshness counter wraps or restarts?

After count 255 the sender transmits freshness byte 0. The receiver can
still authenticate the command because both ends use the full count 256
to calculate the tag. A receiver that starts with the wrong high byte can
see the expected low byte and still reject a legitimate message.

Run these commands from the repository root with the
[authentication dependencies](../authentication/) and the corresponding
RODAS builds. Add `--case BadWindowEdge` to run a single configuration.

```sh
python3 examples/automotive/freshness/check.py
python3 examples/automotive/freshness/check.py --mode debug
```

The checker writes logs, captures and vectors in `out/freshness-*`.
It uses an independent Python AES-CMAC calculation over the captured
application bytes and the expected full counter. The public synthetic
key and the three-byte tag follow the [brake experiment's layout](../authentication/README.md#reconstruct-the-source-capture).
The receiver accepts a forward step of one to eight counts. That window
is a model choice.

## Test the window at both edges

| Run | Receiver's initial count | First full count | Observation |
| --- | ---: | ---: | --- |
| Freshness | 254 | 255 | Low bytes 255, 0 and 1 authenticate. All nine snapshots reach the actuator. |
| WindowEight | 0 | 8 | All nine authenticate. |
| WindowNine | 0 | 9 | All nine are stale. |
| BadTagRecovery | 0 | 1 | The first tag fails. The valid command at count 2 succeeds. |
| BadWindowEdge | 0 | 8 | The first tag fails. The next eight commands are stale. |

Count 2 is acceptable starting from either 0 or 1. To test whether a bad
tag could move the window, compare `WindowEight` and `BadWindowEdge`.
Both send counts 8 through 16. Only the first tag differs. If the receiver
committed the failed count 8, count 9 would be one step ahead. Instead,
the receiver reports it stale, consistent with retaining count 0.

## Compare cold initial conditions and warm restarts

Both `ColdReset` and `ColdAligned` start the sender at 256. They transmit
the same nine frames with full counts 257 through 265. In `ColdReset` the
receiver starts at 0. It attempts to verify the first eight tags with the
wrong high byte and rejects the ninth count as outside the window. In
`ColdAligned` the receiver also starts at 256 and accepts all nine.

The `initialFreshness` parameter is a trusted input from 0 to 4,294,967,295
at each endpoint and defaults to zero. The two cold cases show why the
starting state matters. They leave the source of that state to the
experimenter. The model has no synchronization exchange, persistent storage,
anti-rollback mechanism or key provisioning.

| Run | Observation |
| --- | --- |
| ReplayAfterRestart | The receiver releases its brake at the 132 ms crash. After startup, a copy of the previously accepted fifth snapshot is stale. Snapshot 7 succeeds. |
| Interrupted | Verification completes after receiver startup. There is one captured source frame and no authentication or application decision. |
| SenderInterrupted | Generation completes after sender startup. There is no captured source frame or application decision. |
| Exhaustion | The sender transmits count 4,294,967,295. The next attempt terminates the simulation with the exhaustion diagnostic. |

A warm restart retains the counter in the module object. Queued work
belongs to the session that submitted it. The two interruption runs
observe CPU completions and the absence of downstream actions. They do
not trace individual job identifiers. The [vehicle comparison](../vehicle/)
adds controller wake-up and switch congestion.
