# Review 93 · PC5 coverage and common time pools

A cell on 3.5 GHz provided a common time pool for 5.9 GHz while the
selector reported no coverage on 5.9 GHz. The [fixture](../../../misc/cellular/check_pool_coverage.py)
distinguishes these two decisions through the coverage trace, three
rejected requests and four transmissions. The
[model](../../../../integrations/simu5g/sidelink/model.md#selecting-a-pool-from-decoded-observations)
receives decoded observations between slot transactions. The run has
no infrastructure UEs.

| Request in ms | Observation before the request | Physical slot or drop |
| ---: | --- | --- |
| 310 | Zero level margin and advertisement for a different frequency | 312 |
| 410 | Zero quality margin but advertisement for the target | noNetworkPool |
| 510 | Cell 2 on 3.5 GHz changes tag from 3 to 4. Only the last slice matches. | noNetworkPool |
| 610 | The matching prefix completes the common map | 614 |
| 710 | Cell 1 on 5.9 GHz takes precedence with the same tag and a new prefix | noNetworkPool |
| 810 | Cell 1 supplies its final slice | 816 |
| 910 | Both cells disappear | 912 |

Between 330 and 360 ms, additional scans vary the level and quality
margins independently. A positive pair on the target carrier produces
coverage even when the advertised configuration is for another frequency.

Each transmission requires both candidate subchannels at the indicated
slot and matching packet trees from selection to the destination report.
The checks distinguish incomplete assembly from use of the wrong prefix.
The tag 3 prefix and the later wrong-cell prefix would both enable slot
512 if substituted for the missing tag 4 prefix.

[TS 38.304 V16.11.0](https://www.etsi.org/deliver/etsi_ts/138300_138399/138304/16.11.00_60/ts_138304v161100p.pdf#page=36)
§§5.2.3.2 and 8.1–8.2 distinguish positive selection margins on the target
carrier from detection of a provider on another carrier.
[TS 38.331 V16.21.0](../../../../doc/project/evidence/standard/3gpp/ts-38331-v16.21.0/sources.csv)
§5.2.2.4.13 requires matching segments before application. These inputs
represent only decoded time bitmap slices. The experiment leaves
over-the-air measurement, encoded SIB12 assembly, stored area validity,
dedicated signalling and receive monitoring open. Preferring a suitable
on-carrier provider and withholding transmissions during acquisition
are model policies. [Review 88](../88/README.md) separately checks
continuity when the scenario explicitly requests it.

## Reproduction

Use matching extended INET, RODAS and Simu5G builds. The
[execution ledger](executions.csv) includes the transition replay and
six other release checks. The [input manifest](dependencies.csv)
records the selected sources for these runs.

```bash
export TMPDIR="$PWD/out"
source setenv
unset OMNETPP_NED_PACKAGE_EXCLUSIONS
python3 tests/misc/cellular/check_pool_coverage.py --mode release
python3 tests/misc/cellular/check_pool_coverage.py --mode debug
```
