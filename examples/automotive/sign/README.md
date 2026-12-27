# Advance advice and a physical sign

A fixed sign is recognized when the eastbound car's SUMO front reaches x=30 m.
The entry point is x=35 m. At recognition a separate application requests
4 m/s until the car exits at x=150 m. It uses its own `SumoMobility` request,
so a radio application's cancellation does not withdraw it. Recognition is
ideal and instantaneous, and the sign stays displayed throughout this run.
It is not a vision model or a model of a sign changing in response to radio
cancellation. All cases use the same physical sign and speed policy.

The roadside sender uses the [private roadwork profile](../ivim/README.md),
not IVIM. `Timely` transmits at 0.5 s, `Late` at 3 s, and `SignOnly` places the
car on another channel. The radio target is also 4 m/s. In the two connected
cases it is cancelled at 8 s, after physical recognition. The radio and the
physical sign each own an independent request. The lower active target wins.

A seed-0 release run with a 100 ms SUMO step produced the following results.

| Case | Recognition time / speed | Entry time / speed |
| --- | --- | --- |
| Timely | 3.5 s / 4 m/s | 4.7 s / 4 m/s |
| Late | 2.1 s / 10 m/s | 2.7 s / 7.75 m/s |
| SignOnly | 2.1 s / 10 m/s | 2.7 s / 7.75 m/s |

The timely car reaches the points later because it has already slowed down.
The late packet arrives after entry, so the late and sign-only trajectories
match up to that point. This is one deterministic geometry and does not
estimate delivery probability, driver behavior or stopping safety. The check
also observes speed after radio cancellation while the physical sign still
requests 4 m/s. It does not inspect the internal ownership map.

Run `python3 examples/automotive/sign/check.py` in the configured release
RODAS environment with the extended INET and SUMO libraries. The checker uses
fresh temporary result directories and verifies run identity and termination.
