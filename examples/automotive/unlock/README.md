# Which controllers have to wake to unlock a door?

A handle event at 15 ms starts a Local Interconnect Network (LIN) wake
pulse. With selective CAN wake enabled, the lock confirmed request 42
at 25.643 ms. The unrelated controller stayed asleep. Waking all the
controllers gave the same confirmation time.

After [building RODAS](../../../README.md#build-on-linux), run
`python3 examples/automotive/unlock/check.py` from the repository root.
It starts five release runs of 100 ms each and prints their shared output
directory. Each run contains a log, result vectors and a passive CAN capture.

## Follow request 42

The LIN pulse ends at 15.25 ms. After a configured 2 ms readiness delay,
the next scheduled door response reaches the listener at 20.583333333 ms.
That response carries the preconfigured number 42. The listener passes
it to the body controller, which starts sending CAN network management
(NM) frames.

The body waits for a new NM frame from the lock (identifier `0x601`).
It uses that frame as evidence that the lock application has started.
The body then issues `0x500` with 42 in the first byte. The lock replies
on `0x501` with the same number. Only this reply completes the request.
The monitor can observe these frames but cannot acknowledge them.

| Configuration | Lock startup | Unrelated controller | Handle to confirmation |
| --- | --- | --- | --- |
| Always | Already ready | Already ready | 10.948 ms |
| Full | 4 ms | Wakes with the lock | 10.643 ms |
| Selective | 4 ms | Remains asleep | 10.643 ms |
| Reject | 4 ms | Remains asleep | Rejected at the request event |
| NoDoor | No request | Remains asleep | No confirmation |

In the three runs with a sleeping lock and a request, the body retries
during startup. The lock becomes ready at 24.583333333 ms. It returns to
sleep at 80.803333333 ms, after the body releases its network request at
60 ms and the NM timers expire. In `Full` the unrelated controller follows
the same transitions. In `Selective` its ideal filter accepts only
identifier `0x602`, which the other controllers never transmit.

**Why did Always take longer?** The body requires a fresh NM observation
after each request. In `Always` the lock's preceding NM frame completed at
20.448 ms, just before the request. The next one completed at 25.448 ms.
In `Full` and `Selective` the first post-wake NM frame completed at
25.143333333 ms. This schedule alignment explains the 0.305 ms difference.

The model allows one outstanding request. A queued request has no expiry.
The lock suppresses a repeated number until it enters bus sleep. The
confirmation reports a simulated service response. Physical actuation,
power costs and hardware wake decoding are outside the experiment.
See [controller readiness](../readiness/), [logical NM states](../management/)
and the [LIN schedule](../lin/) for the component models.

## Estimate the effect of selective wake

Run `python3 examples/automotive/unlock/energy.py RESULTS`, replacing
`RESULTS` with the directory printed by `check.py`. The script merges
simultaneous sleep and readiness transitions, then integrates each state
through the final 100 ms cutoff. It includes the three controllers and
excludes the passive monitor, LIN devices and other vehicle loads.

For example, the lock spends 20.583 ms asleep before the request, 4 ms
starting and 56.220 ms ready. The final 19.197 ms asleep brings total
sleep to 39.780 ms. Multiplying milliseconds by watts gives millijoules.

| Configuration | Body | Lock | Unrelated | Total |
| --- | ---: | ---: | ---: | ---: |
| Always | 100 mJ | 100 mJ | 100 mJ | 300 mJ |
| Full | 100 mJ | 62.618 mJ | 62.618 mJ | 225.236 mJ |
| Selective | 100 mJ | 62.618 mJ | 1 mJ | 163.618 mJ |

These illustrative totals use **assumed** loads of 0.01 W asleep, 1.5 W
during startup and 1 W ready. No hardware power measurements enter this
model. Use `--watts SLEEP STARTUP READY` to substitute another set. Equal
power in all three states gives equal totals, even though the wake
patterns still differ. `Reject` has the same energy as `Selective` under
these assumptions, despite failing to unlock the door.
