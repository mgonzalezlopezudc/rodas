# Reviews 32–44 · Standards evidence and execution audit

**217 of 227 assessments now link to executions, including 189 of 192
selected assessments.** Two bounded SOME/IP-TP conditions moved to verified.
The [profile report](../../../../doc/project/evidence/conformance/status.md)
now records 14 verified, 174 partial, nine optional, four missing and
26 unresolved assessments. These are counts of roles and conditions.
No whole profile receives a conformance or verification depth declaration.

The series started at `e4c7b7f2861cd4930f5ad980483fff21db576fbf` on
31 December 2026. Each report identifies the inputs for the working
snapshot. Five new test files and ten claims received independent
[black-box reviews](../../../quality/reviews.csv). Existing files retain
their earlier reviews. The table distinguishes fresh fixture runs from
additional experiments and source decisions.

| Review | Evidence and decision |
| --- | --- |
| [32 · Sender policy](../32/README.md) | Identical publication schedule and exact wire bytes with segmentation enabled or disabled. |
| [33 · Receiver isolation](../33/README.md) | Four concurrent clients, three-piece reserved fields, cancellation and recovery. |
| [34 · Execution audit](#execution-audit) | Seven previously unlinked rows gained runs for existing claims. |
| [35 · CAN](../35/README.md) | Error polarity, acknowledgement, confinement and restart under load. |
| [36 · Redundancy](../36/README.md) | Three observation points, path cuts, delayed replicas and sequence rollover. |
| [37 · TSN ports and clocks](../37/README.md) | Full-duplex timing, gate admission, bridge capacity and recovery. |
| [38 · ISO-TP](../38/README.md) | WAIT budget boundaries and the remaining ISO source decision. |
| [39 · FlexRay](../39/README.md) | Startup eligibility, loss of synchronization and correction across cycles. |
| [40 · PC5](../40/README.md) | Selection, control fields and separate 5G-LENA comparisons. |
| [41 · AUTOSAR](../41/README.md) | Flow Control, diagnostic responses, readiness and freshness. |
| [42 · ITS-G5](../42/README.md) | Two-way Vanetza exchange and independent facilities decoding. |
| [43 · J1939](../43/README.md) | Two fresh Linux comparisons and outstanding SAE editions. |
| [44 · Physical layer](../44/README.md) | Circuit replay and a 28-case model sensitivity sweep. |

## Execution audit

All 357 recorded executions across 200 distinct files passed. The series
includes 197 release runs, 157 debug runs, two Python module runs and one
standalone reference comparison. A fixture invocation can run multiple
configurations. These counts exclude auxiliary experiments and repeated
links from a single fixture to different claims.

Review 34 adds [20 executions](executions.csv) covering 18 files. Sixteen
ran in release, two of those also ran in debug and two Python modules
ran three unit cases each. Four selected rows already had claims but no
matrix execution. The other three newly linked rows in this audit concern
scheduled TSN egress, the J1939 transport peer and the cellular terminal.

| Selected row | First matrix observation |
| --- | --- |
| LIN sleep | The master sends identifier 0x3c followed by 00 and seven FF bytes. The 90.25 ms wake event is digital. |
| CAN capture metadata | Full SocketCAN records give a big-endian identifier, bounded length, flags and a reserved byte. Shortened records remain outside the check. |
| TSN receipt | Clock update times and timeout and restoration signals separate a missing update from a drifting clock. |
| FlexRay exporter | The Python FIBEX test recalculates five header CRCs. Slot 86 distinguishes recomputation from copying a template. |

The [execution ledger](executions.csv) also supersedes earlier runs with
untracked or changed inputs. [Review 40](../40/executions.csv) supplies
the independent capacity query and [Review 42](../42/executions.csv) the
facilities peer. [Reviews 36](../36/README.md) and [37](../37/README.md)
supply three new TSN links, bringing the increase from 207 to 217.

All ten unlinked rows lack a claim. The three selected gaps are J1939 FD
transport, the FlexRay physical transceiver and 100BASE-T1/1000BASE-T1.
The four optional rows concern ISO-TP over XL, FD Light, the XL attachment
interface and scheduled end-station egress. Applicability remains undetermined
for ISO-TP functional addressing, the generic J1939 controller and the PC5
channel. See the [missing sources](../../../../doc/project/evidence/standard/missing-sources.csv)
and [verification priorities](../../../../doc/project/evidence/conformance/depth.md).

## Reproduce the series

Use the snapshot containing these reports. Each `executions.csv` records
the command, mode, fixture digest, exit code and selected dependency groups.
The native run count appears when the runner printed one. The Python and
standalone reference modes cannot satisfy a release requirement. Auxiliary
peer exchanges, the long rollover run and the electrical sweep are documented
in their own reports. They do not increase the fixture counts.

Use OMNeT++ 6.5.0 and set `INET_ROOT` to the extended tree
`39544ff9c850f9cfde76c44488a152466a370540`. Set `SIMU5G_ROOT` to its
compatible built adapter dependency for the cellular runs. The full INET
examples and showcases must be visible to the backbone and edge checkers.
The peer procedures also need the local ASN.1 libraries, ETSI archive,
5G-LENA and Vanetza. The circuit comparison needs ngspice.

```bash
set -e
mkdir -p out/reviews32
export TMPDIR="$PWD/out"
source setenv
unset OMNETPP_NED_PACKAGE_EXCLUSIONS
for mode in release debug; do
    make -j4 MODE="$mode" simu5g
done
for n in {32..44}; do
    sha256sum --quiet -c "tests/reports/black-box/$n/inputs.sha256"
done
python3 tests/quality/report.py
make check-python
python3 _scripts/conformance-matrix.py --archive ../rodas-standards \
    --inet-tree "$(git -C "$INET_ROOT" write-tree)" --out out/reviews32/matrix
../standards-tools/bin/standards-inventory . --archive ../rodas-standards
../standards-tools/bin/standards-conformance .
```

Run the commands in the relevant ledger from the repository root, preparing
the peer inputs in [Review 40](../40/README.md) and [Review 42](../42/README.md)
first. The original native runs excluded the INET examples, showcases and
tutorials to reduce startup time. The [input hashes](inputs.sha256) and
[dependencies](dependencies.csv) identify selected tracked files. They
exclude toolchains and external binary contents unless a report expressly
records a binary hash. Historical results retain their original dependencies
and can still show changed inputs.
