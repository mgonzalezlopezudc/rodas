# IVIM key revocation and replacement

Both vehicles start with the same trust root. At 1 s one receiver revokes a configured subject key. The [experiment](../../../examples/automotive/ivim/check_revocation29.py) repeats each schedule with the restricted receiver swapped between east and west. This isolates the effect of the local revocation decision from the vehicle's identity. The independent Pycrate inputs use an in-vehicle information message (IVIM) applicable in both directions.

The initial message at 0.5 s requests 18 km/h. The update at 1.5 s requests 36 km/h. A cancellation follows at 3 s, then a repeated message at 3.5 s. The vehicles record requested limits in metres per second, with −1 releasing the restriction.

| Receiver | Trust rejection times | Requested limit sequence | Release |
| --- | --- | --- | --- |
| Unrestricted | None | 5, 10, −1 | Cancellation at 3 s |
| Revoked, original key retained | 1.5, 3 and 3.5 s | 5, −1 | Expiry at 5 s |
| Revoked, replacement used for cancellation | 1.5 s | 5, −1 | Cancellation at 3 s |

The checker allows a 50 ms interval beginning at each expected acceptance, rejection and final release time. It checks the order of requested speeds. The absence of an additional rejection after replacement does not reveal the exact replay decision, and the requested speed does not measure vehicle motion.

The synthetic RIV1 envelope, one scheduled revocation and the [earlier credential exchange](facilities-28.md) leave live revocation distribution, independent trust infrastructure and standardized certificate lifecycle procedures open. Run `python3 examples/automotive/ivim/check_revocation29.py` with the release environment, SUMO and the Python reference packages loaded.
