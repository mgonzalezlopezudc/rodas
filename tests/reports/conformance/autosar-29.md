# Coordinating two CAN channels and restoring freshness

## When may both channels sleep?

The [paired network](../../../examples/automotive/management/PairedManagement.ned) connects two independently scheduled CAN networks through reciprocal `shutdownPartner` references between their lock controllers. Each controller has to reach its own waiting state and observe readiness from its configured peers. Only then can the pair prepare for sleep together. The coordination uses a local call between simulated controllers. The readiness indications travel on separate CAN buses.

The [checker](../../../examples/automotive/authentication/check_sync29.py) compares bit 3 of the second byte on identifier `0x600` with the readiness signal at each lock. The bit uses the coordinator indication described by AUTOSAR Classic R24-11 CanNm Table 7.2 and §7.9.7. The [three schedules](../../../examples/automotive/management/paired.ini) distinguish readiness from mere passage of time.

| Schedule | Left channel | Right channel | Both lock controllers |
| --- | --- | --- | --- |
| Paired | Ready at 35.244 ms | Ready at 50.244 ms | Prepare at 59.244 ms and sleep at 69.244 ms |
| Missing | Ready at 35.244 ms | No indication | Remain in Ready Sleep through 100 ms |
| Revoked | Ready at 35.244 ms, cleared at 42.244 ms | Ready at 50.244 ms | Remain in Ready Sleep through 100 ms |

The experiment exercises two channels with a shared shutdown decision. Independent distributed coordinators, recovery after a partition and general AUTOSAR Nm shutdown behavior remain open.

## Why the low byte cannot restore a counter

The brake sender starts at 512, so its next nine messages carry low bytes 1 through 9. A receiver restarting from zero sees the same low bytes it would see at the start of a new run. Without a checkpoint it reports eight authentication failures and one stale decision. With an authenticated counter of 512 the receiver accepts all nine and stores 521.

The optional `managerCheckpoint` startup value is a synthetic record encoded in hexadecimal. Four big-endian counter bytes precede a 16-byte AES-CMAC computed over the bytes `32 10` followed by the counter. The independent Python generator uses the test key with consecutive bytes from `20` to `2f` in hexadecimal. Changing the counter to 513 while retaining the tag leaves the stored value at zero. Replaying the original authenticated record after success leaves it at 521. These controls distinguish checking authenticity from checking whether an authentic checkpoint is newer.

The experiment covers one receiver, a preconfigured record and orderly file access. It does not exercise manager messages on a bus, production key provisioning, crash recovery or brake actuation. Run `python3 examples/automotive/authentication/check_sync29.py` with the release environment and PyCryptodomex available.
