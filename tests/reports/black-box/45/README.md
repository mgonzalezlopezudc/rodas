# Review 45 · Restoring execution evidence

All **232 native fixtures passed in release and debug**. They include the
228 fixtures at `99099418776a4c71b5529477ca014baa7db386b8` and four new
fixtures in this series. The [ledger](executions.csv) contains 525 passing
invocations of 288 files, comprising 284 release, 237 debug, three Python
and one independent reference invocation. One invocation can contain
several configurations. The fifth new file exercises the offline receiver
in Python. All five have [independent reviews](../../../quality/reviews.csv).

The changes to CAN invalidated the previous evidence required by ten
release fixtures behind nine verified conditions. The new ledger covers
all ten. The standalone PC5 capacity comparison has a fresh reference
result. Its old Review 27 release record still has changed inputs and
cannot qualify a simulation. Historical records remain intact.

## Dependency check

The [input groups](dependencies.csv) now include the GeoNetworking router,
forwarding implementation and SUMO physical environment. Diagnostic wire
and end-to-end protection units use their own implementation groups.
A bus edit therefore leaves those two isolated units current.

In a disposable copy of the proposed tree, append a newline to one
[listed input](driftcheck.csv) at a time. Compare the groups returned by
`dependency_changes` in the [matrix generator](../../../../_scripts/conformance-matrix.py)
with the groups on each ledger row, then restore the file. The CAN change
affected 155 records, each GeoNetworking change affected 144 and each
environment change affected 56. Both controls stayed current, and all
groups matched again after restoration. These are conservative input
sets. A fixture can depend on only part of a group. New source files,
toolchains and unrecorded external builds require a separate check.

## Reproduction

Use OMNeT++ 6.5.0, the extended INET tree
`39544ff9c850f9cfde76c44488a152466a370540` and the Simu5G adapter environment
in [Review 34](../34/README.md#reproduce-the-series). The native rows
give single-file replay commands. The 228 original fixtures ran in
batches, followed by separate invocations of the added files. A complete
replay at this revision can batch all 232.

```bash
set -e
mkdir -p out/r45
export TMPDIR="$PWD/out"
source setenv
mapfile -t fixtures < <(git ls-files 'tests/*.test')
for mode in release debug; do
    make -j4 MODE="$mode" simu5g
    OMNETPP_NED_PACKAGE_EXCLUSIONS="inet.examples;inet.showcases;inet.tutorials" \
        MODE="$mode" tests/run-extended --wired-ned --reuse-probe-rules \
        --reuse-launcher --jobs 4 --batch-generate --keep-going \
        --durations "out/r45/$mode.jsonl" "${fixtures[@]}"
done
unset OMNETPP_NED_PACKAGE_EXCLUSIONS
python3 tests/quality/report.py
make check-python
python3 _scripts/conformance-matrix.py --archive ../rodas-standards \
    --inet-tree "$(git -C "$INET_ROOT" write-tree)" --out out/r45/matrix
../standards-tools/bin/standards-inventory . --archive ../rodas-standards
../standards-tools/bin/standards-conformance .
sha256sum --quiet -c tests/reports/black-box/45/inputs.sha256
```

Replay the Python commands in the ledger separately. Prepare the external
inputs for [PC5](../54/README.md), [facilities](../56/README.md) and
[ngspice](../58/README.md) first. The [series manifest](inputs.sha256)
covers the registered run dependencies, fixtures, registers and review
artifacts at publication. Use it at the matching revision.

[Series results and remaining work](../59/README.md)
