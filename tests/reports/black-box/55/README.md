# Review 55 · CanNm withdrawal and diagnostic responses

A repeated network request can interrupt a pending transition to Prepare
Sleep. The [withdrawal experiment](withdrawal.py) moves the request by
one picosecond around the body controller's 44.240 ms transition in
[Distributed](../../../../examples/automotive/management/distributed30.ini).
Each run lasts 100 ms. The [observations](withdrawal.csv) use the
controller's state and readiness signals.

| Second request relative to transition | Body response | Lock readiness returns to zero |
| --- | --- | --- |
| 1 ps early | State 3 to 2 | 44.484 ms minus 1 ps |
| Equal | State 3 to 2 | 44.484 ms |
| 1 ps late | State 3 to 4, then 1 and later 2 | 44.484 ms plus 1 ps |

Only the late case briefly enters Prepare Sleep. Equality follows the
event order of this scenario. The lock reports withdrawal 244 µs after
each request and never enters Prepare Sleep. The release checker also
passed the nominal, missing and revoked cases.
[SWS_CanNm_00341 and 00348](../../../../doc/project/evidence/standard/autosar/cannm-r24-11/requirements.csv)
distinguish indication and cancellation on first qualifying reception
in Network Mode. State vectors alone cannot establish callback identity,
duplicate suppression or the first qualifying packet. Compare repeated
ready and clear frames with the actual indication interface next.

The [diagnostic fixture](../../../unit/DiagnosticWire_1.test) passed in
both builds. Pending, unrelated and incomplete responses cannot satisfy
the tested read. The fixture has one outstanding transaction. Competing
connections, independent deadlines and service arbitration remain open.

Run `python3 tests/reports/black-box/55/withdrawal.py` from the activated
project root. See the [execution ledger](../45/executions.csv).
