# Review 36 · Stream identification and duplicate elimination

Either forward path alone preserved all 13 wheel events on the client
link. Removing both left six. The [replication checker](../../../misc/automotive/check_redundancy.py)
compares the complete wheel UDP payloads on both member paths and on the
link leaving the merger. The two paths carry redundancy tags with sequence
numbers starting at zero and VLAN identifiers 1 and 2. On the client link
the wheel events have neither tag.

| Condition through 150 ms | Primary | Secondary | Client |
| --- | ---: | ---: | ---: |
| Both paths available | 13 | 13 | 13 |
| Secondary cut at 80 ms | 13 | 6 | 13 |
| Primary cut at 80 ms | 6 | 13 | 13 |
| Both cut at 80 ms | 6 | 6 | 6 |
| Secondary delay set to 12 ms | 13 | 12 | 13 |

In the last run every captured secondary copy followed the next client
event. The last secondary copy falls outside the capture window. With
traffic to UDP ports 1000 and 1001 present on the primary and client
links, the secondary carried only wheel traffic among decoded IPv4 UDP
packets. This distinguishes the configured selection rule from indiscriminate
replication. Other encapsulations can escape the parser.

## Sequence rollover

In a separate release run both paths remained available. A 40 µs sample
period placed a full 16-bit wrap inside 2.65 s. The [capture summary](rollover.csv)
shows 65,625 consecutive sample IDs from 1 through 65,625 on each link,
with identical SHA-256 digests of the ordered wheel payloads. At samples
65,536 and 65,537 each path's redundancy sequence changed from 65,535 to
zero. The unsegmented SOME/IP Session ID also passed through zero at sample
65,536. This is separate from the TP session policy in [Review 32](../32/README.md).

The provider recorded 65,626 creations. The last scheduled sample was
at 25 ms + 65,625 × 40 µs = 2,650 ms, exactly at the simulation limit.
It was absent from all three link captures. The client acceptance count
was 65,625. The rollover comparison concerns the captured sequence only.

[IEEE 802.1CB-2017](../../../../doc/project/evidence/standard/ieee/802.1cb-2017/requirements.csv)
clauses 6–8 motivate these two regressions. A merger keyed on payload
equality could produce the same observations. The configured 32-entry
buffer has no measured capacity boundary here. Next vary the sequence
number independently of payload and compare late replicas on either side
of that boundary during wrap. Keep passive identification capabilities
and reverse-direction coverage separate.

## Reproduce the long run

Use the [shared environment](../34/README.md). The [tabulator](rollover.py)
uses the checker's Ethernet parser. The diagnostic network also imports
settings for inactive diagnostic endpoints. The simulator reports unused
entries for those settings.

```bash
set -e
x="$PWD/out/reviews32/wrap"
mkdir -p "$x"
(
    cd examples/automotive/diagnostics
    rodas --release -u Cmdenv -f zonal.ini -c Replication -r 0 --result-dir="$x" \
      '--*.backbone.numPcapRecorders=3' '--*.backbone.pcapRecorder[*].fileFormat="pcap"' \
      '--*.backbone.pcapRecorder[1].moduleNamePatterns="eth[0]"' \
      '--*.backbone.pcapRecorder[2].moduleNamePatterns="eth[1]"' \
      "--*.backbone.pcapRecorder[1].pcapFile=\"$x/primary.pcap\"" \
      "--*.backbone.pcapRecorder[2].pcapFile=\"$x/client.pcap\"" \
      '--*.scenarioManager.script=xml("<script/>")' '--*.server.app[0].samplePeriod=40us' \
      '--*.camera.app[0].source.productionInterval=10s' \
      '--*.radar.app[0].source.productionInterval=10s' \
      '--**.vector-recording=false' '--sim-time-limit=2650ms'
)
python3 tests/reports/black-box/36/rollover.py "$x"
grep -E 'sample(Created|Accepted):count' "$x"/*.sca
```

[Commands and outcomes](executions.csv) · [Dependencies](dependencies.csv) ·
[Input hashes](inputs.sha256)
